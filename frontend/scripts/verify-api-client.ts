
import assert from "node:assert/strict"; // Import Node.js assertion utilities

import {
  ApiError,
} from "../src/lib/api/errors.ts"; // Import structured API errors

import {
  requestJson,
} from "../src/lib/api/client.ts"; // Import the reusable HTTP client

import {
  isApplicationResponse,
  isBackendHealthResponse,
  isSystemResponse,
  isModelsResponse,
} from "../src/lib/api/validators.ts"; // Import runtime response validators

import {
  getApplication,
  getBackendHealth,
  getSystem,
  getModels,
} from "../src/lib/api/system.ts"; // Import typed endpoint functions

const applicationFixture = {
  application: "VoxEval AI",
  version: "0.1.0",
  message: "Welcome to VoxEval AI",
  documentation: "/docs",
  health: "/health",
}; // Reproduce the verified application response contract

const healthFixture = {
  status: "healthy",
  backend: "running",
  ollama: "connected",
  default_model: "qwen2.5:3b",
}; // Reproduce the verified healthy backend response

const degradedFixture = {
  ...healthFixture,
  status: "degraded",
  ollama: "disconnected",
}; // Create a simulated degraded backend response

const systemFixture = {
  application: "VoxEval AI",
  version: "0.1.0",
  environment: "development",
  python_version: "3.11.9",
  operating_system: "Windows",
  default_model: "qwen2.5:3b",
}; // Reproduce the verified system response

const modelsFixture = {
  success: true,
  count: 1,
  models: [
    {
      name: "qwen2.5:3b",
      model: "qwen2.5:3b",
      modified_at: "2026-12-05T12:25:53+05:30",
      size: 1929912432,
      digest: "357c53fb659c5076de1d65ccb0b397446227b71a42be9d1603d46168015c9e4b",
      details: {
        parent_model: "",
        format: "gguf",
        family: "qwen2",
        families: ["qwen2"],
        parameter_size: "3.1B",
        quantization_level: "Q4_K_M",
        context_length: 32768,
        embedding_length: 2048,
        runner: "ggml",
      },
      capabilities: ["completion", "tools"],
    },
  ],
}; // Reproduce the verified installed model metadata

let passed = 0; // Track successful verification groups

async function verify(
  name: string,
  test: () => void | Promise<void>,
): Promise<void> {
  await test(); // Execute the verification group

  passed += 1; // Increment the successful verification count

  console.log(`[PASS] ${name}`); // Display the successful verification result
}

function mockJson(
  payload: unknown,
  status = 200,
): typeof fetch {
  return async () =>
    new Response(
      JSON.stringify(payload),
      {
        status,
        headers: {
          "Content-Type": "application/json",
        },
      },
    ); // Simulate a JSON HTTP response
}

function mockText(
  payload: string,
  status = 200,
): typeof fetch {
  return async () =>
    new Response(payload, {
      status,
    }); // Simulate a non-JSON HTTP response
}

function abortableFetch(): typeof fetch {
  return async (_input, init) =>
    new Promise<Response>((_resolve, reject) => {
      const signal = init?.signal; // Retrieve the request cancellation signal

      if (signal?.aborted) {
        reject(new DOMException("Aborted", "AbortError")); // Reject already cancelled requests

        return; // Stop processing the cancelled request
      }

      signal?.addEventListener(
        "abort",
        () => {
          reject(
            new DOMException("Aborted", "AbortError"),
          ); // Simulate network cancellation
        },
        { once: true },
      ); // Wait until the client cancels the request
    });
}

async function expectApiError(
  operation: Promise<unknown>,
  code: ApiError["code"],
  status?: number,
): Promise<void> {
  await assert.rejects(
    operation,
    (error: unknown) => {
      assert.ok(
        error instanceof ApiError,
      ); // Require a structured API error

      assert.equal(
        error.code,
        code,
      ); // Verify the expected error category

      if (status !== undefined) {
        assert.equal(
          error.status,
          status,
        ); // Verify the expected HTTP status
      }

      return true; // Confirm that the rejection matched expectations
    },
  );
}

