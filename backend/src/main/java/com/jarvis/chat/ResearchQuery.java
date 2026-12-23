package com.jarvis.chat;

import java.util.List;
import java.util.regex.Pattern;

/** Search only bounded public questions. Prior assistant text never supplies search terms. */
public record ResearchQuery(String text, boolean research, boolean specialized) {
    private static final Pattern LOCAL = Pattern.compile(
            "(?i)\\b(?:my|our|mine|we|me personally|personal|private|internal|account|password|secret|token|api key|localhost|clipboard|inbox|emails?|phone number|bank account|this document|attached|above text|provided text)\\b|@|[a-z]:\\\\|https?://|\\R"
            + "|^(?:(?:please|can you|could you) +)*(?:write|create|generate|draft|imagine|make|invent|translate|rewrite|summarize|calculate|solve|debug|implement|refactor|compose|design|pretend|roleplay|how are you|what can you|help me|do you|can you help|tell me a story|how are things)\\b");
    private static final Pattern FACT = Pattern.compile(
            "(?i)^(?:(?:please|can you|could you|tell me|give me|then|so) +)*(?:who|when|where|which|why|whose|how (?:many|much|far|long|big|tall|old|fast|did|does)|what (?:is|are|was|were|happ\\w*|did|does)|did|does|is|are|was|were|has|have|explain|describe|compare|define|about|review|fact.check|verify|research)\\b"
            + "|\\b(?:movie|film|plot|review|biography|history of|capital of|population of|release date|published|founded|invented|discovered|died|dead)\\b");
    private static final Pattern FOLLOW = Pattern.compile(
            "(?i)\\b(?:it|its|he|she|him|her|his|they|them|their|these|those|that|this|same|earlier|more details|tell me more|are you sure|double.check|try again|check again)\\b|அதில்|அதை|அவர்|அது");
    private static final Pattern GENERIC = Pattern.compile(
            "(?i)\\b(?:the|an?|story|plot|hero|villain|ending|climax|cast|author|director|founder|population|capital|release|date|year|price|age|name|latest|update|updates|details|more|news|location|height|size|cost|distance|currency|language|president|prime minister|ceo|review|movie|film|book|country|city|company|of|in|on|for|from|about|who|what|where|when|why|how|did|does|was|were|has|have|is|are|and|then|please|me|give|tell|your|right)\\b");
    private static final Pattern CORRECTION = Pattern.compile(
            "(?i)^(?:no[, ]+)?(?:(?:what|how) about|i(?:'m| am|m)? (?:meant|mean|talking about|asked about|said)|actually|correction[: ]+)\\s*(.+)");
    private static final Pattern SPECIAL = Pattern.compile(
            "(?i)^/(?:stock|gold|commodity|ott)\\b|\\b(?:current time|what time is it|today'?s date|what day is it|date and time|current date|time now|what date is it)\\b|இன்றைய தேதி|தற்போதைய நேரம்");
    private static final Pattern QUOTE = Pattern.compile(
            "(?i)\\b(?:prices?|rates?|quote|trading|ticker|stocks?|nifty|sensex|nasdaq|markets? today)\\b|விலை|பங்குச்சந்தை");

    private static boolean local(String q) {
        return q.isBlank() || q.length() > 300 || LOCAL.matcher(q).find()
                || ChatController.isSystemOrActionCommand(q)
                || q.matches("(?i)(?:what is |what's |how much is )?[\\d\\s+*/^().%?=-]+");
    }

    private static boolean needsSubject(String q) {
        return GENERIC.matcher(FOLLOW.matcher(q).replaceAll(" ")).replaceAll(" ")
                .replaceAll("[^\\p{L}\\p{M}\\d]+", "").isEmpty();
    }

    private static String prior(List<ChatRequest.Turn> history) {
        for (int i = history.size() - 1; i >= 0; --i) {
            var turn = history.get(i);
            if (turn.role() != ChatRequest.Role.user) continue;
            String q = ChatController.normalizeWebSearchQuery(turn.content().strip());
            if (local(q) || SPECIAL.matcher(q).find() || !(FACT.matcher(q).find() || q.endsWith("?") || ChatController.isWebSearchQuery(q) || CORRECTION.matcher(q).matches())) break;
            if (ChatController.isCorrectionOrDispute(q) || needsSubject(q)) continue;
            var correction = CORRECTION.matcher(q);
            if (correction.matches()) q = correction.group(1).split("(?i)\\s+not\\s+", 2)[0];
            return ChatController.extractTopicFromHistory(List.of(new ChatRequest.Turn(ChatRequest.Role.user, q)));
        }
        return null;
    }

    public static ResearchQuery resolve(ChatRequest request, boolean explicit) {
        String q = ChatController.normalizeQueryTypos(request.message().strip());
        boolean web = explicit || q.matches("(?i)^/(?:search|web|google|research|fact)\\s+.*");
        if (!web && LOCAL.matcher(q).find()) return new ResearchQuery(request.message(), false, false);
        if (!web && SPECIAL.matcher(q).find()) return new ResearchQuery(q, false, true);
        if (!web && local(q)) return new ResearchQuery(request.message(), false, false);
        q = ChatController.normalizeWebSearchQuery(q.replaceFirst("(?i)^/(?:research|fact)\\s+", ""));
        boolean dispute = ChatController.isCorrectionOrDispute(q);
        var correction = CORRECTION.matcher(q);
        boolean refocus = correction.matches();
        boolean follow = FOLLOW.matcher(q).find() || needsSubject(q) || dispute || refocus;
        String previous = follow ? prior(request.history()) : null;
        if (previous != null && previous.length() + q.length() > 295) previous = null;
        if (previous != null && q.matches("(?i).*\\b(?:he|she|him|her|his|they|them)\\b.*\\b(?:in|during|at)\\s+.+")) {
            // A new setting replaces the previous setting. Retain only the earlier subject.
            String subject = previous.replaceFirst("(?i)^(?:in|during|at) .+? (?=\\S+ \\S+ (?:is|was|are)\\b)", "")
                    .replaceFirst("(?i)\\s+(?:is|was|are|in|during|at)\\b.*", "");
            if (!subject.isBlank() && !subject.equals(previous)) previous = subject;
        }
        if (refocus && !needsSubject(correction.group(1))) {
            q = correction.group(1).split("(?i)\\s+not\\s+", 2)[0].strip();
            if (previous != null) {
                var relation = Pattern.compile("(?i)^(.{1,50}\\s(?:of|in|for|by)\\s).+$").matcher(previous);
                if (relation.matches() && !q.matches("(?i).*\\b(?:of|in|for|by)\\b.*")) q = relation.group(1) + q;
            }
        } else if (previous != null) {
            if (dispute || q.matches("(?i)^(?:are you sure|try again|check again|double.check)[?!. ]*")) q = previous;
            else {
                String resolved = ChatController.resolveContextualQuery(q, List.of(new ChatRequest.Turn(ChatRequest.Role.user, previous)));
                q = resolved.equals(q) ? previous + " " + q : resolved;
            }
        }
        boolean research = web || q.matches("(?i).*\\b(?:is|are|did|was|were|will|does)\\b.*\\?+$") || refocus || previous != null || FACT.matcher(q).find() || ChatController.isWebSearchQuery(q);
        return new ResearchQuery(research ? q : request.message(), research, !web && QUOTE.matcher(q).find());
    }
}
