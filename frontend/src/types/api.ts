
export interface ApplicationResponse {
    application: string; // Backend application name
    version: string; // Backend application version
    message: string; // Application welcome message
    documentation: string; // Swagger documentation endpoint
    health: string; // Backend health endpoint
  }

  export interface HealthyBackendResponse {
    status: "healthy"; // Successful backend health state
    backend: "running"; // FastAPI is running
    ollama: "connected"; // Ollama is reachable
    default_model: string; // Configured default language model
  }

  export interface DegradedBackendResponse {
    status: "degraded"; // Backend is reachable but a dependency is unavailable
    backend: "running"; // FastAPI remains operational
    ollama: string; // Backend-reported Ollama dependency state
    default_model: string; // Configured default language model
  }

  export type BackendHealthResponse =
    | HealthyBackendResponse
    | DegradedBackendResponse; // Represent supported backend health states

  export interface SystemResponse {
    application: string; // Backend application name
    version: string; // Backend version
    environment: string; // Development or deployment environment
    python_version: string; // Active Python runtime version
    operating_system: string; // Backend operating system
    default_model: string; // Default conversational model
  }

  export interface OllamaModelDetails {
    parent_model?: string; // Optional parent model identifier
    format?: string; // Model storage format
    family?: string; // Primary model family
    families?: string[] | null; // Supported model families
    parameter_size?: string; // Human-readable parameter count
    quantization_level?: string; // Model quantization format
    context_length?: number; // Reported supported context length
    embedding_length?: number; // Reported embedding dimension
    runner?: string; // Model inference runner
  }

  export interface OllamaModel {
    name: string; // Installed model name
    model: string; // Model identifier
    modified_at: string; // Model modification timestamp
    size: number; // Model storage size in bytes
    digest: string; // Model content digest
    details: OllamaModelDetails; // Scientific model metadata
    capabilities?: string[]; // Optional reported model capabilities
  }

  export interface ModelsResponse {
    success: true; // Successful model listing
    count: number; // Number of returned models
    models: OllamaModel[]; // Installed model collection
  }

  export type ResponseValidator<T> = (
    value: unknown,
  ) => value is T; // Define a reusable runtime type guard
