package com.jarvis;

import java.io.IOException;
import java.io.UncheckedIOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.HashMap;
import java.util.Map;
import java.util.regex.Pattern;

final class ProjectEnvironment {
    // Match scripts/load-env.ps1 without executing shell expressions or importing unrelated keys.
    private static final Pattern ENTRY = Pattern.compile("^\\s*(JARVIS_[A-Z_]+|OLLAMA_BASE_URL)\\s*=(.*)$");

    static Map<String, Object> load(Path workingDirectory) {
        Path root = workingDirectory.toAbsolutePath().normalize();
        if (root.endsWith("backend") && Files.isRegularFile(root.resolve("pom.xml"))) {
            root = root.getParent();
        }
        Path file = root.resolve(".env");
        if (!Files.isRegularFile(file)) return Map.of();
        var values = new HashMap<String, Object>();
        try {
            for (String line : Files.readAllLines(file)) {
                var entry = ENTRY.matcher(line.replaceFirst("^\uFEFF", ""));
                if (!entry.matches()) continue;
                String value = entry.group(2).strip();
                if (value.length() >= 2 && ((value.startsWith("\"") && value.endsWith("\""))
                        || (value.startsWith("'") && value.endsWith("'")))) {
                    value = value.substring(1, value.length() - 1);
                }
                if (!value.isEmpty()) values.put(entry.group(1), value);
            }
        } catch (IOException ex) {
            throw new UncheckedIOException("Cannot read project .env", ex);
        }
        return values;
    }
}
