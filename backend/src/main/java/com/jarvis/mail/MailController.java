package com.jarvis.mail;

import java.nio.charset.StandardCharsets;
import java.time.Instant;
import java.util.Base64;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;

import org.springframework.http.MediaType;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.reactive.function.client.WebClient;
import org.springframework.web.server.ResponseStatusException;
import org.springframework.http.HttpStatus;
import reactor.core.publisher.Mono;

@RestController @RequestMapping("/api/v1/mail")
public class MailController {
  private static final String GMAIL_API = "https://gmail.googleapis.com";
  private final GmailConnection connection;
  private final WebClient client;
  private final Map<String, Issued> drafts = new ConcurrentHashMap<>();
  private record Issued(String to, String subject, String body, Instant expires) {}
  public record Draft(String to, String subject, String body) {}
  public record Approval(String draftId, Instant expiresAt) {}
  public record Send(Draft draft, String draftId) {}
  public record Result(String status, String messageId) {}
  @org.springframework.beans.factory.annotation.Autowired
  public MailController(GmailConnection connection) { this(connection, WebClient.create(GMAIL_API)); }
  MailController(GmailConnection connection, WebClient client) { this.connection = connection; this.client = client; }

  @PostMapping("/approve") public synchronized Approval approve(@RequestBody Draft d) {
    validate(d);
    drafts.values().removeIf(item -> item.expires().isBefore(Instant.now()));
    if (drafts.size() >= 32) throw new ResponseStatusException(HttpStatus.TOO_MANY_REQUESTS,"Too many pending drafts.");
    String id = UUID.randomUUID().toString(); Instant exp = Instant.now().plusSeconds(300);
    drafts.put(id, new Issued(d.to(), d.subject(), d.body(), exp));
    return new Approval(id, exp);
  }
  @PostMapping("/send") public Mono<Result> send(@RequestBody Send request, @RequestHeader(value="X-Mail-Approval", required=false) String approval) {
    Draft d=request.draft(); validate(d);
    if (!"approved".equals(approval)) throw new ResponseStatusException(HttpStatus.FORBIDDEN,"Explicit approval is required.");
    String accessToken = connection.accessToken();
    if (accessToken.isBlank()) throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE,"Gmail OAuth is not configured.");
    if (request.draftId()==null) throw new ResponseStatusException(HttpStatus.BAD_REQUEST,"Missing approval.");
    Issued issued=drafts.remove(request.draftId());
    if (issued==null) throw new ResponseStatusException(HttpStatus.CONFLICT,"Draft approval is missing, expired, or already used.");
    if (issued.expires().isBefore(Instant.now())) throw new ResponseStatusException(HttpStatus.GONE,"Draft approval expired.");
    if (!issued.to().equals(d.to()) || !issued.subject().equals(d.subject()) || !issued.body().equals(d.body())) throw new ResponseStatusException(HttpStatus.CONFLICT,"Email changed after approval. Review it again.");
    String raw="To: "+d.to()+"\r\nSubject: =?UTF-8?B?"+Base64.getEncoder().encodeToString(d.subject().getBytes(StandardCharsets.UTF_8))+"?=\r\nMIME-Version: 1.0\r\nContent-Type: text/plain; charset=UTF-8\r\n\r\n"+d.body();
    String encoded=Base64.getUrlEncoder().withoutPadding().encodeToString(raw.getBytes(StandardCharsets.UTF_8));
    return client.post().uri("/gmail/v1/users/me/messages/send").headers(h->h.setBearerAuth(accessToken)).contentType(MediaType.APPLICATION_JSON).bodyValue(Map.of("raw",encoded)).retrieve().bodyToMono(Map.class).map(m->new Result("sent",String.valueOf(m.get("id")))).timeout(java.time.Duration.ofSeconds(20));
  }
  static void validate(Draft d) {
    if(d==null || d.to()==null || d.subject()==null || d.body()==null || d.to().isBlank() || d.subject().isBlank()) throw new ResponseStatusException(HttpStatus.BAD_REQUEST,"Recipient, subject, and body are required.");
    if (d.subject().chars().anyMatch(Character::isISOControl) || d.subject().length()>160 ||
        d.body().isBlank() || d.body().length()>32000 || d.to().length()>254 ||
        !d.to().matches("[a-zA-Z0-9._%+\\-]+@[a-zA-Z0-9.\\-]+\\.[a-zA-Z]{2,63}"))
      throw new ResponseStatusException(HttpStatus.BAD_REQUEST,"Check recipient, subject and message length.");
  }
}
