
// VoxEval AI - Conversation API client verification

import assert from "node:assert/strict"; // Import strict Node.js assertion utilities

import {
  createConversation,
  listConversations,
  getConversation,
  renameConversation,
  deleteConversation,
  getConversationMessages,
} from "../src/lib/api/conversations.ts"; // Import all persistent conversation API operations

import {
  requestNoContent,
} from "../src/lib/api/client.ts"; // Import the centralized no-content request function

import {
  isApiError,
} from "../src/lib/api/errors.ts"; // Import structured API error identification

import type {
  ApiErrorCode,
} from "../src/lib/api/errors.ts"; // Import supported API error classifications

import type {
  PersistentConversation,
  PersistentConversationMessage,
} from "../src/types/conversation-api.ts"; // Import persistent response contracts

const ID =
  "5deb54dc-be1b-4290-8663-3e7771fbf0c4"; // Define a representative conversation identifier

const OTHER_ID =
  "6deb54dc-be1b-4290-8663-3e7771fbf0c4"; // Define an alternative conversation identifier

const MESSAGE_ID =
  "7deb54dc-be1b-4290-8663-3e7771fbf0c4"; // Define a representative message identifier

const TIMESTAMP =
  "2026-12-10T10:00:00.123456+00:00"; // Define a valid timezone-aware timestamp

const BASE_PATH =
  "/backend-api/api/v1/conversations"; // Define the expected frontend proxy endpoint

const CONVERSATION: PersistentConversation = {
  id: ID, // Assign the conversation identifier

  title: "Research conversation", // Assign a representative conversation title

  model: "qwen2.5:3b", // Assign the configured language model

  system_prompt: "Explain clearly.", // Assign the conversation instruction

  created_at: TIMESTAMP, // Assign the creation timestamp

  updated_at: TIMESTAMP, // Assign the modification timestamp
};

const MESSAGE: PersistentConversationMessage = {
  id: MESSAGE_ID, // Assign the message identifier

  conversation_id: ID, // Associate the message with its parent conversation

  role: "assistant", // Identify an assistant-generated message

  content: "This is a verification message.", // Assign representative message content

  model: "qwen2.5:3b", // Assign the generating model

  latency_seconds: 2.5, // Assign representative latency

  generated_tokens: 12, // Assign representative generated tokens

  tokens_per_second: 4.8, // Assign representative generation throughput

  created_at: TIMESTAMP, // Assign the message timestamp
};

const LIST_RESPONSE = {
  success: true, // Represent successful retrieval

  count: 1, // Declare one returned conversation

  limit: 20, // Declare the default pagination limit

  offset: 0, // Declare the default pagination offset

  conversations: [CONVERSATION], // Include the conversation fixture
};

const DETAIL_RESPONSE = {
  ...CONVERSATION, // Include all persistent conversation properties

  messages: [MESSAGE], // Include the representative message history
};

const MESSAGES_RESPONSE = {
  success: true, // Represent successful message retrieval

  conversation_id: ID, // Identify the requested conversation

  count: 1, // Declare one returned message

  messages: [MESSAGE], // Include the representative message
};

interface RecordedRequest {
  url: string; // Store the requested endpoint

  method: string; // Store the HTTP method

  body: unknown; // Store the parsed request body

  signal: AbortSignal | null | undefined; // Store the request cancellation signal
}

function jsonResponse(
  data: unknown,
  status = 200,
): Response {
  return new Response(
    JSON.stringify(data),
    {
      status, // Assign the simulated HTTP status

      headers: {
        "Content-Type": "application/json", // Identify the JSON response format
      },
    },
  ); // Construct a simulated JSON response
}

function mockResponse(
  response: Response,
): {
  fetcher: typeof fetch;
  calls: RecordedRequest[];
} {
  const calls: RecordedRequest[] = []; // Initialize the captured HTTP request collection

  const fetcher: typeof fetch =
    async (input, init) => {
      calls.push({
        url: String(input), // Capture the requested endpoint

        method: init?.method ?? "GET", // Capture the requested HTTP method

        body:
          typeof init?.body === "string"
            ? JSON.parse(init.body)
            : null, // Capture the parsed JSON body when available

        signal: init?.signal, // Capture the request cancellation signal
      });

      return response.clone(); // Return an independent simulated response
    };

  return {
    fetcher, // Expose the injected HTTP implementation

    calls, // Expose captured requests for verification
  };
}

