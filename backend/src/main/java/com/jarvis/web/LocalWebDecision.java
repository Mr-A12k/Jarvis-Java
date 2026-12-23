package com.jarvis.web;

import com.jarvis.chat.*;
import com.jarvis.common.ApiException;
import java.nio.charset.StandardCharsets;
import java.util.*;
import org.springframework.http.HttpStatus;
import reactor.core.publisher.Mono;

/** Reuses the already loaded local model; no external reasoning service. */
public class LocalWebDecision {
    private final ChatService chat;
    public LocalWebDecision(ChatService chat) { this.chat=chat; }
    public Mono<List<WebSearch.Source>> select(String question,List<WebSearch.Source> sources) {
        if(sources.isEmpty()) return Mono.just(List.of());
        List<WebSearch.Source> relevant = rank(question, sources);
        if(relevant.isEmpty()) return Mono.just(List.of());

        String evidence=context(relevant,380);
        var request=new ChatRequest("Select up to 2 source IDs whose excerpts directly answer the question. If none answer it, output NONE. Output ONLY IDs like 1,2 or NONE. Question: "+question,List.of());
        return chat.stream(request,evidence).collectList().map(parts -> {
            try {
                return parse(String.join("",parts),relevant);
            } catch (Exception e) {
                return relevant.stream().limit(2).toList();
            }
        }).onErrorReturn(relevant.stream().limit(2).toList());
    }

    private static final Set<String> STOP_AND_GENERIC_WORDS = Set.of(
            "a", "an", "the", "and", "or", "in", "on", "at", "to", "for", "of", "with",
            "is", "are", "was", "were", "what", "where", "who", "when", "why", "how",
            "search", "online", "internet", "web", "google", "find", "look", "up",
            "please", "can", "you", "tell", "me", "about", "this", "that",
            "official", "tutorial", "guide", "docs", "documentation", "reference",
            "manual", "example", "examples", "code", "learn", "learning",
            "latest", "recent", "new", "update", "updates", "today", "yesterday",
            "your", "give", "movie", "film", "review", "plot", "story", "hero", "does", "did",
            "do", "has", "have", "had", "which", "than", "then", "he", "she", "his",
            "her", "him", "its", "it", "there", "after", "before", "right", "week", "more", "details", "regarding", "many", "much", "long", "far", "could", "would", "should",
            "tomorrow", "best", "top", "question", "info", "information"
    );

    static Set<String> terms(String value) {
        var terms = new LinkedHashSet<String>();
        for (String word : value.toLowerCase(Locale.ROOT).split("[^\\p{L}\\p{M}\\d]+")) {
            if (!word.isEmpty() && !STOP_AND_GENERIC_WORDS.contains(word)) terms.add(switch (word) {
                case "wrote", "written", "author" -> "write";
                case "landed", "landing" -> "land";
                default -> word;
            });
        }
        return terms;
    }

    private static int score(String question, WebSearch.Source source) {
        if (source == null || source.snippet() == null || source.snippet().isBlank()) return -1;
        var keys = new ArrayList<>(terms(question));
        if (keys.isEmpty()) return 0;
        var title = terms(Objects.toString(source.title(), ""));
        var words = terms(source.snippet());
        words.addAll(title);
        int hits = 0, titleHits = 0;
        for (int i = 0; i < keys.size(); i++) {
            String word = keys.get(i);
            if (words.contains(word)) {
                hits++;
                if (title.contains(word)) titleHits++;
            } else if (i + 1 < keys.size() && words.contains(word + keys.get(i + 1))) {
                hits += 2;
                i++;
            } else if (word.matches("\\d+")) return -1;
        }
        int needed = keys.size() < 3 ? keys.size() : Math.max(2, (keys.size() + 1) / 2);
        if (hits < needed) return -1;
        return 4 * hits + titleHits;
    }

    public static boolean isSourceRelevant(String question, WebSearch.Source source) {
        return question != null && score(question, source) >= 0;
    }

    public static List<WebSearch.Source> rank(String question, List<WebSearch.Source> sources) {
        var seen = new HashSet<String>();
        var ranked = sources.stream().filter(s -> isSourceRelevant(question, s))
                .sorted(Comparator.comparingInt((WebSearch.Source s) -> score(question, s)).reversed())
                .filter(s -> s.url() != null && s.url().matches("https?://[^\\s<>]+"))
                .filter(s -> seen.add(s.url().replaceFirst("#.*$", "")))
                .limit(3).toList();
        var numbered = new ArrayList<WebSearch.Source>();
        for (var s : ranked) numbered.add(new WebSearch.Source(numbered.size()+1, Objects.toString(s.title(), ""), s.url(), s.snippet()));
        return numbered;
    }

    static List<WebSearch.Source> parse(String answer,List<WebSearch.Source> sources) {
        String value = answer != null ? answer.replaceAll("<think>[\\s\\S]*?</think>", "").strip() : "";
        if(value.equalsIgnoreCase("NONE")) return List.of();
        if(!value.matches("[1-3](?:\\s*,\\s*[1-3])?")) throw invalid();
        var selected=new ArrayList<WebSearch.Source>();
        for(String id:value.split(",")) {
            var source=sources.stream().filter(s -> s.id()==Integer.parseInt(id.trim())).findFirst().orElseThrow(LocalWebDecision::invalid);
            if(selected.contains(source)) throw invalid();
            selected.add(source);
        }
        return List.copyOf(selected);
    }
    static ApiException invalid() { return new ApiException(HttpStatus.BAD_GATEWAY,"WEB_DECISION_INVALID","The local model could not reliably select web evidence. Try a more specific question."); }
    public static String context(List<WebSearch.Source> sources,int bytesPerSource) {
        StringBuilder result=new StringBuilder();
        for(var source:sources) result.append('[').append(source.id()).append("] ")
            .append(clip(source.title(),50)).append(": ").append(clip(source.snippet(),bytesPerSource-60)).append('\n');
        return result.toString();
    }
    static String clip(String value,int max) {
        var result=new StringBuilder(); int used=0;
        for(int cp:value.codePoints().toArray()) {
            String ch=new String(Character.toChars(cp)); int size=ch.getBytes(StandardCharsets.UTF_8).length;
            if(used+size>max) break; result.append(ch); used+=size;
        }
        return result.toString();
    }
}
