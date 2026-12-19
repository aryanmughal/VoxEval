
// VoxEval AI - Persistent conversation state contracts

import type {
    PersistentConversation,
    PersistentConversationDetail,
    ConversationCreateRequest,
  } from "./conversation-api.ts"; // Reuse the validated persistent API contracts

  import type {
    ApiErrorCode,
  } from "../lib/api/errors.ts"; // Reuse the structured API error classifications

  export type ConversationLoadingState =
    | "idle" // No request has been initiated
    | "loading" // A request is currently active
    | "success" // The request completed successfully
    | "error"; // The request failed

  export type ConversationMutation =
    | "create" // A conversation is being created
    | "rename" // A conversation is being renamed
    | "delete" // A conversation is being deleted
    | null; // No mutation is currently active

  export interface ConversationStateError {
    code: ApiErrorCode | "unknown_error"; // Store the normalized error classification

    message: string; // Store the user-readable error message

    status?: number; // Preserve the HTTP status when available
  }

  export interface PersistentConversationState {
    conversations: PersistentConversation[]; // Store the loaded conversation collection

    activeConversationId: string | null; // Identify the currently selected conversation

    activeConversation: PersistentConversationDetail | null; // Store the selected conversation and its messages

    listStatus: ConversationLoadingState; // Track conversation listing status

    detailStatus: ConversationLoadingState; // Track conversation detail status

    listError: ConversationStateError | null; // Store conversation listing failures

    detailError: ConversationStateError | null; // Store conversation detail failures

    mutationError: ConversationStateError | null; // Store conversation mutation failures

    mutation: ConversationMutation; // Identify the active mutation operation

    isLoadingMore: boolean; // Track additional page retrieval

    nextOffset: number; // Store the next backend pagination offset

    hasMore: boolean; // Indicate whether another page may be available
  }

  export interface PersistentConversationOptions {
    pageSize?: number; // Configure the number of conversations retrieved per page

    autoLoad?: boolean; // Configure automatic initial conversation loading
  }

  export interface PersistentConversationController
    extends PersistentConversationState {

    isMutating: boolean; // Indicate whether a mutation is active

    refreshConversations: () => Promise<void>; // Reload the first conversation page

    loadMoreConversations: () => Promise<void>; // Retrieve the next conversation page

    selectConversation: (
      conversationId: string,
    ) => Promise<void>; // Select and retrieve a persistent conversation

    refreshActiveConversation: () => Promise<void>; // Reload the selected conversation and its messages

    clearSelection: () => void; // Clear the current conversation selection

    createConversation: (
      request?: ConversationCreateRequest,
    ) => Promise<PersistentConversation | null>; // Create a persistent conversation

    renameConversation: (
      conversationId: string,
      title: string,
    ) => Promise<PersistentConversation | null>; // Rename a persistent conversation

    deleteConversation: (
      conversationId: string,
    ) => Promise<boolean>; // Delete a persistent conversation

    clearErrors: () => void; // Clear stored application errors
  }
