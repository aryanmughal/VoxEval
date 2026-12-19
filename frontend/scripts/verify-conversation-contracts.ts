
// VoxEval AI - Persistent conversation contract verification

import assert from "node:assert/strict"; // Import Node.js strict assertion utilities

import type {
  PersistentConversation,
  PersistentConversationMessage,
} from "../src/types/conversation-api.ts"; // Import persistent conversation fixture contracts

import {
  isConversationIdentifier,
  isConversationTimestamp,
  isPersistentConversation,
  isPersistentConversationMessage,
  isPersistentConversationDetail,
  isConversationListResponse,
  isConversationMessagesResponse,
} from "../src/lib/api/conversation-validators.ts"; // Import runtime response validators

import {
  normalizeConversationIdentifier,
  normalizeConversationCreateRequest,
  normalizeConversationUpdateRequest,
  normalizeConversationListQuery,
} from "../src/lib/api/conversation-input.ts"; // Import request normalization utilities

import {
  isApiError,
} from "../src/lib/api/errors.ts"; // Import structured API error identification

const CONVERSATION_ID =
  "5deb54dc-be1b-4290-8663-3e7771fbf0c4"; // Define a representative conversation identifier

const SECOND_CONVERSATION_ID =
  "6deb54dc-be1b-4290-8663-3e7771fbf0c4"; // Define a different conversation identifier

const MESSAGE_ID =
  "7deb54dc-be1b-4290-8663-3e7771fbf0c4"; // Define a representative message identifier

const TIMESTAMP =
  "2026-12-10T10:00:00.123456+00:00"; // Define a representative timezone-aware backend timestamp

const CONVERSATION: PersistentConversation = {
  id: CONVERSATION_ID, // Assign the conversation identifier
  title: "Persistent conversation verification", // Assign a representative conversation title
  model: "qwen2.5:3b", // Assign the configured local language model
  system_prompt: "You are a helpful AI assistant.", // Assign a representative system instruction
  created_at: TIMESTAMP, // Assign the creation timestamp
  updated_at: TIMESTAMP, // Assign the modification timestamp
}; // Create a valid conversation response fixture

const MESSAGE: PersistentConversationMessage = {
  id: MESSAGE_ID, // Assign the message identifier
  conversation_id: CONVERSATION_ID, // Associate the message with its parent conversation
  role: "assistant", // Represent an AI-generated response
  content: "Machine learning identifies patterns in data.", // Assign representative message content
  model: "qwen2.5:3b", // Assign the generating model
  latency_seconds: 12.3375, // Assign representative inference latency
  generated_tokens: 32, // Assign a representative generated token count
  tokens_per_second: 4.25, // Assign representative generation throughput
  created_at: TIMESTAMP, // Assign the message creation timestamp
}; // Create a valid message response fixture

const LIST_RESPONSE = {
  success: true, // Represent successful conversation retrieval
  count: 1, // Declare one returned conversation
  limit: 20, // Define the pagination limit
  offset: 0, // Define the pagination offset
  conversations: [CONVERSATION], // Include the valid conversation fixture
}; // Create a valid conversation listing fixture

const MESSAGE_RESPONSE = {
  success: true, // Represent successful message retrieval
  conversation_id: CONVERSATION_ID, // Identify the requested conversation
  count: 1, // Declare one returned message
  messages: [MESSAGE], // Include the valid message fixture
}; // Create a valid message listing fixture

let passed = 0; // Initialize the successful verification counter

let failed = 0; // Initialize the failed verification counter

function verify(
  name: string,
  operation: () => void,
): void {
  try {
    operation(); // Execute the verification group

    passed += 1; // Increment the successful verification counter

    console.log(`[PASS] ${name}`); // Report the successful verification
  } catch (error: unknown) {
    failed += 1; // Increment the failed verification counter

    console.error(`[FAIL] ${name}`); // Report the failed verification

    console.error(error); // Display the actual assertion failure
  }
}

