package com.jarvis.task;

import java.util.*;
import java.util.regex.Pattern;
import org.springframework.stereotype.Component;

@Component
public final class TaskPlanner {
    public record Action(String tool, String argument) {}
    private record Rule(String tool, Pattern pattern) {}
    private static Rule rule(String tool, String expression) {
        return new Rule(tool, Pattern.compile(expression, Pattern.CASE_INSENSITIVE | Pattern.UNICODE_CASE | Pattern.DOTALL));
    }
    private static final List<Rule> RULES = List.of(
        rule("mail.review", "((?:draft|compose|send|write|prepare) (?:an? )?(?:g?mail|e-?mail)\\b.*)"),
        rule("note.create", "(?:(?:open (?:a |the )?(?:notepad|text editor) and )?(?:write|take|save|make|create) (?:a )?notes?\\b|write in notepad)[: ]+(.+)"),
        rule("app.open","(?:open|start|launch) (?:a |the )?(browser|notepad|text editor|calculator)"),
        rule("browser.open","(?:open|visit|browse) (https://\\S+)"),
        rule("page.read","(?:read|summarize) (https://\\S+)"),
        rule("window.focus","(?:focus|switch to) (?:the )?(notepad|calculator|gedit|kate|firefox|chrome)"),
        rule("device.status","(desktop capabilities|desktop status)"),
        rule("file.search","(?:search (?:my )?files|ask files|/files)(?: for| about)?[: ]+(.+)"),
        rule("market.research","((?:research|check|show|analyse|analyze|/stock|give me)\\b.*\\b(?:markets?|stocks?|nifty|sensex|nasdaq|trading)\\b.*|/stock .+)"),
        rule("code.help","((?:/code|debug|help me debug|explain this code)\\b.+)"),
        rule("web.search","(?:search(?: the web| online)?(?: for| about)?|look up|research|google|/search|இணையத்தில் தேடு) +(.+)"));

    public List<Action> plan(String input) {
        if (input.strip().matches("(?iu)^(?:(?:ஜார்விஸ்|jarvis)[, ]+)?(?:(?:நோட்பேட்|கணிப்பான்|பிரவுசர்|notepad|browser) திறந்து )?(?:buy|sell|trade|வாங்கு|விற்றுவிடு|விற்பனை செய்)(?:\\s.*)?$"))
            return List.of(new Action("blocked", "Trading is research only. No order was placed."));
        input = normalizeLanguage(input);
        // Only split explicit sequences. Note and email contents stay opaque.
        if (!input.matches("(?is).*\\b(?:mail|email|e-mail|notes?|write)\\b.*")) {
            String[] parts = input.split("(?i)\\s+(?:and )?then\\s+", -1);
            if (parts.length > 4) return List.of(new Action("clarify","Please use at most four commands."));
            if (parts.length > 1) {
                List<Action> actions = new ArrayList<>();
                for (String part : parts) {
                    var step = single(part);
                    if (step.isEmpty() || step.stream().anyMatch(a -> Set.of("clarify","blocked","mail.review","note.create").contains(a.tool())))
                        return List.of(new Action("clarify","Check each command. No steps were started."));
                    actions.addAll(step);
                }
                if (actions.size() > 6) return List.of(new Action("clarify","Please shorten this sequence."));
                return List.copyOf(actions);
            }
        }
        return single(input);
    }

