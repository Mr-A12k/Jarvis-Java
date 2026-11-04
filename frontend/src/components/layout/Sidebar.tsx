import { memo } from "react";
import {
  Bookmark,
  CalendarClock,
  Clock,
  Code2,
  Database,
  Globe,
  History,
  Home,
  Laptop,
  LogOut,
  MessageSquare,
  Plus,
  ScanFace,
  Share2,
  ShieldAlert,
  ShieldCheck,
  ShoppingBag,
  SlidersHorizontal,
  Target,
  Volume2,
} from "lucide-react";
import type { ActiveView } from "@/types/navigation";

interface SidebarProps {
  activeView: ActiveView;
  onSelectView: (view: ActiveView) => void;
  onNewChat: () => void;
  connected: boolean;
  busy: boolean;
  voiceBusy: boolean;
  mobileNav: boolean;
  onOpenSavedChats: () => void;
  pendingChallengeCount?: number;
  onOpenApproval?: () => void;
  localSession: boolean;
  onDisconnect: () => void;
}

interface NavItemProps {
  view?: ActiveView;
  activeView?: ActiveView;
  onClick: () => void;
  icon: React.ReactNode;
  label: string;
  disabled?: boolean;
  title?: string;
  className?: string;
  style?: React.CSSProperties;
}

function NavItem({
  view,
  activeView,
  onClick,
  icon,
  label,
  disabled = false,
  title,
  className = "",
  style,
}: NavItemProps) {
  const isSelected = view !== undefined && activeView === view;
  return (
    <button
      className={`nav-item ${isSelected ? "selected" : ""} ${className}`}
      disabled={disabled}
      onClick={onClick}
      title={title ?? label}
      aria-current={isSelected ? "page" : undefined}
      style={style}
    >
      {icon}
      <span className="nav-label">{label}</span>
    </button>
  );
}

