
export type TelemetrySource =
  | "historical"
  | "live"; // Identify whether measurements originate from historical or live experiments

export interface SpokenVoiceMetrics {
  asr_seconds: number; // Measure speech recognition processing time

  llm_seconds: number; // Measure language model processing time

  tts_seconds: number; // Measure speech synthesis stage processing time

  end_to_end_seconds: number; // Measure the backend spoken conversation pipeline duration

  asr_real_time_factor: number | null; // Store the speech recognition real-time factor

  tts_real_time_factor: number | null; // Store the speech synthesis real-time factor

  response_audio_duration_seconds: number | null; // Store the generated audio duration

  llm_tokens_per_second: number | null; // Store language model token generation throughput
}

export interface ResearchObservation {
  id: string; // Identify an individual research observation

  experiment_id: string; // Associate the observation with its research experiment

  conversation_id: string; // Associate the observation with its conversation

  label: string; // Provide a human-readable observation label

  turn_number: number; // Record the conversation turn number

  source: TelemetrySource; // Identify historical or live telemetry

  llm_model: string; // Identify the conversational language model

  asr_model: string; // Identify the speech recognition model

  tts_voice: string; // Identify the speech synthesis voice

  metrics: SpokenVoiceMetrics; // Store the scientific pipeline measurements

  ttft_approximation_seconds: number | null; // Store streaming first-text latency when available
}

export interface PipelineStage {
  name: string; // Provide the processing stage name

  seconds: number; // Store the measured processing duration

  percentage: number; // Store the percentage of combined stage processing time

  color: string; // Store the visualization color
}

export interface LatencyChartPoint {
  label: string; // Provide the chart observation label

  ASR: number; // Store speech recognition latency

  LLM: number; // Store language model latency

  TTS: number; // Store speech synthesis latency

  total: number; // Store measured end-to-end latency
}

export interface LatencyComparison {
  baseline_seconds: number; // Store the baseline observation duration

  comparison_seconds: number; // Store the comparison observation duration

  difference_seconds: number; // Store the absolute signed latency difference

  reduction_percentage: number | null; // Store the relative latency reduction

  speedup_ratio: number | null; // Store the baseline-to-comparison latency ratio
}

export interface ResearchDataset {
  experiment_id: string; // Identify the source research experiment

  title: string; // Provide the experiment title

  description: string; // Describe the experiment methodology

  source: TelemetrySource; // Identify the origin of the measurements

  limitations: string[]; // Document scientific interpretation limitations

  observations: ResearchObservation[]; // Store the individual research observations
}