function expectInvalidRequest(
  operation: () => unknown,
): void {
  assert.throws(
    operation,
    (error: unknown) =>
      isApiError(error) &&
      error.code === "invalid_request",
  ); // Require a structured invalid-request error
}

verify("01 - Valid conversation identifiers", () => {
  assert.equal(isConversationIdentifier(CONVERSATION_ID), true); // Accept a valid UUID-shaped identifier

  assert.equal(isConversationIdentifier(CONVERSATION_ID.toUpperCase()), true); // Accept uppercase UUID characters
});

verify("02 - Invalid conversation identifiers", () => {
  for (const value of ["", "demo-001", "../health", null, 123]) {
    assert.equal(isConversationIdentifier(value), false); // Reject malformed and non-string identifiers
  }
});

verify("03 - Valid timezone-aware timestamps", () => {
  assert.equal(isConversationTimestamp(TIMESTAMP), true); // Accept Python-style microsecond timestamps

  assert.equal(isConversationTimestamp("2026-12-10T10:00:00Z"), true); // Accept UTC timestamps

  assert.equal(isConversationTimestamp("2026-12-10T15:30:00+05:30"), true); // Accept explicit timezone offsets

  assert.equal(isConversationTimestamp("2024-02-29T10:00:00Z"), true); // Accept a valid leap-year date
});

verify("04 - Invalid timestamps", () => {
  for (const value of [
    "invalid",
    "2026-12-10",
    "2026-12-10T10:00:00",
    "2026-02-30T10:00:00Z",
    "2026-12-10T25:00:00Z",
    "2026-12-10T10:00:00+25:00",
    null,
  ]) {
    assert.equal(isConversationTimestamp(value), false); // Reject invalid or timezone-free timestamps
  }
});

verify("05 - Valid persistent conversation", () => {
  assert.equal(isPersistentConversation(CONVERSATION), true); // Accept a complete conversation response
});

verify("06 - Missing conversation properties", () => {
  const incomplete = {
    id: CONVERSATION_ID,
    title: "Incomplete conversation",
  }; // Create an incomplete response fixture

  assert.equal(isPersistentConversation(incomplete), false); // Reject missing required conversation fields
});

verify("07 - Invalid conversation field values", () => {
  assert.equal(isPersistentConversation({ ...CONVERSATION, title: "   " }), false); // Reject blank titles

  assert.equal(isPersistentConversation({ ...CONVERSATION, model: null }), false); // Reject missing model metadata

  assert.equal(isPersistentConversation({ ...CONVERSATION, system_prompt: "" }), false); // Reject empty system instructions
});

verify("08 - Valid persistent message", () => {
  assert.equal(isPersistentConversationMessage(MESSAGE), true); // Accept a valid assistant message
});

verify("09 - Supported message roles", () => {
  for (const role of ["system", "user", "assistant"]) {
    assert.equal(isPersistentConversationMessage({ ...MESSAGE, role }), true); // Accept every supported message role
  }

  assert.equal(isPersistentConversationMessage({ ...MESSAGE, role: "unknown" }), false); // Reject unsupported message roles
});

verify("10 - Nullable scientific message measurements", () => {
  const userMessage = {
    ...MESSAGE,
    role: "user",
    model: null,
    latency_seconds: null,
    generated_tokens: null,
    tokens_per_second: null,
  }; // Create a user message without inference measurements

  assert.equal(isPersistentConversationMessage(userMessage), true); // Preserve unavailable measurements as null
});

verify("11 - Invalid scientific message measurements", () => {
  for (const value of [-1, NaN, Infinity, "12.5"]) {
    assert.equal(isPersistentConversationMessage({ ...MESSAGE, latency_seconds: value }), false); // Reject invalid latency values

    assert.equal(isPersistentConversationMessage({ ...MESSAGE, tokens_per_second: value }), false); // Reject invalid throughput values
  }

  assert.equal(isPersistentConversationMessage({ ...MESSAGE, generated_tokens: 1.5 }), false); // Reject fractional token counts

  assert.equal(isPersistentConversationMessage({ ...MESSAGE, generated_tokens: -1 }), false); // Reject negative token counts
});

