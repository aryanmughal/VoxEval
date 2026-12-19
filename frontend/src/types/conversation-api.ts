
// VoxEval AI - Persistent conversation API contracts

export const CONVERSATION_LIMITS = Object.freeze({
    titleMinLength: 1, // Define the minimum conversation title length

    titleMaxLength: 200, // Match the backend maximum conversation title length

    modelMaxLength: 100, // Match the backend maximum model identifier length

    systemPromptMaxLength: 5000, // Match the backend maximum system prompt length

    messageMaxLength: 50000, // Match the stored message content limit

    defaultPageSize: 20, // Match the default backend pagination limit

    maxPageSize: 100, // Match the maximum backend pagination limit
  }); // Prevent accidental modification of shared contract limits

  export type PersistentMessageRole =
    | "system" // Represent a system-level instruction
    | "user" // Represent a user message
    | "assistant"; // Represent an AI-generated assistant message

  export interface ConversationCreateRequest {
    title?: string; // Allow the backend to supply its default conversation title

    model?: string | null; // Allow the backend to select its configured default model

    system_prompt?: string; // Allow a custom system instruction
  }

  export interface ConversationUpdateRequest {
    title: string; // Require the new conversation title
  }

  export interface ConversationListQuery {
    limit?: number; // Specify the maximum number of conversations to retrieve

    offset?: number; // Specify the number of records to skip
  }

  export interface NormalizedConversationListQuery {
    limit: number; // Store the validated pagination limit

    offset: number; // Store the validated pagination offset
  }

  export interface PersistentConversation {
    id: string; // Store the backend-generated conversation identifier

    title: string; // Store the persistent conversation title

    model: string; // Store the selected language model

    system_prompt: string; // Store the conversation system instruction

    created_at: string; // Store the conversation creation timestamp

    updated_at: string; // Store the latest conversation modification timestamp
  }

  export interface PersistentConversationMessage {
    id: string; // Store the unique message identifier

    conversation_id: string; // Associate the message with its parent conversation

    role: PersistentMessageRole; // Identify the source of the message

    content: string; // Store the actual message text

    model: string | null; // Store the generating model when available

    latency_seconds: number | null; // Store measured inference latency when available

    generated_tokens: number | null; // Store generated token count when available

    tokens_per_second: number | null; // Store measured generation throughput when available

    created_at: string; // Store the message creation timestamp
  }

  export interface PersistentConversationDetail
    extends PersistentConversation {
    messages: PersistentConversationMessage[]; // Include the complete stored conversation history
  }

  export interface ConversationListResponse {
    success: true; // Represent a successful conversation listing operation

    count: number; // Store the number of conversations returned in this page

    limit: number; // Store the applied pagination limit

    offset: number; // Store the applied pagination offset

    conversations: PersistentConversation[]; // Store the returned persistent conversations
  }

  export interface ConversationMessagesResponse {
    success: true; // Represent a successful message retrieval operation

    conversation_id: string; // Identify the requested conversation

    count: number; // Store the number of returned messages

    messages: PersistentConversationMessage[]; // Store the persistent message history
  }
