"use client";

import { useState } from "react";
import { Plus, Search, MessageSquare, RefreshCw, X, ChevronDown, Cpu, Inbox, CloudOff } from "lucide-react";
import { APP_CONFIG } from "@/lib/config";
import WorkspaceNavigation from "./WorkspaceNavigation";
import type { WorkspaceView } from "@/types/workspace";
import type { ConversationSummary } from "@/types/conversation";

interface SidebarProps {
  conversations: ConversationSummary[];
  activeConversationId: string | null;
  onSelectConversation: (id: string) => void;
  onNewConversation: () => void;
  onClose: () => void;
  activeWorkspace: WorkspaceView;
  onNavigate: (workspace: WorkspaceView) => void;
  onRefresh: () => void;
  onMore: () => void;
  hasMore: boolean;
  loading: boolean;
  blocked: boolean;
  listError?: string;
}

const models = [
  ["Recognition", APP_CONFIG.defaultASRModel],
  ["Language", APP_CONFIG.defaultModel],
  ["Voice", APP_CONFIG.defaultTTSVoice],
];

export default function Sidebar({
  conversations, activeConversationId, onSelectConversation, onNewConversation,
  onClose, activeWorkspace, onNavigate, onRefresh, onMore, hasMore, loading, blocked, listError,
}: SidebarProps) {
  const [query, setQuery] = useState("");
  const filtered = conversations.filter(item => item.title.toLowerCase().includes(query.trim().toLowerCase()));

  return (
    <aside id="conversation-sidebar" className="vox-sidebar">
      <div className="flex items-center gap-2">
        <button className="vox-new" type="button" disabled={blocked} onClick={() => { setQuery(""); onNewConversation(); }}>
          <Plus size={19} />New conversation
        </button>
        <button type="button" className="vox-tool md:hidden" aria-label="Close sidebar" onClick={onClose}><X size={19} /></button>
      </div>
      <h2 className="vox-caption">Workspace</h2>
      <WorkspaceNavigation activeWorkspace={activeWorkspace} onNavigate={onNavigate} />
      <div className="vox-history-heading">
        <h2 className="vox-caption">History</h2>
        <button type="button" className="vox-tool" aria-label="Refresh history" title="Refresh history"
          disabled={blocked || loading} onClick={onRefresh}>
          <RefreshCw size={15} className={loading ? "animate-spin" : ""} />
        </button>
      </div>
      <label className="vox-search">
        <Search size={16} />
        <input type="search" aria-label="Search conversations" placeholder="Search chats" value={query} onChange={e => setQuery(e.target.value)} />
      </label>
      <nav aria-label="Conversation history" aria-busy={loading} className="vox-history">
        {filtered.map(item => (
          <button type="button" key={item.id} title={item.title} disabled={blocked} onClick={() => onSelectConversation(item.id)}
            aria-current={item.id === activeConversationId ? "true" : undefined}>
            <MessageSquare size={16} className="shrink-0" /><span className="truncate">{item.title}</span>
          </button>
        ))}
        {listError && <div className="vox-empty-list" role="alert" title={listError}>
          <CloudOff size={22} /><p>History unavailable</p>
          <button type="button" onClick={onRefresh} disabled={loading || blocked}>Try again</button>
        </div>}
        {!filtered.length && !listError && <div className="vox-empty-list">
          <Inbox size={23} /><p>{loading ? "Loading history…" : query ? "No matching chats" : "No conversations yet"}</p>
        </div>}
        {hasMore && <button type="button" onClick={onMore} disabled={loading || blocked}>Load more</button>}
      </nav>
      <details className="vox-models" open>
        <summary><Cpu size={17} />Model defaults<ChevronDown size={15} /></summary>
        <dl>{models.map(([name, value]) => <div key={name}><dt>{name}</dt><dd title={value}>{value}</dd></div>)}</dl>
      </details>
    </aside>
  );
}
