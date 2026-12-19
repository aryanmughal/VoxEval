
"use client"; // Enable interactive message controls

import { useState } from "react"; // Import React state management

import {
  Bot,
  User,
  Copy,
  Check,
} from "lucide-react"; // Import message interface icons

import type {
  ConversationMessage,
} from "@/types/conversation"; // Import the existing message structure

interface MessageBubbleProps {
  message: ConversationMessage; // Receive the message to display
}

export default function MessageBubble({
  message,
}: MessageBubbleProps) {
  const [copyStatus, setCopyStatus] = useState<
    "idle" | "copied" | "error"
  >("idle"); // Track clipboard operation status

  const isUser = message.role === "user"; // Determine whether the message belongs to the user

  const isAssistant = message.role === "assistant"; // Determine whether the message belongs to the assistant

  async function handleCopy() {
    try {
      await navigator.clipboard.writeText(message.content); // Copy the message to the clipboard

      setCopyStatus("copied"); // Confirm successful clipboard access
    } catch {
      setCopyStatus("error"); // Report clipboard access failure
    }
  }

  return (
    <article
      className={`flex gap-3 ${
        isUser ? "justify-end" : "justify-start"
      }`}
    >

      {/* Display the assistant avatar */}
      {!isUser && (
        <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border border-primary/20 bg-primary/10">
          <Bot size={20} className="text-primary" />
        </div>
      )}

      {/* Display the message container */}
      <div
        className={`max-w-[85%] min-w-0 rounded-2xl border px-4 py-3 ${
          isUser
            ? "border-info/20 bg-info/10"
            : "border-border bg-surface"
        }`}
      >

        {/* Display the sender identity */}
        <div className="mb-2 flex flex-wrap items-center gap-2">
          <span
            className={`text-xs font-semibold ${
              isUser ? "text-info" : "text-primary"
            }`}
          >
            {isUser
              ? "You"
              : isAssistant
                ? "VoxEval AI"
                : "System"}
          </span>

          {isAssistant && (
            <span className="text-xs text-muted">
              Assistant response
            </span>
          )}
        </div>

        {/* Preserve line breaks and wrap long message content */}
        <p className="whitespace-pre-wrap wrap-break-word text-sm leading-relaxed text-foreground">
          {message.content}
        </p>

        {/* Display assistant message controls */}
        {isAssistant && (
          <div className="mt-3 flex items-center gap-2 border-t border-border pt-2">
            <button
              type="button"
              onClick={handleCopy}
              aria-label="Copy assistant response"
              className="flex items-center gap-2 rounded-md p-2 text-xs text-muted hover:bg-surface-hover hover:text-primary"
            >
              {copyStatus === "copied" ? (
                <Check size={15} />
              ) : (
                <Copy size={15} />
              )}

              {copyStatus === "copied" ? "Copied" : "Copy"}
            </button>

            <span aria-live="polite" className="text-xs text-danger">
              {copyStatus === "error"
                ? "Unable to copy"
                : ""}
            </span>
          </div>
        )}
      </div>

      {/* Display the user avatar */}
      {isUser && (
        <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border border-info/20 bg-info/10">
          <User size={20} className="text-info" />
        </div>
      )}
    </article>
  ); // Render the appropriate message bubble
}
