
"use client"; // Enable interactive scientific configuration controls

import { useState } from "react"; // Import local interface state management

import {
  AudioLines,
  Brain,
  Volume2,
  SlidersHorizontal,
  Copy,
  Check,
  RotateCcw,
  FileJson,
  AlertTriangle,
} from "lucide-react"; // Import scientific configuration interface icons

import ParameterSlider from "./ParameterSlider"; // Import the reusable parameter adjustment component

import {
  CONFIGURED_MODELS,
  EXPERIMENT_PRESETS,
  PARAMETER_LIMITS,
  RECOGNITION_LANGUAGES,
  serializeExperimentConfig,
} from "@/lib/experimentConfig"; // Import scientific configuration utilities

import type {
  useExperimentConfig,
} from "@/hooks/useExperimentConfig"; // Import the centralized configuration hook type

import type {
  RecognitionLanguage,
} from "@/types/experiment"; // Import supported recognition language definitions

interface ModelConfigurationPanelProps {
  controller: ReturnType<typeof useExperimentConfig>; // Receive the shared application configuration controller
}

export default function ModelConfigurationPanel({
  controller,
}: ModelConfigurationPanelProps) {
  const {
    config,
    activePreset,
    validation,
    updateParameter,
    applyPreset,
    resetDefaults,
  } = controller; // Retrieve centralized configuration state and operations

  const [copyStatus, setCopyStatus] =
    useState<"idle" | "copied" | "error">(
      "idle",
    ); // Track clipboard operation feedback

  const configurationJson = validation.valid
    ? serializeExperimentConfig(config)
    : ""; // Generate JSON only when all parameters are valid

  async function handleCopyConfiguration() {
    if (!validation.valid) {
      return; // Prevent copying invalid experiment parameters
    }

    try {
      await navigator.clipboard.writeText(
        configurationJson,
      ); // Copy the validated configuration snapshot

      setCopyStatus(
        "copied",
      ); // Display successful clipboard feedback
    } catch {
      setCopyStatus(
        "error",
      ); // Display clipboard failure feedback
    }
  }

  function handleReset() {
    resetDefaults(); // Restore scientific configuration defaults

    setCopyStatus(
      "idle",
    ); // Clear previous clipboard feedback
  }

  return (
    <div
      className="mx-auto max-w-6xl space-y-6"
      onChange={() => setCopyStatus("idle")}
    >
      {/* Render the configuration workspace heading */}
      <header className="space-y-2">
        <div className="flex items-center gap-3">
          <SlidersHorizontal
            size={28}
            className="shrink-0 text-primary"
            aria-hidden="true"
          />

          <h1 className="text-2xl font-semibold text-foreground">
            Scientific Model Configuration
          </h1>
        </div>

        <p className="text-sm leading-relaxed text-muted">
          Configure experiment parameters for speech recognition,
          conversational inference and speech synthesis.
        </p>
      </header>

      {/* Clearly identify the current frontend-only implementation */}
      <div className="flex items-start gap-3 rounded-xl border border-warning/20 bg-warning/5 p-4">
        <AlertTriangle
          size={18}
          className="mt-0.5 shrink-0 text-warning"
          aria-hidden="true"
        />

        <p className="text-sm leading-relaxed text-muted">
          Configuration mode only. These parameters are not yet
          connected to live backend inference. Historical research
          observations remain unchanged.
        </p>
      </div>

      {/* Render predefined experiment configuration presets */}
      <section className="space-y-4 rounded-xl border border-border bg-surface p-5">
        <h2 className="font-semibold text-foreground">
          Experiment Presets
        </h2>

        <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
          {EXPERIMENT_PRESETS.map((preset) => {
            const isActive =
              activePreset === preset.id; // Determine whether this preset is selected

            return (
              <button
                key={preset.id}
                type="button"
                aria-pressed={isActive}
                onClick={() => {
                  applyPreset(preset.id); // Apply the requested experiment preset

                  setCopyStatus("idle"); // Clear outdated clipboard feedback
                }}
                className={`rounded-lg border p-4 text-left transition-colors ${
                  isActive
                    ? "border-primary bg-primary/10"
                    : "border-border bg-background hover:border-muted"
                }`}
              >
                <span
                  className={`block text-sm font-semibold ${
                    isActive
                      ? "text-primary"
                      : "text-foreground"
                  }`}
                >
                  {preset.label}
                </span>

                <span className="mt-2 block text-xs leading-relaxed text-muted">
                  {preset.description}
                </span>
              </button>
            );
          })}
        </div>

        <p className="text-xs text-muted">
          Active configuration:{" "}
          <span className="font-medium capitalize text-primary">
            {activePreset}
          </span>
        </p>
      </section>

      {/* Render speech recognition configuration */}
      <section className="space-y-5 rounded-xl border border-border bg-surface p-5">
        <div className="flex items-center gap-3">
          <AudioLines
            className="text-success"
            aria-hidden="true"
          />

          <h2 className="font-semibold text-foreground">
            Speech Recognition (ASR)
          </h2>
        </div>

        {/* Display configured model metadata without claiming live availability */}
        <div className="rounded-lg border border-border bg-background p-4">
          <p className="text-xs text-muted">
            Configured recognition model
          </p>

          <p className="mt-1 font-mono text-sm text-foreground">
            Faster-Whisper {CONFIGURED_MODELS.asr}
          </p>

          <p className="mt-1 text-xs text-muted">
            CPU · INT8 · Multilingual
          </p>
        </div>

        {/* Render the recognition language selector */}
        <div className="space-y-2">
          <label
            htmlFor="recognition-language"
            className="text-sm font-medium text-foreground"
          >
            Recognition language
          </label>

          <select
            id="recognition-language"
            value={config.language}
            onChange={(event) =>
              updateParameter(
                "language",
                event.target.value as RecognitionLanguage,
              )
            }
            className="w-full rounded-lg border border-border bg-background px-3 py-3 text-sm text-foreground"
          >
            {RECOGNITION_LANGUAGES.map((language) => (
              <option
                key={language.value}
                value={language.value}
              >
                {language.label}
              </option>
            ))}
          </select>

          <p className="text-xs text-muted">
            Compare automatic language detection with explicitly
            selected recognition languages.
          </p>
        </div>

        {/* Render word-level timestamp configuration */}
        <label className="flex cursor-pointer items-start gap-3">
          <input
            type="checkbox"
            checked={config.word_timestamps}
            onChange={(event) =>
              updateParameter(
                "word_timestamps",
                event.target.checked,
              )
            }
            className="mt-1 h-4 w-4 accent-primary"
          />

          <span>
            <span className="block text-sm font-medium text-foreground">
              Enable word-level timestamps
            </span>

            <span className="mt-1 block text-xs text-muted">
              Request timing information for individual recognized words.
            </span>
          </span>
        </label>
      </section>

      {/* Render conversational language model configuration */}
      <section className="space-y-6 rounded-xl border border-border bg-surface p-5">
        <div className="flex items-center gap-3">
          <Brain
            className="text-info"
            aria-hidden="true"
          />

          <h2 className="font-semibold text-foreground">
            Conversational Language Model
          </h2>
        </div>

        <div className="rounded-lg border border-border bg-background p-4">
          <p className="text-xs text-muted">
            Configured language model
          </p>

          <p className="mt-1 font-mono text-sm text-foreground">
            {CONFIGURED_MODELS.llm}
          </p>

          <p className="mt-1 text-xs text-muted">
            Local inference through Ollama
          </p>
        </div>

        {/* Render the LLM sampling temperature control */}
        <ParameterSlider
          label="Temperature"
          description="Controls sampling variability. Lower values generally reduce randomness but do not guarantee factual accuracy or identical responses."
          value={config.temperature}
          {...PARAMETER_LIMITS.temperature}
          displayValue={config.temperature.toFixed(1)}
          onChange={(value) =>
            updateParameter("temperature", value)
          }
        />

        {/* Render the maximum generated token count */}
        <div className="space-y-2">
          <label
            htmlFor="maximum-tokens"
            className="text-sm font-medium text-foreground"
          >
            Maximum generated tokens
          </label>

          <input
            id="maximum-tokens"
            type="number"
            {...PARAMETER_LIMITS.max_tokens}
            value={
              Number.isFinite(config.max_tokens)
                ? config.max_tokens
                : ""
            }
            onChange={(event) =>
              updateParameter(
                "max_tokens",
                event.target.valueAsNumber,
              )
            }
            className="w-full rounded-lg border border-border bg-background px-3 py-3 font-mono text-sm text-foreground"
          />

          <p className="text-xs leading-relaxed text-muted">
            Supported range: 1–4096. The recommended initial
            experiment setting is 128 tokens for local CPU inference.
          </p>
        </div>
      </section>

      {/* Render speech synthesis configuration */}
      <section className="space-y-6 rounded-xl border border-border bg-surface p-5">
        <div className="flex items-center gap-3">
          <Volume2
            className="text-warning"
            aria-hidden="true"
          />

          <h2 className="font-semibold text-foreground">
            Speech Synthesis (TTS)
          </h2>
        </div>

        <div className="rounded-lg border border-border bg-background p-4">
          <p className="text-xs text-muted">
            Configured synthesis voice
          </p>

          <p className="mt-1 break-all font-mono text-sm text-foreground">
            {CONFIGURED_MODELS.tts}
          </p>

          <p className="mt-1 text-xs text-muted">
            Piper · English voice · CPU
          </p>
        </div>

        {/* Render speech synthesis speed adjustment */}
        <ParameterSlider
          label="Speech speed"
          description="Adjust the requested synthesis speaking rate. Actual audio duration must be measured experimentally."
          value={config.speed}
          {...PARAMETER_LIMITS.speed}
          displayValue={`${config.speed.toFixed(1)}×`}
          onChange={(value) =>
            updateParameter("speed", value)
          }
        />

        {/* Render speech synthesis volume adjustment */}
        <ParameterSlider
          label="Speech volume"
          description="Adjust synthesis amplitude scaling. This is not a calibrated physical loudness measurement."
          value={config.volume}
          {...PARAMETER_LIMITS.volume}
          displayValue={`${Math.round(config.volume * 100)}%`}
          onChange={(value) =>
            updateParameter("volume", value)
          }
        />
      </section>

      {/* Render configuration validation results */}
      <section className="space-y-3 rounded-xl border border-border bg-surface p-5">
        <h2 className="font-semibold text-foreground">
          Configuration Validation
        </h2>

        {validation.valid ? (
          <div
            role="status"
            className="flex items-center gap-2 text-sm text-success"
          >
            <Check size={18} aria-hidden="true" />
            All experiment parameters are valid.
          </div>
        ) : (
          <div
            role="alert"
            className="space-y-2 text-sm text-danger"
          >
            {validation.errors.map((error) => (
              <p key={error}>{error}</p>
            ))}
          </div>
        )}
      </section>

      {/* Render the validated research configuration snapshot */}
      <section className="space-y-4 rounded-xl border border-border bg-surface p-5">
        <div className="flex items-center gap-3">
          <FileJson
            className="text-primary"
            aria-hidden="true"
          />

          <h2 className="font-semibold text-foreground">
            Experiment Configuration Snapshot
          </h2>
        </div>

        <pre className="max-h-96 overflow-auto rounded-lg border border-border bg-background p-4 font-mono text-xs leading-relaxed text-foreground">
          {validation.valid
            ? configurationJson
            : "Resolve configuration validation errors to generate JSON."}
        </pre>

        {/* Render configuration management actions */}
        <div className="flex flex-wrap items-center justify-between gap-3">
          <button
            type="button"
            onClick={handleReset}
            className="flex items-center gap-2 rounded-lg border border-border px-4 py-3 text-sm text-muted hover:bg-surface-hover hover:text-foreground"
          >
            <RotateCcw size={16} aria-hidden="true" />
            Reset Defaults
          </button>

          <button
            type="button"
            disabled={!validation.valid}
            onClick={handleCopyConfiguration}
            className="flex items-center gap-2 rounded-lg bg-primary px-4 py-3 text-sm font-semibold text-background disabled:cursor-not-allowed disabled:opacity-40"
          >
            {copyStatus === "copied" ? (
              <Check size={16} aria-hidden="true" />
            ) : (
              <Copy size={16} aria-hidden="true" />
            )}

            {copyStatus === "copied"
              ? "Copied"
              : "Copy Configuration"}
          </button>
        </div>

        {/* Display accessible clipboard operation feedback */}
        <p
          aria-live="polite"
          className={`text-xs ${
            copyStatus === "error"
              ? "text-danger"
              : "text-muted"
          }`}
        >
          {copyStatus === "error"
            ? "Clipboard access failed. Select and copy the JSON manually."
            : copyStatus === "copied"
              ? "Experiment configuration copied successfully."
              : "Export this snapshot to document experiment parameters."}
        </p>
      </section>
    </div>
  );
}
