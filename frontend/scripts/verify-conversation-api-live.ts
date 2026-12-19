
// VoxEval AI - Live persistent conversation CRUD experiment

import assert from "node:assert/strict"; // Import strict assertion utilities

import { randomUUID } from "node:crypto"; // Import unique experiment identifier generation

import {
  createConversation,
  listConversations,
  getConversation,
  renameConversation,
  deleteConversation,
  getConversationMessages,
} from "../src/lib/api/conversations.ts"; // Import the actual persistent conversation API client

import {
  isApiError,
} from "../src/lib/api/errors.ts"; // Import structured API error identification

import type {
  ConversationRequestOptions,
} from "../src/lib/api/conversations.ts"; // Import supported conversation request configuration

const FRONTEND_ORIGIN =
  "http://127.0.0.1:3000"; // Define the running local frontend origin

const EXPERIMENT_ID =
  randomUUID(); // Generate a unique identifier for this verification experiment

const TEST_TITLE =
  `CRUD verification ${EXPERIMENT_ID}`; // Generate a unique temporary conversation title

const RENAMED_TITLE =
  `CRUD verified ${EXPERIMENT_ID}`; // Generate a unique replacement conversation title

const SYSTEM_PROMPT =
  "Temporary VoxEval AI conversation API verification."; // Identify the temporary verification conversation

const liveFetcher: typeof fetch =
  async (input, init) => {
    if (
      typeof input !== "string" ||
      !input.startsWith("/backend-api/")
    ) {
      throw new Error("Unexpected frontend proxy endpoint."); // Restrict live requests to the expected frontend proxy
    }

    const url =
      new URL(input, FRONTEND_ORIGIN); // Convert the browser-relative endpoint into an absolute Node.js URL

    if (url.origin !== FRONTEND_ORIGIN) {
      throw new Error("Unexpected request origin."); // Prevent requests to an unintended server
    }

    return fetch(url, init); // Execute the actual HTTP request through the Next.js proxy
  };

const OPTIONS: ConversationRequestOptions = {
  fetcher: liveFetcher, // Use the real local frontend proxy

  timeoutMs: 15000, // Allow fifteen seconds for each live HTTP operation
};

async function expectNotFound(
  operation: () => Promise<unknown>,
): Promise<void> {
  await assert.rejects(
    operation,
    (error: unknown) =>
      isApiError(error) &&
      error.code === "http_error" &&
      error.status === 404,
  ); // Require an actual backend HTTP 404 response
}

async function containsConversation(
  conversationId: string,
): Promise<boolean> {
  const pageSize = 100; // Use the maximum supported conversation page size

  for (let page = 0; page < 100; page += 1) {
    const result = await listConversations(
      {
        limit: pageSize,
        offset: page * pageSize,
      },
      OPTIONS,
    ); // Retrieve the next persistent conversation page

    if (
      result.conversations.some(
        (conversation) => conversation.id === conversationId,
      )
    ) {
      return true; // Confirm that the requested conversation exists
    }

    if (result.count < pageSize) {
      return false; // Confirm absence after reaching the final page
    }
  }

  throw new Error("Conversation pagination safety limit reached."); // Prevent an unbounded verification loop
}

