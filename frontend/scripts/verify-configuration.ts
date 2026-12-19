
import assert from "node:assert/strict"; // Import Node.js strict assertion utilities

import {
  DEFAULT_EXPERIMENT_CONFIG,
  EXPERIMENT_PRESETS,
  CONFIGURED_MODELS,
  validateExperimentConfig,
  buildExperimentSnapshot,
  serializeExperimentConfig,
} from "../src/lib/experimentConfig.ts"; // Import scientific configuration utilities

import type {
  ExperimentConfig,
} from "../src/types/experiment.ts"; // Import experiment configuration definitions

let passed = 0; // Count successfully completed verification groups

function verify(
  name: string,
  operation: () => void,
) {
  operation(); // Execute the verification assertions

  passed += 1; // Increment the successful verification count

  console.log(`[PASS] ${name}`); // Display the verification result
}

function createConfig(
  changes: Partial<ExperimentConfig> = {},
): ExperimentConfig {
  return {
    ...DEFAULT_EXPERIMENT_CONFIG,
    ...changes,
  }; // Create an independent configuration for each verification
}

console.log(
  "\nVOXEVAL AI - SCIENTIFIC CONFIGURATION VERIFICATION\n",
); // Display the verification heading

verify("Default configuration is valid", () => {
  assert.equal(
    validateExperimentConfig(createConfig()).valid,
    true,
  ); // Verify the default configuration
});

verify("Scientific default values", () => {
  assert.equal(DEFAULT_EXPERIMENT_CONFIG.language, "auto"); // Verify the default recognition language

  assert.equal(DEFAULT_EXPERIMENT_CONFIG.word_timestamps, true); // Verify default timestamp generation

  assert.equal(DEFAULT_EXPERIMENT_CONFIG.temperature, 0.3); // Verify default temperature

  assert.equal(DEFAULT_EXPERIMENT_CONFIG.max_tokens, 128); // Verify default token count

  assert.equal(DEFAULT_EXPERIMENT_CONFIG.speed, 1); // Verify default synthesis speed

  assert.equal(DEFAULT_EXPERIMENT_CONFIG.volume, 1); // Verify default synthesis volume
});

verify("Temperature boundaries", () => {
  for (const value of [0, 2]) {
    assert.equal(
      validateExperimentConfig(
        createConfig({ temperature: value }),
      ).valid,
      true,
    ); // Accept both valid temperature boundaries
  }

  for (const value of [-0.1, 2.1]) {
    assert.equal(
      validateExperimentConfig(
        createConfig({ temperature: value }),
      ).valid,
      false,
    ); // Reject out-of-range temperature values
  }
});

verify("Token count boundaries", () => {
  for (const value of [1, 128, 4096]) {
    assert.equal(
      validateExperimentConfig(
        createConfig({ max_tokens: value }),
      ).valid,
      true,
    ); // Accept valid integer token limits
  }

  for (const value of [0, -1, 4097, 128.5]) {
    assert.equal(
      validateExperimentConfig(
        createConfig({ max_tokens: value }),
      ).valid,
      false,
    ); // Reject invalid token limits
  }
});

verify("Speech speed boundaries", () => {
  for (const value of [0.5, 1, 2]) {
    assert.equal(
      validateExperimentConfig(
        createConfig({ speed: value }),
      ).valid,
      true,
    ); // Accept valid speech speed values
  }

  for (const value of [0.4, 2.1]) {
    assert.equal(
      validateExperimentConfig(
        createConfig({ speed: value }),
      ).valid,
      false,
    ); // Reject invalid speech speed values
  }
});

verify("Speech volume boundaries", () => {
  for (const value of [0.1, 0.5, 1]) {
    assert.equal(
      validateExperimentConfig(
        createConfig({ volume: value }),
      ).valid,
      true,
    ); // Accept valid speech volume values
  }

  for (const value of [0, -0.1, 1.1]) {
    assert.equal(
      validateExperimentConfig(
        createConfig({ volume: value }),
      ).valid,
      false,
    ); // Reject invalid speech volume values
  }
});

verify("Non-finite number rejection", () => {
  for (const parameter of [
    "temperature",
    "max_tokens",
    "speed",
    "volume",
  ] as const) {
    for (const value of [NaN, Infinity, -Infinity]) {
      assert.equal(
        validateExperimentConfig(
          createConfig({ [parameter]: value }),
        ).valid,
        false,
      ); // Reject non-finite values for every numeric parameter
    }
  }
});

