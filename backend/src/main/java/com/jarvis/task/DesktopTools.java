package com.jarvis.task;

import java.awt.GraphicsEnvironment;
import java.io.IOException;
import java.net.URI;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.Instant;
import java.time.ZoneOffset;
import java.time.format.DateTimeFormatter;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.UUID;
import org.springframework.stereotype.Component;

/** Safe, bounded desktop operations. No user supplied value is interpreted as a command. */
@Component
public class DesktopTools {
    private static final Map<String, List<String>> WINDOWS = Map.of(
            "notepad", List.of("notepad.exe"), "text editor", List.of("notepad.exe"),
            "calculator", List.of("calc.exe"));
    private static final Map<String, List<String>> LINUX = Map.of(
            "notepad", List.of("gedit", "kate", "mousepad", "xed"),
            "text editor", List.of("gedit", "kate", "mousepad", "xed"),
            "calculator", List.of("gnome-calculator", "kcalc"));
    private static final DateTimeFormatter NOTE_TIME = DateTimeFormatter.ofPattern("uuuuMMdd-HHmmss-SSS")
            .withZone(ZoneOffset.UTC);

    private final com.jarvis.system.DesktopGuiAgentService windows;

    @org.springframework.beans.factory.annotation.Autowired
    public DesktopTools(com.jarvis.system.DesktopGuiAgentService windows) { this.windows = windows; }
    DesktopTools() { this.windows = null; }

    public String focus(String app) {
        String name = app.toLowerCase(Locale.ROOT);
        if (!List.of("notepad","calculator","gedit","kate","firefox","chrome").contains(name) || !desktopAvailable())
            throw new IllegalStateException("Window focus is unavailable.");
        if (os().startsWith("windows") && windows != null) {
            var result = windows.focusWindow(name);
            if (!result.success()) throw new IllegalStateException("No single matching window could be activated.");
            return result.message();
        }
        if (!os().contains("linux") || System.getenv("WAYLAND_DISPLAY") != null || System.getenv("DISPLAY") == null)
            throw new IllegalStateException("This desktop does not allow direct window focus.");
        try {
            var process = new ProcessBuilder("wmctrl","-x","-a",name).start();
            if (!process.waitFor(3,java.util.concurrent.TimeUnit.SECONDS)) process.destroyForcibly();
            else if (process.exitValue()==0) return "Requested focus for " + name + ".";
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        } catch (IOException ignored) {
            throw new IllegalStateException("Window focus requires wmctrl on X11.");
        }
        throw new IllegalStateException("Could not focus a matching window.");
    }

    public String open(String app) {
        if (app == null) throw new IllegalStateException("Choose a supported application.");
        String name = app.strip().toLowerCase(Locale.ROOT);
        if (!List.of("browser", "notepad", "text editor", "calculator").contains(name))
            throw new IllegalStateException("That application is not on the supported allowlist.");
        if (!desktopAvailable()) throw new IllegalStateException("Desktop launching is unavailable in this headless or restricted session.");
        String os = os();
        if (name.equals("browser")) {
            if (os.contains("win")) return launch(name, List.of("rundll32.exe", "url.dll,FileProtocolHandler", "https://duckduckgo.com"));
            if (os.contains("linux")) return launch(name, List.of("xdg-open", "https://duckduckgo.com"));
            throw new IllegalStateException("Browser launching is not supported on this platform.");
        }
        List<String> candidates = os.contains("win") ? WINDOWS.get(name) : os.contains("linux") ? LINUX.get(name) : null;
        if (candidates == null) throw new IllegalStateException("This platform does not support that application.");
        for (String executable : candidates) {
            try { return launch(name, List.of(executable)); }
            catch (MissingExecutable ignored) { /* try the next fixed candidate */ }
        }
        throw new IllegalStateException("No supported application is installed.");
    }

    public String browse(String url) {
        if (url == null || url.isBlank()) throw new IllegalStateException("Enter a valid web address.");
        URI uri;
        try { uri = URI.create(url.strip()); }
        catch (IllegalArgumentException e) { throw new IllegalStateException("Enter a valid http or https address."); }
        String scheme = uri.getScheme();
        if (scheme == null || !(scheme.equalsIgnoreCase("http") || scheme.equalsIgnoreCase("https")) || uri.getHost() == null)
            throw new IllegalStateException("Only valid http and https addresses can be opened.");
        if (!desktopAvailable()) throw new IllegalStateException("Browser launching is unavailable in this headless or restricted session.");
        String os = os();
        if (os.contains("win")) return launch("browser", List.of("rundll32.exe", "url.dll,FileProtocolHandler", uri.toASCIIString()));
        if (os.contains("linux")) return launch("browser", List.of("xdg-open", uri.toASCIIString()));
        throw new IllegalStateException("Browser launching is not supported on this platform.");
    }

