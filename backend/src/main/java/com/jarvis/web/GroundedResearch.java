package com.jarvis.web;

import com.jarvis.chat.ChatRequest;
import com.jarvis.chat.ChatService;
import java.util.*;
import java.util.regex.Pattern;
import reactor.core.publisher.Mono;

/** Never promote a model completion to evidence for a later request. */
public final class GroundedResearch {
    private GroundedResearch() {}
    public static final String MISSING = "No verified web search results were found that answer this question. No unsupported offline answer was substituted.";
    private static final Pattern CITATION = Pattern.compile("\\[(\\d+)\\]");
    private static final Pattern NUMBER = Pattern.compile("\\b\\d+(?:[.,]\\d+)*\\b");

    public static Mono<List<WebSearch.Source>> retrieve(WebSearch search, ChatService chat, String query) {
        if (search == null) return Mono.just(List.of());
        var selector = new LocalWebDecision(chat);
        Mono<List<WebSearch.Source>> web = Mono.defer(() -> search.search(query))
                .flatMap(results -> selector.select(query, results)).defaultIfEmpty(List.of());
        if (search.getActiveProvider() != SearchProvider.AUTO || !WebSearch.referenceQuestion(query)) return web;
        // Respect encyclopedia search ordering after filtering by the requested terms.
        // Avoid a second generative selection pass over near-identical article titles.
        return search.reference(query)
                .map(results -> referencePassages(query, results))
                .onErrorReturn(List.of()).filter(results -> !results.isEmpty()).switchIfEmpty(web);
    }

    private static final Pattern DATE = Pattern.compile(
            "(?i)\\b(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\\s+\\d{1,2}\\b");
    private static final Pattern RANGE = Pattern.compile("\\b\\d+\\s*[–—-]\\s*\\d+\\b");
    private static final Pattern YEAR = Pattern.compile("\\b(?:1[0-9]|20)\\d\\d\\b");

    static List<WebSearch.Source> referencePassages(String query, List<WebSearch.Source> results) {
        // A single focused question needs the top matching article, not every related title.
        for (var source : results) {
            String topic = WebSearch.eventTopic(query);
            if (!LocalWebDecision.isSourceRelevant(topic.isBlank() ? query : topic, source)) continue;
            String excerpt = passage(query, source);
            if (!excerpt.isBlank()) return List.of(new WebSearch.Source(1, source.title(), source.url(), excerpt));
        }
        return List.of();
    }

    private static boolean pointInTime(String query) {
        return query.matches("(?i)^(?:when (?:did|was|is|will)|(?:on )?what date)\\b.*");
    }

    static String passage(String query, WebSearch.Source source) {
        String article = source.snippet().replaceAll("\\s+", " ").strip();
        if (!WebSearch.eventTopic(query).isBlank()) return eventPassage(query, source);
        if (!pointInTime(query)) return LocalWebDecision.clip(article, 540);
        var actions = LocalWebDecision.terms(query);
        actions.removeAll(LocalWebDecision.terms(source.title()));
        String best = "";
        int bestScore = 0;
        for (String sentence : article.split("(?<=[.!?])\\s+")) {
            if (RANGE.matcher(sentence).find()) continue;
            boolean exact = DATE.matcher(sentence).find();
            if (!exact && !YEAR.matcher(sentence).find()) continue;
            var matching = LocalWebDecision.terms(sentence);
            matching.retainAll(actions);
            if (!actions.isEmpty() && matching.isEmpty()) continue;
            int score = matching.size() + (exact ? 5 : 1);
            if (score > bestScore) {
                best = sentence;
                bestScore = score;
            }
        }
        if (best.isBlank()) return "";
        // Keep the event and its date together. Supply the opening year only as context.
        var year = YEAR.matcher(article.split("(?<=[.!?])\\s+", 2)[0]);
        if (!YEAR.matcher(best).find() && year.find()) best += " (Article opening year: " + year.group() + ")";
        return LocalWebDecision.clip(best, 530);
    }

