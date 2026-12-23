package com.jarvis;

import java.io.IOException;
import java.net.InetAddress;
import java.net.ServerSocket;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

class LocalServicesTest {
    @Test
    void onlyStartsForLocalEndpoints() {
        assertEquals(5432, LocalServices.localPort("postgresql://localhost/jarvis", "postgresql", 5432));
        assertEquals(11434, LocalServices.localPort("http://127.0.0.1:11434", "http", 80));
        assertEquals(-1, LocalServices.localPort("http://remote:11434", "http", 80));
        assertEquals(-1, LocalServices.localPort("invalid url", "http", 80));
    }

    @Test
    void leavesExistingListenerAlone() throws IOException {
        try (var server = new ServerSocket(0, 1, InetAddress.getByName("127.0.0.1"))) {
            LocalServices.ensure("test", server.getLocalPort(), () -> fail("Unexpected launch"));
        }
    }
}