const waitingFetcher: typeof fetch =
  async (_input, init) => {
    return new Promise<Response>((_resolve, reject) => {
      const signal = init?.signal; // Retrieve the supplied cancellation signal

      if (!signal) {
        reject(new Error("Missing request signal.")); // Require cancellation support

        return;
      }

      if (signal.aborted) {
        reject(new DOMException("Aborted", "AbortError")); // Reject an already cancelled request

        return;
      }

      signal.addEventListener(
        "abort",
        () => reject(new DOMException("Aborted", "AbortError")),
        { once: true },
      ); // Simulate a pending network request that responds to cancellation
    });
  };

let passed = 0; // Initialize the successful verification counter

let failed = 0; // Initialize the failed verification counter

async function verify(
  name: string,
  operation: () => Promise<void>,
): Promise<void> {
  try {
    await operation(); // Execute the asynchronous verification group

    passed += 1; // Increment the successful verification counter

    console.log(`[PASS] ${name}`); // Report successful verification
  } catch (error: unknown) {
    failed += 1; // Increment the failed verification counter

    console.error(`[FAIL] ${name}`); // Report the failed verification

    console.error(error); // Display the actual failure details
  }
}

async function expectApiError(
  operation: () => Promise<unknown>,
  code: ApiErrorCode,
  status?: number,
): Promise<void> {
  await assert.rejects(
    operation,
    (error: unknown) =>
      isApiError(error) &&
      error.code === code &&
      (status === undefined || error.status === status),
  ); // Require the expected structured API error classification
}