async function main(): Promise<void> {
  console.log(
    "\nVOXEVAL AI - API CLIENT VERIFICATION\n",
  ); // Display the verification heading

  await verify("01 - Application contract", () => {
    assert.ok(isApplicationResponse(applicationFixture)); // Accept the verified application response

    assert.equal(isApplicationResponse(null), false); // Reject a null response

    assert.equal(isApplicationResponse({}), false); // Reject missing required fields
  });

  await verify("02 - Healthy backend contract", () => {
    assert.ok(isBackendHealthResponse(healthFixture)); // Accept valid health data

    assert.equal(
      isBackendHealthResponse({
        ...healthFixture,
        ollama: "disconnected",
      }),
      false,
    ); // Reject contradictory healthy data
  });

  await verify("03 - Degraded backend contract", () => {
    assert.ok(isBackendHealthResponse(degradedFixture)); // Accept valid degraded health data

    assert.equal(
      isBackendHealthResponse({
        ...degradedFixture,
        ollama: "connected",
      }),
      false,
    ); // Reject contradictory degraded data
  });

  await verify("04 - System response contract", () => {
    assert.ok(isSystemResponse(systemFixture)); // Accept verified system information

    assert.equal(
      isSystemResponse({
        ...systemFixture,
        python_version: 311,
      }),
      false,
    ); // Reject an invalid Python version data type
  });

  await verify("05 - Model listing contract", () => {
    assert.ok(isModelsResponse(modelsFixture)); // Accept verified model metadata

    assert.ok(
      isModelsResponse({
        success: true,
        count: 0,
        models: [],
      }),
    ); // Accept a valid empty model collection
  });

  await verify("06 - Model count consistency", () => {
    assert.equal(
      isModelsResponse({
        ...modelsFixture,
        count: 2,
      }),
      false,
    ); // Reject a model count mismatch
  });

  await verify("07 - Invalid model metadata", () => {
    assert.equal(
      isModelsResponse({
        ...modelsFixture,
        models: [
          {
            ...modelsFixture.models[0],
            size: -1,
          },
        ],
      }),
      false,
    ); // Reject an invalid model storage size

    assert.equal(
      isModelsResponse({
        ...modelsFixture,
        models: [
          {
            ...modelsFixture.models[0],
            details: {
              context_length: "32768",
            },
          },
        ],
      }),
      false,
    ); // Reject an invalid context length data type
  });

  await verify("08 - Application endpoint", async () => {
    const result = await getApplication({
      fetcher: mockJson(applicationFixture),
    }); // Request simulated application information

    assert.deepEqual(result, applicationFixture); // Verify returned application data
  });

  await verify("09 - Healthy endpoint HTTP 200", async () => {
    const result = await getBackendHealth({
      fetcher: mockJson(healthFixture),
    }); // Request simulated healthy backend data

    assert.equal(result.status, "healthy"); // Verify the healthy backend state
  });

  await verify("10 - Degraded endpoint HTTP 503", async () => {
    const result = await getBackendHealth({
      fetcher: mockJson(degradedFixture, 503),
    }); // Request simulated degraded backend data

    assert.equal(result.status, "degraded"); // Verify that HTTP 503 preserves valid degraded health information
  });

  await verify("11 - Inconsistent health status", async () => {
    await expectApiError(
      getBackendHealth({
        fetcher: mockJson(healthFixture, 503),
      }),
      "invalid_response",
      503,
    ); // Reject healthy data accompanied by HTTP 503

    await expectApiError(
      getBackendHealth({
        fetcher: mockJson(degradedFixture, 200),
      }),
      "invalid_response",
      200,
    ); // Reject degraded data accompanied by HTTP 200
  });

  await verify("12 - System endpoint", async () => {
    const result = await getSystem({
      fetcher: mockJson(systemFixture),
    }); // Request simulated system information

    assert.deepEqual(result, systemFixture); // Verify returned system data
  });

  await verify("13 - Models endpoint", async () => {
    const result = await getModels({
      fetcher: mockJson(modelsFixture),
    }); // Request simulated model information

    assert.equal(result.count, 1); // Verify the returned model count

    assert.equal(
      result.models[0].name,
      "qwen2.5:3b",
    ); // Verify the returned model identifier
  });

  await verify("14 - HTTP 404 handling", async () => {
    await expectApiError(
      getSystem({
        fetcher: mockJson(
          { detail: "Not found" },
          404,
        ),
      }),
      "http_error",
      404,
    ); // Verify resource-not-found handling
  });

  await verify("15 - HTTP 422 error details", async () => {
    const details = {
      detail: [
        {
          msg: "Invalid request",
        },
      ],
    }; // Create a simulated validation failure

    await assert.rejects(
      getSystem({
        fetcher: mockJson(details, 422),
      }),
      (error: unknown) => {
        assert.ok(error instanceof ApiError); // Require a structured error

        assert.equal(error.code, "http_error"); // Verify the HTTP error category

        assert.equal(error.status, 422); // Verify the HTTP validation status

        assert.deepEqual(error.details, details); // Verify preservation of backend error details

        return true; // Confirm the expected rejection
      },
    );
  });

  await verify("16 - Non-health HTTP 503", async () => {
    await expectApiError(
      getSystem({
        fetcher: mockJson(
          { detail: "Service unavailable" },
          503,
        ),
      }),
      "http_error",
      503,
    ); // Reject an ordinary unsuccessful service response
  });

  await verify("17 - Invalid JSON handling", async () => {
    await expectApiError(
      getSystem({
        fetcher: mockText("<html>Invalid response</html>"),
      }),
      "invalid_json",
      200,
    ); // Reject malformed successful responses
  });

  await verify("18 - Invalid response structure", async () => {
    await expectApiError(
      getSystem({
        fetcher: mockJson({ unexpected: true }),
      }),
      "invalid_response",
      200,
    ); // Reject JSON that violates the system contract
  });

  await verify("19 - Network failure handling", async () => {
    const fetcher: typeof fetch = async () => {
      throw new TypeError("Failed to fetch"); // Simulate a network failure
    };

    await expectApiError(
      getSystem({ fetcher }),
      "network_error",
    ); // Verify normalized network error handling
  });

  await verify("20 - Request timeout", async () => {
    await expectApiError(
      getSystem({
        fetcher: abortableFetch(),
        timeoutMs: 20,
      }),
      "timeout",
    ); // Verify cancellation after the configured timeout
  });

  await verify("21 - Pre-cancelled request", async () => {
    const controller = new AbortController(); // Create a caller cancellation controller

    controller.abort(); // Cancel before starting the request

    let fetchCalled = false; // Track whether network execution occurs

    const fetcher: typeof fetch = async () => {
      fetchCalled = true; // Record unexpected network execution

      return new Response("{}"); // Return an unused simulated response
    };

    await expectApiError(
      getSystem({
        signal: controller.signal,
        fetcher,
      }),
      "cancelled",
    ); // Verify pre-cancellation handling

    assert.equal(fetchCalled, false); // Verify that cancelled requests do not execute
  });

  await verify("22 - Active request cancellation", async () => {
    const controller = new AbortController(); // Create an external cancellation controller

    const operation = getSystem({
      signal: controller.signal,
      fetcher: abortableFetch(),
    }); // Start a simulated pending request

    const verification = expectApiError(
      operation,
      "cancelled",
    ); // Attach the expected rejection assertion

    controller.abort(); // Cancel the pending request

    await verification; // Verify the cancellation result
  });

  await verify("23 - Same-origin proxy routing", async () => {
    const fetcher: typeof fetch = async (input, init) => {
      assert.equal(
        input,
        "/backend-api/api/v1/system",
      ); // Verify the exact same-origin API path

      assert.equal(
        init?.method,
        "GET",
      ); // Verify the expected HTTP method

      assert.equal(
        init?.cache,
        "no-store",
      ); // Verify that API responses are not cached by fetch

      assert.equal(
        new Headers(init?.headers).get("Accept"),
        "application/json",
      ); // Verify the expected response format

      return new Response(
        JSON.stringify(systemFixture),
        { status: 200 },
      ); // Return simulated system information
    };

    await getSystem({ fetcher }); // Verify centralized request construction
  });

  await verify("24 - JSON POST request", async () => {
    const fetcher: typeof fetch = async (input, init) => {
      assert.equal(
        input,
        "/backend-api/api/v1/example",
      ); // Verify the proxied endpoint path

      assert.equal(init?.method, "POST"); // Verify the HTTP method

      assert.equal(
        new Headers(init?.headers).get("Content-Type"),
        "application/json",
      ); // Verify JSON request headers

      assert.equal(
        init?.body,
        JSON.stringify({ prompt: "Hello" }),
      ); // Verify request body serialization

      return new Response(
        JSON.stringify(systemFixture),
        { status: 201 },
      ); // Simulate successful resource creation
    };

    const result = await requestJson(
      "/api/v1/example",
      {
        method: "POST",
        body: { prompt: "Hello" },
        validator: isSystemResponse,
        fetcher,
      },
    ); // Verify reusable JSON POST functionality without a real API call

    assert.equal(result.status, 201); // Verify successful HTTP status preservation
  });

  await verify("25 - Invalid request configuration", async () => {
    await expectApiError(
      requestJson("https://example.com", {
        validator: isSystemResponse,
      }),
      "invalid_request",
    ); // Reject absolute external URLs

    await expectApiError(
      requestJson("/../health", {
        validator: isSystemResponse,
      }),
      "invalid_request",
    ); // Reject path traversal segments

    await expectApiError(
      getSystem({ timeoutMs: 0 }),
      "invalid_request",
    ); // Reject invalid timeout configuration

    await expectApiError(
      requestJson("/health", {
        method: "GET",
        body: {},
        validator: isBackendHealthResponse,
      }),
      "invalid_request",
    ); // Reject unsupported GET request bodies
  });

  await verify("26 - Malformed HTTP error response", async () => {
    await expectApiError(
      getSystem({
        fetcher: mockText(
          "<html>Bad Gateway</html>",
          502,
        ),
      }),
      "http_error",
      502,
    ); // Preserve unsuccessful HTTP status despite a non-JSON body
  });

  await verify("27 - Invalid degraded response", async () => {
    await expectApiError(
      getBackendHealth({
        fetcher: mockJson(
          { detail: "Service unavailable" },
          503,
        ),
      }),
      "invalid_response",
      503,
    ); // Reject HTTP 503 responses without a valid health contract
  });

  await verify("28 - Response body timeout", async () => {
    const fetcher: typeof fetch = async (_input, init) => {
      const stream = new ReadableStream<Uint8Array>({
        start(controller) {
          init?.signal?.addEventListener(
            "abort",
            () => {
              controller.error(
                new DOMException("Aborted", "AbortError"),
              ); // Simulate cancellation while reading the response body
            },
            { once: true },
          );
        },
      }); // Create a response body that does not finish until cancelled

      return new Response(stream, {
        status: 200,
      }); // Simulate successful headers with a stalled response body
    };

    await expectApiError(
      getSystem({
        fetcher,
        timeoutMs: 20,
      }),
      "timeout",
    ); // Verify that timeout protection covers response-body reading
  });

  await verify("29 - Canonical root proxy routing", async () => {
    const fetcher: typeof fetch = async (input, init) => {
      assert.equal(
        input,
        "/backend-api",
      ); // Verify that the backend root URL has no trailing slash

      assert.equal(
        init?.redirect,
        "error",
      ); // Verify that unexpected redirects remain prohibited

      assert.equal(
        init?.method,
        "GET",
      ); // Verify the application endpoint request method

      return new Response(
        JSON.stringify(applicationFixture),
        {
          status: 200,
          headers: {
            "Content-Type": "application/json",
          },
        },
      ); // Simulate a successful application response
    };

    const result = await getApplication({
      fetcher,
    }); // Execute the application endpoint using the corrected proxy path

    assert.deepEqual(
      result,
      applicationFixture,
    ); // Verify that application response validation remains functional
  });

  console.log(
    `\n${passed} API CLIENT VERIFICATION GROUPS PASSED`,
  ); // Display the final verification count

  console.log(
    "ALL API CLIENT CHECKS PASSED\n",
  ); // Confirm successful API client verification
}

main().catch((error: unknown) => {
  console.error(
    "\nAPI CLIENT VERIFICATION FAILED:",
    error,
  ); // Display the verification failure

  process.exitCode = 1; // Return an unsuccessful process exit status
});
