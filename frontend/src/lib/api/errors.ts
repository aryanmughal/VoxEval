
export type ApiErrorCode =
  | "network_error" // Network communication failure
  | "timeout" // Request exceeded its time limit
  | "cancelled" // Request cancelled by the caller
  | "http_error" // Unsuccessful HTTP response
  | "invalid_json" // Invalid JSON response
  | "invalid_response" // Response contract validation failure
  | "invalid_request"; // Invalid request configuration

export interface ApiErrorOptions {
  code: ApiErrorCode; // Structured error category
  message: string; // Human-readable error message
  status?: number; // Optional HTTP status code
  details?: unknown; // Optional diagnostic information
}

export class ApiError extends Error {
  readonly code: ApiErrorCode; // Store the error category

  readonly status: number | undefined; // Store the HTTP status

  readonly details: unknown; // Store additional error information

  constructor(options: ApiErrorOptions) {
    super(options.message); // Initialize the parent Error class

    this.name = "ApiError"; // Set the custom error name

    this.code = options.code; // Assign the error category

    this.status = options.status; // Assign the HTTP status

    this.details = options.details; // Assign diagnostic information
  }
}

export function isApiError(error: unknown): error is ApiError {
  return error instanceof ApiError; // Identify structured API errors
}
