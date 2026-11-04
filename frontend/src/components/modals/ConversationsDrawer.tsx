import { readChatHistory, renameChat, deleteChat } from "@/chatHistory";
import type { Message } from "@/components/chat/ChatMessage";
import { useEffect, useState } from 'react';
import { Clock, MessageSquare, Trash2, Edit2, Check, X, RefreshCw, Plus, Database, Search } from 'lucide-react';
import {
  listConversations,
  getConversationMessages,
  updateConversationTitle,
  deleteConversation,
  saveConversationSnapshot,
  getDatabaseStatus,
  type ConversationRecord,
  type DatabaseStatus,
} from '@/api';

type Props = {
  token: string;
  busy: boolean;
  activeConversationId?: string;
  currentMessages: Message[];
  onSelectConversation: (id: string, title: string, messages: Message[]) => void;
  onNewConversation: () => void;
  onClose: () => void;
};

function getDateGroup(dateStr: string): string {
  const now = new Date();
  const date = new Date(dateStr);
  const diffMs = now.getTime() - date.getTime();
  const diffDays = Math.floor(diffMs / (1000 * 60 * 60 * 24));

  if (diffDays === 0) return "Today";
  if (diffDays === 1) return "Yesterday";
  if (diffDays <= 7) return "Last 7 days";
  return "Older";
}

const GROUP_ORDER = ["Today", "Yesterday", "Last 7 days", "Older"];

