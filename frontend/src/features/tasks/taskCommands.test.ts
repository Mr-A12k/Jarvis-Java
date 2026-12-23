import { afterEach, describe, expect, it, vi } from "vitest";
import { executeLocalTask, resolveFollowUp } from "./taskCommands";
import type { TaskResult } from "@/api";

const result = (status: TaskResult["status"], steps: TaskResult["steps"]): TaskResult => ({
  status, steps, message: status, sources: [], checkedAt: "now",
});
const stream = (text: string, splitAt?: number) => {
  const bytes = new TextEncoder().encode(text);
  const chunks = splitAt === undefined ? [bytes] : [bytes.slice(0, splitAt), bytes.slice(splitAt)];
  return new Response(new ReadableStream<Uint8Array>({
    start(controller) { chunks.forEach((chunk) => controller.enqueue(chunk)); controller.close(); },
  }));
};
afterEach(() => vi.unstubAllGlobals());

describe("task commands", () => {
  it("parses NDJSON frames split across chunks and replaces running step status", async () => {
    const running = result("running", [{ tool: "web.search", status: "running", detail: "cats" }]);
    const done = result("completed", [{ tool: "web.search", status: "completed", detail: "cats" }]);
    const payload = `${JSON.stringify(running)}\n${JSON.stringify(done)}\n`;
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(stream(payload, payload.indexOf("\n") + 8)));
    const updates: TaskResult[] = [];
    await expect(executeLocalTask("search cats", "t", new AbortController().signal, (v) => updates.push(v))).resolves.toBe(true);
    expect(updates.map((u) => u.status)).toEqual(["running", "completed"]);
    expect(updates[1].steps).toEqual(done.steps);
  });

  it("propagates stream errors without falling back", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response(null, { status: 503 })));
    await expect(executeLocalTask("do it", "t", new AbortController().signal, vi.fn())).rejects.toThrow("Task service unavailable");
  });

  it("resolves repeat-search follow-ups from the completed step", () => {
    expect(resolveFollowUp("search again", [{ tool: "web.search", status: "completed", detail: "local AI tools" }])).toBe("search for local AI tools");
    expect(resolveFollowUp("refresh that", [{ tool: "market.research", status: "completed", detail: "market status" }])).toBe("market status");
    expect(resolveFollowUp("search again", [{ tool: "web.search", status: "running", detail: "q" }])).toBe("search again");
  });

  it("passes cancellation signal to fetch and propagates abort", async () => {
    const controller = new AbortController();
    const aborted = new DOMException("Aborted", "AbortError");
    const fetchMock = vi.fn().mockRejectedValue(aborted);
    vi.stubGlobal("fetch", fetchMock);
    await expect(executeLocalTask("do it", "t", controller.signal, vi.fn())).rejects.toBe(aborted);
    expect(fetchMock.mock.calls[0][1].signal).toBe(controller.signal);
  });
});
