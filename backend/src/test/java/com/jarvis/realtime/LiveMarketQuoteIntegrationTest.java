package com.jarvis.realtime;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.jarvis.web.WebSearch;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfEnvironmentVariable;

import java.time.Clock;
import java.time.Instant;

import static org.assertj.core.api.Assertions.assertThat;

/** Opt-in smoke checks against Yahoo Finance's public chart endpoint. Research only; never places trades. */
@EnabledIfEnvironmentVariable(named = "JARVIS_LIVE_MARKET_TESTS", matches = "(?i:true|1|yes)")
class LiveMarketQuoteIntegrationTest {
    private final RealtimeFactService service = new RealtimeFactService(
            new WebSearch(), new ObjectMapper(), Clock.systemUTC());

    @Test
    void retrievesTimestampedIndianIndexQuotes() {
        assertQuote("^NSEI", "INR");
        assertQuote("^BSESN", "INR");
    }

    @Test
    void retrievesTimestampedUsIndexQuotes() {
        assertQuote("^GSPC", "USD");
        assertQuote("^IXIC", "USD");
    }

    private void assertQuote(String symbol, String expectedCurrency) {
        var quote = service.fetchQuote(symbol);
        assertThat(quote).as("Yahoo quote for %s", symbol).isNotNull();
        assertThat(quote.symbol()).isEqualTo(symbol);
        assertThat(quote.price()).isPositive().isFinite();
        assertThat(quote.prevClose()).isPositive().isFinite();
        assertThat(quote.currency()).isEqualTo(expectedCurrency);
        assertThat(quote.quoteTimeEpochSeconds()).as("exchange quote timestamp").isPositive();
        assertThat(quote.retrievedAt()).isNotNull();
        assertThat(quote.retrievedAt()).isBeforeOrEqualTo(Instant.now(Clock.systemUTC()).plusSeconds(5));
        assertThat(Instant.ofEpochSecond(quote.quoteTimeEpochSeconds()))
                .as("exchange timestamp must not be after retrieval")
                .isBeforeOrEqualTo(quote.retrievedAt());
        assertThat(quote.sourceUrl()).startsWith("https://finance.yahoo.com/quote/");
    }
}
