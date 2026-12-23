package com.jarvis.config;

import com.jarvis.ai.OllamaProvider;
import com.jarvis.chat.*;
import com.jarvis.web.*;
import java.net.URI;
import java.time.Duration;
import java.util.List;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfEnvironmentVariable;
import static org.assertj.core.api.Assertions.*;

/** Opt-in live inference, with fixed retrieval results for reproducibility. No public requests. */
@EnabledIfEnvironmentVariable(named = "JARVIS_TEST_LOCAL_RESEARCH", matches = "true")
class LocalResearchIntegrationTest {
    @Test void answerUsingLocalModelWithDistractors() {
        int port = Integer.parseInt(System.getenv().getOrDefault("JARVIS_TEST_OLLAMA_PORT", "11449"));
        var p = new JarvisProperties("", URI.create("http://127.0.0.1:" + port), "qwen3:1.7b",
                2048, 256, 1, Duration.ofSeconds(4), Duration.ofSeconds(90), Duration.ofSeconds(5), "2m");
        var config = new ModelConfiguration();
        var model = new OllamaProvider(config.chatModel(p), config.ollamaWebClient(p), p);
        assertThat(model.health().block().status()).isEqualTo("ready");
        var chat = new ChatService(model, new PromptFactory(p), p);
        var corpus = List.of(
                new WebSearch.Source(1,"Geography of Australia","https://example.org/a","Canberra is the capital of Australia."),
                new WebSearch.Source(2,"Geography of Canada","https://example.org/b","Ottawa is the capital of Canada."),
                new WebSearch.Source(3,"Apollo 11 Moon landing","https://example.org/c","Apollo 11 landed on the Moon on July 20, 1969."),
                new WebSearch.Source(4,"Hamlet","https://example.org/d","William Shakespeare wrote Hamlet."),
                new WebSearch.Source(5,"Planetary science","https://example.org/e","Mars has two moons, Phobos and Deimos."));
        var questions = List.of("What is the capital of Canada?", "When did Apollo 11 land on the Moon?",
                "Who wrote Hamlet?", "How many moons does Mars have?");
        var expected = List.of("Ottawa", "1969", "Shakespeare", "two");
        for (int i = 0; i < questions.size(); i++) {
            var q = questions.get(i);
            var selected = new LocalWebDecision(chat).select(q, corpus).block();
            var answer = GroundedResearch.answer(chat, q, selected).block();
            System.out.println(q + " => " + answer);
            assertThat(answer).containsIgnoringCase(expected.get(i)).doesNotContain("Canberra");
        }
    }
}
