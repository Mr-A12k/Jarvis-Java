package com.jarvis;

import java.io.IOException;
import java.net.InetSocketAddress;
import java.net.Socket;
import java.net.URI;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Set;
import java.util.concurrent.TimeUnit;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.core.env.Environment;

/** Start local Windows dependencies before Spring creates database and AI clients. */
final class LocalServices {
    private static final Logger log = LoggerFactory.getLogger(LocalServices.class);
    private static final Set<String> LOOPBACK = Set.of("localhost", "127.0.0.1");

    static void start(Environment env) {
        if (!System.getProperty("os.name").startsWith("Windows")) return;
        String db = env.getProperty("jarvis.db-url", "");
        if (db.startsWith("jdbc:postgresql://")) {
            int port = localPort(db.substring(5), "postgresql", 5432);
            if (port == 5432) ensure("PostgreSQL", port, LocalServices::postgres);
        }
        int port = localPort(env.getProperty("jarvis.ollama-url", ""), "http", 80);
        if (port > 0) ensure("Ollama", port, () -> ollama(port));
    }

    static int localPort(String url, String scheme, int fallback) {
        try {
            URI uri = URI.create(url);
            if (!scheme.equalsIgnoreCase(uri.getScheme()) || uri.getHost() == null
                    || !LOOPBACK.contains(uri.getHost())) return -1;
            int port = uri.getPort() == -1 ? fallback : uri.getPort();
            return port > 0 && port <= 65535 ? port : -1;
        } catch (IllegalArgumentException invalid) {
            return -1;
        }
    }

    private static ProcessBuilder postgres() {
        // Request elevation only for the service start if the current user lacks permission.
        String command = """
                $service = Get-Service -Name postgresql-x64-18 -ErrorAction Stop
                if ($service.Status -eq 'Stopped') {
                    $sc = Join-Path $env:SystemRoot 'System32/sc.exe'
                    & $sc start postgresql-x64-18
                    if ($LASTEXITCODE -eq 5) {
                        Start-Process -FilePath $sc -ArgumentList 'start','postgresql-x64-18' -Verb RunAs -WindowStyle Hidden -Wait -ErrorAction Stop
                    } else { exit $LASTEXITCODE }
                }
                """;
        return new ProcessBuilder(Path.of(System.getenv("SystemRoot"), "System32", "WindowsPowerShell",
                "v1.0", "powershell.exe").toString(), "-NoProfile", "-NonInteractive", "-Command", command);
    }

    private static ProcessBuilder ollama(int port) {
        Path installed = Path.of("D:/Tools/ollama/ollama.exe");
        var process = new ProcessBuilder(Files.isRegularFile(installed) ? installed.toString() : "ollama.exe", "serve");
        var env = process.environment();
        env.put("OLLAMA_HOST", "127.0.0.1:" + port);
        env.put("OLLAMA_NUM_PARALLEL", "1");
        env.put("OLLAMA_MAX_LOADED_MODELS", "1");
        env.put("OLLAMA_CONTEXT_LENGTH", "2048");
        env.put("OLLAMA_NO_CLOUD", "1");
        env.put("LLAMA_ARG_CACHE_RAM", "0");
        return process;
    }

    private static boolean listening(int port) {
        try (var socket = new Socket()) {
            socket.connect(new InetSocketAddress("127.0.0.1", port), 300);
            return true;
        } catch (IOException offline) {
            return false;
        }
    }

    static void ensure(String name, int port, java.util.function.Supplier<ProcessBuilder> launcher) {
        if (listening(port)) {
            log.info("Reusing {} on port {}.", name, port);
            return;
        }
        log.info("Starting {} on port {}.", name, port);
        try {
            Process child = launcher.get().redirectOutput(ProcessBuilder.Redirect.DISCARD)
                    .redirectError(ProcessBuilder.Redirect.DISCARD).start();
            long deadline = System.nanoTime() + TimeUnit.SECONDS.toNanos(30);
            while (System.nanoTime() < deadline) {
                if (listening(port)) {
                    log.info("{} is listening on port {}.", name, port);
                    return;
                }
                if (!child.isAlive() && child.exitValue() != 0) break;
                Thread.sleep(250);
            }
        } catch (InterruptedException interrupted) {
            Thread.currentThread().interrupt();
            return;
        } catch (IOException failed) {
            log.warn("Could not launch {}: {}", name, failed.getMessage());
        }
        log.warn("{} unavailable on port {}. Check installation and startup permissions.", name, port);
    }
}
