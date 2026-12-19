
import type {
    ConfigurationValidation,
    ExperimentConfig,
    ExperimentPresetDefinition,
  } from "../types/experiment"; // Import scientific configuration types

  export const DEFAULT_EXPERIMENT_CONFIG: Readonly<ExperimentConfig> =
    Object.freeze({
      language: "auto",
      word_timestamps: true,
      temperature: 0.3,
      max_tokens: 128,
      speed: 1.0,
      volume: 1.0,
    }); // Define immutable default experiment parameters

  export const CONFIGURED_MODELS = Object.freeze({
    asr: "base",
    llm: "qwen2.5:3b",
    tts: "en_US-lessac-medium",
  }); // Identify the currently configured local models

  export const PARAMETER_LIMITS = {
    temperature: {
      min: 0,
      max: 2,
      step: 0.1,
    },
    max_tokens: {
      min: 1,
      max: 4096,
      step: 1,
    },
    speed: {
      min: 0.5,
      max: 2,
      step: 0.1,
    },
    volume: {
      min: 0.1,
      max: 1,
      step: 0.1,
    },
  } as const; // Define limits compatible with the spoken conversation endpoint

  export const RECOGNITION_LANGUAGES = [
    { value: "auto", label: "Automatic detection" },
    { value: "en", label: "English" },
    { value: "hi", label: "Hindi" },
    { value: "ur", label: "Urdu" },
    { value: "mr", label: "Marathi" },
  ] as const; // Define supported recognition language options

  export const EXPERIMENT_PRESETS: readonly ExperimentPresetDefinition[] = [
    {
      id: "default",
      label: "Default",
      description: "Balanced local conversation configuration.",
      config: { ...DEFAULT_EXPERIMENT_CONFIG },
    },
    {
      id: "latency",
      label: "Low latency",
      description: "Restrict output length to investigate response latency.",
      config: {
        ...DEFAULT_EXPERIMENT_CONFIG,
        temperature: 0.1,
        max_tokens: 64,
      },
    },
    {
      id: "research",
      label: "Reproducibility",
      description: "Reduce sampling variability during repeated experiments.",
      config: {
        ...DEFAULT_EXPERIMENT_CONFIG,
        temperature: 0,
        max_tokens: 128,
      },
    },
    {
      id: "creative",
      label: "Creative",
      description: "Investigate responses under higher sampling variability.",
      config: {
        ...DEFAULT_EXPERIMENT_CONFIG,
        temperature: 0.9,
        max_tokens: 256,
      },
    },
  ]; // Define predefined experiment configurations

  function isWithinRange(
    value: number,
    minimum: number,
    maximum: number,
  ): boolean {
    return (
      Number.isFinite(value) &&
      value >= minimum &&
      value <= maximum
    ); // Reject non-finite and out-of-range numeric measurements
  }

  export function validateExperimentConfig(
    config: ExperimentConfig,
  ): ConfigurationValidation {
    const errors: string[] = []; // Collect all validation failures

    const validLanguage = RECOGNITION_LANGUAGES.some(
      (language) => language.value === config.language,
    ); // Check whether the recognition language is supported

    if (!validLanguage) {
      errors.push("Unsupported recognition language."); // Reject invalid language selections
    }

    if (typeof config.word_timestamps !== "boolean") {
      errors.push("Word timestamps must be a boolean."); // Reject invalid timestamp configuration
    }

    if (
      !isWithinRange(
        config.temperature,
        PARAMETER_LIMITS.temperature.min,
        PARAMETER_LIMITS.temperature.max,
      )
    ) {
      errors.push("Temperature must be between 0 and 2."); // Enforce the temperature range
    }

    if (
      !Number.isInteger(config.max_tokens) ||
      !isWithinRange(
        config.max_tokens,
        PARAMETER_LIMITS.max_tokens.min,
        PARAMETER_LIMITS.max_tokens.max,
      )
    ) {
      errors.push("Maximum tokens must be an integer between 1 and 4096."); // Enforce valid token limits
    }

    if (
      !isWithinRange(
        config.speed,
        PARAMETER_LIMITS.speed.min,
        PARAMETER_LIMITS.speed.max,
      )
    ) {
      errors.push("Speech speed must be between 0.5 and 2."); // Enforce the synthesis speed range
    }

    if (
      !isWithinRange(
        config.volume,
        PARAMETER_LIMITS.volume.min,
        PARAMETER_LIMITS.volume.max,
      )
    ) {
      errors.push("Speech volume must be between 0.1 and 1."); // Enforce the synthesis volume range
    }

    return {
      valid: errors.length === 0,
      errors,
    }; // Return the complete validation result
  }

  export function buildExperimentSnapshot(
    config: ExperimentConfig,
  ) {
    const validation =
      validateExperimentConfig(config); // Validate the configuration before exporting

    if (!validation.valid) {
      throw new Error(
        validation.errors.join(" "),
      ); // Prevent invalid experiment configurations from being exported
    }

    return {
      schema_version: "1.0",
      models: { ...CONFIGURED_MODELS },
      parameters: { ...config },
    }; // Generate a structured experiment configuration snapshot
  }

  export function serializeExperimentConfig(
    config: ExperimentConfig,
  ): string {
    return JSON.stringify(
      buildExperimentSnapshot(config),
      null,
      2,
    ); // Convert the validated experiment configuration into formatted JSON
  }
