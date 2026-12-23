package com.jarvis.mail;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.test.web.reactive.server.WebTestClient;
import org.springframework.web.reactive.function.client.WebClient;
import org.springframework.web.util.UriComponentsBuilder;

import java.io.IOException;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.util.Base64;
import java.util.Map;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.concurrent.atomic.AtomicReference;

import static org.assertj.core.api.Assertions.assertThat;

/** Exercises the full local HTTP flow while routing OAuth and Gmail API calls only to this in-process fake. */
class GmailLocalProviderIntegrationTest {
    private HttpServer provider;
    private WebTestClient api;
    private final ObjectMapper json = new ObjectMapper();
    private final AtomicReference<String> tokenForm = new AtomicReference<>();
    private final AtomicReference<String> gmailAuthorization = new AtomicReference<>();
    private final AtomicReference<String> gmailRaw = new AtomicReference<>();
    private final AtomicInteger sends = new AtomicInteger();

    @BeforeEach
    void startLocalProvider() throws IOException {
        provider = HttpServer.create(new InetSocketAddress("127.0.0.1", 0), 0);
        provider.createContext("/token", exchange -> {
            tokenForm.set(new String(exchange.getRequestBody().readAllBytes(), StandardCharsets.UTF_8));
            respond(exchange, 200, "{\"access_token\":\"fake-local-token\",\"expires_in\":3600}");
        });
        provider.createContext("/gmail/v1/users/me/messages/send", exchange -> {
            gmailAuthorization.set(exchange.getRequestHeaders().getFirst("Authorization"));
            JsonNode body = json.readTree(exchange.getRequestBody());
            gmailRaw.set(body.path("raw").asText());
            sends.incrementAndGet();
            respond(exchange, 200, "{\"id\":\"mock-message-42\"}");
        });
        provider.start();

        String base = "http://127.0.0.1:" + provider.getAddress().getPort();
        var oauth = new GmailConnection("local-client-id", "local-client-secret", "", WebClient.create(base));
        var mail = new MailController(oauth, WebClient.create(base));
        api = WebTestClient.bindToController(oauth, mail).build();
    }

    @AfterEach
    void stopLocalProvider() {
        if (provider != null) provider.stop(0);
    }

    @Test
    void oauthCallbackAndApprovedSendUseOnlyLocalProvider() throws Exception {
        var connect = api.post().uri("/api/v1/mail/connect")
                .bodyValue(Map.of("origin", "http://127.0.0.1:5173"))
                .exchange().expectStatus().isOk().expectBody(Map.class).returnResult().getResponseBody();
        assertThat(connect).isNotNull();
        String authorizationUrl = String.valueOf(connect.get("url"));
        var query = UriComponentsBuilder.fromUriString(authorizationUrl).build().getQueryParams();
        assertThat(authorizationUrl).startsWith("https://accounts.google.com/o/oauth2/v2/auth");
        assertThat(query.getFirst("client_id")).isEqualTo("local-client-id");
        assertThat(query.getFirst("scope")).isEqualTo("https://www.googleapis.com/auth/gmail.send");
        assertThat(query.getFirst("code_challenge_method")).isEqualTo("S256");
        String state = query.getFirst("state");
        assertThat(state).isNotBlank();

        api.post().uri("/api/v1/mail/callback").bodyValue(new GmailConnection.Callback(state, "fake-code"))
                .exchange().expectStatus().isOk();
        assertThat(tokenForm.get()).contains("client_id=local-client-id", "client_secret=local-client-secret",
                "grant_type=authorization_code", "code_verifier=", "code=fake-code");
        assertThat(tokenForm.get()).contains("redirect_uri=http%3A%2F%2F127.0.0.1%3A5173%2F");
        api.get().uri("/api/v1/mail/connection").exchange().expectStatus().isOk()
                .expectBody().json("{\"connected\":true}");

        var draft = new MailController.Draft("recipient@example.com", "Local test ✓", "This was intercepted locally.");
        var approval = api.post().uri("/api/v1/mail/approve").bodyValue(draft)
                .exchange().expectStatus().isOk().expectBody(MailController.Approval.class).returnResult().getResponseBody();
        assertThat(approval).isNotNull();
        api.post().uri("/api/v1/mail/send").header("X-Mail-Approval", "approved")
                .bodyValue(new MailController.Send(draft, approval.draftId()))
                .exchange().expectStatus().isOk().expectBody().json("{\"status\":\"sent\",\"messageId\":\"mock-message-42\"}");

        assertThat(gmailAuthorization.get()).isEqualTo("Bearer fake-local-token");
        assertThat(sends.get()).isEqualTo(1);
        String decoded = new String(Base64.getUrlDecoder().decode(gmailRaw.get()), StandardCharsets.UTF_8);
        assertThat(decoded).contains("To: recipient@example.com", "=?UTF-8?B?", "This was intercepted locally.");
        assertThat(decoded).contains(Base64.getEncoder().encodeToString("Local test ✓".getBytes(StandardCharsets.UTF_8)));

        api.post().uri("/api/v1/mail/send").header("X-Mail-Approval", "approved")
                .bodyValue(new MailController.Send(draft, approval.draftId()))
                .exchange().expectStatus().isEqualTo(409);
        assertThat(sends.get()).isEqualTo(1);
    }

    @Test
    void rejectsMismatchedCallbackStateWithoutContactingProvider() {
        api.post().uri("/api/v1/mail/connect").bodyValue(Map.of("origin", "http://127.0.0.1:5173"))
                .exchange().expectStatus().isOk();
        api.post().uri("/api/v1/mail/callback").bodyValue(new GmailConnection.Callback("wrong-state", "fake-code"))
                .exchange().expectStatus().isBadRequest();
        assertThat(tokenForm.get()).isNull();
    }

    private static void respond(HttpExchange exchange, int status, String body) throws IOException {
        byte[] bytes = body.getBytes(StandardCharsets.UTF_8);
        exchange.getResponseHeaders().set("Content-Type", "application/json");
        exchange.sendResponseHeaders(status, bytes.length);
        try (var output = exchange.getResponseBody()) { output.write(bytes); }
    }
}
