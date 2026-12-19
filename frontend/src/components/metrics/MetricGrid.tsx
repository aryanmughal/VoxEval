
import {
    Mic,
    Brain,
    AudioWaveform,
    Timer,
    Gauge,
    Clock,
    Zap,
    Activity,
  } from "lucide-react"; // Import scientific metric icons

  import MetricCard from "./MetricCard"; // Import the reusable measurement card

  import type {
    ResearchObservation,
  } from "@/types/metrics"; // Import the scientific observation structure

  import {
    PIPELINE_COLORS,
  } from "@/lib/metrics"; // Import consistent pipeline visualization colors

  interface MetricGridProps {
    observation: ResearchObservation; // Receive the selected research observation
  }

  export default function MetricGrid({
    observation,
  }: MetricGridProps) {
    const metrics = observation.metrics; // Extract the selected scientific measurements

    return (
      <section aria-label="Scientific performance metrics">
        {/* Render the primary pipeline latency measurements */}
        <div className="grid grid-cols-1 gap-3 min-[400px]:grid-cols-2 xl:grid-cols-4">
          <MetricCard
            title="ASR latency"
            value={metrics.asr_seconds}
            unit="seconds"
            description="Backend speech recognition processing duration, including measured preprocessing and transcription operations."
            icon={Mic}
            color={PIPELINE_COLORS.ASR}
          />

          <MetricCard
            title="LLM latency"
            value={metrics.llm_seconds}
            unit="seconds"
            description="Time measured for conversational language model processing."
            icon={Brain}
            color={PIPELINE_COLORS.LLM}
          />

          <MetricCard
            title="TTS latency"
            value={metrics.tts_seconds}
            unit="seconds"
            description="Time measured for the speech synthesis stage, including associated synthesis operations."
            icon={AudioWaveform}
            color={PIPELINE_COLORS.TTS}
          />

          <MetricCard
            title="End-to-end latency"
            value={metrics.end_to_end_seconds}
            unit="seconds"
            description="Backend spoken conversation pipeline duration, excluding browser recording, HTTP transfer and audio playback."
            icon={Timer}
            color={PIPELINE_COLORS.TOTAL}
          />
        </div>

        {/* Render the secondary research measurements */}
        <h2 className="mb-3 mt-6 text-sm font-semibold text-foreground">
          Additional research measurements
        </h2>

        <div className="grid grid-cols-1 gap-3 min-[400px]:grid-cols-2 xl:grid-cols-3">
          <MetricCard
            title="Token throughput"
            value={metrics.llm_tokens_per_second}
            unit="tokens / second"
            description="Generated language model tokens divided by measured token generation duration."
            icon={Gauge}
            color="#60a5fa"
          />

          <MetricCard
            title="ASR real-time factor"
            value={metrics.asr_real_time_factor}
            unit="processing / audio duration"
            description="Ratio of measured ASR processing time to input audio duration. Values below one indicate faster-than-real-time processing under the metric's measurement boundary."
            icon={Activity}
            color="#4ade80"
          />

          <MetricCard
            title="TTS real-time factor"
            value={metrics.tts_real_time_factor}
            unit="synthesis / audio duration"
            description="Ratio of speech synthesis time to generated audio duration. Values below one indicate faster-than-real-time synthesis."
            icon={Activity}
            color="#fbbf24"
          />

          <MetricCard
            title="Response audio duration"
            value={metrics.response_audio_duration_seconds}
            unit="seconds"
            description="Playback duration of the generated speech response."
            icon={AudioWaveform}
            color="#a78bfa"
          />

          <MetricCard
            title="First-text latency"
            value={observation.ttft_approximation_seconds}
            unit="seconds"
            description="Approximate elapsed time until the first nonempty streamed text chunk is received. This is not necessarily the exact first-token generation time."
            icon={Zap}
            color="#22d3ee"
          />

          <MetricCard
            title="Conversation turn"
            value={observation.turn_number}
            unit="turn number"
            description="Sequential position of the observation within its original experimental conversation."
            icon={Clock}
            color="#94a3b8"
            decimals={0}
          />
        </div>
      </section>
    );
  }
