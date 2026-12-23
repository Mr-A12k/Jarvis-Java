package com.jarvis.media;

import com.jarvis.common.ApiException;
import com.fasterxml.jackson.annotation.JsonAlias;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.core.io.FileSystemResource;
import org.springframework.core.io.Resource;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.http.codec.multipart.FilePart;
import org.springframework.web.bind.annotation.*;
import reactor.core.publisher.Mono;
import reactor.core.scheduler.Schedulers;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Base64;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;

/**
 * REST controller for the Media Studio feature.
 * Proxies generation requests to the Python engine and serves media files.
 */
@RestController
@RequestMapping("/api/v1/media")
@CrossOrigin(origins = "*", allowedHeaders = "*")
public class MediaStudioController {

    private static final Logger log = LoggerFactory.getLogger(MediaStudioController.class);

    private final MediaStudioService service;
    private final MediaFileStore fileStore;

    public MediaStudioController(MediaStudioService service, MediaFileStore fileStore) {
        this.service = service;
        this.fileStore = fileStore;
    }

    // ── Request Records ──────────────────────────────────────────────

    public record PhotoRequest(
            String prompt,
            @JsonAlias({"negative_prompt", "negativePrompt"}) String negativePrompt,
            Integer width,
            Integer height,
            Integer steps,
            @JsonAlias({"cfg_scale", "cfgScale"}) Double cfgScale
    ) {}

    public record AnimateRequest(
            @JsonAlias({"prompt", "motion_prompt", "motionPrompt"}) String prompt,
            @JsonAlias({"image_path", "imagePath", "image", "source_image_url"}) String imagePath,
            Integer frames,
            Integer steps,
            Integer fps,
            Integer width,
            Integer height
    ) {}

    public record VideoRequest(
            @JsonAlias({"prompt", "motion_prompt", "motionPrompt"}) String prompt,
            @JsonAlias({"image_path", "imagePath", "image", "source_image_url"}) String imagePath,
            Integer frames,
            Integer steps,
            Integer fps,
            Integer width,
            Integer height
    ) {}

    public record VoiceRequest(
            @JsonAlias({"text", "script", "prompt"}) String text,
            @JsonAlias({"sample_audio_path", "sampleAudioPath", "voice_sample", "sampleAudio"}) String sampleAudioPath,
            @JsonAlias({"ref_text", "refText", "reference_text"}) String refText
    ) {}

    public record ComposeRequest(
            @JsonAlias({"video_path", "videoPath", "video_filename", "videoFilename"}) String videoPath,
            @JsonAlias({"audio_path", "audioPath", "audio_filename", "audioFilename", "voice_filename", "voiceFilename"}) String audioPath,
            @JsonAlias({"output_path", "outputPath"}) String outputPath
    ) {}

    // ── Engine Status Endpoints ─────────────────────────────────────

    @GetMapping({"/health", "/status"})
    public Mono<ResponseEntity<Map<String, Object>>> getStatus() {
        return Mono.fromCallable(service::getEngineStatus)
                .map(ResponseEntity::ok)
                .subscribeOn(Schedulers.boundedElastic());
    }

    // ── Generation Endpoints ────────────────────────────────────────

    @PostMapping("/photo")
    public Mono<ResponseEntity<Map<String, Object>>> generatePhoto(@RequestBody PhotoRequest req) {
        return Mono.fromCallable(() -> enrichResult(service.generatePhoto(
                        req.prompt(),
                        req.negativePrompt(),
                        req.width() != null ? req.width() : 512,
                        req.height() != null ? req.height() : 512,
                        req.steps() != null ? req.steps() : 25,
                        req.cfgScale() != null ? req.cfgScale() : 7.0
                )))
                .map(ResponseEntity::ok)
                .onErrorResume(e -> {
                    log.error("Photo generation failed", e);
                    return Mono.just(errorResponse(e));
                })
                .subscribeOn(Schedulers.boundedElastic());
    }

    @PostMapping({"/animate", "/video"})
    public Mono<ResponseEntity<Map<String, Object>>> generateAnimation(@RequestBody AnimateRequest req) {
        return Mono.fromCallable(() -> {
                    String imgPath = req.imagePath();
                    if (imgPath != null && !imgPath.isBlank() && !Files.exists(Path.of(imgPath))) {
                        var p = fileStore.getFilePath("photos", imgPath);
                        if (p.isPresent()) {
                            imgPath = p.get().toString();
                        } else {
                            var u = fileStore.getFilePath("uploads", imgPath);
                            if (u.isPresent()) {
                                imgPath = u.get().toString();
                            }
                        }
                    }
                    return enrichResult(service.generateVideo(
                            req.prompt(),
                            imgPath,
                            req.frames() != null ? req.frames() : 16,
                            req.steps() != null ? req.steps() : 20,
                            req.fps() != null ? req.fps() : 8,
                            req.width() != null ? req.width() : 512,
                            req.height() != null ? req.height() : 512
                    ));
                })
                .map(ResponseEntity::ok)
                .onErrorResume(e -> {
                    log.error("Animation generation failed", e);
                    return Mono.just(errorResponse(e));
                })
                .subscribeOn(Schedulers.boundedElastic());
    }

