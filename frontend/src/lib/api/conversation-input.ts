
// VoxEval AI - Persistent conversation request normalization

import {
    CONVERSATION_LIMITS,
  } from "../../types/conversation-api.ts"; // Import backend-compatible request limits

  import type {
    ConversationCreateRequest,
    ConversationUpdateRequest,
    ConversationListQuery,
    NormalizedConversationListQuery,
  } from "../../types/conversation-api.ts"; // Import conversation request contracts

  import {
    ApiError,
  } from "./errors.ts"; // Reuse the existing structured API error architecture

  import {
    isConversationIdentifier,
    isConversationRecord,
    isNonNegativeSafeInteger,
  } from "./conversation-validators.ts"; // Import reusable runtime validation utilities

  function invalidRequest(
    message: string,
  ): never {
    throw new ApiError({
      code: "invalid_request", // Classify the failure as an invalid API request
      message, // Preserve a meaningful validation error message
    }); // Reject invalid requests before performing network communication
  }

  function normalizeRequiredText(
    value: unknown,
    fieldName: string,
    maxLength: number,
  ): string {
    if (typeof value !== "string") {
      return invalidRequest(
        `${fieldName} must be a string.`,
      ); // Reject values that are not strings
    }

    const normalized =
      value.trim(); // Remove surrounding whitespace

    const characterCount =
      Array.from(normalized).length; // Count Unicode code points consistently with Python string length

    if (characterCount === 0) {
      return invalidRequest(
        `${fieldName} cannot be empty.`,
      ); // Reject blank input
    }

    if (characterCount > maxLength) {
      return invalidRequest(
        `${fieldName} must not exceed ${maxLength} characters.`,
      ); // Enforce the corresponding backend length restriction
    }

    return normalized; // Return the validated and normalized string
  }

  export function normalizeConversationIdentifier(
    value: unknown,
  ): string {
    if (!isConversationIdentifier(value)) {
      return invalidRequest(
        "Invalid conversation identifier.",
      ); // Reject malformed identifiers before constructing endpoint paths
    }

    return value; // Preserve the exact backend identifier
  }

  export function normalizeConversationCreateRequest(
    request: ConversationCreateRequest = {},
  ): ConversationCreateRequest {
    if (!isConversationRecord(request)) {
      return invalidRequest(
        "Conversation creation request must be an object.",
      ); // Reject invalid request containers
    }

    const allowedFields = new Set([
      "title",
      "model",
      "system_prompt",
    ]); // Define the supported conversation creation properties

    for (const field of Object.keys(request)) {
      if (!allowedFields.has(field)) {
        return invalidRequest(
          `Unsupported conversation creation field: ${field}.`,
        ); // Reject unexpected request properties
      }
    }

    const normalized: ConversationCreateRequest =
      {}; // Initialize the normalized creation request

    if (request.title !== undefined) {
      normalized.title = normalizeRequiredText(
        request.title,
        "Conversation title",
        CONVERSATION_LIMITS.titleMaxLength,
      ); // Validate and normalize an explicitly supplied title
    }

    if (request.model === null) {
      normalized.model = null; // Preserve an explicit request for the backend default model
    } else if (request.model !== undefined) {
      normalized.model = normalizeRequiredText(
        request.model,
        "Model",
        CONVERSATION_LIMITS.modelMaxLength,
      ); // Validate an explicitly selected model
    }

    if (request.system_prompt !== undefined) {
      normalized.system_prompt = normalizeRequiredText(
        request.system_prompt,
        "System prompt",
        CONVERSATION_LIMITS.systemPromptMaxLength,
      ); // Validate a custom system instruction
    }

    return normalized; // Preserve omitted fields so the backend can apply its defaults
  }

  export function normalizeConversationUpdateRequest(
    request: ConversationUpdateRequest,
  ): ConversationUpdateRequest {
    if (!isConversationRecord(request)) {
      return invalidRequest(
        "Conversation update request must be an object.",
      ); // Reject invalid update request containers
    }

    for (const field of Object.keys(request)) {
      if (field !== "title") {
        return invalidRequest(
          `Unsupported conversation update field: ${field}.`,
        ); // Prevent modification of unsupported conversation properties
      }
    }

    return {
      title: normalizeRequiredText(
        request.title,
        "Conversation title",
        CONVERSATION_LIMITS.titleMaxLength,
      ), // Require a valid replacement conversation title
    }; // Return the normalized conversation update request
  }

  export function normalizeConversationListQuery(
    query: ConversationListQuery = {},
  ): NormalizedConversationListQuery {
    if (!isConversationRecord(query)) {
      return invalidRequest(
        "Conversation pagination query must be an object.",
      ); // Reject invalid pagination query containers
    }

    for (const field of Object.keys(query)) {
      if (field !== "limit" && field !== "offset") {
        return invalidRequest(
          `Unsupported pagination field: ${field}.`,
        ); // Reject unsupported pagination parameters
      }
    }

    const limit =
      query.limit === undefined
        ? CONVERSATION_LIMITS.defaultPageSize
        : query.limit; // Apply the default pagination limit only when omitted

    const offset =
      query.offset === undefined
        ? 0
        : query.offset; // Apply the default pagination offset only when omitted

    if (
      !isNonNegativeSafeInteger(limit) ||
      limit < 1 ||
      limit > CONVERSATION_LIMITS.maxPageSize
    ) {
      return invalidRequest(
        `Conversation limit must be an integer between 1 and ${CONVERSATION_LIMITS.maxPageSize}.`,
      ); // Reject invalid pagination limits
    }

    if (!isNonNegativeSafeInteger(offset)) {
      return invalidRequest(
        "Conversation offset must be a nonnegative safe integer.",
      ); // Reject invalid pagination offsets
    }

    return {
      limit, // Return the validated pagination limit
      offset, // Return the validated pagination offset
    }; // Return the normalized pagination query
  }
