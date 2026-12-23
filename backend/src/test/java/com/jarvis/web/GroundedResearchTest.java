package com.jarvis.web;

import com.jarvis.chat.*;
import com.jarvis.config.JarvisProperties;
import com.jarvis.knowledge.KnowledgeService;
import org.junit.jupiter.api.Test;
import java.util.List;
import reactor.core.publisher.*;
import static org.mockito.Mockito.*;
import static org.assertj.core.api.Assertions.*;

class GroundedResearchTest {
    private static WebSearch.Source source(int id, String title, String content) {
        return new WebSearch.Source(id, title, "https://example.org/" + id, content);
    }
    private final WebSearch.Source canada = source(1, "Canada", "Ottawa is the capital of Canada.");

    @Test void encyclopediaFallbackRespectsIntentAndProviderChoice() {
        assertThat(WebSearch.referenceQuestion("Who wrote Hamlet?")).isTrue();
        assertThat(WebSearch.referenceQuestion("Who won the election today?")).isFalse();
        var search = mock(WebSearch.class);
        var chat = mock(ChatService.class);
        when(search.getActiveProvider()).thenReturn(SearchProvider.AUTO);
        when(search.reference(anyString())).thenReturn(Mono.error(new IllegalStateException("timeout")));
        when(search.search(anyString())).thenReturn(Mono.just(List.of(canada)));
        when(chat.stream(any(), anyString())).thenReturn(Flux.just("1"));
        assertThat(GroundedResearch.retrieve(search,chat,"What is the capital of Canada?").block()).containsExactly(canada);
    }

    @Test void referenceResultsKeepProviderOrderAndDiscardUnrelatedTopics() {
        var search = mock(WebSearch.class);
        var chat = mock(ChatService.class);
        when(search.getActiveProvider()).thenReturn(SearchProvider.AUTO);
        when(search.reference(anyString())).thenReturn(Mono.just(List.of(canada,
                source(2,"Australia","Canberra is the capital of Australia."))));
        assertThat(GroundedResearch.retrieve(search,chat,"What is the capital of Canada?").block()).containsExactly(canada);
        verifyNoInteractions(chat);
        verify(search,never()).search(anyString());
    }

    @Test void distinguishEventDateFromDurationAndOtherDates() {
        var mission = source(2,"Voyager 9", "Voyager 9 (May 1–12, 2032) was a research flight. "
                + "It launched on May 1. The probe landed on May 7 at noon.");
        var sources = GroundedResearch.referencePassages("When did Voyager 9 land?", List.of(
                source(1, "Voyager", "The Voyager probe landed on May 3."), mission));
        assertThat(sources).hasSize(1);
        assertThat(sources.getFirst().snippet()).contains("May 7", "2032").doesNotContain("May 1");
        assertThat(GroundedResearch.supported("Voyager 9 landed on May 9 [1].",sources)).isFalse();
        assertThat(GroundedResearch.referencePassages("When did Voyager 9 land?", List.of(
                source(1, "Voyager 9", "Voyager 9 (May 1–12, 2032) landed successfully.")))).isEmpty();
    }

    @Test void findsPlotEvidenceByAliasWithoutTrustingIntro() {
        var page = source(1,"The Long Journey", "A film about a voyage.\n== Plot ==\nThe ship sails. Vale survives the storm. The crew returns home.\n== Cast ==\nActor as Mira Vale / Captain Blue:\n");
        var result = GroundedResearch.referencePassages("What happened to CaptainBlue in the Long Journey?", List.of(page));
        assertThat(result).hasSize(1);
        assertThat(result.getFirst().snippet()).contains("Mira Vale", "survives the storm");
    }

    @Test void blocksUnsupportedClaimsAndInventedLinks() {
        var sources = List.of(source(1, "Space", "Apollo 11 landed on the Moon in 1969."));
        assertThat(GroundedResearch.supported("Apollo 11 landed on the Moon in 1969 [1].", sources)).isTrue();
        for (var answer : List.of("Apollo 11 landed in 1970 [1].", "Apollo 11 landed in 1969 [7].",
                "Apollo 11 did not land on the Moon [1].", "Apollo 11 landed in 1969.",
                "Apollo 11 [1] https://example.org", "Apollo 11 [1]\nInvented extra details",
                "Apollo 11 landed on Mars in 1969 [1]."))
            assertThat(GroundedResearch.supported(answer, sources)).as(answer).isFalse();
    }

    @Test void ranksSpecificTermsAndDeduplicatesLinks() {
        var unrelated = source(2, "Australia", "Canberra is the capital of Australia.");
        assertThat(LocalWebDecision.rank("What is the capital of Canada?", List.of(unrelated,canada,canada)))
                .containsExactly(canada);
        assertThat(LocalWebDecision.rank("Java", List.of(source(1,"JavaScript","JavaScript guide")))).isEmpty();
        assertThat(LocalWebDecision.rank("election results 2020", List.of(source(1,"Election results", "Results for 2024")))).isEmpty();
        assertThat(LocalWebDecision.rank("Avengers Dooms Day review", List.of(source(1,"Streaming", "OTT releases this week")))).isEmpty();
    }

    @Test void noAnswerOnMissingEvidenceEvenWithOldCache() {
        var chat = mock(ChatService.class);
        var search = mock(WebSearch.class);
        var memory = mock(KnowledgeService.class);
        when(search.search(anyString())).thenReturn(Mono.just(List.of(canada)));
        var controller = new ChatController(chat, mock(JarvisProperties.class), null, null, memory, search);
        var reply = controller.complete(new ChatRequest("Who wrote Hamlet?", List.of())).block();
        assertThat(reply.text()).contains("No verified web search results");
        verifyNoInteractions(memory, chat);
    }

    @Test void wrongHistoryIsExcludedAcrossBothEndpoints() {
        var chat = mock(ChatService.class);
        var search = mock(WebSearch.class);
        var memory = mock(KnowledgeService.class);
        when(search.search(anyString())).thenReturn(Mono.just(List.of(canada)));
        when(chat.stream(any(), anyString())).thenAnswer(call -> {
            ChatRequest request = call.getArgument(0);
            assertThat(request.history()).isEmpty();
            assertThat(request.message()).doesNotContain("Toronto");
            return request.message().startsWith("Select") ? Flux.just("1") : Flux.just("Toronto [1]");
        });
        var turns = List.of(new ChatRequest.Turn(ChatRequest.Role.user,"What is the capital of Canada?"),
                new ChatRequest.Turn(ChatRequest.Role.assistant, "Toronto"));
        var controller = new ChatController(chat, mock(JarvisProperties.class), null, null, memory, search);
        var reply = controller.complete(new ChatRequest("Are you sure?", turns)).block();
        assertThat(reply.text()).contains("Ottawa").doesNotContain("Toronto");
        var stream = new WebController(search, chat, memory).stream(new WebController.Request("Are you sure?", turns))
                .collectList().block();
        assertThat(stream.get(1).data().text()).contains("Ottawa").doesNotContain("Toronto");
        verifyNoInteractions(memory);
    }
}
