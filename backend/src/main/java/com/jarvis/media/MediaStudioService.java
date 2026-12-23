package com.jarvis.media;

import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.jarvis.common.ApiException;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;

import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.Map;

/**
 * Service that proxies requests to the Media Studio Python FastAPI server.
 * Handles photo generation, video generation, voice cloning, and media composition.
 */
@Service
public class MediaStudioService {

    private static final Logger log = LoggerFactory.getLogger(MediaStudioService.class);
    private static final TypeReference<Map<String, Object>> MAP_TYPE = new TypeReference<>() {};
    private static final Duration DEFAULT_TIMEOUT = Duration.ofMinutes(5);

    private final ObjectMapper json;
    private final String baseUrl;
    private final HttpClient httpClient;

    @Autowired
    public MediaStudioService(
            @Autowired(required = false) ObjectMapper json,
            @Value("${jarvis.media.studio.url:http://127.0.0.1:18089}") String baseUrl
    ) {
        this.json = json != null ? json : new ObjectMapper();
        this.baseUrl = baseUrl.replaceAll("/$", "");
        this.httpClient = HttpClient.newBuilder()
                .connectTimeout(Duration.ofSeconds(15))
                .build();
        log.info("MediaStudioService initialized with engine URL: {}", this.baseUrl);
    }

    /**
     * Checks the health/status of the Media Studio Python server.
     *
     * @return map with server status and GPU information
     */
    public Map<String, Object> getEngineStatus() {
        Map<String, Object> status = new LinkedHashMap<>();
        try {
            HttpRequest request = HttpRequest.newBuilder()
                    .uri(URI.create(baseUrl + "/health"))
                    .timeout(Duration.ofSeconds(5))
                    .GET()
                    .build();

            log.debug("Checking engine status at {}/health", baseUrl);
            HttpResponse<String> response = httpClient.send(request, HttpResponse.BodyHandlers.ofString());

            if (response.statusCode() == 200) {
                Map<String, Object> parsed = json.readValue(response.body(), MAP_TYPE);
                parsed.put("online", true);
                log.debug("Engine status: online, response={}", response.body());
                return parsed;
            } else {
                log.warn("Engine health check returned status {}", response.statusCode());
            }
        } catch (Exception e) {
            log.debug("Engine is offline or unreachable: {}", e.getMessage());
        }

        status.put("online", false);
        status.put("status", "offline");
        status.put("setupCommand", "powershell -File scripts/start-media-studio.ps1");
        return status;
    }

    /**
     * Generates a photo from a text prompt.
     *
     * @param prompt         positive descriptive prompt
     * @param negativePrompt negative prompt of things to avoid
     * @param width          image width (default 512)
     * @param height         image height (default 512)
     * @param steps          inference steps (default 25)
     * @param cfgScale       classifier-free guidance scale (default 7.0)
     * @return generation result map from Python engine
     */
    public Map<String, Object> generatePhoto(String prompt, String negativePrompt, int width, int height, int steps, double cfgScale) {
        Map<String, Object> body = new HashMap<>();
        body.put("prompt", prompt);
        body.put("negative_prompt", negativePrompt != null ? negativePrompt : "");
        body.put("width", width);
        body.put("height", height);
        body.put("steps", steps);
        body.put("cfg_scale", cfgScale);

        log.info("Requesting photo generation: prompt='{}', {}x{}, steps={}, cfgScale={}", prompt, width, height, steps, cfgScale);
        return postJson("/api/media/photo", body);
    }

    /**
     * Overload for photo generation with default cfgScale (7.0).
     */
    public Map<String, Object> generatePhoto(String prompt, String negativePrompt, int width, int height, int steps) {
        return generatePhoto(prompt, negativePrompt, width, height, steps, 7.0);
    }

    /**
     * Generates a video from a text prompt, optionally animating an existing image.
     *
     * @param prompt    prompt describing the motion or scene
     * @param imagePath optional path to source image to animate
     * @param frames    number of output frames (default 16)
     * @param steps     sampling steps (default 20)
     * @param fps       frames per second (default 8)
     * @param width     output width (default 512)
     * @param height    output height (default 512)
     * @return generation result map from Python engine
     */
    public Map<String, Object> generateVideo(String prompt, String imagePath, int frames, int steps, int fps, int width, int height) {
        Map<String, Object> body = new HashMap<>();
        body.put("prompt", prompt);
        if (imagePath != null && !imagePath.isBlank()) {
            body.put("image_path", imagePath);
        }
        body.put("frames", frames);
        body.put("steps", steps);
        body.put("fps", fps);
        body.put("width", width);
        body.put("height", height);

        log.info("Requesting video generation: prompt='{}', imagePath='{}', frames={}, steps={}, fps={}, {}x{}",
                prompt, imagePath, frames, steps, fps, width, height);
        return postJson("/api/media/animate", body);
    }