const Sidebar = memo(function Sidebar({
  activeView,
  onSelectView,
  onNewChat,
  connected,
  busy,
  voiceBusy,
  mobileNav,
  onOpenSavedChats,
  pendingChallengeCount = 0,
  onOpenApproval,
  localSession,
  onDisconnect,
}: SidebarProps) {
  const disabledActions = !connected || busy || voiceBusy;

  return (
    <aside
      className={`sidebar ${mobileNav ? "open" : ""}`}
      aria-label="Main navigation"
    >
      {/* ── Brand ── */}
      <a className="brand" href="/" aria-label="JARVIS home">
        <div className="brand-mark">J</div>
        <div className="brand-text-wrap">
          <span className="brand-text">JARVIS</span>
          <span className="brand-sub">Personal AI</span>
        </div>
      </a>

      {/* ── New Chat ── */}
      <button
        className="new-chat"
        disabled={disabledActions}
        onClick={onNewChat}
        title="Start a new conversation"
      >
        <Plus size={16} />
        <span>New chat</span>
      </button>

      {/* ── Chat History shortcut ── */}
      <button
        className="nav-item"
        disabled={disabledActions}
        onClick={onOpenSavedChats}
        title="Chat History"
      >
        <Clock size={16} />
        <span className="nav-label">Chat History</span>
      </button>

      {/* ── Section: (no caption) ── */}
      <nav className="nav-section" aria-label="Main">
        <NavItem
          view="assistant"
          activeView={activeView}
          onClick={() => onSelectView("assistant")}
          icon={<MessageSquare size={16} />}
          label="Assistant"
          title="Assistant"
        />
        <NavItem
          view="voice"
          activeView={activeView}
          onClick={() => onSelectView("voice")}
          icon={<Volume2 size={16} />}
          label="Voice & Personas"
          disabled={disabledActions}
          title="Voice & Personas"
        />
        <NavItem
          view="desktop"
          activeView={activeView}
          onClick={() => onSelectView("desktop")}
          icon={<Laptop size={16} />}
          label="Desktop Tools"
          disabled={disabledActions}
          title="Desktop Tools"
        />
      </nav>

      {/* ── Section: TOOLS ── */}
      <div className="nav-caption">TOOLS</div>
      <nav className="nav-section" aria-label="Tools">
        <NavItem
          view="coding"
          activeView={activeView}
          onClick={() => onSelectView("coding")}
          icon={<Code2 size={16} />}
          label="Coding Studio"
          disabled={disabledActions}
          title="Coding Studio"
        />
        <NavItem
          view="automation"
          activeView={activeView}
          onClick={() => onSelectView("automation")}
          icon={<Globe size={16} />}
          label="Browser Automation"
          disabled={disabledActions}
          title="Browser Automation"
        />
        <NavItem
          view="goals"
          activeView={activeView}
          onClick={() => onSelectView("goals")}
          icon={<Target size={16} />}
          label="Goal Planner"
          disabled={disabledActions}
          title="Goal Planner"
        />
        <NavItem
          view="scheduler"
          activeView={activeView}
          onClick={() => onSelectView("scheduler")}
          icon={<CalendarClock size={16} />}
          label="Scheduler"
          disabled={disabledActions}
          title="Scheduler"
        />
      </nav>

      {/* ── Section: DATA ── */}
      <div className="nav-caption">DATA</div>
      <nav className="nav-section" aria-label="Data">
        <NavItem
          view="database_memory"
          activeView={activeView}
          onClick={() => onSelectView("database_memory")}
          icon={<Database size={16} />}
          label="Database Memories"
          disabled={disabledActions}
          title="Database Memories"
        />
        <NavItem
          view="files"
          activeView={activeView}
          onClick={() => onSelectView("files")}
          icon={<Bookmark size={16} />}
          label="Files & Memory"
          disabled={disabledActions}
          title="Files & Memory"
        />
        <NavItem
          view="shopping"
          activeView={activeView}
          onClick={() => onSelectView("shopping")}
          icon={<ShoppingBag size={16} />}
          label="Shopping"
          disabled={disabledActions}
          title="Shopping"
        />
      </nav>

      {/* ── Section: ADVANCED ── */}
      <div className="nav-caption">ADVANCED</div>
      <nav className="nav-section" aria-label="Advanced">
        <NavItem
          view="graph"
          activeView={activeView}
          onClick={() => onSelectView("graph")}
          icon={<Share2 size={16} />}
          label="Neural Graph"
          disabled={disabledActions}
          title="Neural Graph"
        />
        <NavItem
          view="biometrics"
          activeView={activeView}
          onClick={() => onSelectView("biometrics")}
          icon={<ScanFace size={16} />}
          label="Biometrics"
          disabled={disabledActions}
          title="Biometrics"
        />
        <NavItem
          view="smarthome"
          activeView={activeView}
          onClick={() => onSelectView("smarthome")}
          icon={<Home size={16} />}
          label="Smart Home"
          disabled={disabledActions}
          title="Smart Home"
        />
      </nav>

      {/* ── Pending Approvals badge ── */}
      {pendingChallengeCount > 0 && (
        <button
          className="nav-item action-needed"
          style={{
            color: "#fbbf24",
            borderColor: "rgba(245, 158, 11, 0.4)",
            background: "rgba(245, 158, 11, 0.12)",
          }}
          onClick={onOpenApproval}
          title={`${pendingChallengeCount} pending approval${pendingChallengeCount > 1 ? "s" : ""}`}
        >
          <ShieldAlert size={16} />
          <span className="nav-label">
            Pending Approvals
            <span className="nav-badge">{pendingChallengeCount}</span>
          </span>
        </button>
      )}

      {/* ── Settings ── */}
      <NavItem
        view="settings"
        activeView={activeView}
        onClick={() => onSelectView("settings")}
        icon={<SlidersHorizontal size={16} />}
        label="Settings"
        title="Settings"
      />

      {/* ── Spacer ── */}
      <div className="sidebar-spacer" aria-hidden="true" />

      {/* ── Local-by-design note ── */}
      <div className="sidebar-note">
        <ShieldCheck size={16} />
        <strong>Local by design.</strong>
        <p>
          Answers run locally. Web search sends your current question to
          DuckDuckGo when enabled.
        </p>
      </div>

      {/* ── Bottom: user + disconnect ── */}
      <div className="sidebar-bottom">
        <span className="avatar" aria-hidden="true">K</span>
        <div className="sidebar-bottom-info">
          <span className="sidebar-bottom-name">Local Mode</span>
          <small>
            {connected ? "Connected this session" : "Not connected"}
          </small>
        </div>
        {connected && (
          <button
            className="icon-button"
            title={localSession ? "Clear session" : "Disconnect and clear session"}
            disabled={voiceBusy}
            onClick={onDisconnect}
          >
            <LogOut size={16} />
          </button>
        )}
      </div>
    </aside>
  );
});

export default Sidebar;
