
export type RecognitionLanguage =
  | "auto"
  | "en"
  | "hi"
  | "ur"
  | "mr"; // Define supported language selections

export type ExperimentPreset =
  | "default"
  | "latency"
  | "research"
  | "creative"
  | "custom"; // Define experiment configuration categories

export interface ExperimentConfig {
  language: RecognitionLanguage; // Store the selected recognition language

  word_timestamps: boolean; // Enable or disable word-level timestamps

  temperature: number; // Control LLM sampling randomness

  max_tokens: number; // Limit the generated response token count

  speed: number; // Control speech synthesis speed

  volume: number; // Control speech synthesis volume
}

export interface ConfigurationValidation {
  valid: boolean; // Indicate whether all parameters are valid

  errors: string[]; // Store configuration validation errors
}

export interface ExperimentPresetDefinition {
  id: Exclude<ExperimentPreset, "custom">; // Identify a predefined experiment preset

  label: string; // Store the user-facing preset name

  description: string; // Explain the scientific purpose of the preset

  config: ExperimentConfig; // Store the associated experiment parameters
}
