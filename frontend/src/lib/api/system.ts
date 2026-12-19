
import type {
  ApplicationResponse,
  BackendHealthResponse,
  SystemResponse,
  ModelsResponse,
} from "../../types/api.ts"; // Import backend response types

import {
  requestJson,
} from "./client.ts"; // Import the centralized HTTP client

import {
  ApiError,
} from "./errors.ts"; // Import structured error handling

import {
  isApplicationResponse,
  isBackendHealthResponse,
  isSystemResponse,
  isModelsResponse,
} from "./validators.ts"; // Import endpoint-specific runtime validators

export interface SystemRequestOptions {
  signal?: AbortSignal; // Optional caller cancellation signal
  timeoutMs?: number; // Optional timeout override
  fetcher?: typeof fetch; // Optional injected fetch implementation
}

export async function getApplication(
  options: SystemRequestOptions = {},
): Promise<ApplicationResponse> {
  const response = await requestJson<ApplicationResponse>(
    "/",
    {
      ...options,
      validator: isApplicationResponse,
    },
  ); // Request and validate backend application information

  return response.data; // Return typed application metadata
}

export async function getBackendHealth(
  options: SystemRequestOptions = {},
): Promise<BackendHealthResponse> {
  const response = await requestJson<BackendHealthResponse>(
    "/health",
    {
      ...options,
      validator: isBackendHealthResponse,
      acceptedStatuses: [503],
    },
  ); // Permit a valid degraded backend response with HTTP 503

  if (
    response.status === 200 &&
    response.data.status === "healthy"
  ) {
    return response.data; // Return a healthy backend response
  }

  if (
    response.status === 503 &&
    response.data.status === "degraded"
  ) {
    return response.data; // Return a reachable but degraded backend response
  }

  throw new ApiError({
    code: "invalid_response",
    message: "Backend health status and HTTP status are inconsistent.",
    status: response.status,
  }); // Reject contradictory health information
}

export async function getSystem(
  options: SystemRequestOptions = {},
): Promise<SystemResponse> {
  const response = await requestJson<SystemResponse>(
    "/api/v1/system",
    {
      ...options,
      validator: isSystemResponse,
    },
  ); // Request and validate backend system information

  return response.data; // Return typed system information
}

export async function getModels(
  options: SystemRequestOptions = {},
): Promise<ModelsResponse> {
  const response = await requestJson<ModelsResponse>(
    "/api/v1/models",
    {
      ...options,
      validator: isModelsResponse,
    },
  ); // Request and validate the installed model collection

  return response.data; // Return typed model information
}
