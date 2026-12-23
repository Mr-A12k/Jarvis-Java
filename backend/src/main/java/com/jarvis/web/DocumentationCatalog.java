package com.jarvis.web;

import java.util.Locale;
import java.util.Map;
import java.util.Optional;
import java.util.regex.Pattern;

/** Exact documentation-home requests only. Never interpolate user input into a URL. */
final class DocumentationCatalog {
    private static final Pattern REQUEST = Pattern.compile(
            "^(?:official )?(?:docs|documentation)(?: for| of)? (.+)$|^(.+?) (?:official )?(?:docs|documentation)$");
    private static final Map<String, String> HOMES = Map.of(
            "postgresql", "https://www.postgresql.org/docs/",
            "python", "https://docs.python.org/3/",
            "react", "https://react.dev/learn",
            "typescript", "https://www.typescriptlang.org/docs/",
            "node.js", "https://nodejs.org/api/",
            "maven", "https://maven.apache.org/guides/",
            "git", "https://git-scm.com/doc");

    private DocumentationCatalog() {}

    static Optional<String> lookup(String query) {
        if (query == null || query.length() > 100) return Optional.empty();
        var matcher = REQUEST.matcher(query.strip().toLowerCase(Locale.ROOT).replaceAll("\\s+", " "));
        if (!matcher.matches()) return Optional.empty();
        String product = matcher.group(1) != null ? matcher.group(1) : matcher.group(2);
        return Optional.ofNullable(HOMES.get(product));
    }
}