    /** Normalize a deliberately small set of common Tamil and mixed-language command forms. */
    private static String normalizeLanguage(String input) {
        // Keep trailing punctuation intact: it may be part of note/search payload.
        String value = input.strip();
        // Tamil phrases with a clear, bounded intent. Keep the user's payload untouched.
        var browserTamil = java.util.regex.Pattern.compile("(?iu)^(?:ஜார்விஸ்[, ]*)?(?:குரோம்|பிரவுசர்) திறந்து (?:இணையத்தில் )?(?:தேடு|தேடுங்கள்)(?:\\s+(.+))?$").matcher(value);
        if (browserTamil.matches()) value = browserTamil.group(1) == null
            ? "open browser and search" : "open browser and search for " + browserTamil.group(1).strip();
        value = value.replaceFirst("(?iu)^(?:ஜார்விஸ்[, ]*)?(?:இணையத்தில் )?(?:தேடு|தேடுங்கள்)\\s+(.+)$", "search the web for $1");
        value = value.replaceFirst("(?iu)^(?:ஜார்விஸ்[, ]*)?(?:என் )?கோப்புகளைத் தேடு\\s*(?:[:：]|பற்றி)?\\s*(.+)$", "search my files for $1");
        value = value.replaceFirst("(?iu)^(?:ஜார்விஸ்[, ]*)?(?:குறிப்பு எழுது|குறிப்பைச் சேமி|குறிப்பு உருவாக்கு)\\s*[:：]?\\s*(.+)$", "write note: $1");
        value = value.replaceFirst("(?iu)^(?:ஜார்விஸ்[, ]*)?(?:டெஸ்க்டாப் நிலை|கணினி நிலை|டெஸ்க்டாப் திறன்கள்)$", "desktop status");
        value = value.replaceFirst("(?iu)^(?:ஜார்விஸ்[, ]*)?(?:கால்குலேட்டர்|கணிப்பான்) திற(?:க்கவும்)?$", "open calculator");
        var mixedApp = java.util.regex.Pattern.compile("(?iu)^(?:jarvis[, ]*)?(notepad|browser|calculator) (?:open|thira|thirakka|start)(?:u|vum)?$").matcher(value);
        if (mixedApp.matches()) value = "open " + mixedApp.group(1).toLowerCase(Locale.ROOT);
        // Tamil speakers often keep the English app name and use a Tamil verb (or
        // put the app first). Restrict this to known app names and verb endings.
        var appFirstTamil = java.util.regex.Pattern.compile("(?iu)^(?:jarvis[, ]*)?(notepad|browser|chrome|calculator)\\s+(?:a[h]?\\s+)?(?:open|thira|thirakka|thirandhu|start|open\\s+)?(?:pannu|pannunga| pannidu|sei|seyyu|thira|thirakka)(?:\\s+வும்)?$").matcher(value);
        if (appFirstTamil.matches()) value = "open " + appFirstTamil.group(1).toLowerCase(Locale.ROOT);
        var verbFirstTamil = java.util.regex.Pattern.compile("(?iu)^(?:jarvis[, ]*)?(?:open|start|thira|thirakka|thirandhu)\\s+(?:the\\s+)?(notepad|browser|chrome|calculator)(?:\\s+(?:pannu|pannunga|sei|seyyu|வும்))?$").matcher(value);
        if (verbFirstTamil.matches()) value = "open " + verbFirstTamil.group(1).toLowerCase(Locale.ROOT);
        value = value.replaceAll("(?iu)\\bchrome\\b", "browser");
        // A few common code-switched English command scaffolds used with Tamil content.
        value = value.replaceFirst("(?iu)^(?:please )?(?:web search|search online) (?:for |about )?(.+)$", "search the web for $1");
        value = value.replaceFirst("(?iu)^(?:jarvis[, ]*)?(?:google|web|internet)(?:\\s+la)?\\s+(?:search|thedu|thedunga|thedi)\\s+(?:pannu|pannunga|sei|seyyu)(?:\\s+(?:for|about))?\\s+(.+)$", "search the web for $1");
        value = value.replaceFirst("(?iu)^(?:jarvis[, ]*)?(?:search|google)\\s+(?:pannu|pannunga|sei|seyyu|thedu|thedunga)(?:\\s+(?:for|about))?\\s+(.+)$", "search the web for $1");
        value = value.replaceFirst("(?iu)^(?:jarvis[, ]*)?(?:search|google)\\s+(?:the web\\s+)?(?:for|about)\\s+(.+)$", "search the web for $1");
        return value;
    }

    private List<Action> single(String input) {
        String command = input.strip().replaceFirst("(?i)^(?:hey )?(?:jarvis[, ]+)?(?:can you |could you )?(?:please )?", "");
        if (command.matches("(?is)^(buy|sell|trade|execute|place|run|delete|overwrite|transfer|/tool|mcp call|call tool)\\b.*"))
            return List.of(new Action("blocked","This action is outside the assistant’s permissions."));
        if (command.matches("(?i)^(?:open|search|search for|research|look up|write notes?|open browser and search)$"))
            return List.of(new Action("clarify","Please specify the app, topic or note text."));
        if (command.matches("(?i)^(?:நோட்பேட்|notepad) திற(?:க்கவும்)?$")) return List.of(new Action("app.open","notepad"));
        if (command.matches("(?i)^open (?:a |the )?browser and search .+")) {
            String query = command.replaceFirst("(?i)^open (?:a |the )?browser and search (?:the web )?(?:for |about )?", "").strip();
            return List.of(new Action("browser.search",query),new Action("web.search",query));
        }
        for (Rule rule : RULES) {
            var match = rule.pattern.matcher(command);
            if (match.matches()) return List.of(new Action(rule.tool,match.group(1).strip()));
        }
        if (command.matches("(?i)^(open|launch|start|send|close) .+"))
            return List.of(new Action("clarify","Specify a supported app, an approved HTTPS address or an email draft."));
        return List.of();
    }
}
