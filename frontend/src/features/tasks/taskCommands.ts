import { apiHeaders, type TaskResult } from "@/api";

export const STARTER_COMMANDS = [
  "Open a browser and search for local AI tools",
  "Open text editor",
  "Draft an email about tomorrow's meeting",
  "Research today's market status with sources",
] as const;

export function resolveFollowUp(text: string, previous?: TaskResult["steps"]): string {
  const step = previous?.at(-1);
  if (step?.status !== "completed") return text;
  if (/^(?:search again|refresh that|refresh it)$/i.test(text.trim())) {
    if (step.tool === "web.search") return "search for " + step.detail;
    if (step.tool === "market.research") return step.detail;
  }
  return text;
}

export async function executeLocalTask(text: string, token: string, signal: AbortSignal,
  update: (result: TaskResult) => void): Promise<boolean> {
  if (text.length > 4000) return false;
  const response = await fetch("/api/v1/tasks/stream", {
    method: "POST", signal, headers: { ...apiHeaders(token), "Content-Type": "application/json" },
    body: JSON.stringify({ text }),
  });
  if (!response.ok || !response.body) throw new Error("Task service unavailable. Check the backend.");
  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
  let buffer = "";
  const steps: TaskResult["steps"] = [];
  try {
    while (true) {
      const { value, done } = await reader.read();
      buffer += value ?? "";
      const lines = buffer.split("\n");
      buffer = lines.pop()!;
      for (const line of lines) {
        if (!line.trim()) continue;
        const result: TaskResult = JSON.parse(line);
        if (!result.steps.length && result.status === "unsupported") return false;
        if (steps.at(-1)?.status === "running") steps.pop();
        steps.push(...result.steps);
        update({ ...result, steps: [...steps] });
      }
      if (done) break;
    }
    if (buffer.trim() || !steps.length || steps.at(-1)?.status === "running")
      throw new Error("Task interrupted before completion.");
    return true;
  } finally {
    await reader.cancel().catch(() => {});
    reader.releaseLock();
  }
}
