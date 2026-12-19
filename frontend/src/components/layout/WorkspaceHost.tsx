"use client"; // Enable client-side workspace management

import { useState, type ReactNode } from "react";
import { HISTORICAL_TELEMETRY } from "@/data/historicalTelemetry"; // Use the recorded observation identifiers // Import React content type

import PerformanceDashboard from "@/components/metrics/PerformanceDashboard"; // Import research dashboard

import type { WorkspaceView } from "@/types/workspace"; // Import workspace identifiers

interface WorkspaceHostProps {
  activeWorkspace: WorkspaceView; // Currently selected workspace

  conversationContent: ReactNode; // Persistent conversation interface

  configurationContent: ReactNode; // Model configuration interface

  researchVisited: boolean; // Preserve compatibility with existing AppShell
}

export default function WorkspaceHost({
  activeWorkspace,
  conversationContent,
  configurationContent,
  researchVisited,
}: WorkspaceHostProps) {
  const [selectedId, setSelectedId] = useState(HISTORICAL_TELEMETRY.observations[0]?.id ?? ""); // Retain selection while charts are unmounted

  const conversationActive =
    activeWorkspace === "conversation"; // Check conversation visibility

  const researchActive =
    activeWorkspace === "research"; // Check research visibility

  const configurationActive =
    activeWorkspace === "configuration"; // Check configuration visibility

  return (
    <div className="relative h-full min-h-0 min-w-0">

      {/* Preserve conversation state during workspace navigation */}
      <section
        id="conversation-workspace"
        aria-label="Conversation workspace"
        hidden={!conversationActive}
        className="h-full min-h-0 min-w-0"
      >
        {conversationContent}
      </section>

      {/* Mount research charts only when the workspace is visible */}
      {researchVisited && researchActive && (
        <section
          id="research-workspace"
          aria-label="Scientific research workspace"
          className="h-full min-h-0 min-w-0 overflow-y-auto overflow-x-hidden"
        >
          <div className="mx-auto w-full max-w-[1600px] p-4 sm:p-6">
            <PerformanceDashboard selectedObservationId={selectedId} onObservationChange={setSelectedId} />
          </div>
        </section>
      )}

      {/* Mount configuration controls when selected */}
      {configurationActive && (
        <section
          id="configuration-workspace"
          aria-label="Scientific model configuration workspace"
          className="h-full min-h-0 min-w-0 overflow-y-auto overflow-x-hidden"
        >
          <div className="mx-auto w-full p-4 sm:p-6">
            {configurationContent}
          </div>
        </section>
      )}
    </div>
  );
}
