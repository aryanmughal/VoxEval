
"use client"; // Enable interactive workspace navigation

import {
  MessageSquare,
  ChartNoAxesCombined,
  SlidersHorizontal,
} from "lucide-react"; // Import icons for all application workspaces
import type { WorkspaceView } from "@/types/workspace"; // Import supported workspace identifiers

interface WorkspaceNavigationProps {
  activeWorkspace: WorkspaceView; // Receive the currently active workspace

  onNavigate: (workspace: WorkspaceView) => void; // Receive the workspace navigation callback
}

const navigationItems = [
  {
    id: "conversation",
    label: "Conversation",
    description: "Open the conversation workspace",
    icon: MessageSquare,
  },
  {
    id: "research",
    label: "Research Dashboard",
    description: "Open scientific performance analysis",
    icon: ChartNoAxesCombined,
  },
  {
    id: "configuration",
    label: "Model Configuration",
    description: "Configure scientific experiment parameters",
    icon: SlidersHorizontal,
  },
] as const; // Define all available application navigation destinations

export default function WorkspaceNavigation({
  activeWorkspace,
  onNavigate,
}: WorkspaceNavigationProps) {
  return (
    <nav
      aria-label="Application workspaces"
      className="vox-nav"
    >
      {/* Display the workspace navigation heading */}


      {/* Generate a navigation button for each supported workspace */}
      {navigationItems.map((item) => {
        const Icon = item.icon; // Retrieve the icon associated with this workspace

        const isActive =
          activeWorkspace === item.id; // Determine whether this workspace is active

        return (
          <button
            key={item.id}
            type="button"
            aria-current={isActive ? "true" : undefined}
            title={item.description}
            onClick={() => onNavigate(item.id)}
            className={`flex w-full items-center gap-3 rounded-lg border px-3 py-3 text-left text-sm transition-colors ${
              isActive
                ? "border-primary/20 bg-primary/10 text-primary"
                : "border-transparent text-muted hover:bg-surface-hover hover:text-foreground"
            }`}
          >
            {/* Display the workspace icon */}
            <Icon
              size={18}
              className="shrink-0"
              aria-hidden="true"
            />

            {/* Display the workspace navigation label */}
            <span className="min-w-0 flex-1 font-medium">
              {item.label}
            </span>

            {/* Display the active workspace indicator */}
            {isActive && (
              <span
                className="h-2 w-2 shrink-0 rounded-full bg-primary"
                aria-hidden="true"
              />
            )}
          </button>
        );
      })}
    </nav>
  );
}
