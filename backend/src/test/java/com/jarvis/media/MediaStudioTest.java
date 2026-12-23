package com.jarvis.media;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.jarvis.ai.AiToolRegistry;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.Map;
import java.util.Optional;

import static org.junit.jupiter.api.Assertions.*;

public class MediaStudioTest {

    private MediaFileStore fileStore;
    private MediaStudioService studioService;

    @BeforeEach
    public void setup() {
        fileStore = new MediaFileStore();
        fileStore.init();
        studioService = new MediaStudioService(new ObjectMapper(), "http://127.0.0.1:18089");
    }

    @Test
    public void testFileStoreDirectoryInitAndUpload() throws IOException {
        String testContent = "Test voice sample content";
        byte[] bytes = testContent.getBytes();

        Path saved = fileStore.saveUpload("test_sample.wav", bytes);
        assertNotNull(saved);
        assertTrue(Files.exists(saved));
        assertEquals(bytes.length, Files.size(saved));

        Optional<Path> found = fileStore.getFilePath("uploads", saved.getFileName().toString());
        assertTrue(found.isPresent());
        assertEquals(saved.toAbsolutePath().normalize(), found.get().toAbsolutePath().normalize());

        List<Map<String, Object>> uploads = fileStore.listFiles("uploads");
        assertNotNull(uploads);
        assertFalse(uploads.isEmpty());
        assertTrue(uploads.stream().anyMatch(f -> saved.getFileName().toString().equals(f.get("filename"))));
    }

    @Test
    public void testFileStorePathTraversalPrevention() {
        Optional<Path> invalid1 = fileStore.getFilePath("photos", "../secret.txt");
        assertTrue(invalid1.isEmpty());

        Optional<Path> invalid2 = fileStore.getFilePath("photos", "..\\secret.txt");
        assertTrue(invalid2.isEmpty());

        Optional<Path> invalid3 = fileStore.getFilePath("photos", "/etc/passwd");
        assertTrue(invalid3.isEmpty());
    }

    @Test
    public void testEngineStatusOfflineFallback() {
        Map<String, Object> status = studioService.getEngineStatus();
        assertNotNull(status);
        assertFalse((Boolean) status.get("online"));
        assertEquals("offline", status.get("status"));
        assertNotNull(status.get("setupCommand"));
    }

    @Test
    public void testAiToolRegistryMediaTools() {
        AiToolRegistry registry = new AiToolRegistry(null, new ObjectMapper(), null, null, null, studioService);

        assertTrue(registry.getTool("generate_photo").isPresent());
        assertTrue(registry.getTool("animate_image").isPresent());
        assertTrue(registry.getTool("generate_video").isPresent());
        assertTrue(registry.getTool("generate_speech_clone").isPresent());

        AiToolRegistry.ToolDefinition photoTool = registry.getTool("generate_photo").get();
        assertFalse(photoTool.consequential());
        assertTrue(photoTool.parameterDoc().containsKey("prompt"));

        AiToolRegistry.ToolDefinition animateTool = registry.getTool("animate_image").get();
        assertTrue(animateTool.parameterDoc().containsKey("image_path"));
        assertTrue(animateTool.parameterDoc().containsKey("prompt"));

        AiToolRegistry.ToolDefinition videoTool = registry.getTool("generate_video").get();
        assertTrue(videoTool.parameterDoc().containsKey("prompt"));

        AiToolRegistry.ToolDefinition speechTool = registry.getTool("generate_speech_clone").get();
        assertTrue(speechTool.parameterDoc().containsKey("sample_audio_path"));
        assertTrue(speechTool.parameterDoc().containsKey("text"));
    }
}
