package com.jarvis.media;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Component;

import jakarta.annotation.PostConstruct;
import java.io.IOException;
import java.nio.file.DirectoryStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.attribute.BasicFileAttributes;
import java.time.Instant;
import java.util.*;

/**
 * Utility class to manage files in data/media/photos, data/media/videos,
 * data/media/voices, and data/media/uploads.
 */
@Component
public class MediaFileStore {

    private static final Logger log = LoggerFactory.getLogger(MediaFileStore.class);

    private static final Path BASE_DIR = Path.of("data", "media").toAbsolutePath().normalize();
    private static final Path PHOTOS_DIR = BASE_DIR.resolve("photos");
    private static final Path VIDEOS_DIR = BASE_DIR.resolve("videos");
    private static final Path VOICES_DIR = BASE_DIR.resolve("voices");
    private static final Path UPLOADS_DIR = BASE_DIR.resolve("uploads");
    private static final Path SAMPLES_DIR = BASE_DIR.resolve("samples");

    @PostConstruct
    public void init() {
        ensureDirectories();
    }

    /**
     * Ensures all media directories exist upon startup.
     */
    public void ensureDirectories() {
        try {
            Files.createDirectories(PHOTOS_DIR);
            Files.createDirectories(VIDEOS_DIR);
            Files.createDirectories(VOICES_DIR);
            Files.createDirectories(UPLOADS_DIR);
            Files.createDirectories(SAMPLES_DIR);
            log.info("Media directories initialized at {}", BASE_DIR);
        } catch (IOException e) {
            log.error("Failed to create media directories at {}", BASE_DIR, e);
        }
    }

    /**
     * Lists files in the directory corresponding to the given type.
     * Returns a list of maps each containing filename, size, created timestamp.
     *
     * @param type one of "photos", "videos", "voices", "uploads", "samples"
     * @return list of file information maps
     */
    public List<Map<String, Object>> listFiles(String type) {
        if (type == null || type.isBlank()) {
            return Collections.emptyList();
        }
        Path directory;
        try {
            directory = resolveTypeDir(type);
        } catch (IllegalArgumentException e) {
            return Collections.emptyList();
        }
        return listDirectoryFiles(directory);
    }

    private List<Map<String, Object>> listDirectoryFiles(Path directory) {
        List<Map<String, Object>> result = new ArrayList<>();
        if (!Files.isDirectory(directory)) {
            return result;
        }
        try (DirectoryStream<Path> stream = Files.newDirectoryStream(directory)) {
            for (Path entry : stream) {
                if (Files.isRegularFile(entry)) {
                    Map<String, Object> info = new LinkedHashMap<>();
                    String filename = entry.getFileName().toString();
                    long size = 0L;
                    Instant created = Instant.EPOCH;
                    Instant modified = Instant.EPOCH;

                    try {
                        BasicFileAttributes attrs = Files.readAttributes(entry, BasicFileAttributes.class);
                        size = attrs.size();
                        created = attrs.creationTime().toInstant();
                        modified = attrs.lastModifiedTime().toInstant();
                    } catch (IOException e) {
                        try {
                            size = Files.size(entry);
                            modified = Files.getLastModifiedTime(entry).toInstant();
                            created = modified;
                        } catch (IOException ignored) {}
                    }

                    info.put("filename", filename);
                    info.put("name", filename);
                    info.put("size", size);
                    info.put("created", created.toString());
                    info.put("createdTimestamp", created.toEpochMilli());
                    info.put("createdAt", created.toString());
                    info.put("lastModified", modified.toString());
                    result.add(info);
                }
            }
        } catch (IOException e) {
            log.warn("Failed to list files in {}", directory, e);
        }

        result.sort((a, b) -> {
            Long t1 = (Long) a.getOrDefault("createdTimestamp", 0L);
            Long t2 = (Long) b.getOrDefault("createdTimestamp", 0L);
            return t2.compareTo(t1);
        });
        return result;
    }