async function main(): Promise<void> {
  let createdConversationId: string | null =
    null; // Track only the temporary conversation created by this experiment

  let deletionConfirmed =
    false; // Track whether the deletion operation completed successfully

  let passed =
    0; // Initialize the successful live verification counter

  const startedAt =
    performance.now(); // Record the experiment start time

  console.log(`Experiment ID: ${EXPERIMENT_ID}`); // Display the unique experiment identifier

  console.log(`Temporary title: ${TEST_TITLE}`); // Display the title for troubleshooting and cleanup

  try {
    const created = await createConversation(
      {
        title: TEST_TITLE,
        system_prompt: SYSTEM_PROMPT,
      },
      OPTIONS,
    ); // Create a temporary persistent conversation

    createdConversationId =
      created.id; // Store the validated backend-generated identifier

    console.log(`Temporary conversation ID: ${createdConversationId}`); // Record the exact identifier for safe cleanup

    assert.equal(created.title, TEST_TITLE); // Verify the stored conversation title

    assert.equal(created.system_prompt, SYSTEM_PROMPT); // Verify the stored system instruction

    passed += 1; // Record successful creation

    console.log("[PASS] 01 - Persistent conversation creation"); // Report successful creation

    const retrieved = await getConversation(
      createdConversationId,
      OPTIONS,
    ); // Retrieve the newly stored conversation

    assert.equal(retrieved.id, createdConversationId); // Verify the persistent conversation identifier

    assert.equal(retrieved.title, TEST_TITLE); // Verify the persisted title

    assert.equal(retrieved.system_prompt, SYSTEM_PROMPT); // Verify the persisted system instruction

    assert.deepEqual(retrieved.messages, []); // Verify that a new conversation has no messages

    passed += 1; // Record successful retrieval

    console.log("[PASS] 02 - Persistent conversation retrieval"); // Report successful retrieval

    assert.equal(
      await containsConversation(createdConversationId),
      true,
    ); // Verify that the temporary conversation appears in the persistent listing

    passed += 1; // Record successful listing verification

    console.log("[PASS] 03 - Conversation listing persistence"); // Report successful listing verification

    const renamed = await renameConversation(
      createdConversationId,
      { title: RENAMED_TITLE },
      OPTIONS,
    ); // Rename the temporary persistent conversation

    assert.equal(renamed.title, RENAMED_TITLE); // Verify the updated title

    assert.equal(renamed.id, createdConversationId); // Verify the original conversation identity

    passed += 1; // Record successful renaming

    console.log("[PASS] 04 - Persistent conversation renaming"); // Report successful renaming

    const updated = await getConversation(
      createdConversationId,
      OPTIONS,
    ); // Retrieve the conversation after renaming

    assert.equal(updated.title, RENAMED_TITLE); // Verify that the updated title was persisted

    assert.equal(updated.created_at, created.created_at); // Verify that the original creation timestamp was preserved

    assert.equal(updated.model, created.model); // Verify that the selected language model was preserved

    assert.equal(updated.system_prompt, SYSTEM_PROMPT); // Verify that the system instruction was preserved

    passed += 1; // Record successful update persistence verification

    console.log("[PASS] 05 - Updated conversation persistence"); // Report successful update persistence

    const messages = await getConversationMessages(
      createdConversationId,
      OPTIONS,
    ); // Retrieve the temporary conversation message collection

    assert.equal(messages.count, 0); // Verify that no messages were generated

    assert.deepEqual(messages.messages, []); // Verify the empty message history

    passed += 1; // Record successful message retrieval

    console.log("[PASS] 06 - Persistent message collection retrieval"); // Report successful message retrieval

    await deleteConversation(
      createdConversationId,
      OPTIONS,
    ); // Delete only the temporary conversation created by this experiment

    deletionConfirmed = true; // Record successful HTTP 204 deletion

    passed += 1; // Record successful deletion

    console.log("[PASS] 07 - Persistent conversation deletion"); // Report successful deletion

    await expectNotFound(
      () => getConversation(
        createdConversationId!,
        OPTIONS,
      ),
    ); // Verify that the deleted conversation is no longer retrievable

    passed += 1; // Record successful deletion verification

    console.log("[PASS] 08 - Deleted conversation returns HTTP 404"); // Report successful absence verification

    await expectNotFound(
      () => getConversationMessages(
        createdConversationId!,
        OPTIONS,
      ),
    ); // Verify that the deleted conversation message endpoint is unavailable

    passed += 1; // Record successful message endpoint verification

    console.log("[PASS] 09 - Deleted conversation messages return HTTP 404"); // Report successful endpoint verification

    assert.equal(
      await containsConversation(createdConversationId),
      false,
    ); // Verify that the deleted conversation no longer appears in the listing

    passed += 1; // Record successful listing cleanup verification

    console.log("[PASS] 10 - Deleted conversation absent from listing"); // Report successful cleanup verification

    const elapsedSeconds =
      (performance.now() - startedAt) / 1000; // Calculate the observed verification runtime

    console.log("\n========================================"); // Display the verification summary separator

    console.log(`Experiment ID: ${EXPERIMENT_ID}`); // Display the experiment identifier

    console.log(`Passed live checks: ${passed}/10`); // Display the successful live verification count

    console.log(`Runtime seconds: ${elapsedSeconds.toFixed(4)}`); // Display the observed experiment runtime

    console.log("ALL LIVE CONVERSATION CRUD CHECKS PASSED"); // Confirm complete live verification success

    console.log("========================================"); // Display the closing summary separator

  } finally {
    if (createdConversationId && !deletionConfirmed) {
      try {
        await deleteConversation(
          createdConversationId,
          OPTIONS,
        ); // Attempt cleanup of only the known temporary conversation

        console.log("[CLEANUP] Temporary conversation deleted."); // Confirm successful cleanup
      } catch (error: unknown) {
        if (
          isApiError(error) &&
          error.status === 404
        ) {
          console.log("[CLEANUP] Temporary conversation already absent."); // Handle an already deleted conversation
        } else {
          console.error(
            `[CLEANUP FAILED] Review temporary conversation: ${createdConversationId}`,
          ); // Identify the exact temporary conversation requiring manual review

          console.error(error); // Display the cleanup failure

          process.exitCode = 1; // Signal unsuccessful cleanup
        }
      }
    }
  }
}

main().catch((error: unknown) => {
  console.error("[FAIL] Live conversation CRUD verification failed."); // Report unsuccessful live verification

  console.error(error); // Display the actual verification failure

  console.error(`Temporary title: ${TEST_TITLE}`); // Preserve the unique title for manual inspection

  process.exitCode = 1; // Signal unsuccessful script execution
});
