
"use client"; // Enable client-side React state management

import { useState } from "react"; // Import React state management

import { APP_CONFIG } from "@/lib/config"; // Import application configuration

import type {
  ConversationMessage,
} from "@/types/conversation"; // Import the existing message type

type MessageStore = Record<string, ConversationMessage[]>; // Associate message histories with conversation identifiers

export function useDemoConversation() {
  const [messageStore, setMessageStore] =
    useState<MessageStore>({}); // Store separate message histories for each conversation

  function getMessages(conversationId: string) {
    return messageStore[conversationId] ?? []; // Return the selected conversation history
  }

  function sendMessage(conversationId: string, content: string) {
    const prompt = content.trim(); // Remove unnecessary surrounding whitespace

    if (!prompt || prompt.length > 10000) {
      return; // Reject empty or excessively long messages
    }

    const timestamp = new Date().toISOString(); // Generate the current UTC timestamp

    const userMessage: ConversationMessage = {
      id: crypto.randomUUID(), // Generate a unique message identifier
      conversation_id: conversationId, // Associate the message with its conversation
      role: "user", // Identify the user message
      content: prompt, // Store the submitted text
      model: null, // User messages do not require an inference model
      latency_seconds: null, // No inference latency is available
      generated_tokens: null, // No generated tokens are available
      tokens_per_second: null, // No generation throughput is available
      created_at: timestamp, // Record the message creation time
    };

    const assistantMessage: ConversationMessage = {
      id: crypto.randomUUID(), // Generate a unique assistant message identifier
      conversation_id: conversationId, // Associate the response with its conversation
      role: "assistant", // Identify the simulated assistant
      content:
        "This is a simulated response from the VoxEval AI frontend. Real language model inference will be connected in Phase 1.6C.", // Clearly identify the temporary response
      model: APP_CONFIG.defaultModel, // Store the configured target model
      latency_seconds: null, // Do not fabricate inference latency
      generated_tokens: null, // Do not fabricate token measurements
      tokens_per_second: null, // Do not fabricate generation throughput
      created_at: timestamp, // Record the response creation time
    };

    setMessageStore((previous) => ({
      ...previous, // Preserve all existing conversation histories
      [conversationId]: [
        ...(previous[conversationId] ?? []), // Preserve the selected conversation history
        userMessage, // Append the submitted message
        assistantMessage, // Append the simulated response
      ],
    }));
  }

  return {
    getMessages, // Expose the conversation history accessor
    sendMessage, // Expose the message submission function
  };
}
