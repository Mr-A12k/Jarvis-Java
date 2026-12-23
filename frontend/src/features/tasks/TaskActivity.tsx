import type { TaskResult } from "@/api";

export default function TaskActivity({ steps }: { steps: TaskResult["steps"] }) {
  if (steps.length === 0) return null;
  return (
    <ol className="task-steps" aria-label="Task actions">
      {steps.map((step, index) => (
        <li key={`${step.tool}-${index}`}>
          <span className="task-step-index">{String(index + 1).padStart(2, "0")}</span>
          <span>{step.tool.replaceAll(".", " ")}{step.tool !== "mail.review" && <> · {step.detail}</>}</span>
          <strong>{step.status}</strong>
        </li>
      ))}
    </ol>
  );
}
