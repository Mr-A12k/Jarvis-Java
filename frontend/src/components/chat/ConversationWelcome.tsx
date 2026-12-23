import type { RefObject } from "react";
import type { Diagnostics, Health } from "@/api";
type Props = {
  busy: boolean;
  diagnostics: Diagnostics | null;
  health: Health | null;
  starters: readonly string[];
  onSelectStarter: (command: string) => void;
  onOpenHud: () => void;
  textareaRef: RefObject<HTMLTextAreaElement | null>;
};

export default function ConversationWelcome(_props: Props) {
  return <div className="empty-chat"><h1>What can I help with?</h1></div>;
}
