
import type {
  ResponseValidator,
} from "../../types/api.ts"; // Import the generic response validator type

import {
  ApiError,
  isApiError,
} from "./errors.ts"; // Import structured API error handling

export const API_BASE_PATH =
  "/backend-api"; // Use the same-origin Next.js backend proxy

export const DEFAULT_TIMEOUT_MS =
  10_000; // Set the default request timeout to ten seconds

export interface ApiRequestOptions<T> {
  validator: ResponseValidator<T>; // Require runtime response validation
  method?: "GET" | "POST" | "PATCH" | "PUT" | "DELETE"; // Supported HTTP methods
  body?: unknown; // Optional JSON request payload
  timeoutMs?: number; // Optional request timeout override
  signal?: AbortSignal; // Optional external cancellation signal
  acceptedStatuses?: readonly number[]; // Explicitly permitted non-success statuses
  fetcher?: typeof fetch; // Optional injected fetch implementation for testing
  expectNoContent?: boolean; // Require an empty HTTP 204 response instead of JSON
}

export interface ApiResponse<T> {
  data: T; // Validated response payload
  status: number; // Actual HTTP response status
}

export async function requestJson<T>(
  path: string,
  options: ApiRequestOptions<T>,
): Promise<ApiResponse<T>> {
  const timeoutMs =
    options.timeoutMs ?? DEFAULT_TIMEOUT_MS; // Resolve the request timeout

  if (
    !Number.isFinite(timeoutMs) ||
    timeoutMs <= 0 ||
    timeoutMs > 2_147_483_647
  ) {
    throw new ApiError({
      code: "invalid_request",
      message: "Request timeout is invalid.",
    }); // Reject unsupported timeout configurations
  }

  if (
    !path.startsWith("/") ||
    path.startsWith("//") ||
    path.includes("\\") ||
    /[\u0000-\u0020]/.test(path) ||
    /%2e|%2f|%5c/i.test(path) ||
    path.split("?")[0].split("/").some(
      (segment) => segment === "." || segment === "..",
    )
  ) {
    throw new ApiError({
      code: "invalid_request",
      message: "Invalid backend API path.",
    }); // Restrict requests to expected relative backend paths
  }

  const method =
    options.method ?? "GET"; // Default to the HTTP GET method

  if (
    method === "GET" &&
    options.body !== undefined
  ) {
    throw new ApiError({
      code: "invalid_request",
      message: "GET requests cannot contain a JSON body.",
    }); // Reject unsupported GET request payloads
  }

  if (options.signal?.aborted) {
    throw new ApiError({
      code: "cancelled",
      message: "Request was cancelled.",
    }); // Reject requests cancelled before execution
  }

  const controller =
    new AbortController(); // Create an internal request cancellation controller

  let abortCause:
    | "timeout"
    | "cancelled"
    | undefined; // Track the first cancellation cause

  const abortRequest = (
    cause: "timeout" | "cancelled",
  ) => {
    if (!controller.signal.aborted) {
      abortCause = cause; // Preserve the original cancellation reason

      controller.abort(); // Cancel the active network operation
    }
  };

  const handleExternalAbort = () => {
    abortRequest("cancelled"); // Forward caller cancellation
  };

  options.signal?.addEventListener(
    "abort",
    handleExternalAbort,
    { once: true },
  ); // Subscribe to external cancellation

  const timeoutId = setTimeout(() => {
    abortRequest("timeout"); // Cancel requests exceeding their time budget
  }, timeoutMs);

  const fetcher =
    options.fetcher ?? fetch; // Use the real or injected fetch implementation

  try {
    const headers = new Headers({
      Accept: "application/json",
    }); // Request a JSON response

    let serializedBody: string | undefined; // Prepare an optional serialized payload

    if (options.body !== undefined) {
      headers.set(
        "Content-Type",
        "application/json",
      ); // Identify the request body format

      try {
        serializedBody =
          JSON.stringify(options.body); // Serialize the request payload

        if (serializedBody === undefined) {
          throw new Error("Unsupported JSON value."); // Reject non-serializable values
        }
      } catch {
        throw new ApiError({
          code: "invalid_request",
          message: "Request body could not be serialized.",
        }); // Report invalid JSON request data
      }
    }


    const requestPath =
    path === "/"
      ? API_BASE_PATH // Use the canonical proxy URL for the backend root endpoint
      : `${API_BASE_PATH}${path}`; // Preserve all other backend endpoint paths

  const response = await fetcher(
    requestPath, // Execute the request using the corrected proxy URL
    {
      method, // Specify the HTTP request method
      headers, // Include the configured HTTP headers
      body: serializedBody, // Include the optional serialized JSON payload
      signal: controller.signal, // Support request timeout and cancellation
      cache: "no-store", // Prevent cached API responses
      redirect: "error", // Continue rejecting unexpected HTTP redirects
    },
  ); // Execute the same-origin backend request

    const accepted =
      response.ok ||
      options.acceptedStatuses?.includes(response.status) === true; // Determine whether the HTTP status is permitted

    const rawBody =
      await response.text(); // Read the complete response body

    if (controller.signal.aborted) {
      throw new Error("Request aborted."); // Prevent cancelled responses from being returned
    }

    if (options.expectNoContent && response.ok) { // Handle successful requests expecting no content
      if (response.status !== 204 || rawBody.length !== 0) { // Require HTTP 204 with an empty response body
        throw new ApiError({
          code: "invalid_response", // Classify an unexpected successful response
          message: "Expected an empty HTTP 204 response.", // Explain the response contract violation
          status: response.status, // Preserve the actual HTTP status
        });
      }

      const emptyData: unknown = null; // Represent an empty response internally as null

      if (!options.validator(emptyData)) { // Validate the internal no-content representation
        throw new ApiError({
          code: "invalid_response", // Report an incompatible response validator
          message: "No-content response validation failed.", // Explain the validation failure
          status: response.status, // Preserve the actual HTTP status
        });
      }

      return {
        data: emptyData, // Return the validated null representation
        status: response.status, // Return HTTP 204
      };
    }

    let payload: unknown; // Store untrusted response data before validation

    try {
      payload =
        JSON.parse(rawBody) as unknown; // Parse the server response without trusting its structure
    } catch {
      if (!accepted) {
        throw new ApiError({
          code: "http_error",
          message: `Backend returned HTTP ${response.status}.`,
          status: response.status,
        }); // Preserve unsuccessful HTTP status information
      }

      throw new ApiError({
        code: "invalid_json",
        message: "Backend returned invalid JSON.",
        status: response.status,
      }); // Reject malformed successful responses
    }

    if (!accepted) {
      throw new ApiError({
        code: "http_error",
        message: `Backend returned HTTP ${response.status}.`,
        status: response.status,
        details: payload,
      }); // Preserve structured backend error information
    }

    if (!options.validator(payload)) {
      throw new ApiError({
        code: "invalid_response",
        message: "Backend response failed runtime validation.",
        status: response.status,
      }); // Reject JSON that violates the expected API contract
    }

    return {
      data: payload,
      status: response.status,
    }; // Return validated and strongly typed response data

  } catch (error: unknown) {
    if (abortCause === "timeout") {
      throw new ApiError({
        code: "timeout",
        message: `Backend request exceeded ${timeoutMs} ms.`,
      }); // Report request timeout
    }

    if (abortCause === "cancelled") {
      throw new ApiError({
        code: "cancelled",
        message: "Backend request was cancelled.",
      }); // Report caller cancellation
    }

    if (isApiError(error)) {
      throw error; // Preserve existing structured API errors
    }

    throw new ApiError({
      code: "network_error",
      message: "Unable to complete the backend request.",
    }); // Normalize remaining network or transport failures

  } finally {
    clearTimeout(timeoutId); // Remove the request timeout timer

    options.signal?.removeEventListener(
      "abort",
      handleExternalAbort,
    ); // Remove the external cancellation listener
  }
}
export type NoContentRequestOptions = Omit<
  ApiRequestOptions<null>,
  "validator" | "expectNoContent" | "acceptedStatuses"
>; // Reuse the existing request options without allowing incompatible response configuration

export async function requestNoContent(
  path: string,
  options: NoContentRequestOptions = {},
): Promise<void> {
  await requestJson<null>(path, {
    ...options, // Preserve method, timeout, cancellation and injected fetcher

    expectNoContent: true, // Require a successful empty HTTP 204 response

    validator: (value: unknown): value is null =>
      value === null, // Validate the internal empty response representation
  });

  // Return no application data after successful completion
}
