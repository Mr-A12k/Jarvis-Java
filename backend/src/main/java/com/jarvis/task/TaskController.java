package com.jarvis.task;

import com.jarvis.automation.BrowserService;
import com.jarvis.chat.*;
import com.jarvis.files.LocalFiles;
import com.jarvis.realtime.RealtimeFactService;
import com.jarvis.web.*;
import jakarta.validation.Valid;
import jakarta.validation.constraints.*;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.time.*;
import java.util.*;
import java.util.concurrent.Callable;
import org.springframework.http.MediaType;
import org.springframework.web.bind.annotation.*;
import reactor.core.publisher.*;
import reactor.core.scheduler.Schedulers;

@RestController
@RequestMapping("/api/v1/tasks")
public class TaskController {
    public record Command(@NotBlank @Size(max=4000) String text) {}
    public record Step(String tool, String status, String detail) {}
    public record Result(String status, String message, List<Step> steps, List<WebSearch.Source> sources, Instant checkedAt) {}
    private final TaskPlanner planner;
    private final Arithmetic calculator = new Arithmetic();
    private final DesktopTools desktop;
    private final WebSearch search;
    private final BrowserService browser;
    private final ChatService chat;
    private final LocalFiles files;
    private final RealtimeFactService facts;

    public TaskController(TaskPlanner planner, DesktopTools desktop, WebSearch search, BrowserService browser,
                          ChatService chat, LocalFiles files, RealtimeFactService facts) {
        this.planner = planner;
        this.desktop = desktop;
        this.search = search;
        this.browser = browser;
        this.chat = chat;
        this.files = files;
        this.facts = facts;
    }

    @PostMapping("/run")
    public Mono<Result> run(@Valid @RequestBody Command command) {
        return stream(command).filter(result -> !result.status.equals("running")).reduce((first,last) ->
            new Result(last.status, first.message + "\n\n" + last.message,
                java.util.stream.Stream.concat(first.steps.stream(),last.steps.stream()).toList(),last.sources,last.checkedAt));
    }

    @PostMapping(value="/stream", produces=MediaType.APPLICATION_NDJSON_VALUE)
    public Flux<Result> stream(@Valid @RequestBody Command command) {
        var plan = planner.plan(command.text);
        if (plan.isEmpty()) {
            var action = new TaskPlanner.Action("math.calculate", command.text);
            try {
                var answer = calculator.answer(command.text);
                if (answer.isPresent()) return Flux.just(result(action, "completed", answer.get(), List.of()));
            } catch (com.jarvis.common.ApiException invalid) {
                return Flux.just(result(action, "clarify", invalid.getMessage(), List.of()));
            }
        }
        if (plan.isEmpty()) return Flux.just(new Result("unsupported","No matching tool.",List.of(),List.of(),Instant.now()));
        return Flux.fromIterable(plan).concatMap(action -> Flux.concat(
            Mono.just(result(action,"running","",List.of())),
            Mono.defer(() -> execute(action)).timeout(Duration.ofSeconds(120))
                .onErrorReturn(result(action,"unavailable","The tool could not finish. Check the service and retry.",List.of()))),1)
            .takeUntil(event -> event.status.equals("unavailable") && !event.steps.getFirst().tool.equals("browser.search"));
    }

    private Result result(TaskPlanner.Action action,String status,String message,List<WebSearch.Source> sources) {
        return new Result(status,message,List.of(new Step(action.tool(),status,action.argument())),sources,Instant.now());
    }

