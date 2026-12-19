
// VoxEval AI - Persistent conversation state verification

import assert from "node:assert/strict"; // Import strict Node.js assertions

import {
  normalizePageSize,
  createInitialConversationState,
  mergeConversationPages,
  upsertConversation,
  removeConversation,
  normalizeConversationError,
  isCancelledConversationError,
  isCurrentRequest,
  calculateNextOffset,
  hasAdditionalPage,
} from "../src/lib/persistentConversationState.ts"; // Import reusable persistent state utilities

import {
  ApiError,
} from "../src/lib/api/errors.ts"; // Import structured API error construction

import type {
  PersistentConversation,
} from "../src/types/conversation-api.ts"; // Import the persistent conversation contract

const TIMESTAMP =
  "2026-12-10T10:00:00.000000+00:00"; // Define a representative timezone-aware timestamp

const CONVERSATION_A: PersistentConversation = {
  id: "5deb54dc-be1b-4290-8663-3e7771fbf0c4", // Assign the first conversation identifier

  title: "Conversation A", // Assign the first conversation title

  model: "qwen2.5:3b", // Assign the configured language model

  system_prompt: "Explain clearly.", // Assign the conversation instruction

  created_at: TIMESTAMP, // Assign the creation timestamp

  updated_at: TIMESTAMP, // Assign the modification timestamp
};

const CONVERSATION_B: PersistentConversation = {
  ...CONVERSATION_A, // Reuse common conversation metadata

  id: "6deb54dc-be1b-4290-8663-3e7771fbf0c4", // Assign the second conversation identifier

  title: "Conversation B", // Assign the second conversation title
};

const CONVERSATION_C: PersistentConversation = {
  ...CONVERSATION_A, // Reuse common conversation metadata

  id: "7deb54dc-be1b-4290-8663-3e7771fbf0c4", // Assign the third conversation identifier

  title: "Conversation C", // Assign the third conversation title
};

let passed =
  0; // Initialize the successful verification counter

let failed =
  0; // Initialize the failed verification counter

function verify(
  name: string,
  operation: () => void,
): void {

  try {
    operation(); // Execute the verification group

    passed +=
      1; // Record successful verification

    console.log(
      `[PASS] ${name}`,
    ); // Display the successful verification result

  } catch (error: unknown) {

    failed +=
      1; // Record unsuccessful verification

    console.error(
      `[FAIL] ${name}`,
    ); // Display the failed verification result

    console.error(
      error,
    ); // Display the actual failure details
  }
}

verify("01 - Default page size", () => {

  assert.equal(
    normalizePageSize(),
    20,
  ); // Verify the default pagination size
});

verify("02 - Valid custom page sizes", () => {

  for (const value of [1, 10, 20, 50, 100]) {

    assert.equal(
      normalizePageSize(value),
      value,
    ); // Verify valid custom pagination sizes
  }
});

verify("03 - Invalid page sizes", () => {

  for (const value of [0, -1, 101, 1.5, NaN, Infinity]) {

    assert.equal(
      normalizePageSize(value),
      20,
    ); // Verify safe fallback for invalid pagination sizes
  }
});

verify("04 - Initial conversation collection", () => {

  const state =
    createInitialConversationState(); // Create a new initial state

  assert.deepEqual(
    state.conversations,
    [],
  ); // Verify the initial collection is empty
});

verify("05 - Initial conversation selection", () => {

  const state =
    createInitialConversationState(); // Create a new initial state

  assert.equal(
    state.activeConversationId,
    null,
  ); // Verify no conversation is initially selected

  assert.equal(
    state.activeConversation,
    null,
  ); // Verify no conversation details are initially loaded
});

verify("06 - Initial loading states", () => {

  const state =
    createInitialConversationState(); // Create a new initial state

  assert.equal(
    state.listStatus,
    "idle",
  ); // Verify the initial listing status

  assert.equal(
    state.detailStatus,
    "idle",
  ); // Verify the initial detail status

  assert.equal(
    state.isLoadingMore,
    false,
  ); // Verify pagination is initially inactive
});

