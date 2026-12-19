"use client"; // Enable interactive application state management

import {
  useEffect,
  useState,
} from "react"; // Import React state and lifecycle hooks

import AppHeader from "./AppHeader"; // Import the existing application header

import Sidebar from "./Sidebar"; // Import the existing conversation sidebar

import StatusBar from "./StatusBar"; // Import the existing application status bar

import WorkspaceHost from "./WorkspaceHost"; // Import the unified workspace hosting component

import MessageList from "@/components/conversation/MessageList"; // Render persisted messages
import LiveComposer from "@/components/conversation/LiveComposer";
import { usePersistentConversation } from "@/hooks/usePersistentConversation";
import { streamTurn, spokenTurn, type LiveResult } from "@/lib/api/liveTurns";
import { useRef } from "react";
import { Pencil, Trash2, BarChart3, FlaskConical, AlertCircle } from "lucide-react";
import type { WorkspaceView } from "@/types/workspace";
import ModelConfigurationPanel from "@/components/settings/ModelConfigurationPanel";
import { useExperimentConfig } from "@/hooks/useExperimentConfig";

export default function AppShell() {
  const [sidebarOpen, setSidebarOpen] =
    useState(true); // Manage desktop sidebar visibility

  const [mobileSidebarOpen, setMobileSidebarOpen] =
    useState(false); // Manage mobile sidebar visibility

  const [isDesktop, setIsDesktop] =
    useState(false); // Track whether the viewport uses the desktop layout

  const [activeWorkspace, setActiveWorkspace] =
    useState<WorkspaceView>("conversation"); // Start in the conversation workspace

  const [researchVisited, setResearchVisited] =
    useState(false); // Defer research dashboard mounting until first activation

  const controller = usePersistentConversation(); // Load real SQLite history
  const { conversations, activeConversationId, activeConversation } = controller;
  const experimentController = useExperimentConfig();
  const lock = useRef(false); // Prevent overlapping inference requests
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [partial, setPartial] = useState("");
  const [pendingPrompt, setPendingPrompt] = useState("");
  const [result, setResult] = useState<LiveResult | null>(null);
  const blocked = busy || controller.isMutating;

  useEffect(() => {
    const mediaQuery = window.matchMedia(
      "(min-width: 768px)",
    ); // Match the Tailwind desktop breakpoint

    function synchronizeViewport() {
      setIsDesktop(
        mediaQuery.matches,
      ); // Synchronize responsive application state

      if (mediaQuery.matches) {
        setMobileSidebarOpen(false); // Close the mobile drawer when entering desktop mode
      }
    }

    synchronizeViewport(); // Initialize viewport state after mounting

    mediaQuery.addEventListener(
      "change",
      synchronizeViewport,
    ); // Monitor responsive viewport changes

    return () => {
      mediaQuery.removeEventListener(
        "change",
        synchronizeViewport,
      ); // Remove the viewport listener during component cleanup
    };
  }, []); // Register the viewport listener once

  useEffect(() => {
    function handleEscape(event: KeyboardEvent) {
      if (
        event.key === "Escape" &&
        mobileSidebarOpen
      ) {
        setMobileSidebarOpen(false); // Close the mobile drawer when Escape is pressed
      }
    }

    window.addEventListener(
      "keydown",
      handleEscape,
    ); // Register the keyboard listener

    return () => {
      window.removeEventListener(
        "keydown",
        handleEscape,
      ); // Remove the keyboard listener during cleanup
    };
  }, [mobileSidebarOpen]); // Update the listener when drawer visibility changes

  function handleToggleSidebar() {
    if (
      window.matchMedia("(min-width: 768px)").matches
    ) {
      setSidebarOpen(
        (previous) => !previous,
      ); // Toggle the desktop sidebar
    } else {
      setMobileSidebarOpen(
        (previous) => !previous,
      ); // Toggle the mobile sidebar
    }
  }

  function handleCloseSidebar() {
    if (
      window.matchMedia("(min-width: 768px)").matches
    ) {
      setSidebarOpen(false); // Close the desktop sidebar
    } else {
      setMobileSidebarOpen(false); // Close the mobile sidebar
    }
  }

  function handleNavigate(workspace: WorkspaceView) {
    if (workspace === "research") {
      setResearchVisited(true); // Activate the research dashboard on its first visit
    }

    setActiveWorkspace(
      workspace,
    ); // Switch to the requested workspace

    setMobileSidebarOpen(false); // Close the mobile drawer after navigation
  }

  function handleSelectConversation(id: string) {
    if (lock.current || controller.isMutating) return; // Avoid switching during inference
    setResult(null); setError("");
    void controller.selectConversation(id);
    handleNavigate("conversation");
  }
  async function handleNewConversation() {
    if (lock.current || controller.isMutating) return;
    setResult(null); setError("");
    await controller.createConversation(); // Use backend-generated identifiers
    handleNavigate("conversation");
  }
  async function runTurn(input: string | File): Promise<boolean> {
    if (lock.current || controller.isMutating || !experimentController.validation.valid || controller.detailStatus === "loading") return false;
    lock.current = true; setBusy(true); setError(""); setResult(null); setPartial("");
    setPendingPrompt(typeof input === "string" ? input : `Audio: ${input.name}`);
    let confirmed = false;
    try {
      const id = activeConversationId ?? (await controller.createConversation({ title: typeof input === "string" ? input.slice(0, 50) : "Voice conversation" }))?.id;
      if (!id) throw new Error("Couldn’t start a conversation. Check your server connection");
      const config = experimentController.config;
      const measured = typeof input === "string" ? await streamTurn(id, input, config, setPartial) : await spokenTurn(id, input, config);
      setResult(measured); confirmed = true;
    } catch (e) { setError(`${e instanceof Error ? e.message : "Request failed"}. Check saved history before retrying.`); }
    finally {
      await Promise.all([controller.refreshActiveConversation(), controller.refreshConversations()]); // Reconcile even ambiguous failures
      setPartial(""); setPendingPrompt(""); lock.current = false; setBusy(false);
    }
    return confirmed;
  }

  const hasMessages = Boolean(activeConversation?.messages.length || busy || result);
  const invalidConfig = !experimentController.validation.valid;
  const activeError = error || controller.detailError?.message || controller.mutationError?.message;

  const effectiveSidebarOpen = isDesktop
    ? sidebarOpen
    : mobileSidebarOpen; // Report the correct sidebar state for the current viewport

  return (
    <div className="vox-shell flex h-dvh min-h-0 flex-col overflow-hidden">
      {/* Render the shared application header */}
      <AppHeader
        sidebarOpen={effectiveSidebarOpen}
        onToggleSidebar={handleToggleSidebar}
      />

      {/* Render the responsive application workspace */}
      <div className="relative flex min-h-0 flex-1 overflow-hidden">
        {/* Render the mobile sidebar dismissal backdrop */}
        {mobileSidebarOpen && (
          <button
            type="button"
            aria-label="Close navigation sidebar"
            onClick={() => setMobileSidebarOpen(false)}
            className="absolute inset-0 z-20 bg-black/60 md:hidden"
          />
        )}

        {/* Render the responsive conversation and navigation sidebar */}
        <div
          className={`absolute inset-y-0 left-0 z-30 md:relative md:z-auto ${
            mobileSidebarOpen ? "block" : "hidden"
          } ${
            sidebarOpen ? "md:block" : "md:hidden"
          }`}
        >
          <Sidebar
            conversations={conversations}
            activeConversationId={activeConversationId}
            onSelectConversation={handleSelectConversation}
            onNewConversation={handleNewConversation}
            onClose={handleCloseSidebar}
            activeWorkspace={activeWorkspace}
            onNavigate={handleNavigate}
            onRefresh={() => void controller.refreshConversations()}
            onMore={() => void controller.loadMoreConversations()}
            hasMore={controller.hasMore}
            loading={controller.isLoadingMore || controller.listStatus === "loading"}
            listError={controller.listError?.message}
            blocked={blocked}
          />
        </div>

        {/* Render the currently active application workspace */}
        <main inert={mobileSidebarOpen} className="min-h-0 min-w-0 flex-1 overflow-hidden">

          <WorkspaceHost
            activeWorkspace={activeWorkspace}
            researchVisited={researchVisited}
            configurationContent={
              <ModelConfigurationPanel
                controller={experimentController}
              />
            }
            conversationContent={
              <section className={hasMessages ? "vox-chat" : "vox-chat is-new"}>
                {activeConversationId && (
                  <header className="vox-chat-top">
                    <strong className="truncate">{activeConversation?.title || "New conversation"}</strong>
                    <a href="/evaluation" target="_blank" rel="noopener noreferrer" title="Evaluate response" aria-label="Evaluate response">
                      <FlaskConical size={17} /><span className="hidden sm:inline">Evaluate response</span>
                    </a>
                    <button className="vox-tool" disabled={blocked} title="Rename" aria-label="Rename" onClick={() => {
                      const title = window.prompt("New title", activeConversation?.title);
                      if (title?.trim()) void controller.renameConversation(activeConversationId, title.trim());
                    }}><Pencil size={16}/></button>
                    <button className="vox-tool text-danger" title="Delete" aria-label="Delete" disabled={blocked} onClick={() => {
                      if (window.confirm("Permanently delete this conversation and its messages?")) {
                        setResult(null);
                        setError("");
                        void controller.deleteConversation(activeConversationId);
                      }
                    }}><Trash2 size={16}/></button>
                  </header>
                )}
                {hasMessages && <div className="vox-timeline">
                  <MessageList messages={activeConversation?.messages ?? []} isProcessing={busy && !partial} />
                  {pendingPrompt && <p className="vox-pending">{pendingPrompt}</p>}
                  {partial && <p className="vox-partial">{partial}</p>}
                  {result && <section className="vox-results">
                    {result.audioUrl && <audio controls autoPlay src={result.audioUrl} />}
                    {result.warning && <p className="text-warning">{result.warning}</p>}
                    <details>
                      <summary><BarChart3 size={16}/> Latest response metrics</summary>
                      <dl className="grid grid-cols-2 gap-3 text-xs sm:grid-cols-3">
                        {Object.entries(result.metrics).filter(([, value]) => typeof value === "number" || value === null).map(([key, value]) =>
                          <div key={key}><dt className="text-muted">{key.replaceAll("_", " ")}</dt>
                            <dd>{typeof value === "number" ? value.toFixed(4) : "Unavailable"}</dd>
                          </div>)}
                      </dl>
                    </details>
                  </section>}
                </div>}
                <LiveComposer visible={activeWorkspace === "conversation"} welcome={!hasMessages} disabled={blocked || invalidConfig || controller.detailStatus === "loading" || controller.detailStatus === "error"}
                  onText={runTurn} onAudio={runTurn}>
                  {controller.detailStatus === "loading" && <p role="status" className="text-muted">Loading conversation…</p>}
                  {invalidConfig && <p className="vox-alert" role="alert">Review your model settings before sending.
                    <button onClick={() => handleNavigate("configuration")}>Open settings</button></p>}
                  {activeError && <div role="alert" className="vox-alert">
                    <AlertCircle size={16} className="shrink-0" />
                    <span>{activeError}</span>
                    {controller.detailStatus === "error" && <button onClick={() => void controller.refreshActiveConversation()}>Retry</button>}
                    <button onClick={() => { setError(""); controller.clearErrors(); if (controller.detailStatus === "error") controller.clearSelection(); }}>Dismiss</button>
                  </div>}
                </LiveComposer>
              </section>
            }
          />
        </main>
      </div>

      {/* Render the shared application status information */}
      <StatusBar />
    </div>
  );
}
