package com.jarvis.speech;

import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.server.ResponseStatusException;
import reactor.core.publisher.Mono;
import reactor.core.scheduler.Schedulers;

import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.Duration;
import java.io.File;
import java.util.Map;
import java.util.concurrent.Semaphore;
import java.util.concurrent.TimeUnit;

@RestController
@RequestMapping("/api/v1/speech")
public class SpeechController {
    private static final org.slf4j.Logger log = org.slf4j.LoggerFactory.getLogger(SpeechController.class);
    private static final long MAX_AUDIO_BYTES = 10L * 1024 * 1024;
    private final Semaphore decoderPermit = new Semaphore(1);
    private final String executable;
    private final String model;

    public SpeechController() {
        this(System.getenv().getOrDefault("JARVIS_WHISPER_CPP", "whisper-cli"), System.getenv().getOrDefault("JARVIS_WHISPER_MODEL", ""));
    }

    SpeechController(String executable, String model) {
        this.executable = executable;
        this.model = model;
    }

    @GetMapping("/status")
    public Map<String, Object> status() {
        boolean modelConfigured = modelConfigured();
        boolean executableAvailable = executableAvailable();
        return Map.of("available", modelConfigured && executableAvailable, "engine", "whisper.cpp",
                "modelConfigured", modelConfigured, "executableAvailable", executableAvailable);
    }

    @PostMapping(value="/transcribe", consumes="audio/wav")
    public Mono<Map<String, String>> transcribe(@RequestBody byte[] audio,
                                                @RequestParam(defaultValue="auto") String language) {
        if (!modelConfigured() || !executableAvailable()) return Mono.error(new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE,
                "Local speech is not configured. Set JARVIS_WHISPER_MODEL and JARVIS_WHISPER_CPP."));
        if (audio == null || audio.length < 44 || audio.length > MAX_AUDIO_BYTES) return Mono.error(new ResponseStatusException(HttpStatus.BAD_REQUEST, "WAV audio must be between 44 bytes and 10 MB."));
        if (language == null || !language.matches("(?i)(auto|en|ta)")) {
            return Mono.error(new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "language must be one of: auto, en, ta."));
        }
        String lang = language.toLowerCase(java.util.Locale.ROOT);
        return Mono.fromCallable(() -> {
            try {
                if (!PcmRecording.hasSignal(audio))
                    return Map.of("text", "", "language", lang, "engine", "whisper.cpp");
            } catch (IllegalArgumentException invalid) {
                throw new ResponseStatusException(HttpStatus.BAD_REQUEST, invalid.getMessage());
            }
            if (!decoderPermit.tryAcquire()) throw new ResponseStatusException(HttpStatus.TOO_MANY_REQUESTS,
                    "A local transcription is already running. Retry when it finishes.");
            try { return run(audio, lang); }
            finally { decoderPermit.release(); }
        }).subscribeOn(Schedulers.boundedElastic()).timeout(Duration.ofMinutes(3));
    }

    private boolean modelConfigured() {
        if (model.isBlank()) return false;
        try {
            Path path = Path.of(model);
            return Files.isRegularFile(path) && Files.isReadable(path) && Files.size(path) > 0;
        } catch (java.io.IOException | RuntimeException e) {
            return false;
        }
    }

    private boolean executableAvailable() {
        return resolveExecutable() != null;
    }

    private Path resolveExecutable() {
        if (executable.isBlank()) return null;
        try {
            Path configured = Path.of(executable);
            if (configured.isAbsolute() || configured.getParent() != null)
                return isExecutable(configured) ? configured.toAbsolutePath() : null;
            boolean windows = File.separatorChar == '\\';
            String filename = windows && !executable.toLowerCase(java.util.Locale.ROOT).endsWith(".exe")
                ? executable + ".exe" : executable;
            for (String directory : System.getenv().getOrDefault("PATH", "").split(File.pathSeparator)) {
                Path root = Path.of(directory);
                if (!root.isAbsolute()) continue;
                Path candidate = root.resolve(filename);
                if (isExecutable(candidate)) return candidate;
            }
        } catch (java.nio.file.InvalidPathException ignored) {
            return null;
        }
        return null;
    }

    private boolean isExecutable(Path path) {
        return Files.isRegularFile(path) && Files.isExecutable(path);
    }

    private Map<String, String> run(byte[] audio, String language) throws Exception {
        Path dir = Files.createTempDirectory("jarvis-speech-");
        try {
            Path input = dir.resolve("input.wav");
            Path output = dir.resolve("transcript");
            Path logFile = dir.resolve("whisper.log");
            Files.write(input, audio);
            Path transcript = dir.resolve("transcript.txt");
            Path binary = resolveExecutable();
            if (binary == null) throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE, "Decoder unavailable");
            boolean fast = useShortContext(language, audio.length, model);
            long deadline = System.nanoTime() + TimeUnit.SECONDS.toNanos(175);
            while (true) {
                var builder = new ProcessBuilder(binary.toString(), "-m", model, "-f", input.toString(),
                        "-l", language, "-otxt", "-of", output.toString(), "-nt");
                if (fast) builder.command().addAll(java.util.List.of("-ac", "384", "-bs", "3", "-nf"));
                Process process = builder.redirectErrorStream(true).redirectOutput(logFile.toFile()).start();
                try {
                    if (!process.waitFor(deadline - System.nanoTime(), TimeUnit.NANOSECONDS))
                        throw new ResponseStatusException(HttpStatus.GATEWAY_TIMEOUT, "Local transcription timed out.");
                    if (process.exitValue() == 0 && Files.isRegularFile(transcript)) {
                        String text = Files.readString(transcript, StandardCharsets.UTF_8).trim();
                        if (!fast || !text.isBlank())
                            return Map.of("text", text, "language", language, "engine", "whisper.cpp");
                    }
                    log.warn("Local decoder returned no usable result, exit={} shortContext={}", process.exitValue(), fast);
                } finally {
                    if (process.isAlive()) process.destroyForcibly().waitFor(2, TimeUnit.SECONDS);
                }
                if (!fast) throw new ResponseStatusException(HttpStatus.BAD_GATEWAY, "Local transcription failed.");
                Files.deleteIfExists(transcript);
                fast = false;
            }
        } catch (java.io.IOException error) {
            throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE, "Local speech runtime unavailable.", error);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw e;
        } finally {
            try (var paths = Files.walk(dir)) { paths.sorted(java.util.Comparator.reverseOrder()).forEach(p -> { try { Files.deleteIfExists(p); } catch (Exception ignored) {} }); }
        }
    }

    static boolean useShortContext(String language, int bytes, String model) {
        return "en".equals(language) && bytes <= 44 + 6 * 32000
                && Path.of(model).getFileName().toString().equals("ggml-small-q5_1.bin");
    }
}