verify("07 - Initial error states", () => {

  const state =
    createInitialConversationState(); // Create a new initial state

  assert.equal(state.listError, null); // Verify no initial listing error

  assert.equal(state.detailError, null); // Verify no initial detail error

  assert.equal(state.mutationError, null); // Verify no initial mutation error
});

verify("08 - Initial mutation and pagination", () => {

  const state =
    createInitialConversationState(); // Create a new initial state

  assert.equal(state.mutation, null); // Verify no initial mutation

  assert.equal(state.nextOffset, 0); // Verify the initial pagination offset

  assert.equal(state.hasMore, false); // Verify pagination initially remains disabled
});

verify("09 - Independent initial state instances", () => {

  const first =
    createInitialConversationState(); // Create the first state instance

  const second =
    createInitialConversationState(); // Create the second state instance

  first.conversations.push(
    CONVERSATION_A,
  ); // Modify only the first instance

  assert.deepEqual(
    second.conversations,
    [],
  ); // Verify the second instance remains independent
});

verify("10 - Merge independent conversation pages", () => {

  const result =
    mergeConversationPages(
      [CONVERSATION_A],
      [CONVERSATION_B],
    ); // Merge two independent conversation pages

  assert.deepEqual(
    result,
    [CONVERSATION_A, CONVERSATION_B],
  ); // Verify both conversations remain available
});

verify("11 - Duplicate conversation prevention", () => {

  const result =
    mergeConversationPages(
      [CONVERSATION_A, CONVERSATION_B],
      [CONVERSATION_B, CONVERSATION_C],
    ); // Merge overlapping conversation pages

  assert.equal(
    result.length,
    3,
  ); // Verify duplicate conversation identifiers are removed

  assert.deepEqual(
    result,
    [CONVERSATION_A, CONVERSATION_B, CONVERSATION_C],
  ); // Verify conversation ordering is preserved
});

verify("12 - Incoming metadata replacement", () => {

  const updated = {
    ...CONVERSATION_A,
    title: "Updated conversation A",
  }; // Create an updated representation of conversation A

  const result =
    mergeConversationPages(
      [CONVERSATION_A],
      [updated],
    ); // Merge the updated conversation metadata

  assert.deepEqual(
    result,
    [updated],
  ); // Verify incoming metadata replaces the existing representation
});

verify("13 - Empty page merging", () => {

  assert.deepEqual(
    mergeConversationPages(
      [CONVERSATION_A],
      [],
    ),
    [CONVERSATION_A],
  ); // Verify an empty incoming page preserves existing records
});

verify("14 - Merge does not mutate inputs", () => {

  const existing =
    [CONVERSATION_A]; // Create an existing conversation collection

  const incoming =
    [CONVERSATION_B]; // Create an incoming conversation collection

  mergeConversationPages(
    existing,
    incoming,
  ); // Execute page merging

  assert.deepEqual(existing, [CONVERSATION_A]); // Verify the existing input remains unchanged

  assert.deepEqual(incoming, [CONVERSATION_B]); // Verify the incoming input remains unchanged
});

verify("15 - Insert new conversation", () => {

  const result =
    upsertConversation(
      [CONVERSATION_A],
      CONVERSATION_B,
    ); // Insert a newly created conversation

  assert.deepEqual(
    result,
    [CONVERSATION_B, CONVERSATION_A],
  ); // Verify the new conversation appears first
});

verify("16 - Update existing conversation", () => {

  const updated = {
    ...CONVERSATION_B,
    title: "Renamed conversation B",
  }; // Create updated conversation metadata

  const result =
    upsertConversation(
      [CONVERSATION_A, CONVERSATION_B],
      updated,
    ); // Update the existing conversation

  assert.deepEqual(
    result,
    [updated, CONVERSATION_A],
  ); // Verify the updated conversation appears first without duplication
});

verify("17 - Remove selected conversation", () => {

  const result =
    removeConversation(
      [CONVERSATION_A, CONVERSATION_B],
      CONVERSATION_A.id,
    ); // Remove the requested conversation

  assert.deepEqual(
    result,
    [CONVERSATION_B],
  ); // Verify unrelated conversations remain available
});

