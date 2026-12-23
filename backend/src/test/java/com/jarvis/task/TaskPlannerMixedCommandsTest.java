package com.jarvis.task;

import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

class TaskPlannerMixedCommandsTest {
    private final TaskPlanner planner = new TaskPlanner();

    @Test void recognizesTamilAndPhoneticAppWordOrders() {
        for (String command : new String[] { "browser open pannu", "notepad ah thira", "calculator thirakka", "thira browser" }) {
            assertEquals(new TaskPlanner.Action("app.open", command.contains("calculator") ? "calculator" : command.contains("notepad") ? "notepad" : "browser"),
                planner.plan(command).getFirst(), command);
        }
    }

    @Test void recognizesCodeSwitchedSearchAndPreservesQueryPunctuation() {
        assertEquals(new TaskPlanner.Action("web.search", "weather in Chennai?"), planner.plan("google la search pannu weather in Chennai?").getFirst());
        assertEquals(new TaskPlanner.Action("web.search", "தமிழ் poems!"), planner.plan("search pannunga தமிழ் poems!").getFirst());
        assertEquals(new TaskPlanner.Action("web.search", "Tamil poems"), planner.plan("இணையத்தில் தேடுங்கள் Tamil poems").getFirst());
    }

    @Test void keepsNotePayloadOpaqueAndBlocksMixedTradingRequests() {
        assertEquals(new TaskPlanner.Action("note.create", "Buy milk, then call Amma!"), planner.plan("குறிப்பு எழுது: Buy milk, then call Amma!").getFirst());
        assertEquals("blocked", planner.plan("browser open pannu then buy 10 shares").getFirst().tool());
    }
}
