
import type {
    ApplicationResponse,
    BackendHealthResponse,
    SystemResponse,
    OllamaModelDetails,
    OllamaModel,
    ModelsResponse,
  } from "../../types/api.ts"; // Import the expected API response contracts

  export function isRecord(
    value: unknown,
  ): value is Record<string, unknown> {
    return (
      typeof value === "object" &&
      value !== null &&
      !Array.isArray(value)
    ); // Verify that the value is a non-null object
  }

  export function isNonEmptyString(
    value: unknown,
  ): value is string {
    return (
      typeof value === "string" &&
      value.trim().length > 0
    ); // Reject missing, non-string and blank values
  }

  export function isNonNegativeInteger(
    value: unknown,
  ): value is number {
    return (
      typeof value === "number" &&
      Number.isSafeInteger(value) &&
      value >= 0
    ); // Verify a safely representable non-negative integer
  }

  export function isStringArray(
    value: unknown,
  ): value is string[] {
    return (
      Array.isArray(value) &&
      value.every((item) => typeof item === "string")
    ); // Verify that every array element is a string
  }

  export function isApplicationResponse(
    value: unknown,
  ): value is ApplicationResponse {
    if (!isRecord(value)) {
      return false; // Reject values that are not objects
    }

    return (
      isNonEmptyString(value.application) &&
      isNonEmptyString(value.version) &&
      isNonEmptyString(value.message) &&
      isNonEmptyString(value.documentation) &&
      isNonEmptyString(value.health)
    ); // Validate the complete application response
  }

  export function isBackendHealthResponse(
    value: unknown,
  ): value is BackendHealthResponse {
    if (!isRecord(value)) {
      return false; // Reject invalid health response objects
    }

    if (
      value.backend !== "running" ||
      !isNonEmptyString(value.default_model)
    ) {
      return false; // Reject missing backend identity information
    }

    if (value.status === "healthy") {
      return value.ollama === "connected"; // Require a connected dependency for healthy status
    }

    if (value.status === "degraded") {
      return (
        isNonEmptyString(value.ollama) &&
        value.ollama !== "connected"
      ); // Require a reported dependency failure for degraded status
    }

    return false; // Reject unsupported health states
  }

  export function isSystemResponse(
    value: unknown,
  ): value is SystemResponse {
    if (!isRecord(value)) {
      return false; // Reject invalid system response objects
    }

    return (
      isNonEmptyString(value.application) &&
      isNonEmptyString(value.version) &&
      isNonEmptyString(value.environment) &&
      isNonEmptyString(value.python_version) &&
      isNonEmptyString(value.operating_system) &&
      isNonEmptyString(value.default_model)
    ); // Validate all required system fields
  }

  export function isOllamaModelDetails(
    value: unknown,
  ): value is OllamaModelDetails {
    if (!isRecord(value)) {
      return false; // Reject invalid model metadata
    }

    const optionalStringFields = [
      "parent_model",
      "format",
      "family",
      "parameter_size",
      "quantization_level",
      "runner",
    ]; // Define optional textual metadata fields

    for (const field of optionalStringFields) {
      if (
        value[field] !== undefined &&
        typeof value[field] !== "string"
      ) {
        return false; // Reject malformed textual metadata
      }
    }

    if (
      value.families !== undefined &&
      value.families !== null &&
      !isStringArray(value.families)
    ) {
      return false; // Reject malformed model family collections
    }

    const optionalNumericFields = [
      "context_length",
      "embedding_length",
    ]; // Define optional numeric metadata fields

    for (const field of optionalNumericFields) {
      if (
        value[field] !== undefined &&
        !isNonNegativeInteger(value[field])
      ) {
        return false; // Reject malformed numeric metadata
      }
    }

    return true; // Accept valid model details
  }

  export function isOllamaModel(
    value: unknown,
  ): value is OllamaModel {
    if (!isRecord(value)) {
      return false; // Reject invalid model objects
    }

    return (
      isNonEmptyString(value.name) &&
      isNonEmptyString(value.model) &&
      isNonEmptyString(value.modified_at) &&
      isNonNegativeInteger(value.size) &&
      isNonEmptyString(value.digest) &&
      isOllamaModelDetails(value.details) &&
      (
        value.capabilities === undefined ||
        isStringArray(value.capabilities)
      )
    ); // Validate model identity, storage and scientific metadata
  }

  export function isModelsResponse(
    value: unknown,
  ): value is ModelsResponse {
    if (!isRecord(value)) {
      return false; // Reject invalid model listing objects
    }

    return (
      value.success === true &&
      isNonNegativeInteger(value.count) &&
      Array.isArray(value.models) &&
      value.models.every(isOllamaModel) &&
      value.count === value.models.length
    ); // Validate the model collection and reported count
  }
