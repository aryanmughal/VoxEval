
// VoxEval AI - Persistent conversation state utilities

import type {
    PersistentConversation,
  } from "../types/conversation-api.ts"; // Import the persistent conversation contract

  import type {
    PersistentConversationState,
    ConversationStateError,
  } from "../types/persistent-conversation.ts"; // Import frontend state contracts

  import {
    isApiError,
  } from "./api/errors.ts"; // Import structured API error identification

  export const DEFAULT_CONVERSATION_PAGE_SIZE =
    20; // Define the default conversation page size

  export function normalizePageSize(
    value?: number,
  ): number {
    if (
      typeof value !== "number" ||
      !Number.isSafeInteger(value) ||
      value < 1 ||
      value > 100
    ) {
      return DEFAULT_CONVERSATION_PAGE_SIZE; // Use the default for invalid pagination values
    }

    return value; // Return the validated page size
  }

  export function createInitialConversationState():
    PersistentConversationState {

    return {
      conversations: [], // Initialize an empty conversation collection

      activeConversationId: null, // Start without a selected conversation

      activeConversation: null, // Start without loaded conversation details

      listStatus: "idle", // Initialize the conversation listing status

      detailStatus: "idle", // Initialize the conversation detail status

      listError: null, // Start without a listing error

      detailError: null, // Start without a detail error

      mutationError: null, // Start without a mutation error

      mutation: null, // Start without an active mutation

      isLoadingMore: false, // Start without pagination activity

      nextOffset: 0, // Start pagination from the first record

      hasMore: false, // Wait for the first response before enabling pagination
    };
  }

  export function mergeConversationPages(
    existing: PersistentConversation[],
    incoming: PersistentConversation[],
  ): PersistentConversation[] {

    const records =
      new Map<string, PersistentConversation>(); // Create a collection indexed by conversation identifier

    for (const conversation of existing) {
      records.set(
        conversation.id,
        conversation,
      ); // Preserve existing conversation order
    }

    for (const conversation of incoming) {
      records.set(
        conversation.id,
        conversation,
      ); // Append new records or replace duplicate records with incoming metadata
    }

    return Array.from(
      records.values(),
    ); // Return the deduplicated conversation collection
  }

  export function upsertConversation(
    conversations: PersistentConversation[],
    conversation: PersistentConversation,
  ): PersistentConversation[] {

    return [
      conversation, // Place the newly created or updated conversation first

      ...conversations.filter(
        (item) => item.id !== conversation.id,
      ), // Remove any previous representation of the same conversation
    ];
  }

  export function removeConversation(
    conversations: PersistentConversation[],
    conversationId: string,
  ): PersistentConversation[] {

    return conversations.filter(
      (conversation) => conversation.id !== conversationId,
    ); // Remove only the conversation matching the requested identifier
  }

  export function normalizeConversationError(
    error: unknown,
  ): ConversationStateError {

    if (isApiError(error)) {
      return {
        code: error.code, // Preserve the structured API error classification

        message: error.message, // Preserve the normalized API error message

        status: error.status, // Preserve the HTTP status when available
      };
    }

    return {
      code: "unknown_error", // Classify an unexpected application failure

      message: "An unexpected conversation operation error occurred.", // Avoid exposing internal implementation details
    };
  }

  export function isCancelledConversationError(
    error: unknown,
  ): boolean {

    return (
      isApiError(error) &&
      error.code === "cancelled"
    ); // Identify intentional request cancellation
  }

  export function isCurrentRequest(
    requestId: number,
    currentRequestId: number,
    signal: AbortSignal,
  ): boolean {

    return (
      requestId === currentRequestId &&
      !signal.aborted
    ); // Accept only the latest request that has not been cancelled
  }

  export function calculateNextOffset(
    requestedOffset: number,
    returnedCount: number,
  ): number {

    return (
      requestedOffset + returnedCount
    ); // Advance by the number of records returned by the backend
  }

  export function hasAdditionalPage(
    returnedCount: number,
    pageSize: number,
  ): boolean {

    return (
      returnedCount === pageSize
    ); // A full page indicates that another page may exist
  }
