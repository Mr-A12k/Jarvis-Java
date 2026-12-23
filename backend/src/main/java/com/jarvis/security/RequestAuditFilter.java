package com.jarvis.security;

import java.util.UUID;
import java.util.Set;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.core.Ordered;
import org.springframework.core.annotation.Order;
import org.springframework.stereotype.Component;
import org.springframework.web.server.WebFilter;
import org.springframework.web.server.WebFilterChain;
import org.springframework.web.server.ServerWebExchange;
import reactor.core.publisher.Mono;

/** Logs request metadata only. Never log headers, query strings, or bodies. */
@Component
@Order(Ordered.HIGHEST_PRECEDENCE)
public final class RequestAuditFilter implements WebFilter {
    private static final Logger LOG = LoggerFactory.getLogger(RequestAuditFilter.class);
    public static final String REQUEST_ID = "jarvis.requestId";
    private static final Set<String> KNOWN_AREAS = Set.of("chat", "mail", "speech", "tasks", "web", "automation", "voice", "files", "health", "session", "realtime", "mcp", "database", "goal", "scheduler", "desktop", "vision", "media", "shopping", "smarthome", "biometrics", "coding", "knowledge", "diagnostics");

    @Override
    public Mono<Void> filter(ServerWebExchange exchange, WebFilterChain chain) {
        String requestId = UUID.randomUUID().toString();
        long started = System.nanoTime();
        exchange.getAttributes().put(REQUEST_ID, requestId);
        exchange.getResponse().getHeaders().set("X-Request-ID", requestId);
        return chain.filter(exchange).doFinally(signal -> {
            int status = exchange.getResponse().getStatusCode() == null ? (signal == reactor.core.publisher.SignalType.ON_COMPLETE ? 200 : 0) : exchange.getResponse().getStatusCode().value();
            String route = exchange.getRequest().getPath().value();
            // Route paths can contain user data; log only the first static API segment.
            String candidate = route.startsWith("/api/v1/") ? route.substring(8).split("/", 2)[0] : "web";
            String area = KNOWN_AREAS.contains(candidate) ? candidate : "other";
            LOG.info("request id={} method={} area={} status={} outcome={} durationMs={}", requestId,
                    exchange.getRequest().getMethod(), area, status, signal, (System.nanoTime() - started) / 1_000_000);
        });
    }
}