    /** Search the body for the requested event, including alternate names from cast credits. */
    static String eventPassage(String query, WebSearch.Source source) {
        String body = source.snippet();
        var plot = Pattern.compile("(?is)==\\s*(?:plot|synopsis|story|summary)\\s*==(.+?)(?:\\n==|$)").matcher(body);
        boolean narrative = plot.find();
        String section = (narrative ? plot.group(1) : body).replaceAll("\\s+", " ").strip();
        var names = LocalWebDecision.terms(query);
        names.removeAll(LocalWebDecision.terms(source.title()));
        names.removeAll(Set.of("die","died","dies","dead","death","survive","killed","climax","ending","happened","happend","final","snap"));
        String alias = "";
        var credits = Pattern.compile("(?m)\\bas ([\\p{L}.' -]{2,50}) / ([\\p{L}.' -]{2,50})[:\\n]").matcher(body);
        String compact = query.toLowerCase(Locale.ROOT).replace(" ", "");
        while (credits.find()) {
            if (compact.contains(credits.group(1).strip().toLowerCase(Locale.ROOT).replace(" ", ""))
                    || compact.contains(credits.group(2).strip().toLowerCase(Locale.ROOT).replace(" ", ""))) {
                alias = credits.group(1).strip() + " / " + credits.group(2).strip();
                names.addAll(LocalWebDecision.terms(alias));
                break;
            }
        }
        String[] lines = section.split("(?<=[.!?])\\s+");
        boolean fate = query.matches("(?i).*\\b(?:die|died|dies|dead|death|survive|killed|climax|ending|happ\\w+ to)\\b.*");
        if (!fate) return LocalWebDecision.clip(section, 530);
        int best = -1, score = 0;
        for (int i = 0; i < lines.length; i++) {
            var overlap = LocalWebDecision.terms(lines[i]);
            overlap.retainAll(names);
            if (!names.isEmpty() && overlap.isEmpty()) continue;
            int points = overlap.size() + 1;
            if (lines[i].matches("(?i).*\\b(?:die[ds]?|death|fatal\\w*|sacrific\\w*|surviv\\w*|perish\\w*|kill\\w*|funeral|buried|slain|mortally)\\b.*")) points += 6;
            if (points > score) { score = points; best = i; }
        }
        if (best < 0) return "";
        String result = lines[best] + (best + 1 < lines.length ? " " + lines[best+1] : "");
        return LocalWebDecision.clip((alias.isBlank() ? "" : alias + ". ") + result, 530);
    }

    public static Mono<String> answer(ChatService chat, String query, List<WebSearch.Source> sources) {
        if (sources.isEmpty()) return Mono.just(MISSING);
        String evidence = LocalWebDecision.context(sources, 600);
        return chat.stream(new ChatRequest(query, List.of()), evidence)
                .collectList().map(parts -> String.join("", parts).replaceAll("(?s)<think>.*?</think>", "").strip())
                .map(text -> supported(text, sources) && (!pointInTime(query) || !RANGE.matcher(text).find())
                        ? text : excerpts(sources))
                .onErrorReturn(excerpts(sources));
    }

    // Consistency checks cannot establish entailment. Show extracts when attribution fails.
    public static boolean supported(String answer, List<WebSearch.Source> sources) {
        if (answer.isBlank() || answer.contains("://") || answer.contains("[TOOL_CALL") || answer.contains("<think>")) return false;
        for (String line : answer.split("\\R+")) {
            if (line.isBlank()) continue;
            var citations = CITATION.matcher(line);
            var evidence = new StringBuilder();
            while (citations.find()) {
                var source = sources.stream().filter(s -> Integer.toString(s.id()).equals(citations.group(1))).findFirst();
                if (source.isEmpty()) return false;
                evidence.append(source.get().title()).append(' ').append(source.get().snippet()).append(' ');
            }
            if (evidence.isEmpty()) return false;
            String claim = CITATION.matcher(line).replaceAll("");
            var dates = DATE.matcher(claim);
            while (dates.find()) {
                if (!evidence.toString().toLowerCase(Locale.ROOT).contains(dates.group().toLowerCase(Locale.ROOT))) return false;
            }
            var numbers = NUMBER.matcher(evidence).results().map(r -> r.group()).toList();
            if (NUMBER.matcher(claim).results().anyMatch(n -> !numbers.contains(n.group()))) return false;
            var terms = LocalWebDecision.terms(claim);
            var facts = LocalWebDecision.terms(evidence.toString());
            if (terms.isEmpty() || terms.stream().filter(facts::contains).count() * 4 < terms.size() * 3) return false;
            var names = Pattern.compile("\\b\\p{Lu}[\\p{L}\\p{M}]+\\b").matcher(claim);
            while (names.find()) {
                String word = names.group().toLowerCase(Locale.ROOT);
                if (terms.contains(word) && !facts.contains(word)) return false;
            }
            if (terms.contains("not") != facts.contains("not")) return false;
        }
        return true;
    }

    private static String excerpts(List<WebSearch.Source> sources) {
        StringBuilder text = new StringBuilder("From the source:");
        for (var source : sources) {
            String snippet = LocalWebDecision.clip(source.snippet().contains(" / ") || source.snippet().contains("Article opening year")
                    ? source.snippet() : source.snippet().split("(?<=[.!?])\\s+", 2)[0], 500).replaceAll("\\s+", " ")
                    .replaceAll("([\\\\*_{}\\[\\]<>])", "\\\\$1");
            text.append("\n\n> ").append(snippet).append(" [").append(source.id()).append(']');
        }
        return text.toString();
    }
}
