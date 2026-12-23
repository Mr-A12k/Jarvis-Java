package com.jarvis.task;

import static org.junit.jupiter.api.Assertions.*;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Map;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

class DesktopToolsTest {
    private final DesktopTools tools = new DesktopTools() {
        @Override boolean desktopAvailable() { return false; }
    };

    @Test void acceptsOnlyHttpAndHttpsUrls() {
        assertThrows(IllegalStateException.class, () -> tools.browse("file:///etc/passwd"));
        assertThrows(IllegalStateException.class, () -> tools.browse("https://"));
        assertThrows(IllegalStateException.class, () -> tools.browse("javascript:alert(1)"));
    }

    @Test void rejectsAppsOutsideTheFixedAllowlist() {
        assertThrows(IllegalStateException.class, () -> tools.open("powershell"));
        assertThrows(IllegalStateException.class, () -> tools.open("notepad.exe & calc.exe"));
    }

    @Test void savesEachNoteAsANewFile(@TempDir Path temp) throws Exception {
        String previous = System.getProperty("user.home");
        try {
            System.setProperty("user.home", temp.toString());
            String first = tools.note("first");
            String second = tools.note("second");
            Path folder = temp.resolve("Documents").resolve("Jarvis Notes");
            try (var files = Files.list(folder)) { assertEquals(2, files.count()); }
            assertNotEquals(first, second);
        } finally {
            if (previous == null) System.clearProperty("user.home");
            else System.setProperty("user.home", previous);
        }
    }

    @Test void reportsSessionAndWindowActionLimits() {
        String info = tools.capabilities();
        assertTrue(info.contains("Platform:"));
        assertTrue(info.contains("window"));
    }

    @Test void detectsInteractiveWindowsSessionEvenWhenAwtIsHeadless() {
        assertTrue(DesktopTools.hasDesktopSession("windows 11", Map.of("SESSIONNAME", "Console", "USERNAME", "kabil"), true));
        assertFalse(DesktopTools.hasDesktopSession("windows 11", Map.of("USERNAME", "service"), true));
        assertTrue(DesktopTools.hasDesktopSession("linux", Map.of("WAYLAND_DISPLAY", "wayland-0"), true));
        assertFalse(DesktopTools.hasDesktopSession("linux", Map.of(), true));
    }
}