verify("12 - Zero measurements remain valid", () => {
  assert.equal(isPersistentConversationMessage({
    ...MESSAGE,
    latency_seconds: 0,
    generated_tokens: 0,
    tokens_per_second: 0,
  }), true); // Distinguish valid recorded zero values from missing measurements
});

verify("13 - Valid conversation detail", () => {
  assert.equal(isPersistentConversationDetail({
    ...CONVERSATION,
    messages: [MESSAGE],
  }), true); // Accept a complete conversation with valid history
});

verify("14 - Empty conversation history", () => {
  assert.equal(isPersistentConversationDetail({
    ...CONVERSATION,
    messages: [],
  }), true); // Accept a newly created conversation without messages
});

verify("15 - Conversation message ownership validation", () => {
  assert.equal(isPersistentConversationDetail({
    ...CONVERSATION,
    messages: [{ ...MESSAGE, conversation_id: SECOND_CONVERSATION_ID }],
  }), false); // Reject messages associated with another conversation
});

verify("16 - Duplicate message identifier validation", () => {
  assert.equal(isPersistentConversationDetail({
    ...CONVERSATION,
    messages: [MESSAGE, MESSAGE],
  }), false); // Reject duplicate messages within a conversation
});

verify("17 - Valid conversation listing", () => {
  assert.equal(isConversationListResponse(LIST_RESPONSE), true); // Accept a valid paginated conversation response
});

verify("18 - Empty conversation listing", () => {
  assert.equal(isConversationListResponse({
    ...LIST_RESPONSE,
    count: 0,
    conversations: [],
  }), true); // Accept a database page containing no conversations
});

verify("19 - Conversation count consistency", () => {
  assert.equal(isConversationListResponse({
    ...LIST_RESPONSE,
    count: 2,
  }), false); // Reject a declared count that differs from the returned collection
});

verify("20 - Invalid pagination response metadata", () => {
  for (const limit of [0, -1, 101, 1.5]) {
    assert.equal(isConversationListResponse({
      ...LIST_RESPONSE,
      limit,
    }), false); // Reject invalid pagination limits
  }

  assert.equal(isConversationListResponse({
    ...LIST_RESPONSE,
    offset: -1,
  }), false); // Reject a negative pagination offset
});

verify("21 - Duplicate conversation identifiers", () => {
  assert.equal(isConversationListResponse({
    ...LIST_RESPONSE,
    count: 2,
    conversations: [CONVERSATION, CONVERSATION],
  }), false); // Reject duplicate conversations within a page
});

verify("22 - Valid message listing", () => {
  assert.equal(isConversationMessagesResponse(MESSAGE_RESPONSE), true); // Accept a valid message collection

  assert.equal(isConversationMessagesResponse({
    ...MESSAGE_RESPONSE,
    count: 0,
    messages: [],
  }), true); // Accept an empty message collection
});

verify("23 - Invalid message listing consistency", () => {
  assert.equal(isConversationMessagesResponse({
    ...MESSAGE_RESPONSE,
    count: 2,
  }), false); // Reject inconsistent message counts

  assert.equal(isConversationMessagesResponse({
    ...MESSAGE_RESPONSE,
    messages: [{ ...MESSAGE, conversation_id: SECOND_CONVERSATION_ID }],
  }), false); // Reject messages belonging to another conversation

  assert.equal(isConversationMessagesResponse({
    ...MESSAGE_RESPONSE,
    count: 2,
    messages: [MESSAGE, MESSAGE],
  }), false); // Reject duplicate message identifiers
});

verify("24 - Conversation creation defaults", () => {
  assert.deepEqual(
    normalizeConversationCreateRequest(),
    {},
  ); // Preserve omitted properties for backend default handling

  assert.deepEqual(
    normalizeConversationCreateRequest({ model: null }),
    { model: null },
  ); // Preserve an explicit default model request
});

