
"use client"; // Enable client-side configuration state management

import { useState } from "react"; // Import the React state management hook

import {
  DEFAULT_EXPERIMENT_CONFIG,
  EXPERIMENT_PRESETS,
  validateExperimentConfig,
} from "@/lib/experimentConfig"; // Import configuration defaults and validation utilities

import type {
  ExperimentConfig,
  ExperimentPreset,
} from "@/types/experiment"; // Import experiment configuration types

export function useExperimentConfig() {
  const [config, setConfig] =
    useState<ExperimentConfig>({
      ...DEFAULT_EXPERIMENT_CONFIG,
    }); // Initialize the application configuration using scientific defaults

  const [activePreset, setActivePreset] =
    useState<ExperimentPreset>(
      "default",
    ); // Track the currently selected experiment preset

  function updateParameter<K extends keyof ExperimentConfig>(
    parameter: K,
    value: ExperimentConfig[K],
  ) {
    setConfig((previous) => ({
      ...previous,
      [parameter]: value,
    })); // Update only the selected configuration parameter

    setActivePreset(
      "custom",
    ); // Mark manually modified configurations as custom
  }

  function applyPreset(
    presetId: Exclude<ExperimentPreset, "custom">,
  ) {
    const preset = EXPERIMENT_PRESETS.find(
      (item) => item.id === presetId,
    ); // Retrieve the requested predefined experiment configuration

    if (!preset) {
      return; // Ignore unsupported preset identifiers
    }

    setConfig({
      ...preset.config,
    }); // Apply a copy of the selected configuration

    setActivePreset(
      preset.id,
    ); // Update the active preset indicator
  }

  function resetDefaults() {
    setConfig({
      ...DEFAULT_EXPERIMENT_CONFIG,
    }); // Restore the original experiment parameters

    setActivePreset(
      "default",
    ); // Restore the default preset indicator
  }

  const validation =
    validateExperimentConfig(config); // Recalculate validation whenever the component renders

  return {
    config,
    activePreset,
    validation,
    updateParameter,
    applyPreset,
    resetDefaults,
  }; // Expose centralized configuration state and operations
}