verify("18 - Remove nonexistent conversation", () => {

  const result =
    removeConversation(
      [CONVERSATION_A],
      CONVERSATION_B.id,
    ); // Attempt removal of an unavailable identifier

  assert.deepEqual(
    result,
    [CONVERSATION_A],
  ); // Verify the existing conversation remains unchanged
});

verify("19 - Structured API error normalization", () => {

  const error =
    new ApiError({
      code: "http_error",
      message: "Conversation not found.",
      status: 404,
    }); // Construct a representative backend error

  assert.deepEqual(
    normalizeConversationError(error),
    {
      code: "http_error",
      message: "Conversation not found.",
      status: 404,
    },
  ); // Verify structured API error information is preserved
});

verify("20 - Unexpected error normalization", () => {

  const result =
    normalizeConversationError(
      new Error("Internal implementation details"),
    ); // Normalize an unexpected application error

  assert.equal(
    result.code,
    "unknown_error",
  ); // Verify the unexpected error classification

  assert.equal(
    result.message.includes("Internal implementation details"),
    false,
  ); // Verify internal implementation details are not exposed
});

verify("21 - Cancellation error identification", () => {

  const cancelled =
    new ApiError({
      code: "cancelled",
      message: "Request cancelled.",
    }); // Construct an intentional cancellation error

  const timeout =
    new ApiError({
      code: "timeout",
      message: "Request timed out.",
    }); // Construct a request timeout error

  assert.equal(
    isCancelledConversationError(cancelled),
    true,
  ); // Verify intentional cancellation is identified

  assert.equal(
    isCancelledConversationError(timeout),
    false,
  ); // Verify timeouts remain distinguishable from cancellation
});

verify("22 - Current request acceptance", () => {

  const controller =
    new AbortController(); // Create an active request controller

  assert.equal(
    isCurrentRequest(
      5,
      5,
      controller.signal,
    ),
    true,
  ); // Verify the latest active request is accepted
});

verify("23 - Obsolete request rejection", () => {

  const controller =
    new AbortController(); // Create an active request controller

  assert.equal(
    isCurrentRequest(
      4,
      5,
      controller.signal,
    ),
    false,
  ); // Verify an obsolete request is rejected
});

verify("24 - Cancelled request rejection", () => {

  const controller =
    new AbortController(); // Create a request controller

  controller.abort(); // Cancel the request

  assert.equal(
    isCurrentRequest(
      5,
      5,
      controller.signal,
    ),
    false,
  ); // Verify cancelled requests are rejected even when identifiers match
});

verify("25 - Pagination offset and completion", () => {

  assert.equal(
    calculateNextOffset(0, 20),
    20,
  ); // Verify the first page offset

  assert.equal(
    calculateNextOffset(20, 7),
    27,
  ); // Verify partial page offset advancement

  assert.equal(
    calculateNextOffset(40, 0),
    40,
  ); // Verify an empty page does not advance the offset

  assert.equal(
    hasAdditionalPage(20, 20),
    true,
  ); // Verify a full page may have a successor

  assert.equal(
    hasAdditionalPage(7, 20),
    false,
  ); // Verify a partial page terminates pagination

  assert.equal(
    hasAdditionalPage(0, 20),
    false,
  ); // Verify an empty page terminates pagination
});

console.log(
  "\n========================================",
); // Display the verification summary separator

console.log(
  `Passed verification groups: ${passed}`,
); // Display the successful verification count

console.log(
  `Failed verification groups: ${failed}`,
); // Display the failed verification count

console.log(
  `Total verification groups: ${passed + failed}`,
); // Display the complete verification count

console.log(
  "========================================",
); // Display the closing summary separator

if (failed > 0) {

  process.exitCode =
    1; // Signal unsuccessful automated verification

} else {

  console.log(
    "ALL PERSISTENT CONVERSATION STATE CHECKS PASSED",
  ); // Confirm successful state utility verification
}