    /** Writes a new UTF-8 note under Documents/Jarvis Notes; existing notes are never replaced. */
    public String note(String content) {
        if (content == null || content.isBlank()) throw new IllegalStateException("A note needs some content.");
        if (content.length() > 100_000) throw new IllegalStateException("Notes are limited to 100,000 characters.");
        try {
            Path dir = Path.of(System.getProperty("user.home"), "Documents", "Jarvis Notes");
            Files.createDirectories(dir);
            String base = "Note-" + NOTE_TIME.format(Instant.now()) + "-" + UUID.randomUUID() + ".txt";
            Path file = dir.resolve(base);
            Files.writeString(file, content, StandardCharsets.UTF_8, java.nio.file.StandardOpenOption.CREATE_NEW,
                    java.nio.file.StandardOpenOption.WRITE);
            String saved = "Saved a new note: " + file;
            if (!desktopAvailable()) return saved + " The editor was not opened because this session has no graphical desktop.";
            List<String> editors = os().contains("win") ? List.of("notepad.exe") :
                    os().contains("linux") ? List.of("gedit", "kate", "mousepad", "xed") : List.of();
            for (String editor : editors) {
                try { launch("text editor", List.of(editor, file.toString())); return saved + " Opened it in the text editor."; }
                catch (MissingExecutable ignored) { /* try the next fixed editor */ }
                catch (IllegalStateException e) { return saved + " The note editor could not be opened."; }
            }
            return saved + " The note was saved, but no supported text editor could be opened.";
        } catch (IOException | SecurityException e) {
            throw new IllegalStateException("The note could not be saved to Documents/Jarvis Notes.");
        }
    }

    public String capabilities() {
        String os = os();
        String session = System.getenv("WAYLAND_DISPLAY") != null ? "Wayland" :
                (System.getenv("DISPLAY") != null || System.getenv("XAUTHORITY") != null) ? "X11" : "no graphical session detected";
        String actions = os.contains("win") ? "Launch allowlisted apps, open http/https URLs, and save unique notes. Supported window focus is available." :
                os.contains("linux") ? "Launch allowlisted apps, open http/https URLs, and save unique notes. X11 window focus requires wmctrl. Wayland window control is unavailable." :
                "Unique notes are supported. App launching and window control are not supported on this platform.";
        return "Platform: " + os + "; display: " + session + ". " + actions;
    }

    private String launch(String label, List<String> command) {
        try {
            Process process = new ProcessBuilder(command).start();
            try { Thread.sleep(150); } catch (InterruptedException e) { Thread.currentThread().interrupt(); }
            if (!process.isAlive() && process.exitValue() != 0) throw new IllegalStateException("The " + label + " could not be launched.");
            return "Launched " + label + ".";
        } catch (IOException e) {
            if (e.getMessage() != null && (e.getMessage().toLowerCase(Locale.ROOT).contains("cannot find") || e.getMessage().toLowerCase(Locale.ROOT).contains("error=2")))
                throw new MissingExecutable();
            throw new IllegalStateException("The " + label + " could not be launched.");
        } catch (SecurityException e) {
            throw new IllegalStateException("Application launch was denied by this session.");
        }
    }

    boolean desktopAvailable() {
        return hasDesktopSession(os(), System.getenv(), GraphicsEnvironment.isHeadless());
    }
    static boolean hasDesktopSession(String os, Map<String, String> environment, boolean headless) {
        if (!headless) return true;
        if (os.contains("win")) return environment.containsKey("SESSIONNAME") && !environment.get("SESSIONNAME").isBlank()
                && environment.containsKey("USERNAME") && !environment.get("USERNAME").isBlank();
        return environment.containsKey("WAYLAND_DISPLAY") || environment.containsKey("DISPLAY");
    }
    private static String os() { return System.getProperty("os.name", "unknown").toLowerCase(Locale.ROOT); }
    private static final class MissingExecutable extends RuntimeException { }
}