    @PostMapping("/voice")
    public Mono<ResponseEntity<Map<String, Object>>> generateVoice(@RequestBody VoiceRequest req) {
        return Mono.fromCallable(() -> {
                    String sPath = req.sampleAudioPath();
                    if (sPath != null && !sPath.isBlank() && !Files.exists(Path.of(sPath))) {
                        var u = fileStore.getFilePath("uploads", sPath);
                        if (u.isPresent()) {
                            sPath = u.get().toString();
                        } else {
                            var v = fileStore.getFilePath("voices", sPath);
                            if (v.isPresent()) {
                                sPath = v.get().toString();
                            }
                        }
                    }
                    return enrichResult(service.generateVoice(
                            req.text(),
                            sPath,
                            req.refText()
                    ));
                })
                .map(ResponseEntity::ok)
                .onErrorResume(e -> {
                    log.error("Voice generation failed", e);
                    return Mono.just(errorResponse(e));
                })
                .subscribeOn(Schedulers.boundedElastic());
    }

    @PostMapping("/compose")
    public Mono<ResponseEntity<Map<String, Object>>> composeMedia(@RequestBody ComposeRequest req) {
        return Mono.fromCallable(() -> {
                    String vPath = req.videoPath();
                    String aPath = req.audioPath();
                    if (vPath != null && !Files.exists(Path.of(vPath))) {
                        vPath = fileStore.getAbsolutePath("videos", vPath).toString();
                    }
                    if (aPath != null && !Files.exists(Path.of(aPath))) {
                        aPath = fileStore.getAbsolutePath("voices", aPath).toString();
                    }
                    return enrichResult(service.composeMedia(
                            vPath,
                            aPath,
                            req.outputPath()
                    ));
                })
                .map(ResponseEntity::ok)
                .onErrorResume(e -> {
                    log.error("Media composition failed", e);
                    return Mono.just(errorResponse(e));
                })
                .subscribeOn(Schedulers.boundedElastic());
    }

    // ── File Listing Endpoints ──────────────────────────────────────

    @GetMapping("/files/{type}")
    public Mono<ResponseEntity<Map<String, Object>>> listFiles(@PathVariable String type) {
        return Mono.fromCallable(() -> {
                    List<Map<String, Object>> files = fileStore.listFiles(type);
                    Map<String, Object> result = new LinkedHashMap<>();
                    result.put("type", type);
                    result.put("files", files);
                    return ResponseEntity.ok(result);
                })
                .subscribeOn(Schedulers.boundedElastic());
    }

    @GetMapping("/files/photos")
    public Mono<ResponseEntity<Map<String, Object>>> listPhotos() {
        return listFiles("photos");
    }

    @GetMapping("/files/videos")
    public Mono<ResponseEntity<Map<String, Object>>> listVideos() {
        return listFiles("videos");
    }

    @GetMapping("/files/voices")
    public Mono<ResponseEntity<Map<String, Object>>> listVoices() {
        return listFiles("voices");
    }

    @GetMapping("/files/uploads")
    public Mono<ResponseEntity<Map<String, Object>>> listUploads() {
        return listFiles("uploads");
    }

    // ── Media Streaming Endpoint ────────────────────────────────────

    @GetMapping("/stream/{type}/{filename}")
    public Mono<ResponseEntity<Resource>> streamMedia(
            @PathVariable String type,
            @PathVariable String filename
    ) {
        return Mono.fromCallable(() -> {
            Optional<Path> maybePath = fileStore.getFilePath(type, filename);
            if (maybePath.isEmpty()) {
                return ResponseEntity.notFound().<Resource>build();
            }
            Path filePath = maybePath.get();
            if (!Files.exists(filePath)) {
                return ResponseEntity.notFound().<Resource>build();
            }
            Resource resource = new FileSystemResource(filePath);
            String contentType = resolveContentType(filename);
            return ResponseEntity.ok()
                    .header(HttpHeaders.CONTENT_DISPOSITION, "inline; filename=\"" + filename + "\"")
                    .contentType(MediaType.parseMediaType(contentType))
                    .body(resource);
        }).subscribeOn(Schedulers.boundedElastic());
    }

    // ── File Upload Endpoints ───────────────────────────────────────

