
"use client"; // Enable interactive text input

import { useState } from "react"; // Import React state management

import type {
  FormEvent,
  KeyboardEvent,
} from "react"; // Import React event types

import {
  Send,
  Paperclip,
} from "lucide-react"; // Import message submission icons

import MicrophoneButton from "@/components/voice/MicrophoneButton"; // Import the microphone placeholder

import { APP_CONFIG } from "@/lib/config"; // Import the configured AI model

interface MessageComposerProps {
  onSend: (content: string) => void; // Receive the message submission callback

  disabled?: boolean; // Receive the optional processing restriction
}

export default function MessageComposer({
  onSend,
  disabled = false,
}: MessageComposerProps) {
  const [draft, setDraft] = useState(""); // Store the current message input

  const maxCharacters = 10000; // Match the existing backend prompt limit

  const canSend =
    !disabled &&
    draft.trim().length > 0 &&
    draft.length <= maxCharacters; // Determine whether the message can be submitted

  function submitMessage() {
    if (!canSend) {
      return; // Prevent invalid or duplicate submissions
    }

    onSend(draft.trim()); // Send the validated message

    setDraft(""); // Clear the composer after submission
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); // Prevent the browser from reloading the page

    submitMessage(); // Submit the current message
  }

  function handleKeyDown(
    event: KeyboardEvent<HTMLTextAreaElement>,
  ) {
    if (
      event.key === "Enter" &&
      !event.shiftKey &&
      !event.nativeEvent.isComposing
    ) {
      event.preventDefault(); // Prevent an unwanted newline

      submitMessage(); // Submit using the Enter key
    }
  }

  return (
    <div className="border-t border-border bg-background px-4 py-4">

      <form
        onSubmit={handleSubmit}
        className="mx-auto max-w-4xl rounded-2xl border border-border bg-surface p-3 focus-within:border-primary/50"
      >

        {/* Display the multiline message input */}
        <textarea
          value={draft}
          onChange={(event) =>
            setDraft(event.target.value)
          }
          onKeyDown={handleKeyDown}
          disabled={disabled}
          maxLength={maxCharacters}
          rows={3}
          aria-label="Enter your message"
          placeholder="Type your message here..."
          className="w-full resize-none bg-transparent p-2 text-sm leading-relaxed text-foreground outline-none placeholder:text-muted"
        />

        {/* Display message controls */}
        <div className="flex flex-wrap items-center justify-between gap-3">

          <div className="flex items-center gap-2">

            <MicrophoneButton />

            <button
              type="button"
              disabled
              aria-label="Audio attachment not yet available"
              title="Audio uploads will be enabled in Phase 1.6D"
              className="rounded-xl p-3 text-muted"
            >
              <Paperclip size={20} />
            </button>
          </div>

          <div className="flex items-center gap-3">

            <span className="hidden font-mono text-xs text-muted sm:inline">
              {APP_CONFIG.defaultModel}
            </span>

            <button
              type="submit"
              disabled={!canSend}
              aria-label="Send message"
              className="flex items-center gap-2 rounded-xl bg-primary px-4 py-3 text-sm font-semibold text-background transition-colors hover:bg-primary-hover"
            >
              <Send size={17} />

              <span>Send</span>
            </button>
          </div>
        </div>
      </form>

      {/* Display input instructions and character count */}
      <div className="mx-auto mt-2 flex max-w-4xl flex-wrap justify-between gap-2 text-xs text-muted">
        <span>Enter to send · Shift + Enter for a new line</span>

        <span>
          {draft.length.toLocaleString()} / {maxCharacters.toLocaleString()}
        </span>
      </div>
    </div>
  ); // Render the interactive message composer
}
