
"use client"; // Enable interactive conversation components

import { MessageSquare } from "lucide-react"; // Import the conversation header icon

import WelcomePanel from "./WelcomePanel"; // Import the existing welcome interface

import MessageList from "./MessageList"; // Import the message history

import MessageComposer from "./MessageComposer"; // Import the message input component

import type {
  ConversationSummary,
  ConversationMessage,
} from "@/types/conversation"; // Import existing conversation types

interface ConversationPanelProps {
  conversation: ConversationSummary | null; // Receive the selected conversation

  messages: ConversationMessage[]; // Receive the selected conversation history

  onSend: (content: string) => void; // Receive the message submission callback

  isProcessing?: boolean; // Receive the optional inference processing state
}

export default function ConversationPanel({
  conversation,
  messages,
  onSend,
  isProcessing = false,
}: ConversationPanelProps) {
  return (
    <section className="flex h-full min-h-0 flex-col">

      {/* Display the selected conversation header */}
      {conversation && (
        <header className="flex items-center gap-3 border-b border-border bg-surface px-5 py-4">

          <MessageSquare
            size={20}
            className="shrink-0 text-primary"
          />

          <div className="min-w-0 flex-1">
            <h2 className="truncate text-sm font-semibold">
              {conversation.title}
            </h2>

            <p className="mt-1 text-xs text-muted">
              {conversation.model} · Local demonstration
            </p>
          </div>

          <span className="rounded-md border border-warning/20 bg-warning/5 px-2 py-1 text-xs text-warning">
            Demo
          </span>
        </header>
      )}

      {/* Display the scrollable conversation content */}
      <div className="min-h-0 flex-1 overflow-y-auto">

        {messages.length === 0 ? (
          <WelcomePanel
            conversationTitle={
              conversation?.title ?? null
            }
          />
        ) : (
          <MessageList
            messages={messages}
            isProcessing={isProcessing}
          />
        )}
      </div>

      {/* Display the message input interface */}
      <MessageComposer
        key={conversation?.id ?? "new-conversation"}
        onSend={onSend}
        disabled={isProcessing}
      />
    </section>
  ); // Render the complete conversation workspace
}
