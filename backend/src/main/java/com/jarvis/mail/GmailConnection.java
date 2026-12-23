package com.jarvis.mail;

import java.nio.charset.StandardCharsets;
import java.security.*;
import java.time.*;
import java.util.*;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.reactive.function.BodyInserters;
import org.springframework.web.reactive.function.client.WebClient;
import org.springframework.web.server.ResponseStatusException;
import org.springframework.web.util.UriComponentsBuilder;
import reactor.core.publisher.Mono;

@RestController
@RequestMapping("/api/v1/mail")
public class GmailConnection {
    private static final String TOKEN_ENDPOINT = "https://oauth2.googleapis.com";
    private final String clientId;
    private final String secret;
    private final WebClient tokenClient;
    private volatile String token;
    private volatile Instant expiry = Instant.MAX;
    private Pending pending;
    private record Pending(String state, String verifier, String redirect, Instant expires) {}
    public record Callback(String state, String code) {}

    public GmailConnection() {
        this(System.getenv().getOrDefault("JARVIS_GMAIL_CLIENT_ID", ""),
                System.getenv().getOrDefault("JARVIS_GMAIL_CLIENT_SECRET", ""),
                System.getenv().getOrDefault("JARVIS_GMAIL_ACCESS_TOKEN", ""), WebClient.create(TOKEN_ENDPOINT));
    }

    GmailConnection(String clientId, String secret, String accessToken, WebClient tokenClient) {
        this.clientId = clientId;
        this.secret = secret;
        this.token = accessToken;
        this.tokenClient = tokenClient;
    }

    String accessToken() { return expiry.isAfter(Instant.now()) ? token : ""; }

    @GetMapping("/connection")
    public Map<String,Boolean> status() { return Map.of("connected", !accessToken().isBlank()); }

    @PostMapping("/connect")
    public synchronized Map<String,String> connect(@RequestBody Map<String,String> request) throws NoSuchAlgorithmException {
        String origin = request.get("origin");
        if (!Set.of("http://127.0.0.1:5173","http://127.0.0.1:18080").contains(origin))
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST,"Use the local JARVIS address.");
        if (clientId.isBlank()) throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE,"Configure Gmail desktop OAuth first.");
        byte[] bytes = new byte[32];
        new SecureRandom().nextBytes(bytes);
        var encoder = Base64.getUrlEncoder().withoutPadding();
        String verifier = encoder.encodeToString(bytes);
        String challenge = encoder.encodeToString(MessageDigest.getInstance("SHA-256").digest(verifier.getBytes(StandardCharsets.US_ASCII)));
        pending = new Pending(UUID.randomUUID().toString(),verifier,origin+"/",Instant.now().plusSeconds(180));
        return Map.of("url",UriComponentsBuilder.fromUriString("https://accounts.google.com/o/oauth2/v2/auth")
            .queryParam("client_id",clientId).queryParam("redirect_uri",pending.redirect).queryParam("response_type","code")
            .queryParam("scope","https://www.googleapis.com/auth/gmail.send").queryParam("state",pending.state)
            .queryParam("code_challenge",challenge).queryParam("code_challenge_method","S256").build().encode().toUriString());
    }

    @PostMapping("/callback")
    public synchronized Mono<Void> callback(@RequestBody Callback callback) {
        var flow = pending;
        if (flow == null || !flow.state.equals(callback.state) || flow.expires.isBefore(Instant.now()) || callback.code == null)
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST,"Gmail connection expired.");
        pending = null;
        var form = BodyInserters.fromFormData("client_id",clientId).with("client_secret",secret)
            .with("redirect_uri",flow.redirect).with("grant_type","authorization_code")
            .with("code_verifier",flow.verifier).with("code",callback.code);
        return tokenClient.post().uri("/token")
            .body(form).retrieve().bodyToMono(com.fasterxml.jackson.databind.JsonNode.class)
            .timeout(Duration.ofSeconds(15)).filter(json -> json.hasNonNull("access_token"))
            .switchIfEmpty(Mono.error(new IllegalStateException()))
            .doOnNext(json -> {
                expiry = Instant.now().plusSeconds(json.path("expires_in").asLong(3600)-30);
                token = json.get("access_token").asText();
            }).then();
    }
}
