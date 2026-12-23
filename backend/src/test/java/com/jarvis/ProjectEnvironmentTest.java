package com.jarvis;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Map;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import static org.junit.jupiter.api.Assertions.*;

class ProjectEnvironmentTest {
    @Test
    void loadsOnlyProjectSettingsFromEitherLaunchDirectory(@TempDir Path root) throws IOException {
        Path backend = Files.createDirectory(root.resolve("backend"));
        Files.createFile(backend.resolve("pom.xml"));
        assertTrue(ProjectEnvironment.load(backend).isEmpty());
        Files.writeString(root.resolve(".env"), """
                # Local configuration
                JARVIS_DB_USER = "local"
                JARVIS_DB_PASSWORD='a=b#c'
                SPRING_APPLICATION_NAME=ignored
                """);
        var expected = Map.of("JARVIS_DB_USER", "local", "JARVIS_DB_PASSWORD", "a=b#c");
        assertEquals(expected, ProjectEnvironment.load(root));
        assertEquals(expected, ProjectEnvironment.load(backend));
    }
}