verify("Supported language validation", () => {
  for (const language of [
    "auto",
    "en",
    "hi",
    "ur",
    "mr",
  ] as const) {
    assert.equal(
      validateExperimentConfig(
        createConfig({ language }),
      ).valid,
      true,
    ); // Accept supported recognition languages
  }

  const invalid = createConfig({
    language: "invalid" as ExperimentConfig["language"],
  }); // Construct an invalid runtime language value

  assert.equal(
    validateExperimentConfig(invalid).valid,
    false,
  ); // Reject unsupported language selections
});

verify("Timestamp boolean validation", () => {
  assert.equal(
    validateExperimentConfig(
      createConfig({ word_timestamps: false }),
    ).valid,
    true,
  ); // Accept disabled word timestamps

  const invalid = createConfig({
    word_timestamps: "true" as unknown as boolean,
  }); // Simulate an invalid runtime timestamp value

  assert.equal(
    validateExperimentConfig(invalid).valid,
    false,
  ); // Reject non-boolean timestamp settings
});

verify("All predefined presets are valid", () => {
  assert.equal(
    EXPERIMENT_PRESETS.length,
    4,
  ); // Verify the expected number of experiment presets

  for (const preset of EXPERIMENT_PRESETS) {
    assert.equal(
      validateExperimentConfig(preset.config).valid,
      true,
    ); // Validate every predefined configuration
  }
});

verify("Low-latency preset parameters", () => {
  const preset = EXPERIMENT_PRESETS.find(
    (item) => item.id === "latency",
  ); // Retrieve the low-latency experiment preset

  assert.ok(preset); // Verify that the preset exists

  assert.equal(preset.config.max_tokens, 64); // Verify the reduced token limit

  assert.equal(preset.config.temperature, 0.1); // Verify the configured temperature
});

verify("Reproducibility preset parameters", () => {
  const preset = EXPERIMENT_PRESETS.find(
    (item) => item.id === "research",
  ); // Retrieve the reproducibility experiment preset

  assert.ok(preset); // Verify that the preset exists

  assert.equal(preset.config.temperature, 0); // Verify the reduced sampling variability configuration
});

verify("Default configuration immutability", () => {
  const custom = createConfig(); // Create an independent configuration copy

  custom.temperature = 1.5; // Modify the independent configuration

  assert.equal(
    DEFAULT_EXPERIMENT_CONFIG.temperature,
    0.3,
  ); // Verify that the original defaults remain unchanged

  assert.equal(
    Object.isFrozen(DEFAULT_EXPERIMENT_CONFIG),
    true,
  ); // Verify that default configuration is frozen
});

verify("Experiment snapshot generation", () => {
  const snapshot =
    buildExperimentSnapshot(createConfig()); // Generate a validated experiment snapshot

  assert.equal(snapshot.schema_version, "1.0"); // Verify the snapshot schema version

  assert.equal(snapshot.models.asr, CONFIGURED_MODELS.asr); // Verify recognition model metadata

  assert.equal(snapshot.models.llm, CONFIGURED_MODELS.llm); // Verify language model metadata

  assert.equal(snapshot.models.tts, CONFIGURED_MODELS.tts); // Verify synthesis voice metadata

  assert.deepEqual(
    snapshot.parameters,
    createConfig(),
  ); // Verify exported experiment parameters
});

verify("JSON serialization round trip", () => {
  const config = createConfig({
    language: "hi",
    temperature: 0.7,
    speed: 1.5,
  }); // Create a customized scientific configuration

  const serialized =
    serializeExperimentConfig(config); // Serialize the experiment configuration

  const restored =
    JSON.parse(serialized); // Parse the generated JSON

  assert.deepEqual(
    restored.parameters,
    config,
  ); // Verify that serialization preserves all parameter values
});

verify("Invalid configuration export rejection", () => {
  assert.throws(() =>
    serializeExperimentConfig(
      createConfig({ max_tokens: -1 }),
    ),
  ); // Prevent invalid experiment configurations from being serialized
});

verify("Multiple validation error reporting", () => {
  const result = validateExperimentConfig(
    createConfig({
      temperature: -1,
      max_tokens: 0,
      speed: 3,
      volume: 2,
    }),
  ); // Construct a configuration containing multiple invalid parameters

  assert.equal(result.valid, false); // Verify that the configuration is rejected

  assert.equal(result.errors.length, 4); // Verify that all validation errors are reported
});

console.log(
  "\nDefault experiment configuration:",
); // Display the default configuration heading

console.log(
  serializeExperimentConfig(createConfig()),
); // Display the validated configuration snapshot

console.log(
  `\n${passed} VERIFICATION GROUPS PASSED`,
); // Display the successful verification count

console.log(
  "ALL SCIENTIFIC CONFIGURATION CHECKS PASSED",
); // Display the final verification result
