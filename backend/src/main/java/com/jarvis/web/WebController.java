package com.jarvis.web;

import com.jarvis.chat.*;
import com.jarvis.common.ApiErrors;
import com.jarvis.knowledge.KnowledgeService;
import jakarta.validation.Valid;
import jakarta.validation.constraints.*;
import java.util.List;
import java.util.Objects;
import java.util.Optional;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.MediaType;
import org.springframework.http.codec.ServerSentEvent;
import org.springframework.web.bind.annotation.*;
import reactor.core.publisher.*;

@RestController
@RequestMapping("/api/v1/web")
public class WebController {
    private final WebSearch search;
    private final ChatService chat;

    public WebController(WebSearch search, ChatService chat) {
        this(search, chat, null);
    }

    @Autowired
    public WebController(WebSearch search, ChatService chat, @Autowired(required = false) KnowledgeService knowledgeService) {
        this.search = search;
        this.chat = chat;
    }

    public record Request(
            @NotBlank @Size(max=300) String message,
            @Size(max=6) List<ChatRequest.Turn> history
    ) {
        public Request {
            history = history == null ? List.of() : List.copyOf(history);
        }
        public Request(String message) {
            this(message, List.of());
        }
    }
    public record Data(String text, List<WebSearch.Source> sources, String code, String message) {}

    public record ProviderInfo(String id, String displayName, String description, boolean active) {}
    public record ProviderUpdateRequest(String provider) {}

    @GetMapping("/providers")
    public List<ProviderInfo> getProviders() {
        SearchProvider current = search.getActiveProvider();
        return java.util.Arrays.stream(SearchProvider.values())
                .map(p -> new ProviderInfo(p.name(), p.displayName(), p.description(), p == current))
                .toList();
    }

    @PostMapping("/provider")
    public ProviderInfo setProvider(@RequestBody ProviderUpdateRequest req) {
        SearchProvider selected = SearchProvider.fromString(req != null ? req.provider() : null);
        search.setActiveProvider(selected);
        return new ProviderInfo(selected.name(), selected.displayName(), selected.description(), true);
    }

    @PostMapping(value="/stream", produces=MediaType.TEXT_EVENT_STREAM_VALUE)
    public Flux<ServerSentEvent<Data>> stream(@Valid @RequestBody Request request) {
        String resolvedQuery = ResearchQuery.resolve(new ChatRequest(request.message(), request.history()), true).text();
        var fact = new LocalFacts().answer(resolvedQuery);
        if (fact.isPresent()) {
            return Flux.just(event("delta", new Data(fact.get(), null, null, null)), event("done", new Data(null, null, null, null)));
        }

        return GroundedResearch.retrieve(search, chat, resolvedQuery)
                .flatMapMany(sources -> Flux.just(event("sources", new Data(null, sources, null, null)))
                        .concatWith(GroundedResearch.answer(chat, resolvedQuery, sources)
                                .map(text -> event("delta", new Data(text, null, null, null)))))
                .concatWithValues(event("done", new Data(null, null, null, null)))
                .onErrorResume(error -> {
                    var safe = ApiErrors.modelError(error);
                    return Mono.just(event("error", new Data(null, null, safe.code(), safe.getMessage())));
                });
    }

    private static ServerSentEvent<Data> event(String type, Data data) {
        return ServerSentEvent.<Data>builder(data).event(type).build();
    }
}
