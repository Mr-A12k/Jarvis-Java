package com.jarvis.chat;

import java.math.BigDecimal;
import java.math.MathContext;
import java.util.Optional;
import com.jarvis.common.ApiException;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Component;

/** Bounded numeric expressions only. No scripting, SQL or model execution. */
@Component
public class Arithmetic {
    public Optional<String> answer(String input) {
        String source = input.strip().toLowerCase(java.util.Locale.ROOT);
        boolean explicit = source.matches("(?s)^(?:calculate|கணக்கு|கணக்கிடு|கணக்கிடுங்கள்):.*");
        if (!explicit && source.length() > 256) return Optional.empty();
        String expression = explicit ? source.substring(source.indexOf(':') + 1) : source
            .replaceFirst("^(?:what is|calculate|கணக்கு என்ன|கணக்கிடு|தமிழில் மட்டும் பதில் சொல்லுங்கள்[.]|reply with just the result of)\\s+", "")
            .replaceFirst("[?？.]?\\s*இலக்கத்தில் மட்டும் பதில் தரவும்[.]?$", "")
            .replaceFirst("\\s+(?:எத்தனை|எவ்வளவு|what is it)[?？.]?$", "")
            .replaceFirst("[?？.]$", "");
        expression = normalizeExpression(expression);
        if (!explicit && (!expression.matches("[0-9+*/().\\s-]+") ||
                !expression.matches("(?s).*[0-9)]\\s*[-+*/].*"))) return Optional.empty();
        if (expression.isEmpty() || expression.length() > 256 || !expression.matches("[0-9+*/().\\s-]+")) throw invalid();
        try {
            Parser parser = new Parser(expression);
            BigDecimal result = parser.expression(0);
            parser.space();
            if (parser.pos != expression.length()) throw invalid();
            return Optional.of("Calculator result: " + result.stripTrailingZeros().toPlainString());
        } catch (ArithmeticException | NumberFormatException e) { throw invalid(); }
    }
    private static String normalizeExpression(String expression) {
        String normalized = expression.toLowerCase(java.util.Locale.ROOT).strip()
            .replaceAll("(?iu)(?<![\\p{L}])(?:plus|கூட்டல்)(?![\\p{L}])", "+")
            .replaceAll("(?iu)(?<![\\p{L}])(?:minus|கழித்தல்)(?![\\p{L}])", "-")
            .replaceAll("(?iu)(?<![\\p{L}])(?:times|multiplied by|பெருக்கல்)(?![\\p{L}])", "*")
            .replaceAll("(?iu)(?<![\\p{L}])(?:divided by|வகுத்தல்)(?![\\p{L}])", "/")
            .replaceAll("(?iu)(?<![\\p{L}])(?:equals|எத்தனை|எவ்வளவு)(?![\\p{L}])", " ");
        var words = java.util.regex.Pattern.compile("[\\p{L}\\p{M}]+").matcher(normalized);
        normalized = words.replaceAll(word -> switch (word.group()) {
            case "zero", "பூஜ்ஜியம்" -> "0";
            case "one", "ஒன்று" -> "1";
            case "two", "இரண்டு" -> "2";
            case "three", "மூன்று" -> "3";
            case "four", "நான்கு" -> "4";
            case "five", "ஐந்து" -> "5";
            case "six", "ஆறு" -> "6";
            case "seven", "ஏழு" -> "7";
            case "eight", "எட்டு" -> "8";
            case "nine", "ஒன்பது" -> "9";
            case "ten", "பத்து" -> "10";
            default -> word.group();
        });
        StringBuilder digits = new StringBuilder();
        for (int i = 0; i < normalized.length(); i++) {
            char c = normalized.charAt(i);
            digits.append(c >= '௦' && c <= '௯' ? (char) ('0' + c - '௦') : c);
        }
        return digits.toString().replace('×','*').replace('÷','/').replace('−','-').replace('＋','+')
            .replaceAll("[?？]$", "").strip();
    }
    private static ApiException invalid() {
        return new ApiException(HttpStatus.BAD_REQUEST, "INVALID_CALCULATION", "Use calculate: followed by numbers, parentheses and + - * /. Maximum 256 characters; division by zero is not allowed.");
    }
    private static class Parser {
        final String text; int pos;
        Parser(String text) { this.text = text; }
        void space() { while (pos < text.length() && Character.isWhitespace(text.charAt(pos))) pos++; }
        boolean eat(char c) { space(); if (pos < text.length() && text.charAt(pos)==c) { pos++; return true; } return false; }
        BigDecimal expression(int depth) {
            var result = term(depth);
            while (true) { if (eat('+')) result=result.add(term(depth),MathContext.DECIMAL128); else if (eat('-')) result=result.subtract(term(depth),MathContext.DECIMAL128); else return result; }
        }
        BigDecimal term(int depth) {
            var result = atom(depth);
            while (true) { if (eat('*')) result=result.multiply(atom(depth),MathContext.DECIMAL128); else if (eat('/')) result=result.divide(atom(depth),MathContext.DECIMAL128); else return result; }
        }
        BigDecimal atom(int depth) {
            if (depth > 24) throw invalid();
            if (eat('+')) return atom(depth+1);
            if (eat('-')) return atom(depth+1).negate();
            if (eat('(')) { var value=expression(depth+1); if (!eat(')')) throw invalid(); return value; }
            space(); int start=pos;
            while (pos < text.length() && (Character.isDigit(text.charAt(pos)) || text.charAt(pos)=='.')) pos++;
            if (start==pos) throw invalid();
            return new BigDecimal(text.substring(start,pos),MathContext.DECIMAL128);
        }
    }
}
