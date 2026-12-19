
"use client"; // Enable browser-side scrolling behavior

import { useEffect, useRef } from "react"; // Import React lifecycle and reference hooks

import MessageBubble from "./MessageBubble"; // Import the reusable message component

import type {
  ConversationMessage,
} from "@/types/conversation"; // Import message type definitions

interface MessageListProps {
  messages: ConversationMessage[]; // Receive the selected conversation history

  isProcessing?: boolean; // Receive the optional inference processing state
}

export default function MessageList({
  messages,
  isProcessing = false,
}: MessageListProps) {
  const bottomRef = useRef<HTMLDivElement>(null); // Reference the end of the conversation

  useEffect(() => {
    bottomRef.current?.scrollIntoView({
      behavior: "auto",
      block: "end",
    }); // Scroll to the newest message
  }, [messages, isProcessing]); // Run when messages or processing state change

  return (
    <div
      role="log"
      aria-label="Conversation messages"
      aria-live="polite"
      className="mx-auto w-full max-w-4xl space-y-6 px-4 py-6"
    >

      {/* Render every message in chronological order */}
      {messages.map((message) => (
        <MessageBubble
          key={message.id}
          message={message}
        />
      ))}

      {/* Display a processing indicator when inference is active */}
      {isProcessing && (
        <div
          role="status"
          className="flex items-center gap-3 text-sm text-muted"
        >
          <span className="h-2 w-2 animate-pulse rounded-full bg-primary" />

          Processing your message...
        </div>
      )}

      {/* Mark the bottom of the message history */}
      <div ref={bottomRef} />
    </div>
  ); // Render the conversation history
}
