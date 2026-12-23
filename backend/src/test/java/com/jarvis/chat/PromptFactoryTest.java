package com.jarvis.chat;

import com.jarvis.ai.SegmentRouter;
import com.jarvis.config.JarvisProperties;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.net.URI;
import java.time.Duration;
import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;

class PromptFactoryTest {

    private PromptFactory factory;
    private JarvisProperties settings;

    @BeforeEach
    void setUp() {
        settings = new JarvisProperties("", URI.create("http://127.0.0.1:11434"),
                "jarvis-general:latest", 8192, 2048, 1,
                Duration.ofSeconds(1), Duration.ofSeconds(5), Duration.ofSeconds(1), "30s");
        factory = new PromptFactory(settings);
    }

    @Test
    void detectsTamilScriptAndSpokenSlangDirective() {
        assertThat(PromptFactory.isTamil("வணக்கம் ஜார்விஸ், எப்படி இருக்கீங்க?")).isTrue();
        assertThat(PromptFactory.isTamil("இன்றைய தங்கம் விலை என்ன?")).isTrue();

        String directive = PromptFactory.detectLanguageDirective("வணக்கம் பாஸ்!");
        assertThat(directive).contains("TAMIL FLUENT SPOKEN SLANG MODE");
        assertThat(directive).contains("சொல்லுங்க பாஸ்");
        assertThat(directive).contains("STRICT ZERO HALLUCINATION DIRECTIVE");
    }

    @Test
    void detectsTanglishPatterns() {
        assertThat(PromptFactory.isTamil("vanakkam")).isTrue();
        assertThat(PromptFactory.isTamil("epdi iruk")).isTrue();
        assertThat(PromptFactory.isTamil("nandri")).isTrue();
    }

    @Test
    void doesNotFalselyDetectEnglishAsTamil() {
        assertThat(PromptFactory.isTamil("What is the weather today?")).isFalse();
        assertThat(PromptFactory.isTamil("Explain how to write Python code")).isFalse();
    }

    @Test
    void buildsPromptWithZeroHallucinationAndCodeSegment() {
        var request = new ChatRequest("Write a quicksort algorithm in Java", List.of());
        var route = new SegmentRouter.RouteDecision(
                SegmentRouter.Segment.CODE,
                "jarvis-coder:latest",
                0.2,
                "Code segment route"
        );

        var prompt = factory.build(request, "", List.of(), route);
        String promptText = prompt.getInstructions().get(0).getText();

        assertThat(promptText).contains("ZERO HALLUCINATION");
        assertThat(promptText).contains("jarvis-coder");
        assertThat(prompt.getOptions().getModel()).isEqualTo("jarvis-coder:latest");
    }

    @Test
    void buildsPromptWithGeneralSegment() {
        var request = new ChatRequest("Who was Nikola Tesla?", List.of());
        var route = new SegmentRouter.RouteDecision(
                SegmentRouter.Segment.GENERAL,
                "jarvis-general:latest",
                0.7,
                "General segment route"
        );

        var prompt = factory.build(request, "", List.of(), route);
        String promptText = prompt.getInstructions().get(0).getText();

        assertThat(promptText).contains("jarvis-general");
        assertThat(promptText).contains("FACTUAL RIGOR & ZERO HALLUCINATION");
        assertThat(prompt.getOptions().getModel()).isEqualTo("jarvis-general:latest");
    }

    @Test
    void buildsPromptWithTamilSpokenSlangDirectiveWhenTamilInput() {
        var request = new ChatRequest("இன்னைக்கு என்ன பிளான் பாஸ்?", List.of());
        var route = new SegmentRouter.RouteDecision(
                SegmentRouter.Segment.GENERAL,
                "jarvis-general:latest",
                0.7,
                "General segment route"
        );

        var prompt = factory.build(request, "", List.of(), route);
        String promptText = prompt.getInstructions().get(0).getText();

        assertThat(promptText).contains("TAMIL FLUENT SPOKEN SLANG MODE");
        assertThat(promptText).contains("பாஸ்");
    }
}
