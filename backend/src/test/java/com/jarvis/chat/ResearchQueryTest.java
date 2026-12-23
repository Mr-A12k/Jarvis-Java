package com.jarvis.chat;

import java.util.List;
import org.junit.jupiter.api.Test;
import static org.assertj.core.api.Assertions.*;

class ResearchQueryTest {
    private ResearchQuery ask(String message, String... history) {
        var turns = new java.util.ArrayList<ChatRequest.Turn>();
        for (String q : history) {
            turns.add(new ChatRequest.Turn(ChatRequest.Role.user, q));
            turns.add(new ChatRequest.Turn(ChatRequest.Role.assistant, "**Invented prior answer**"));
        }
        return ResearchQuery.resolve(new ChatRequest(message, turns), false);
    }

    @Test void followsUserOnlyAndRespectsTopicChanges() {
        assertThat(ask("who is the hero", "review the movie Arrival", "what is the story?").text())
                .contains("Arrival").doesNotContain("Invented");
        assertThat(ask("what is its population?", "what is the capital of Japan?").text()).contains("Japan");
        assertThat(ask("I meant Canada not Japan", "what is the capital of Japan?").text())
                .contains("capital of Canada").doesNotContain("Japan");
        assertThat(ask("What about Brazil?", "What is the capital of Japan?").text()).contains("capital of Brazil").doesNotContain("Japan");
        assertThat(ask("Who wrote Hamlet?", "what is the capital of Japan?").text()).isEqualTo("Who wrote Hamlet?");
        assertThat(ask("are you sure?", "Who invented the telephone?").text()).contains("telephone");
        assertThat(ask("what time is it?", "Explain gravity").specialized()).isTrue();
    }

    @Test void keepsLocalWorkAndPrivateContentOutOfSearch() {
        for (String q : List.of("What is my password?", "open calculator", "What is 8 * 9?",
                "write a story about Saturn", "what is your name", "summarize my emails", "Hi"))
            assertThat(ask(q).research()).as(q).isFalse();
        assertThat(ask("what is its name?", "my password is secret").text()).doesNotContain("secret");
    }

    @Test void followsSubjectIntoAnotherSetting() {
        assertThat(ask("in dooms day iron man is there??").research()).isTrue();
        assertThat(ask("he was dead in the end game right after the final snap??",
                "in dooms day iron man is there??").text()).contains("iron man", "end game").doesNotContain("dooms day");
        assertThat(ask("im talking about the endgame not the dooms day movie",
                "what happened to the ironman in the end game climax").text()).contains("endgame").doesNotContain("dooms day");
    }

    @Test void factsUseRetrievalAcrossSubjects() {
        for (String q : List.of("What is photosynthesis?", "Who wrote Hamlet?", "When did Apollo 11 land?",
                "How many moons does Mars have?", "Explain DNS", "What is the chemical symbol for gold?",
                "tell me your review about the avengers dooms day movie ??"))
            assertThat(ask(q).research()).as(q).isTrue();
    }
}