    /**
     * Multipart form file upload.
     */
    @PostMapping(value = "/upload-sample", consumes = MediaType.MULTIPART_FORM_DATA_VALUE)
    public Mono<ResponseEntity<Map<String, Object>>> uploadSampleMultipart(@RequestPart("file") FilePart filePart) {
        String originalName = filePart.filename();
        return filePart.content()
                .map(dataBuffer -> {
                    byte[] bytes = new byte[dataBuffer.readableByteCount()];
                    dataBuffer.read(bytes);
                    return bytes;
                })
                .reduce(this::concatBytes)
                .flatMap(bytes -> Mono.fromCallable(() -> {
                    Path saved = fileStore.saveUpload(originalName, bytes);
                    Map<String, Object> result = new LinkedHashMap<>();
                    result.put("success", true);
                    result.put("fileName", saved.getFileName().toString());
                    result.put("path", saved.toAbsolutePath().toString());
                    result.put("size", bytes.length);
                    return ResponseEntity.status(HttpStatus.CREATED).body(result);
                }).subscribeOn(Schedulers.boundedElastic()))
                .onErrorResume(e -> {
                    log.error("Sample multipart upload failed", e);
                    return Mono.just(errorResponse(e));
                });
    }

    /**
     * Base64 JSON payload upload.
     * Expects body with {"data": "base64...", "filename": "sample.wav"}.
     */
    @PostMapping(value = "/upload-sample", consumes = MediaType.APPLICATION_JSON_VALUE)
    public Mono<ResponseEntity<Map<String, Object>>> uploadSampleBase64(@RequestBody Map<String, Object> body) {
        return Mono.fromCallable(() -> {
            String rawData = null;
            if (body.containsKey("data")) rawData = String.valueOf(body.get("data"));
            else if (body.containsKey("base64")) rawData = String.valueOf(body.get("base64"));
            else if (body.containsKey("content")) rawData = String.valueOf(body.get("content"));

            if (rawData == null || rawData.isBlank()) {
                throw new IllegalArgumentException("No base64 data provided in request body ('data' or 'base64')");
            }
            if (rawData.contains(",")) {
                rawData = rawData.substring(rawData.indexOf(",") + 1);
            }
            byte[] bytes = Base64.getDecoder().decode(rawData.trim());

            String originalName = "sample.wav";
            if (body.containsKey("filename")) originalName = String.valueOf(body.get("filename"));
            else if (body.containsKey("fileName")) originalName = String.valueOf(body.get("fileName"));

            Path saved = fileStore.saveUpload(originalName, bytes);
            Map<String, Object> result = new LinkedHashMap<>();
            result.put("success", true);
            result.put("fileName", saved.getFileName().toString());
            result.put("path", saved.toAbsolutePath().toString());
            result.put("size", bytes.length);
            return ResponseEntity.status(HttpStatus.CREATED).body(result);
        }).subscribeOn(Schedulers.boundedElastic())
        .onErrorResume(e -> {
            log.error("Sample base64 upload failed", e);
            return Mono.just(errorResponse(e));
        });
    }

    // ── Helpers ─────────────────────────────────────────────────────

    private Map<String, Object> enrichResult(Map<String, Object> map) {
        if (map != null && !map.containsKey("filename") && map.containsKey("path")) {
            Object p = map.get("path");
            if (p != null) {
                String strPath = String.valueOf(p);
                if (!strPath.isBlank()) {
                    String fn = Path.of(strPath).getFileName().toString();
                    map.put("filename", fn);
                }
            }
        }
        return map;
    }

    private byte[] concatBytes(byte[] a, byte[] b) {
        byte[] result = new byte[a.length + b.length];
        System.arraycopy(a, 0, result, 0, a.length);
        System.arraycopy(b, 0, result, a.length, b.length);
        return result;
    }

    private String resolveContentType(String filename) {
        String lower = filename.toLowerCase();
        if (lower.endsWith(".png")) return "image/png";
        if (lower.endsWith(".jpg") || lower.endsWith(".jpeg")) return "image/jpeg";
        if (lower.endsWith(".webp")) return "image/webp";
        if (lower.endsWith(".gif")) return "image/gif";
        if (lower.endsWith(".mp4")) return "video/mp4";
        if (lower.endsWith(".webm")) return "video/webm";
        if (lower.endsWith(".wav")) return "audio/wav";
        if (lower.endsWith(".mp3")) return "audio/mpeg";
        if (lower.endsWith(".ogg")) return "audio/ogg";
        if (lower.endsWith(".m4a")) return "audio/mp4";
        return "application/octet-stream";
    }

    private ResponseEntity<Map<String, Object>> errorResponse(Throwable e) {
        Map<String, Object> error = new LinkedHashMap<>();
        error.put("error", true);
        HttpStatus status = HttpStatus.INTERNAL_SERVER_ERROR;
        if (e instanceof ApiException ae) {
            status = ae.status();
            error.put("code", ae.code());
            error.put("message", ae.getMessage());
        } else {
            error.put("message", e.getMessage() != null ? e.getMessage() : e.getClass().getSimpleName());
        }
        return ResponseEntity.status(status).body(error);
    }
}