    private Mono<Result> execute(TaskPlanner.Action action) {
        String argument = action.argument();
        return switch (action.tool()) {
            case "window.focus" -> local(action, () -> desktop.focus(argument));
            case "app.open" -> local(action, () -> desktop.open(argument));
            case "device.status" -> local(action, desktop::capabilities);
            case "note.create" -> local(action, () -> desktop.note(argument));
            case "browser.search" -> local(action, () -> desktop.browse("https://duckduckgo.com/?q=" +
                    URLEncoder.encode(argument, StandardCharsets.UTF_8)));
            case "browser.open" -> local(action, () -> {
                browser.validateUrl(argument);
                return desktop.browse(argument);
            });
            case "page.read" -> io(() -> browser.navigate(argument,15000)).flatMap(page -> {
                if (page.statusCode() >= 400 || !safeLink(page.finalUrl())) return missing(action);
                return summarize(action,List.of(new WebSearch.Source(1,page.title(),page.finalUrl(),LocalFiles.clip(page.content(),1800))));
            });
            case "web.search" -> search.search(argument).flatMap(found -> summarize(action,
                LocalWebDecision.rank(argument, found.stream().filter(s -> safeLink(s.url())).toList())));
            case "file.search" -> io(() -> files.retrieve(argument)).flatMap(hits -> {
                if (hits.isEmpty()) return missing(action);
                var evidence = new StringBuilder();
                var references = new StringBuilder();
                int index = 0;
                for (var hit : hits.stream().limit(4).toList()) {
                    String label = "[" + (++index) + "] " + hit.path();
                    evidence.append(label).append(" ").append(hit.excerpt()).append("\n");
                    references.append("\n").append(label);
                }
                return answer(argument,evidence.toString()).map(text -> result(action,"completed",text+"\n"+references,List.of()));
            });
            case "market.research" -> io(() -> market(action));
            case "mail.review" -> chat.draftEmail(argument)
                .map(body -> result(new TaskPlanner.Action("mail.review",body),"review",
                    body.isBlank() ? "Model unavailable. Enter your draft below." : "Review the email below before sending.",List.of()));
            case "code.help" -> chat.respondOnly(new ChatRequest(argument,List.of()))
                .collectList().map(parts -> result(action,"completed",String.join("",parts),List.of()));
            default -> Mono.just(result(action,"unsupported",argument,List.of()));
        };
    }

    private static boolean safeLink(String url) {
        try {
            URI uri = URI.create(url);
            return uri.getHost()!=null && uri.getUserInfo()==null && "https".equalsIgnoreCase(uri.getScheme());
        } catch (RuntimeException invalid) { return false; }
    }

    private Mono<Result> missing(TaskPlanner.Action action) {
        return Mono.just(result(action,"unavailable","No usable evidence was found.",List.of()));
    }

    private Mono<String> answer(String question,String evidence) {
        return chat.streamFiles(new ChatRequest(question,List.of()),evidence).collectList().map(parts -> String.join("",parts));
    }

    private Mono<Result> summarize(TaskPlanner.Action action,List<WebSearch.Source> sources) {
        if (sources.isEmpty()) return missing(action);
        Instant fetched = Instant.now();
        return ("web.search".equals(action.tool())
                ? com.jarvis.web.GroundedResearch.answer(chat, action.argument(), sources)
                : answer("Summarize relevant findings for " + action.argument(),LocalWebDecision.context(sources,650)))
            .onErrorReturn("Sources found. Local summarization is unavailable.")
            .map(text -> result(action,"completed",text + "\n\nRetrieved " + fetched,sources));
    }

    private Result market(TaskPlanner.Action action) {
        String ticker = action.argument().replaceFirst("(?i)^/stock +","").strip().toUpperCase(Locale.ROOT);
        var symbols = ticker.matches("[A-Z][A-Z0-9.\\-]{0,14}") ? List.of(ticker) : List.of("^NSEI","^BSESN","^GSPC");
        var summary = new StringBuilder("Market snapshot · quotes may be delayed.\n");
        var sources = new ArrayList<WebSearch.Source>();
        for (String symbol : symbols) {
            var quote = facts.fetchQuote(symbol);
            if (quote == null || quote.price() <= 0 || quote.quoteTimeEpochSeconds() <= 0 || !safeLink(quote.sourceUrl())) continue;
            sources.add(new WebSearch.Source(sources.size()+1, quote.name(), quote.sourceUrl(),quote.marketSessionStatus()));
            summary.append(String.format(Locale.ROOT,"\n- %s %.2f %s (%+.2f%%) · %s · %s [%d]",symbol,quote.price(),
                quote.currency(),quote.changePercent(),Instant.ofEpochSecond(quote.quoteTimeEpochSeconds()),quote.marketSessionStatus(),sources.size()));
        }
        if (sources.isEmpty()) return result(action,"unavailable","No timestamped market quotes available.",List.of());
        summary.append("\n\nResearch only. Check session and quote times before comparing markets. Use /stock SYMBOL for a specific ticker.");
        return result(action,"completed",summary.toString(),sources);
    }

    private Mono<Result> local(TaskPlanner.Action action,Callable<String> work) {
        return io(work).map(message -> result(action,"completed",message,List.of()))
            .onErrorResume(IllegalStateException.class, e -> Mono.just(result(action,"unavailable",e.getMessage(),List.of())));
    }

    private static <T> Mono<T> io(Callable<T> work) {
        return Mono.fromCallable(work).subscribeOn(Schedulers.boundedElastic());
    }
}