    /**
     * Resolves and returns an Optional<Path> for a valid, existing media file.
     * Prevents path traversal vulnerabilities.
     *
     * @param type     media category (photos, videos, voices, uploads, samples)
     * @param filename file name within that category
     * @return Optional containing the resolved path if found and valid, empty otherwise
     */
    public Optional<Path> getFilePath(String type, String filename) {
        if (filename == null || filename.isBlank() || filename.contains("..") || filename.contains("/") || filename.contains("\\")) {
            return Optional.empty();
        }
        try {
            Path dir = resolveTypeDir(type);
            Path resolved = dir.resolve(filename).toAbsolutePath().normalize();
            if (!resolved.startsWith(dir)) {
                return Optional.empty();
            }
            if (Files.exists(resolved) && Files.isRegularFile(resolved)) {
                return Optional.of(resolved);
            }
        } catch (Exception e) {
            log.warn("Error resolving file path for type='{}', filename='{}': {}", type, filename, e.getMessage());
        }
        return Optional.empty();
    }

    /**
     * Saves uploaded bytes into the uploads directory.
     *
     * @param originalFilename original name of the uploaded file
     * @param bytes            file content
     * @return Path to the saved file
     */
    public Path saveUpload(String originalFilename, byte[] bytes) {
        if (bytes == null) {
            bytes = new byte[0];
        }
        ensureDirectories();

        String cleanName;
        if (originalFilename != null && !originalFilename.isBlank()) {
            cleanName = Path.of(originalFilename).getFileName().toString().replaceAll("[^a-zA-Z0-9._-]", "_");
        } else {
            cleanName = "upload_" + System.currentTimeMillis();
        }
        if (cleanName.isBlank() || cleanName.equals(".")) {
            cleanName = "upload_" + System.currentTimeMillis();
        }

        Path target = UPLOADS_DIR.resolve(cleanName);
        if (Files.exists(target)) {
            String prefix = cleanName.contains(".") ? cleanName.substring(0, cleanName.lastIndexOf('.')) : cleanName;
            String suffix = cleanName.contains(".") ? cleanName.substring(cleanName.lastIndexOf('.')) : "";
            cleanName = prefix + "_" + UUID.randomUUID().toString().substring(0, 8) + suffix;
            target = UPLOADS_DIR.resolve(cleanName);
        }

        try {
            Files.write(target, bytes);
            log.info("Saved upload file: {} ({} bytes)", target, bytes.length);
            return target;
        } catch (IOException e) {
            log.error("Failed to write upload file {}", target, e);
            throw new RuntimeException("Failed to save upload file: " + e.getMessage(), e);
        }
    }

    // ── Convenience methods ──────────────────────────────────────────

    public List<Map<String, Object>> listPhotos() { return listFiles("photos"); }
    public List<Map<String, Object>> listVideos() { return listFiles("videos"); }
    public List<Map<String, Object>> listVoices() { return listFiles("voices"); }
    public List<Map<String, Object>> listUploads() { return listFiles("uploads"); }
    public List<Map<String, Object>> listSamples() { return listFiles("samples"); }

    public Path saveSampleFile(String fileName, byte[] data) throws IOException {
        return saveUpload(fileName, data);
    }

    public Path getAbsolutePath(String type, String fileName) {
        return getFilePath(type, fileName)
                .orElseGet(() -> {
                    Path dir = resolveTypeDir(type);
                    return dir.resolve(fileName).toAbsolutePath().normalize();
                });
    }

    public Path getPhotosDir() { return PHOTOS_DIR; }
    public Path getVideosDir() { return VIDEOS_DIR; }
    public Path getVoicesDir() { return VOICES_DIR; }
    public Path getUploadsDir() { return UPLOADS_DIR; }
    public Path getSamplesDir() { return SAMPLES_DIR; }

    private Path resolveTypeDir(String type) {
        return switch (type.toLowerCase()) {
            case "photos" -> PHOTOS_DIR;
            case "videos" -> VIDEOS_DIR;
            case "voices" -> VOICES_DIR;
            case "uploads" -> UPLOADS_DIR;
            case "samples" -> SAMPLES_DIR;
            default -> throw new IllegalArgumentException("Unknown media type: " + type);
        };
    }
}
