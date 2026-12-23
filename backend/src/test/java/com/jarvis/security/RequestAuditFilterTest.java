package com.jarvis.security;

import static org.junit.jupiter.api.Assertions.*;

import org.junit.jupiter.api.Test;
import org.springframework.mock.http.server.reactive.MockServerHttpRequest;
import org.springframework.mock.web.server.MockServerWebExchange;
import reactor.core.publisher.Mono;

class RequestAuditFilterTest {
    @Test
    void assignsRequestIdWithoutTrustingCallerValue() {
        var request = MockServerHttpRequest.get("/api/v1/tasks/run?secret=private")
                .header("X-Request-ID", "attacker-chosen").build();
        var exchange = MockServerWebExchange.from(request);
        var filter = new RequestAuditFilter();

        filter.filter(exchange, ignored -> Mono.empty()).block();

        String id = exchange.getResponse().getHeaders().getFirst("X-Request-ID");
        assertNotNull(id);
        assertNotEquals("attacker-chosen", id);
        assertEquals(id, exchange.getAttribute(RequestAuditFilter.REQUEST_ID));
    }
}