    /**
     * Overload for video generation with default width and height (512x512).
     */
    public Map<String, Object> generateVideo(String prompt, String imagePath, int frames, int steps, int fps) {
        return generateVideo(prompt, imagePath, frames, steps, fps, 512, 512);
    }

    /**
     * Generates speech cloned from reference audio using F5-TTS.
     *
     * @param text            text to speak
     * @param sampleAudioPath path to reference sample audio (.wav / .mp3)
     * @param refText         optional reference text matching the sample audio
     * @return generation result map from Python engine
     */
    public Map<String, Object> generateVoice(String text, String sampleAudioPath, String refText) {
        Map<String, Object> body = new HashMap<>();
        body.put("text", text);
        if (sampleAudioPath != null && !sampleAudioPath.isBlank()) {
            body.put("sample_audio_path", sampleAudioPath);
        }
        body.put("ref_text", refText != null ? refText : "");

        log.info("Requesting voice generation: text='{}', samplePath='{}', refText='{}'",
                truncate(text, 50), sampleAudioPath, truncate(refText, 30));
        return postJson("/api/media/voice", body);
    }

    /**
     * Composites / muxes video and audio into a single MP4 file.
     *
     * @param videoPath  path to source video file
     * @param audioPath  path to source audio file
     * @param outputPath optional output file path
     * @return composition result map from Python engine
     */
    public Map<String, Object> composeMedia(String videoPath, String audioPath, String outputPath) {
        Map<String, Object> body = new HashMap<>();
        body.put("video_path", videoPath);
        body.put("audio_path", audioPath);
        if (outputPath != null && !outputPath.isBlank()) {
            body.put("output_path", outputPath);
        }

        log.info("Requesting media composition: video='{}', audio='{}', output='{}'", videoPath, audioPath, outputPath);
        return postJson("/api/media/compose", body);
    }

    /**
     * Overload for media composition with automatic output path.
     */
    public Map<String, Object> composeMedia(String videoPath, String audioPath) {
        return composeMedia(videoPath, audioPath, null);
    }

    /**
     * Alias for composeMedia for backwards compatibility.
     */
    public Map<String, Object> compositeMedia(String videoPath, String audioPath) {
        return composeMedia(videoPath, audioPath, null);
    }

    // ── Internal HTTP Post Helper ────────────────────────────────────

    private Map<String, Object> postJson(String path, Map<String, Object> body) {
        try {
            String requestBody = json.writeValueAsString(body);
            log.debug("POST {} body={}", path, requestBody);

            HttpRequest request = HttpRequest.newBuilder()
                    .uri(URI.create(baseUrl + path))
                    .timeout(DEFAULT_TIMEOUT)
                    .header("Content-Type", "application/json")
                    .POST(HttpRequest.BodyPublishers.ofString(requestBody))
                    .build();

            HttpResponse<String> response = httpClient.send(request, HttpResponse.BodyHandlers.ofString());
            log.info("Response from {}: status={}, body={}", path, response.statusCode(), truncate(response.body(), 200));

            if (response.statusCode() >= 200 && response.statusCode() < 300) {
                return json.readValue(response.body(), MAP_TYPE);
            }

            // Extract error message from response
            String detail = response.body();
            try {
                Map<String, Object> parsed = json.readValue(response.body(), MAP_TYPE);
                if (parsed.containsKey("detail")) {
                    detail = String.valueOf(parsed.get("detail"));
                }
            } catch (Exception ignored) {}

            HttpStatus status = HttpStatus.resolve(response.statusCode());
            if (status == null) status = HttpStatus.INTERNAL_SERVER_ERROR;
            throw new ApiException(status, "MEDIA_ENGINE_ERROR", detail);

        } catch (ApiException e) {
            throw e;
        } catch (java.net.ConnectException e) {
            log.warn("Media Studio engine offline or unreachable at {}", baseUrl);
            throw new ApiException(HttpStatus.SERVICE_UNAVAILABLE, "MEDIA_ENGINE_OFFLINE",
                    "Media Studio engine is unreachable at " + baseUrl + ". Please start it via scripts/start-media-studio.ps1");
        } catch (java.net.http.HttpTimeoutException e) {
            log.warn("Media Studio engine request timed out for {}", path);
            throw new ApiException(HttpStatus.GATEWAY_TIMEOUT, "MEDIA_ENGINE_TIMEOUT",
                    "Media Studio generation timed out after 5 minutes.");
        } catch (Exception e) {
            log.error("Media Studio request failed for {}: {}", path, e.getMessage(), e);
            throw new ApiException(HttpStatus.INTERNAL_SERVER_ERROR, "MEDIA_STUDIO_FAILED",
                    "Media Studio request failed: " + e.getMessage());
        }
    }

    private String truncate(String s, int max) {
        if (s == null) return "";
        return s.length() <= max ? s : s.substring(0, max) + "...";
    }
}
