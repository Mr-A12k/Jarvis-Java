package com.jarvis.mail;

import static org.junit.jupiter.api.Assertions.*;
import org.junit.jupiter.api.Test;
import org.springframework.web.server.ResponseStatusException;

class MailControllerTest {
  @Test void rejectsHeaderInjection() {
    var ex=assertThrows(ResponseStatusException.class,()->MailController.validate(new MailController.Draft("a@b.com", "Hi\r\nBcc: x@y.com", "body")));
    assertEquals(400,ex.getStatusCode().value());
  }
  @Test void requiresValidRecipient() {
    assertThrows(ResponseStatusException.class,()->MailController.validate(new MailController.Draft("not-an-email", "Hi", "body")));
  }
  @Test void acceptsAValidDraft() { assertDoesNotThrow(()->MailController.validate(new MailController.Draft("a@example.com", "Hello", "Body\ntext"))); }

  @Test void approvalCannotBeChangedOrReplayed() {
    var connection = new GmailConnection() {
      @Override String accessToken() { return "test"; }
    };
    var controller = new MailController(connection);
    var original = new MailController.Draft("a@example.com","Subject","Message");
    var changed = new MailController.Draft("b@example.com","Subject","Message");
    var id = controller.approve(original).draftId();
    assertThrows(ResponseStatusException.class, () -> controller.send(new MailController.Send(changed,id),"approved"));
    assertThrows(ResponseStatusException.class, () -> controller.send(new MailController.Send(original,id),"approved"));
    var fresh = new MailController.Send(original,controller.approve(original).draftId());
    assertThrows(ResponseStatusException.class, () -> controller.send(fresh,null));
    controller.send(fresh,"approved"); // no subscription, no network
    assertThrows(ResponseStatusException.class, () -> controller.send(fresh,"approved"));
  }
}
