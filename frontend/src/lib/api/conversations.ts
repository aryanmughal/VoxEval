
// VoxEval AI - Persistent conversation API client

import type {
    ConversationCreateRequest,
    ConversationUpdateRequest,
    ConversationListQuery,
    ConversationListResponse,
    ConversationMessagesResponse,
    PersistentConversation,
    PersistentConversationDetail,
  } from "../../types/conversation-api.ts"; // Import the validated persistent conversation contracts

  import {
    requestJson,
    requestNoContent,
  } from "./client.ts"; // Reuse the centralized HTTP communication architecture

  import {
    ApiError,
  } from "./errors.ts"; // Reuse structured API error handling

  import {
    normalizeConversationIdentifier,
    normalizeConversationCreateRequest,
    normalizeConversationUpdateRequest,
    normalizeConversationListQuery,
  } from "./conversation-input.ts"; // Import request normalization utilities

  import {
    isPersistentConversation,
    isPersistentConversationDetail,
    isConversationListResponse,
    isConversationMessagesResponse,
  } from "./conversation-validators.ts"; // Import runtime response validators

  const CONVERSATION_ENDPOINT =
    "/api/v1/conversations"; // Define the common backend conversation endpoint

  export interface ConversationRequestOptions {
    signal?: AbortSignal; // Support cancellation by the calling frontend component

    timeoutMs?: number; // Allow a custom request timeout

    fetcher?: typeof fetch; // Allow an injected HTTP implementation for testing
  }

  function conversationPath(
    conversationId: string,
  ): string {
    const normalizedId =
      normalizeConversationIdentifier(conversationId); // Validate the identifier before constructing the endpoint

    return `${CONVERSATION_ENDPOINT}/${encodeURIComponent(normalizedId)}`; // Construct a safe conversation-specific endpoint
  }

  function requireStatus(
    actualStatus: number,
    expectedStatus: number,
  ): void {
    if (actualStatus !== expectedStatus) {
      throw new ApiError({
        code: "invalid_response", // Classify an unexpected successful HTTP response

        message: `Expected HTTP ${expectedStatus}, received HTTP ${actualStatus}.`, // Explain the response status mismatch

        status: actualStatus, // Preserve the actual HTTP status
      });
    }
  }

  function requireConversationIdentity(
    actualId: string,
    expectedId: string,
  ): void {
    if (actualId !== expectedId) {
      throw new ApiError({
        code: "invalid_response", // Classify an inconsistent conversation response

        message: "The returned conversation identifier does not match the requested identifier.", // Explain the identity mismatch
      });
    }
  }

  export async function createConversation(
    request: ConversationCreateRequest = {},
    options: ConversationRequestOptions = {},
  ): Promise<PersistentConversation> {
    const normalizedRequest =
      normalizeConversationCreateRequest(request); // Validate and normalize the creation request

    const result =
      await requestJson<PersistentConversation>(
        CONVERSATION_ENDPOINT,
        {
          ...options, // Preserve optional timeout and cancellation configuration

          method: "POST", // Request creation of a persistent conversation

          body: normalizedRequest, // Send the validated creation properties

          validator: isPersistentConversation, // Validate the returned conversation object
        },
      );

    requireStatus(result.status, 201); // Require the backend creation success status

    return result.data; // Return the newly created persistent conversation
  }

  export async function listConversations(
    query: ConversationListQuery = {},
    options: ConversationRequestOptions = {},
  ): Promise<ConversationListResponse> {
    const normalizedQuery =
      normalizeConversationListQuery(query); // Validate pagination values and apply defaults

    const parameters = new URLSearchParams({
      limit: String(normalizedQuery.limit), // Encode the requested page size

      offset: String(normalizedQuery.offset), // Encode the requested starting position
    });

    const path =
      `${CONVERSATION_ENDPOINT}?${parameters.toString()}`; // Construct the paginated listing endpoint

    const result =
      await requestJson<ConversationListResponse>(
        path,
        {
          ...options, // Preserve optional request configuration

          method: "GET", // Retrieve existing conversations

          validator: isConversationListResponse, // Validate the complete listing response
        },
      );

    requireStatus(result.status, 200); // Require the successful retrieval status

    if (
      result.data.limit !== normalizedQuery.limit ||
      result.data.offset !== normalizedQuery.offset
    ) {
      throw new ApiError({
        code: "invalid_response", // Classify inconsistent pagination metadata

        message: "Returned pagination metadata does not match the requested page.", // Explain the pagination mismatch

        status: result.status, // Preserve the response status
      });
    }

    return result.data; // Return the validated paginated conversation collection
  }

  export async function getConversation(
    conversationId: string,
    options: ConversationRequestOptions = {},
  ): Promise<PersistentConversationDetail> {
    const path =
      conversationPath(conversationId); // Validate the identifier and construct the endpoint

    const result =
      await requestJson<PersistentConversationDetail>(
        path,
        {
          ...options, // Preserve optional request configuration

          method: "GET", // Retrieve a persistent conversation and its history

          validator: isPersistentConversationDetail, // Validate conversation details and stored messages
        },
      );

    requireStatus(result.status, 200); // Require the successful retrieval status

    requireConversationIdentity(
      result.data.id,
      conversationId,
    ); // Verify that the returned conversation is the requested conversation

    return result.data; // Return the validated conversation detail
  }

  export async function renameConversation(
    conversationId: string,
    request: ConversationUpdateRequest,
    options: ConversationRequestOptions = {},
  ): Promise<PersistentConversation> {
    const path =
      conversationPath(conversationId); // Validate the identifier and construct the endpoint

    const normalizedRequest =
      normalizeConversationUpdateRequest(request); // Validate and normalize the replacement title

    const result =
      await requestJson<PersistentConversation>(
        path,
        {
          ...options, // Preserve optional request configuration

          method: "PATCH", // Request a partial conversation update

          body: normalizedRequest, // Send the validated replacement title

          validator: isPersistentConversation, // Validate the updated conversation
        },
      );

    requireStatus(result.status, 200); // Require the successful update status

    requireConversationIdentity(
      result.data.id,
      conversationId,
    ); // Verify that the backend updated the expected conversation

    if (result.data.title !== normalizedRequest.title) {
      throw new ApiError({
        code: "invalid_response", // Classify an inconsistent update response

        message: "The returned conversation title does not match the requested title.", // Explain the unexpected title

        status: result.status, // Preserve the response status
      });
    }

    return result.data; // Return the validated updated conversation
  }

  export async function deleteConversation(
    conversationId: string,
    options: ConversationRequestOptions = {},
  ): Promise<void> {
    const path =
      conversationPath(conversationId); // Validate the identifier before requesting deletion

    await requestNoContent(
      path,
      {
        ...options, // Preserve optional timeout and cancellation configuration

        method: "DELETE", // Request deletion of the persistent conversation
      },
    ); // Require successful HTTP 204 completion without a JSON response body
  }

  export async function getConversationMessages(
    conversationId: string,
    options: ConversationRequestOptions = {},
  ): Promise<ConversationMessagesResponse> {
    const path =
      `${conversationPath(conversationId)}/messages`; // Construct the conversation message retrieval endpoint

    const result =
      await requestJson<ConversationMessagesResponse>(
        path,
        {
          ...options, // Preserve optional request configuration

          method: "GET", // Retrieve the stored message collection

          validator: isConversationMessagesResponse, // Validate the message response and parent identifiers
        },
      );

    requireStatus(result.status, 200); // Require the successful message retrieval status

    requireConversationIdentity(
      result.data.conversation_id,
      conversationId,
    ); // Verify that the message collection belongs to the requested conversation

    return result.data; // Return the validated persistent message collection
  }