export default function ConversationsDrawer({
  token,
  busy,
  activeConversationId,
  currentMessages,
  onSelectConversation,
  onNewConversation,
  onClose,
}: Props) {
  const [conversations, setConversations] = useState<ConversationRecord[]>([]);
  const [status, setStatus] = useState<DatabaseStatus | null>(null);
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editTitle, setEditTitle] = useState('');
  const [searchQuery, setSearchQuery] = useState('');

  async function loadData() {
    setLoading(true);
    setError('');
    try {
      const local = readChatHistory();
      setConversations(local);
      const dbStatus = await getDatabaseStatus(token);
      setStatus(dbStatus);
      if (dbStatus.ready) {
        const list: ConversationRecord[] = [];
        for (let offset = 0; ; offset += 100) {
          const page = await listConversations(token, 100, offset);
          list.push(...page);
          if (page.length < 100) break;
        }
        setConversations([...local, ...list.filter(c => !local.some(l => l.id === c.id))]
          .sort((a, b) => b.updated_at.localeCompare(a.updated_at)));
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Failed to load database conversations.');
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    if (!busy) void loadData();
  }, [token, busy]);

  async function handleSelect(c: ConversationRecord) {
    if (busy) return;
    setLoading(true);
    setError('');
    try {
      const local = readChatHistory().find(chat => chat.id === c.id);
      if (local) {
        onSelectConversation(c.id, c.title, local.messages);
        onClose();
        return;
      }
      const msgs = [];
      for (let after = 0; ; ) {
        const page = await getConversationMessages(token, c.id, after, 100);
        msgs.push(...page);
        if (page.length < 100) break;
        after = page[page.length - 1].id;
      }
      onSelectConversation(
        c.id,
        c.title,
        msgs.map(m => ({ id: crypto.randomUUID(), role: m.role, content: m.content })),
      );
      onClose();
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Could not load messages.');
    } finally {
      setLoading(false);
    }
  }

  async function handleSaveCurrent() {
    if (currentMessages.length === 0) return;
    setSaving(true);
    setError('');
    try {
      const firstUserMsg = currentMessages.find(m => m.role === 'user')?.content || 'Conversation';
      const defaultTitle = firstUserMsg.slice(0, 50).trim() || 'Saved Chat';
      const saved = await saveConversationSnapshot(token, defaultTitle, currentMessages);
      setConversations(prev => [saved, ...prev]);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Failed to save snapshot.');
    } finally {
      setSaving(false);
    }
  }

  async function handleRename(c: ConversationRecord) {
    if (!editTitle.trim()) return;
    try {
      const updated = readChatHistory().some(chat => chat.id === c.id)
        ? renameChat(c.id, editTitle.trim())
        : await updateConversationTitle(token, c.id, c.version, editTitle.trim());
      setConversations(prev => prev.map(item => (item.id === c.id ? updated : item)));
      setEditingId(null);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Could not rename conversation.');
    }
  }

  async function handleDelete(c: ConversationRecord) {
    if (busy) return;
    if (!window.confirm(`Delete conversation "${c.title}"?`)) return;
    try {
      if (!c.id.startsWith("local-")) await deleteConversation(token, c.id, c.version);
      deleteChat(c.id);
      setConversations(prev => prev.filter(item => item.id !== c.id));
      if (activeConversationId === c.id) {
        onNewConversation();
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Could not delete conversation.');
    }
  }

  async function handleClearAllLocal() {
    const localConvs = conversations.filter(c => c.id.startsWith("local-"));
    if (localConvs.length === 0) return;
    if (!window.confirm(`Delete all ${localConvs.length} local conversation(s)? This cannot be undone.`)) return;
    for (const c of localConvs) {
      deleteChat(c.id);
    }
    setConversations(prev => prev.filter(c => !c.id.startsWith("local-")));
    if (activeConversationId && activeConversationId.startsWith("local-")) {
      onNewConversation();
    }
  }

  // Filter by search query
  const filtered = searchQuery.trim()
    ? conversations.filter(c => c.title.toLowerCase().includes(searchQuery.toLowerCase()))
    : conversations;

  // Group by date
  const grouped: Record<string, ConversationRecord[]> = {};
  for (const c of filtered) {
    const group = getDateGroup(c.updated_at);
    if (!grouped[group]) grouped[group] = [];
    grouped[group].push(c);
  }

  const hasLocalConvs = conversations.some(c => c.id.startsWith("local-"));

  return (
    <aside className="conversations-drawer" aria-label="Saved conversations">
      <div className="drawer-header">
        <div className="drawer-title">
          <Database size={17} />
          <h2>Saved Conversations</h2>
          {/* DB sync status badge */}
          <span
            title={status?.ready ? "Database connected" : "Database offline"}
            style={{
              width: 8,
              height: 8,
              borderRadius: "50%",
              background: status?.ready ? "#22c55e" : "#ef4444",
              display: "inline-block",
              marginLeft: 4,
              flexShrink: 0,
            }}
          />
        </div>
        <div className="drawer-actions">
          <button className="icon-button" title="Refresh" onClick={loadData} disabled={loading}>
            <RefreshCw size={14} className={loading ? 'spin' : ''} />
          </button>
          <button className="icon-button" title="Close" onClick={onClose}>
            <X size={16} />
          </button>
        </div>
      </div>

      {error && <div className="error-banner" role="alert">{error}</div>}

      <div className="drawer-top-actions">
        <button
          className="primary-button"
          disabled={busy || saving || currentMessages.length === 0 || !status?.ready}
          onClick={handleSaveCurrent}
        >
          <Plus size={15} /> {saving ? 'Saving snapshot…' : 'Save current chat to database'}
        </button>
        {hasLocalConvs && (
          <button
            className="icon-button"
            title="Clear all local conversations"
            onClick={handleClearAllLocal}
            disabled={busy}
            style={{ color: "#ef4444" }}
          >
            <Trash2 size={14} />
            <span style={{ fontSize: "11px", marginLeft: 4 }}>Clear local</span>
          </button>
        )}
      </div>

      {/* Search input */}
      <div style={{ position: "relative", marginBottom: "10px" }}>
        <Search
          size={13}
          style={{ position: "absolute", left: 8, top: "50%", transform: "translateY(-50%)", color: "#64748b", pointerEvents: "none" }}
        />
        <input
          type="text"
          value={searchQuery}
          onChange={e => setSearchQuery(e.target.value)}
          placeholder="Search conversations…"
          style={{
            width: "100%",
            boxSizing: "border-box",
            background: "rgba(255,255,255,0.04)",
            border: "1px solid rgba(255,255,255,0.1)",
            borderRadius: "6px",
            padding: "6px 8px 6px 26px",
            color: "#f1f5f9",
            fontSize: "12px",
            outline: "none",
          }}
        />
      </div>

      <p>Chats are saved automatically in this browser.</p>

      {/* Loading skeleton */}
      {loading ? (
        <div style={{ display: "flex", flexDirection: "column", gap: "8px", padding: "4px 0" }}>
          {[1, 2, 3].map(i => (
            <div
              key={i}
              style={{
                height: 48,
                borderRadius: 8,
                background: "rgba(255,255,255,0.05)",
                animation: "pulse 1.5s ease-in-out infinite",
                opacity: 1 - i * 0.15,
              }}
            />
          ))}
        </div>
      ) : filtered.length === 0 ? (
        <div className="drawer-empty-state">
          <MessageSquare size={32} style={{ color: "#475569", marginBottom: 8 }} />
          <p style={{ fontWeight: 600, color: "#94a3b8", marginBottom: 4 }}>
            {searchQuery ? "No matches found" : "No saved conversations yet."}
          </p>
          <small style={{ color: "#64748b" }}>
            {searchQuery
              ? `Try a different search term.`
              : "Start a conversation to see it here."}
          </small>
        </div>
      ) : (
        <div className="conversation-list">
          {GROUP_ORDER.filter(g => grouped[g]?.length > 0).map(group => (
            <div key={group}>
              <div className="conv-date-group">{group}</div>
              {grouped[group].map(c => {
                const isEditing = editingId === c.id;
                const isActive = activeConversationId === c.id;
                // Conversation preview: first user message content up to 60 chars
                const preview = (() => {
                  const localChat = readChatHistory().find(ch => ch.id === c.id);
                  const firstUser = localChat?.messages?.find((m: Message) => m.role === 'user');
                  if (firstUser?.content) return firstUser.content.slice(0, 60);
                  return null;
                })();
                return (
                  <div key={c.id} className={`conversation-item ${isActive ? 'active' : ''}`}>
                    {isEditing ? (
                      <div className="conversation-edit-row">
                        <input
                          type="text"
                          value={editTitle}
                          maxLength={100}
                          autoFocus
                          onChange={e => setEditTitle(e.target.value)}
                          onKeyDown={e => {
                            if (e.key === 'Enter') void handleRename(c);
                            if (e.key === 'Escape') setEditingId(null);
                          }}
                        />
                        <button className="icon-button" onClick={() => void handleRename(c)} title="Save title">
                          <Check size={14} />
                        </button>
                        <button className="icon-button" onClick={() => setEditingId(null)} title="Cancel">
                          <X size={14} />
                        </button>
                      </div>
                    ) : (
                      <>
                        <button className="conversation-select-button" disabled={busy} onClick={() => void handleSelect(c)}>
                          <MessageSquare size={14} />
                          <div className="conversation-info">
                            <span className="conversation-title">{c.title}</span>
                            {preview && (
                              <span
                                className="conversation-preview"
                                style={{
                                  fontSize: "11px",
                                  color: "#64748b",
                                  whiteSpace: "nowrap",
                                  overflow: "hidden",
                                  textOverflow: "ellipsis",
                                  maxWidth: "100%",
                                  display: "block",
                                }}
                              >
                                {preview}{preview.length === 60 ? "…" : ""}
                              </span>
                            )}
                            <span className="conversation-date">
                              <Clock size={10} />
                              {new Date(c.created_at).toLocaleDateString(undefined, {
                                month: 'short',
                                day: 'numeric',
                                hour: '2-digit',
                                minute: '2-digit',
                              })}
                            </span>
                          </div>
                        </button>
                        <div className="conversation-item-actions">
                          <button
                            className="icon-button"
                            title="Rename"
                            onClick={() => {
                              setEditingId(c.id);
                              setEditTitle(c.title);
                            }}
                          >
                            <Edit2 size={13} />
                          </button>
                          <button className="icon-button" title="Delete" disabled={busy} onClick={() => void handleDelete(c)}>
                            <Trash2 size={13} />
                          </button>
                        </div>
                      </>
                    )}
                  </div>
                );
              })}
            </div>
          ))}
        </div>
      )}
    </aside>
  );
}
