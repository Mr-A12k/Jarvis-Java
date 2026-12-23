package com.jarvis.speech;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import org.springframework.web.server.ResponseStatusException;
import java.nio.file.Files;
import java.nio.file.Path;
import static org.junit.jupiter.api.Assertions.*;

class SpeechControllerTest {
    @TempDir Path tempDir;
    @Test void shortContextIsLimitedToMeasuredEnglishConfiguration() {
        var model = "ggml-small-q5_1.bin";
        assertTrue(SpeechController.useShortContext("en", 128000, model));
        assertFalse(SpeechController.useShortContext("en", 220000, model));
        assertFalse(SpeechController.useShortContext("ta", 128000, model));
        assertFalse(SpeechController.useShortContext("auto", 128000, model));
        assertFalse(SpeechController.useShortContext("en", 128000, "custom.bin"));
    }
    @Test
    void statusAlwaysIdentifiesOptionalLocalEngine() {
        var status = new SpeechController("whisper-cli", "").status();
        assertEquals("whisper.cpp", status.get("engine"));
        assertEquals(false, status.get("available"));
        assertEquals(false, status.get("modelConfigured"));
    }

    @Test
    void transcriptionExplainsMissingModelConfiguration() {
        var controller = new SpeechController("whisper-cli", "");
        var clip = new byte[44];
        clip[0] = 'R'; clip[1] = 'I'; clip[2] = 'F'; clip[3] = 'F';
        clip[8] = 'W'; clip[9] = 'A'; clip[10] = 'V'; clip[11] = 'E';
        var error = assertThrows(ResponseStatusException.class, () -> controller.transcribe(clip, "auto").block());
        assertEquals(503, error.getStatusCode().value());
    }

    @Test
    void languageSelectionRejectsUnknownCodesInsteadOfSilentlyUsingAuto() throws Exception {
        Path model = Files.createFile(tempDir.resolve("language-model.bin"));
        Files.write(model, new byte[] {1});
        Path executable = Path.of(ProcessHandle.current().info().command().orElseThrow());
        var controller = new SpeechController(executable.toString(), model.toString());
        var error = assertThrows(ResponseStatusException.class,
                () -> controller.transcribe(wav(), "fr").block());
        assertEquals(400, error.getStatusCode().value());
    }

    @Test
    void configuredModelDoesNotMakeSpeechAvailableWhenExecutableIsMissing() throws Exception {
        Path model = Files.createFile(tempDir.resolve("model.bin"));
        Files.write(model, new byte[] {1});
        var status = new SpeechController(tempDir.resolve("missing-whisper-cli").toString(), model.toString()).status();
        assertEquals(true, status.get("modelConfigured"));
        assertEquals(false, status.get("executableAvailable"));
        assertEquals(false, status.get("available"));
    }

    private byte[] wav() {
        var clip = new byte[44];
        clip[0] = 'R'; clip[1] = 'I'; clip[2] = 'F'; clip[3] = 'F';
        clip[8] = 'W'; clip[9] = 'A'; clip[10] = 'V'; clip[11] = 'E';
        return clip;
    }
}