async function main(): Promise<void> {
  await verify("01 - Conversation creation", async () => {
    const mock = mockResponse(
      jsonResponse(CONVERSATION, 201),
    ); // Simulate successful creation

    const result = await createConversation(
      { title: CONVERSATION.title },
      { fetcher: mock.fetcher },
    ); // Execute the creation API function

    assert.deepEqual(result, CONVERSATION); // Verify the returned conversation

    assert.equal(mock.calls[0].url, BASE_PATH); // Verify the creation endpoint

    assert.equal(mock.calls[0].method, "POST"); // Verify the creation method

    assert.deepEqual(
      mock.calls[0].body,
      { title: CONVERSATION.title },
    ); // Verify the transmitted request body
  });

  await verify("02 - Conversation creation defaults", async () => {
    const mock = mockResponse(
      jsonResponse(CONVERSATION, 201),
    ); // Simulate successful creation

    await createConversation(
      {},
      { fetcher: mock.fetcher },
    ); // Create a conversation using backend defaults

    assert.deepEqual(mock.calls[0].body, {}); // Verify omitted properties remain omitted
  });

  await verify("03 - Conversation creation normalization", async () => {
    const mock = mockResponse(
      jsonResponse(CONVERSATION, 201),
    ); // Simulate successful creation

    await createConversation(
      {
        title: "  Research conversation  ",
        model: " qwen2.5:3b ",
        system_prompt: " Explain clearly. ",
      },
      { fetcher: mock.fetcher },
    ); // Submit creation properties containing surrounding whitespace

    assert.deepEqual(mock.calls[0].body, {
      title: "Research conversation",
      model: "qwen2.5:3b",
      system_prompt: "Explain clearly.",
    }); // Verify normalized request properties
  });

  await verify("04 - Invalid creation input", async () => {
    const mock = mockResponse(
      jsonResponse(CONVERSATION, 201),
    ); // Prepare a response that should never be requested

    await expectApiError(
      () => createConversation(
        { title: "   " },
        { fetcher: mock.fetcher },
      ),
      "invalid_request",
    ); // Require rejection of invalid creation input

    assert.equal(mock.calls.length, 0); // Verify no network request was executed
  });

  await verify("05 - Invalid creation response", async () => {
    const mock = mockResponse(
      jsonResponse({ id: ID }, 201),
    ); // Simulate an incomplete conversation response

    await expectApiError(
      () => createConversation({}, { fetcher: mock.fetcher }),
      "invalid_response",
    ); // Reject an invalid creation response
  });

  await verify("06 - Incorrect creation status", async () => {
    const mock = mockResponse(
      jsonResponse(CONVERSATION, 200),
    ); // Simulate an unexpected successful status

    await expectApiError(
      () => createConversation({}, { fetcher: mock.fetcher }),
      "invalid_response",
      200,
    ); // Require HTTP 201 for conversation creation
  });

  await verify("07 - Default conversation listing", async () => {
    const mock = mockResponse(
      jsonResponse(LIST_RESPONSE),
    ); // Simulate successful conversation retrieval

    const result = await listConversations(
      {},
      { fetcher: mock.fetcher },
    ); // Retrieve the default conversation page

    assert.deepEqual(result, LIST_RESPONSE); // Verify the complete listing response

    assert.equal(
      mock.calls[0].url,
      `${BASE_PATH}?limit=20&offset=0`,
    ); // Verify the default pagination endpoint

    assert.equal(mock.calls[0].method, "GET"); // Verify the retrieval method
  });

  await verify("08 - Custom conversation pagination", async () => {
    const mock = mockResponse(
      jsonResponse({
        ...LIST_RESPONSE,
        limit: 10,
        offset: 30,
      }),
    ); // Simulate a custom conversation page

    await listConversations(
      { limit: 10, offset: 30 },
      { fetcher: mock.fetcher },
    ); // Retrieve the requested conversation page

    assert.equal(
      mock.calls[0].url,
      `${BASE_PATH}?limit=10&offset=30`,
    ); // Verify the custom pagination parameters
  });

  await verify("09 - Empty conversation listing", async () => {
    const mock = mockResponse(
      jsonResponse({
        ...LIST_RESPONSE,
        count: 0,
        conversations: [],
      }),
    ); // Simulate an empty database page

    const result = await listConversations(
      {},
      { fetcher: mock.fetcher },
    ); // Retrieve the empty conversation page

    assert.equal(result.count, 0); // Verify the returned conversation count

    assert.deepEqual(result.conversations, []); // Verify the empty collection
  });

  await verify("10 - Invalid pagination input", async () => {
    const mock = mockResponse(
      jsonResponse(LIST_RESPONSE),
    ); // Prepare an unused simulated response

    await expectApiError(
      () => listConversations(
        { limit: 101 },
        { fetcher: mock.fetcher },
      ),
      "invalid_request",
    ); // Reject an excessive pagination limit

    assert.equal(mock.calls.length, 0); // Verify invalid pagination never reaches the network
  });

  await verify("11 - Pagination response mismatch", async () => {
    const mock = mockResponse(
      jsonResponse({
        ...LIST_RESPONSE,
        offset: 10,
      }),
    ); // Simulate a different page from the requested page

    await expectApiError(
      () => listConversations({}, { fetcher: mock.fetcher }),
      "invalid_response",
      200,
    ); // Reject inconsistent pagination metadata
  });

  await verify("12 - Invalid listing response structure", async () => {
    const mock = mockResponse(
      jsonResponse({
        ...LIST_RESPONSE,
        count: 99,
      }),
    ); // Simulate an inconsistent conversation count

    await expectApiError(
      () => listConversations({}, { fetcher: mock.fetcher }),
      "invalid_response",
    ); // Reject the malformed conversation listing
  });

  await verify("13 - Conversation detail retrieval", async () => {
    const mock = mockResponse(
      jsonResponse(DETAIL_RESPONSE),
    ); // Simulate successful detail retrieval

    const result = await getConversation(
      ID,
      { fetcher: mock.fetcher },
    ); // Retrieve the conversation detail

    assert.deepEqual(result, DETAIL_RESPONSE); // Verify the returned conversation and history

    assert.equal(
      mock.calls[0].url,
      `${BASE_PATH}/${ID}`,
    ); // Verify the conversation-specific endpoint
  });

  await verify("14 - Conversation identity mismatch", async () => {
    const mock = mockResponse(
      jsonResponse({
        ...CONVERSATION,
        id: OTHER_ID,
        messages: [],
      }),
    ); // Simulate a valid but incorrect conversation

    await expectApiError(
      () => getConversation(ID, { fetcher: mock.fetcher }),
      "invalid_response",
    ); // Reject a conversation belonging to another identifier
  });

  await verify("15 - Invalid conversation identifier", async () => {
    const mock = mockResponse(
      jsonResponse(DETAIL_RESPONSE),
    ); // Prepare an unused simulated response

    await expectApiError(
      () => getConversation("../health", { fetcher: mock.fetcher }),
      "invalid_request",
    ); // Reject an unsafe endpoint identifier

    assert.equal(mock.calls.length, 0); // Verify no HTTP request was performed
  });

  await verify("16 - Conversation not found", async () => {
    const mock = mockResponse(
      jsonResponse(
        { detail: "Conversation not found" },
        404,
      ),
    ); // Simulate a missing conversation

    await expectApiError(
      () => getConversation(ID, { fetcher: mock.fetcher }),
      "http_error",
      404,
    ); // Preserve the backend not-found status
  });

  await verify("17 - Conversation renaming", async () => {
    const renamed = {
      ...CONVERSATION,
      title: "Updated research title",
    }; // Define the expected updated conversation

    const mock = mockResponse(
      jsonResponse(renamed),
    ); // Simulate a successful conversation update

    const result = await renameConversation(
      ID,
      { title: "  Updated research title  " },
      { fetcher: mock.fetcher },
    ); // Rename the conversation using normalized input

    assert.deepEqual(result, renamed); // Verify the updated conversation

    assert.equal(mock.calls[0].method, "PATCH"); // Verify the update method

    assert.deepEqual(
      mock.calls[0].body,
      { title: "Updated research title" },
    ); // Verify the normalized replacement title

    assert.equal(
      mock.calls[0].url,
      `${BASE_PATH}/${ID}`,
    ); // Verify the update endpoint
  });

  await verify("18 - Invalid rename input", async () => {
    const mock = mockResponse(
      jsonResponse(CONVERSATION),
    ); // Prepare an unused simulated response

    await expectApiError(
      () => renameConversation(
        ID,
        { title: "" },
        { fetcher: mock.fetcher },
      ),
      "invalid_request",
    ); // Reject an empty replacement title

    assert.equal(mock.calls.length, 0); // Verify no update request was executed
  });

  await verify("19 - Rename identity mismatch", async () => {
    const mock = mockResponse(
      jsonResponse({
        ...CONVERSATION,
        id: OTHER_ID,
        title: "Updated title",
      }),
    ); // Simulate an update response for another conversation

    await expectApiError(
      () => renameConversation(
        ID,
        { title: "Updated title" },
        { fetcher: mock.fetcher },
      ),
      "invalid_response",
    ); // Reject an inconsistent conversation identifier
  });

  await verify("20 - Rename title mismatch", async () => {
    const mock = mockResponse(
      jsonResponse(CONVERSATION),
    ); // Simulate a response containing the original title

    await expectApiError(
      () => renameConversation(
        ID,
        { title: "Updated title" },
        { fetcher: mock.fetcher },
      ),
      "invalid_response",
    ); // Reject an inconsistent replacement title
  });

  await verify("21 - Successful conversation deletion", async () => {
    const mock = mockResponse(
      new Response(null, { status: 204 }),
    ); // Simulate successful deletion without a response body

    const result = await deleteConversation(
      ID,
      { fetcher: mock.fetcher },
    ); // Execute the persistent deletion function

    assert.equal(result, undefined); // Verify successful deletion returns no application data

    assert.equal(mock.calls[0].method, "DELETE"); // Verify the deletion method

    assert.equal(
      mock.calls[0].url,
      `${BASE_PATH}/${ID}`,
    ); // Verify the deletion endpoint

    assert.equal(mock.calls[0].body, null); // Verify no request body was transmitted
  });

  await verify("22 - Unexpected deletion response", async () => {
    const mock = mockResponse(
      jsonResponse({ success: true }, 200),
    ); // Simulate an unexpected JSON deletion response

    await expectApiError(
      () => deleteConversation(ID, { fetcher: mock.fetcher }),
      "invalid_response",
      200,
    ); // Require an empty HTTP 204 response
  });

  await verify("23 - Missing conversation deletion", async () => {
    const mock = mockResponse(
      jsonResponse(
        { detail: "Conversation not found" },
        404,
      ),
    ); // Simulate deletion of a missing conversation

    await expectApiError(
      () => deleteConversation(ID, { fetcher: mock.fetcher }),
      "http_error",
      404,
    ); // Preserve the backend deletion error
  });

  await verify("24 - Invalid deletion identifier", async () => {
    const mock = mockResponse(
      new Response(null, { status: 204 }),
    ); // Prepare an unused deletion response

    await expectApiError(
      () => deleteConversation("invalid-id", { fetcher: mock.fetcher }),
      "invalid_request",
    ); // Reject an invalid deletion identifier

    assert.equal(mock.calls.length, 0); // Verify no deletion request reached the network
  });

  await verify("25 - Conversation message retrieval", async () => {
    const mock = mockResponse(
      jsonResponse(MESSAGES_RESPONSE),
    ); // Simulate successful message retrieval

    const result = await getConversationMessages(
      ID,
      { fetcher: mock.fetcher },
    ); // Retrieve the persistent message collection

    assert.deepEqual(result, MESSAGES_RESPONSE); // Verify the complete message response

    assert.equal(
      mock.calls[0].url,
      `${BASE_PATH}/${ID}/messages`,
    ); // Verify the message retrieval endpoint

    assert.equal(mock.calls[0].method, "GET"); // Verify the retrieval method
  });

  await verify("26 - Message collection identity mismatch", async () => {
    const mock = mockResponse(
      jsonResponse({
        success: true,
        conversation_id: OTHER_ID,
        count: 0,
        messages: [],
      }),
    ); // Simulate a valid message collection for another conversation

    await expectApiError(
      () => getConversationMessages(ID, { fetcher: mock.fetcher }),
      "invalid_response",
    ); // Reject the inconsistent message collection identifier
  });

  await verify("27 - Network failure handling", async () => {
    const fetcher: typeof fetch = async () => {
      throw new TypeError("Simulated network failure."); // Simulate unavailable network connectivity
    };

    await expectApiError(
      () => listConversations({}, { fetcher }),
      "network_error",
    ); // Verify normalized network error handling
  });

  await verify("28 - Request timeout handling", async () => {
    await expectApiError(
      () => listConversations(
        {},
        {
          fetcher: waitingFetcher,
          timeoutMs: 25,
        },
      ),
      "timeout",
    ); // Verify automatic cancellation after the configured timeout
  });

  await verify("29 - External cancellation handling", async () => {
    const controller = new AbortController(); // Create an external cancellation controller

    const pendingRequest = getConversation(
      ID,
      {
        fetcher: waitingFetcher,
        signal: controller.signal,
        timeoutMs: 1000,
      },
    ); // Start a simulated pending conversation request

    const assertion = expectApiError(
      () => pendingRequest,
      "cancelled",
    ); // Register the expected cancellation rejection

    controller.abort(); // Cancel the active request

    await assertion; // Verify normalized cancellation handling
  });

  await verify("30 - Centralized no-content handling", async () => {
    const successfulMock = mockResponse(
      new Response(null, { status: 204 }),
    ); // Simulate an empty successful response

    await requestNoContent(
      "/verification",
      {
        method: "DELETE",
        fetcher: successfulMock.fetcher,
      },
    ); // Verify the centralized HTTP 204 function independently

    const invalidMock = mockResponse(
      new Response(null, { status: 200 }),
    ); // Simulate an empty response with an incorrect status

    await expectApiError(
      () => requestNoContent(
        "/verification",
        {
          method: "DELETE",
          fetcher: invalidMock.fetcher,
        },
      ),
      "invalid_response",
      200,
    ); // Verify that an empty body alone is insufficient for successful deletion
  });

  console.log("\n========================================"); // Display the verification summary separator

  console.log(`Passed verification groups: ${passed}`); // Display the successful verification count

  console.log(`Failed verification groups: ${failed}`); // Display the failed verification count

  console.log(`Total verification groups: ${passed + failed}`); // Display the complete verification count

  console.log("========================================"); // Display the closing summary separator

  if (failed > 0) {
    process.exitCode = 1; // Signal unsuccessful automated verification
  } else {
    console.log("ALL CONVERSATION API CHECKS PASSED"); // Confirm complete verification success
  }
}

main().catch((error: unknown) => {
  console.error(error); // Display unexpected verification failures

  process.exitCode = 1; // Signal unsuccessful script execution
});
