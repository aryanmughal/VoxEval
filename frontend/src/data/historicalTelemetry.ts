
import type {
    ResearchDataset,
  } from "@/types/metrics"; // Import the scientific dataset structure

  const EXPERIMENT_ID =
    "ca4e249a-d54e-472c-b73a-22d7a19c783d"; // Identify the completed spoken conversation experiment

  const CONVERSATION_ID =
    "5deb54dc-be1b-4290-8663-3e7771fbf0c4"; // Identify the original experimental conversation

  export const HISTORICAL_TELEMETRY: ResearchDataset = {
    experiment_id: EXPERIMENT_ID, // Associate the dataset with its original experiment

    title: "Complete Spoken Conversation Experiment", // Provide the research experiment title

    description:
      "Two consecutive spoken conversation turns processed locally using Faster-Whisper, Ollama and Piper.", // Describe the original experiment

    source: "historical", // Explicitly identify these measurements as historical

    limitations: [
      "Only two conversation turns were observed.", // Document the limited sample size

      "The observations are not a controlled cold-versus-warm benchmark.", // Prevent unsupported causal conclusions

      "Model residency, caching and operating system resource usage were not independently controlled.", // Document potential confounding factors

      "End-to-end latency excludes browser recording, HTTP upload, network transfer and audio playback.", // Define the measurement boundary

      "Unavailable measurements are represented as null.", // Prevent fabricated scientific measurements

      "Latency measurements are reproduced at their previously reported precision.", // Document numerical precision
    ],

    observations: [
      {
        id: "historical-turn-001", // Identify the first historical observation

        experiment_id: EXPERIMENT_ID, // Associate the observation with its experiment

        conversation_id: CONVERSATION_ID, // Associate the observation with its conversation

        label: "First turn", // Provide the chart label

        turn_number: 1, // Record the first conversation turn

        source: "historical", // Identify the measurement source

        llm_model: "qwen2.5:3b", // Record the original conversational model

        asr_model: "base", // Record the original speech recognition model

        tts_voice: "en_US-lessac-medium", // Record the original speech synthesis voice

        metrics: {
          asr_seconds: 3.5902, // Record measured ASR processing latency

          llm_seconds: 12.3375, // Record measured LLM processing latency

          tts_seconds: 2.5119, // Record measured TTS stage latency

          end_to_end_seconds: 18.4397, // Record measured pipeline latency

          asr_real_time_factor: null, // Leave the unimported ASR real-time factor unavailable

          tts_real_time_factor: null, // Leave the unimported TTS real-time factor unavailable

          response_audio_duration_seconds: 9.6015, // Record the generated speech duration

          llm_tokens_per_second: null, // Leave the unimported throughput measurement unavailable
        },

        ttft_approximation_seconds: null, // No streaming first-text measurement was imported
      },

      {
        id: "historical-turn-002", // Identify the second historical observation

        experiment_id: EXPERIMENT_ID, // Associate the observation with its experiment

        conversation_id: CONVERSATION_ID, // Associate the observation with its conversation

        label: "Follow-up turn", // Provide the chart label

        turn_number: 2, // Record the second conversation turn

        source: "historical", // Identify the measurement source

        llm_model: "qwen2.5:3b", // Record the original conversational model

        asr_model: "base", // Record the original speech recognition model

        tts_voice: "en_US-lessac-medium", // Record the original speech synthesis voice

        metrics: {
          asr_seconds: 2.2002, // Record measured ASR processing latency

          llm_seconds: 6.6755, // Record measured LLM processing latency

          tts_seconds: 2.2143, // Record measured TTS stage latency

          end_to_end_seconds: 11.0902, // Record measured pipeline latency

          asr_real_time_factor: null, // Leave the unimported ASR real-time factor unavailable

          tts_real_time_factor: null, // Leave the unimported TTS real-time factor unavailable

          response_audio_duration_seconds: 9.5782, // Record the generated speech duration

          llm_tokens_per_second: null, // Leave the unimported throughput measurement unavailable
        },

        ttft_approximation_seconds: null, // No streaming first-text measurement was imported
      },
    ],
  };