verify("25 - Conversation creation normalization", () => {
  assert.deepEqual(
    normalizeConversationCreateRequest({
      title: "  Research conversation  ",
      model: " qwen2.5:3b ",
      system_prompt: " Explain clearly. ",
    }),
    {
      title: "Research conversation",
      model: "qwen2.5:3b",
      system_prompt: "Explain clearly.",
    },
  ); // Verify normalization of every supported creation property
});

verify("26 - Invalid conversation creation input", () => {
  expectInvalidRequest(() =>
    normalizeConversationCreateRequest({ title: "   " }),
  ); // Reject blank conversation titles

  expectInvalidRequest(() =>
    normalizeConversationCreateRequest({ title: "a".repeat(201) }),
  ); // Reject excessively long conversation titles

  expectInvalidRequest(() =>
    normalizeConversationCreateRequest({ model: "a".repeat(101) }),
  ); // Reject excessively long model identifiers

  expectInvalidRequest(() =>
    normalizeConversationCreateRequest({ system_prompt: "a".repeat(5001) }),
  ); // Reject excessively long system instructions

  assert.equal(
    normalizeConversationCreateRequest({ title: "🙂".repeat(200) }).title,
    "🙂".repeat(200),
  ); // Verify Unicode code-point length compatibility
});

verify("27 - Conversation update normalization", () => {
  assert.deepEqual(
    normalizeConversationUpdateRequest({
      title: "  Updated research title  ",
    }),
    {
      title: "Updated research title",
    },
  ); // Verify normalized conversation renaming

  expectInvalidRequest(() =>
    normalizeConversationUpdateRequest({ title: "" }),
  ); // Reject an empty replacement title
});

verify("28 - Pagination query normalization", () => {
  assert.deepEqual(
    normalizeConversationListQuery(),
    { limit: 20, offset: 0 },
  ); // Verify default pagination values

  assert.deepEqual(
    normalizeConversationListQuery({ limit: 10, offset: 30 }),
    { limit: 10, offset: 30 },
  ); // Verify explicitly supplied pagination values
});

verify("29 - Invalid pagination query input", () => {
  for (const limit of [0, -1, 101, 1.5, NaN, Infinity]) {
    expectInvalidRequest(() =>
      normalizeConversationListQuery({ limit }),
    ); // Reject invalid pagination limits
  }

  for (const offset of [-1, 1.5, NaN, Infinity]) {
    expectInvalidRequest(() =>
      normalizeConversationListQuery({ offset }),
    ); // Reject invalid pagination offsets
  }
});

verify("30 - Safe identifiers and unsupported request fields", () => {
  assert.equal(
    normalizeConversationIdentifier(CONVERSATION_ID),
    CONVERSATION_ID,
  ); // Preserve a valid conversation identifier

  expectInvalidRequest(() =>
    normalizeConversationIdentifier("../health"),
  ); // Reject unsafe endpoint path input

  const unexpectedRequest = {
    title: "Valid title",
    unexpected: true,
  }; // Create a request containing an unsupported property

  expectInvalidRequest(() =>
    normalizeConversationCreateRequest(unexpectedRequest),
  ); // Reject unsupported creation request properties

  expectInvalidRequest(() =>
    normalizeConversationUpdateRequest(unexpectedRequest),
  ); // Reject unsupported update request properties
});

console.log("\n========================================"); // Display the verification summary separator

console.log(`Passed verification groups: ${passed}`); // Display the successful verification count

console.log(`Failed verification groups: ${failed}`); // Display the failed verification count

console.log(`Total verification groups: ${passed + failed}`); // Display the complete verification count

console.log("========================================"); // Display the closing summary separator

if (failed > 0) {
  process.exitCode = 1; // Signal unsuccessful automated verification
} else {
  console.log("ALL CONVERSATION CONTRACT CHECKS PASSED"); // Confirm complete verification success
}
