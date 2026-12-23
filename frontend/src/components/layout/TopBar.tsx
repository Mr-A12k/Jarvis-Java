import { memo } from "react";
import { History, Menu, Sparkles, Radio } from "lucide-react";
import type { ActiveView } from "@/types/navigation";

interface TopBarProps {
  activeView: ActiveView;
  connected: boolean;
  ready: boolean;
  busy: boolean;
  voiceBusy: boolean;
  wakeWordActive?: boolean;
  onToggleWakeWord?: () => void;
  mobileNav: boolean;
  onToggleMobileNav: () => void;
  onOpenHud: () => void;
  onOpenSavedChats: () => void;
  modelName?: string;
}

const VIEW_TITLES: Record<ActiveView, string> = {
  assistant: "JARVIS",
  voice: "Voice & Personas",
  database_memory: "Memories",
  files: "Files",
  shopping: "Shopping",
  automation: "Automation",
  scheduler: "Scheduler",
  settings: "Settings",
  saved_chats: "History",
  biometrics: "Biometrics",
  goals: "Goal Planner",
  desktop: "Desktop",
  smarthome: "Smart Home",
  coding: "Coding Studio",
  graph: "Knowledge Graph",
  media_studio: "Media Studio",
};

const TopBar = memo(function TopBar({
  activeView,
  connected,
  ready,
  busy,
  voiceBusy,
  wakeWordActive = false,
  onToggleWakeWord,
  mobileNav,
  onToggleMobileNav,
  onOpenHud,
  onOpenSavedChats,
  modelName = "",
}: TopBarProps) {
  const currentTitle = VIEW_TITLES[activeView] ?? "Assistant";

  return (
    <header className="topbar">
      {/* ── Left: mobile menu + title ── */}
      <div className="topbar-left">
        <button
          className="icon-button mobile-menu"
          aria-label="Toggle navigation"
          aria-expanded={mobileNav}
          onClick={onToggleMobileNav}
        >
          <Menu size={18} />
        </button>

        {/* JARVIS brand mark shown on mobile only */}
        <span className="topbar-brand-mobile" aria-hidden="true">J</span>

        <h1 className="topbar-title">{currentTitle}</h1>
      </div>

      {/* ── Right: actions + status ── */}
      <div className="topbar-actions">
        {/* Wake-word toggle */}
        {connected && onToggleWakeWord && (
          <button
            className={`text-button wake-word-topbar-btn ${wakeWordActive ? "wake-active" : ""}`}
            onClick={onToggleWakeWord}
            title={
              wakeWordActive
                ? "Hands-Free Wake Word is ACTIVE ('Hey Jarvis') — Click to disable"
                : "Enable Hands-Free Wake Word ('Hey Jarvis')"
            }
          >
            <Radio size={14} className={wakeWordActive ? "wake-pulse-icon" : ""} />
            <span>{wakeWordActive ? "Wake-Word: ACTIVE" : "Wake-Word: OFF"}</span>
          </button>
        )}

        {/* Iron Man HUD */}
        {connected && (
          <button
            className="text-button iron-man-btn"
            onClick={onOpenHud}
            title="Open Iron Man J.A.R.V.I.S. 3D Holographic HUD"
          >
            <Sparkles size={14} />
            <span>HUD</span>
          </button>
        )}

        {/* Saved chats / History */}
        {connected && (
          <button
            className="text-button"
            onClick={onOpenSavedChats}
            disabled={busy || voiceBusy}
            title="Chat History"
          >
            <History size={14} />
            <span>History</span>
          </button>
        )}

        {/* Model pill / connection status */}
        {connected && ready && modelName ? (
          <span className="topbar-model-pill">
            <span className="status-dot ready" />
            {modelName}
          </span>
        ) : (
          <div className="connection-label">
            <span className={`status-dot ${ready ? "ready" : ""}`} />
            {connected
              ? ready
                ? "Model ready"
                : "Model unavailable"
              : "Not connected"}
          </div>
        )}
      </div>
    </header>
  );
});

export default TopBar;
