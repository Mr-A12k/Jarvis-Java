import MailReview from "@/features/mail/MailReview";
import { useEffect, useRef, useState } from "react";
import type React from "react";
import type { Diagnostics, Health } from "@/api";
import ChatMessage from "@/components/chat/ChatMessage";
import type { Message } from "@/components/chat/ChatMessage";
import PromptComposer from "@/components/chat/PromptComposer";
import ModelInspector from "@/components/chat/ModelInspector";
import ConversationWelcome from "@/components/chat/ConversationWelcome";

interface ChatWorkspaceProps {
  token: string;
  messages: Message[];
  draft: string;
  onDraftChange: (text: string) => void;
  onSubmit: (e: React.FormEvent) => void;
  onStop: () => void;
  onAsk: (text: string, onDelta?: (delta: string) => void) => Promise<string>;
  busy: boolean;
  voiceBusy: boolean;
  onVoiceBusyChange: (busy: boolean) => void;
  webSearch: boolean;
  onWebSearchChange: (enabled: boolean) => void;
  health: Health | null;
  ready: boolean;
  onRefreshHealth: () => void;
  diagnostics: Diagnostics | null;
  hudOpen: boolean;
  onHudOpenChange: (open: boolean) => void;
  onOpenSettings: () => void;
  onNavigate?: (view: any) => void;
  starters: string[];
  bottomRef: React.RefObject<HTMLDivElement | null>;
  textareaRef: React.RefObject<HTMLTextAreaElement | null>;
  attachedImage?: string | null;
  onAttachedImageChange?: (image: string | null) => void;
}

export default function ChatWorkspace({
  token,
  messages,
  draft,
  onDraftChange,
  onSubmit,
  onStop,
  onAsk,
  busy,
  voiceBusy,
  onVoiceBusyChange,
  webSearch,
  onWebSearchChange,
  health,
  ready,
  onRefreshHealth,
  diagnostics,
  hudOpen,
  onHudOpenChange,
  onOpenSettings,
  onNavigate,
  starters,
  bottomRef,
  textareaRef,
  attachedImage,
  onAttachedImageChange,
}: ChatWorkspaceProps) {
  const messagesContainerRef = useRef<HTMLDivElement>(null);
  const isNearBottomRef = useRef(true);
  const scrollRafRef = useRef<number | null>(null);
  const [showScrollBtn, setShowScrollBtn] = useState(false);

  const handleScroll = () => {
    const el = messagesContainerRef.current;
    if (!el) return;
    const distanceToBottom = el.scrollHeight - el.scrollTop - el.clientHeight;
    // Pinned to bottom if within 100px
    isNearBottomRef.current = distanceToBottom < 100;
    setShowScrollBtn(distanceToBottom >= 100);
  };

  const scrollToBottom = () => {
    const el = messagesContainerRef.current;
    if (el) {
      el.scrollTo({ top: el.scrollHeight, behavior: "smooth" });
    }
  };

  useEffect(() => {
    const el = messagesContainerRef.current;
    if (!el) return;

    if (isNearBottomRef.current) {
      if (scrollRafRef.current === null) {
        scrollRafRef.current = requestAnimationFrame(() => {
          scrollRafRef.current = null;
          if (messagesContainerRef.current) {
            messagesContainerRef.current.scrollTop = messagesContainerRef.current.scrollHeight;
          }
        });
      }
    }
  }, [messages]);

  useEffect(() => {
    return () => {
      if (scrollRafRef.current !== null) {
        cancelAnimationFrame(scrollRafRef.current);
      }
    };
  }, []);

  const [inspecting, setInspecting] = useState(false);
  return (
    <div className="chat-layout">
      <section className="chat-workspace" aria-label="Conversation" style={{ position: "relative" }}>
        <div
          ref={messagesContainerRef}
          onScroll={handleScroll}
          className="messages"
          aria-live="polite"
          aria-relevant="additions text"
        >
          {messages.length === 0 ? (
            <ConversationWelcome busy={busy} diagnostics={diagnostics} health={health} starters={starters}
              onSelectStarter={onDraftChange} onOpenHud={() => onHudOpenChange(true)} textareaRef={textareaRef} />
          ) : (
            messages.map((m, idx) => (
              <div key={m.id}>
              <ChatMessage
                message={m}
                isStreaming={busy && idx === messages.length - 1 && m.role === "assistant"}
              />
              {m.taskSteps?.at(-1)?.status === "review" && idx === messages.length - 1 &&
                <MailReview token={token} command={m.taskSteps.at(-1)!.detail} />}
              </div>
            ))
          )}
          <div ref={bottomRef} />
        </div>

        {/* Scroll-to-bottom FAB */}
        {showScrollBtn && (
          <button
            type="button"
            className="scroll-to-bottom-btn"
            onClick={scrollToBottom}
            aria-label="Scroll to bottom"
          >
            ↓
          </button>
        )}

        <PromptComposer
          onInspector={() => setInspecting(value => !value)}
          token={token}
          draft={draft}
          onDraftChange={onDraftChange}
          onSubmit={onSubmit}
          onStop={onStop}
          onAsk={onAsk}
          busy={busy}
          voiceBusy={voiceBusy}
          onVoiceBusyChange={onVoiceBusyChange}
          webSearch={webSearch}
          onWebSearchChange={onWebSearchChange}
          health={health}
          ready={ready}
          onRefreshHealth={onRefreshHealth}
          diagnostics={diagnostics}
          hudOpen={hudOpen}
          onHudOpenChange={onHudOpenChange}
          onNavigate={onNavigate}
          textareaRef={textareaRef}
          attachedImage={attachedImage}
          onAttachedImageChange={onAttachedImageChange}
        />
      </section>

      {inspecting && <ModelInspector
        health={health}
        diagnostics={diagnostics}
        ready={ready}
        busy={busy}
        onRefresh={onRefreshHealth}
        onExpandHud={() => onHudOpenChange(true)}
        onOpenSettings={onOpenSettings}
        onNavigate={onNavigate}
        onSelectCommand={(cmd) => {
          onDraftChange(cmd + " ");
          textareaRef.current?.focus();
        }}
      />}
    </div>
  );
}
