import { useState, useEffect, memo } from "react";
import type React from "react";
import { ArrowUp, Globe, Mic, Plus, AudioLines, Square, Flame, Monitor } from "lucide-react";
import type { Diagnostics, Health } from "@/api";
import { playJarvisSound } from "@/utils/audioEffects";
import { fileToBase64 } from "@/utils/screenCapture";
import ScreenCaptureBar from "./ScreenCaptureBar";
import ScreenCaptureModal from "@/components/modals/ScreenCaptureModal";
import { useDictation } from "@/features/speech/useDictation";
import { TranscriptReview } from "@/features/speech/TranscriptReview";
import { corrections, type Utterance } from "@/features/speech/corrections";

interface PromptComposerProps {
  onInspector: () => void;
  token: string;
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
  onNavigate?: (view: any) => void;
  textareaRef: React.RefObject<HTMLTextAreaElement | null>;
  attachedImage?: string | null;
  onAttachedImageChange?: (image: string | null) => void;
}

const PromptComposer = memo(function PromptComposer({
  onInspector,
  token,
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
  onNavigate,
  textareaRef,
  attachedImage,
  onAttachedImageChange,
}: PromptComposerProps) {
  const [warMode, setWarMode] = useState<boolean>(() => {
    try {
      return localStorage.getItem("jarvis_war_mode") === "true";
    } catch {
      return false;
    }
  });
  const [screenModalOpen, setScreenModalOpen] = useState(false);

  const [utterance, setUtterance] = useState<Utterance | null>(null);
  const [storageNotice, setStorageNotice] = useState("");
  const { language, chooseLanguage, phase, speechError, handleDictation } = useDictation(token, (text, detected) => {
    setUtterance(!draft.trim() && text.length <= 200 ? { heard: text, language: detected } : null);
    setStorageNotice("");
    onDraftChange([draft.trim(), text].filter(Boolean).join(" "));
    textareaRef.current?.focus();
  });
  const dictating = phase === "recording";
  const transcribing = phase === "requesting" || phase === "transcribing";

  // Auto-resize textarea as user types
  useEffect(() => {
    const textarea = textareaRef.current;
    if (!textarea) return;
    textarea.style.height = "auto";
    textarea.style.height = textarea.scrollHeight + "px";
  }, [draft]);

  useEffect(() => {
    const handleWarToggle = (e: any) => {
      const next = e.detail !== undefined ? e.detail : localStorage.getItem("jarvis_war_mode") === "true";
      setWarMode(next);
    };
    window.addEventListener("jarvis_war_mode_toggled", handleWarToggle);
    return () => window.removeEventListener("jarvis_war_mode_toggled", handleWarToggle);
  }, []);

  const handleWarToggle = () => {
    const next = !warMode;
    setWarMode(next);
    try {
      localStorage.setItem("jarvis_war_mode", String(next));
      window.dispatchEvent(new CustomEvent("jarvis_war_mode_toggled", { detail: next }));
    } catch {}
    if (next) {
      playJarvisSound("war_alert");
    } else {
      playJarvisSound("standby");
    }
  };

  const handleVoiceToggle = () => {
    if (voiceBusy) {
      window.dispatchEvent(new CustomEvent("jarvis_stop_voice"));
      onVoiceBusyChange(false);
    } else {
      window.dispatchEvent(new CustomEvent("jarvis_talk"));
    }
  };

  const handlePaste = async (e: React.ClipboardEvent) => {
    const items = e.clipboardData?.items;
    if (!items) return;
    for (let i = 0; i < items.length; i++) {
      if (items[i].type.indexOf("image") !== -1) {
        const file = items[i].getAsFile();
        if (file) {
          e.preventDefault();
          try {
            const dataUrl = await fileToBase64(file);
            onAttachedImageChange?.(dataUrl);
            if (!draft.trim()) {
              onDraftChange("Look at my screen and help me debug");
            }
            playJarvisSound("action");
          } catch {}
          break;
        }
      }
    }
  };

  // Drag & drop image support
  const handleDrop = async (e: React.DragEvent) => {
    e.preventDefault();
    const files = e.dataTransfer?.files;
    if (!files || files.length === 0) return;
    for (let i = 0; i < files.length; i++) {
      if (files[i].type.startsWith("image/")) {
        try {
          const dataUrl = await fileToBase64(files[i]);
          onAttachedImageChange?.(dataUrl);
          if (!draft.trim()) {
            onDraftChange("Look at my screen and help me debug");
          }
          playJarvisSound("action");
        } catch {}
        break;
      }
    }
  };

  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault();
  };

  const handleSubmitWrapper = (e: React.FormEvent) => {
    setUtterance(null);
    setStorageNotice("");
    onSubmit(e);
    // Reset textarea height after submit
    if (textareaRef.current) {
      textareaRef.current.style.height = "auto";
    }
  };

  const handleOpenSettings = () => {
    window.dispatchEvent(new CustomEvent("jarvis_open_settings"));
  };

  return (
    <div
      className="composer-area"
      onPaste={handlePaste}
      onDrop={handleDrop}
      onDragOver={handleDragOver}
    >
      {speechError && <p role="alert">{speechError}</p>}
      {storageNotice && <p role="status">{storageNotice}</p>}
      {utterance && <TranscriptReview key={utterance.heard} input={utterance} draft={draft}
        onChange={onDraftChange} onDismiss={() => setUtterance(null)} />}
      {health && !ready && (
        <div className="runtime-warning">
          {health.detail}{" "}
          <button onClick={onRefreshHealth}>Check again</button>
        </div>
      )}

      <form className={`composer ${draft.trim() || attachedImage ? "has-input" : ""} ${warMode || webSearch ? "tools-on" : ""}`} onSubmit={handleSubmitWrapper}>
        {attachedImage && onAttachedImageChange && (
          <ScreenCaptureBar
            imageDataUrl={attachedImage}
            onRemove={() => onAttachedImageChange(null)}
            onSelectPrompt={(p) => {
              onDraftChange(p);
              textareaRef.current?.focus();
            }}
          />
        )}

        <textarea
          ref={textareaRef}
          value={draft}
          onChange={(e) => onDraftChange(e.target.value)}
          placeholder={
            attachedImage
              ? "Ask JARVIS about your screen… (e.g. Look at my screen and help me debug)"
              : webSearch
              ? "Ask JARVIS anything… (Web search enabled)"
              : "Ask anything"
          }
          rows={1}
          maxLength={webSearch ? 300 : 4000}
          aria-label="Message JARVIS"
          disabled={busy || voiceBusy}
          onKeyDown={(e) => {
            if (
              e.key === "Enter" &&
              !e.shiftKey &&
              !e.nativeEvent.isComposing
            ) {
              e.preventDefault();
              e.currentTarget.form?.requestSubmit();
            }
          }}
        />

        {/* Character counter */}
        {draft.length > 200 && (
          <span className="char-counter">{draft.length}/4000</span>
        )}

        <button type="button" className="chat-add" aria-label="Tools" popoverTarget="chat-tools">
          <Plus size={22} />
        </button>
        <div id="chat-tools" popover="auto" onClick={event => {
          if ((event.target as Element).closest("button")) event.currentTarget.hidePopover();
        }}>
          <button type="button" className="composer-tool-btn" onClick={handleOpenSettings}>Model · {health?.model || "Ollama"}</button>
            <button type="button" className="composer-tool-btn inspector-toggle" onClick={onInspector}>Toggle model details</button>
          <select aria-label="Dictation language" title="Dictation language" className="composer-tool-btn speech-language"
              value={language} disabled={phase !== "idle"}
              onChange={event => chooseLanguage(event.target.value as typeof language)}>
              <option value="auto">Auto</option>
              <option value="en">English</option>
              <option value="ta">தமிழ்</option>
            </select>
          <button type="button" className="composer-tool-btn" onClick={() => {
            try {
              corrections(localStorage).clear();
              setUtterance(null);
              setStorageNotice("Saved dictation corrections cleared.");
            } catch { setStorageNotice("Browser storage unavailable."); }
          }}>Clear saved dictation corrections</button>
            <button
              type="button"
              className={`composer-tool-btn screen-btn ${attachedImage ? "active" : ""}`}
              onClick={() => setScreenModalOpen(true)}
              disabled={busy}
              title={attachedImage ? "Screen capture attached. Click to change." : "Look at my screen and help me debug"}
            >
              <Monitor size={13} className={attachedImage ? "text-cyan-400" : ""} />
              <span>{attachedImage ? "Screen Attached" : "Look at Screen"}</span>
            </button>

            <button
              type="button"
              className={`composer-tool-btn ${webSearch ? "active" : ""}`}
              onClick={() => onWebSearchChange(!webSearch)}
              disabled={busy}
              title={webSearch ? "Web search enabled (Live Internet & Chromium)" : "Enable Web search"}
            >
              <Globe size={13} />
              <span>Web search</span>
            </button>

            <button
              type="button"
              className={`composer-tool-btn war-btn ${warMode ? "active" : ""}`}
              onClick={handleWarToggle}
              disabled={busy}
              title={warMode ? "War Mode Engaged (House Party Combat Protocol)" : "Engage War Mode"}
            >
              <Flame size={13} className={warMode ? "war-flame-active" : ""} />
              <span>{warMode ? "War Mode" : "War Mode"}</span>
            </button>

        </div>
        <div className="chat-controls">
            <button
              type="button"
              className={`composer-tool-btn mic-btn ${dictating ? "recording" : ""}`}
              onClick={handleDictation}
              disabled={!dictating && !transcribing && (busy || voiceBusy)}
              title={dictating ? "Stop recording" : transcribing ? "Cancel transcription" : "Dictate locally in English or Tamil"}
            >
              {dictating || transcribing ? <Square size={13} fill="currentColor" /> : <Mic size={19} />}
              <span>{dictating ? "Stop dictation" : transcribing ? "Cancel" : "Dictate"}</span>
            </button>

            <button
              type="button"
              className={`composer-tool-btn mic-btn ${voiceBusy ? "recording" : ""}`}
              onClick={handleVoiceToggle}
              disabled={busy && !voiceBusy}
              title={voiceBusy ? "Stop voice listening/speaking" : "Talk to JARVIS (Voice input)"}
            >
              {voiceBusy ? <Square size={13} fill="currentColor" /> : <AudioLines size={20} />}
              <span>{voiceBusy ? "Stop" : "Voice"}</span>
            </button>

            {busy ? (
              <button
                type="button"
                className="send-button"
                aria-label="Stop response"
                onClick={onStop}
              >
                <Square size={15} fill="currentColor" />
              </button>
            ) : draft.trim() || attachedImage ? (
              <button
                className="send-button"
                aria-label="Send message"
                disabled={(!draft.trim() && !attachedImage) || voiceBusy}
              >
                <ArrowUp size={19} />
              </button>
            ) : null}
        </div>
      </form>

      <div className="composer-caption">JARVIS can make mistakes. Check important info.</div>

      <ScreenCaptureModal
        token={token}
        isOpen={screenModalOpen}
        onClose={() => setScreenModalOpen(false)}
        onImageSelected={(dataUrl, defaultPrompt) => {
          onAttachedImageChange?.(dataUrl);
          if (defaultPrompt && !draft.trim()) {
            onDraftChange(defaultPrompt);
          }
          playJarvisSound("action");
        }}
      />
    </div>
  );
});

export default PromptComposer;
