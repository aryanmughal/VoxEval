
import { Mic } from "lucide-react"; // Import the microphone icon

export default function MicrophoneButton() {
  return (
    <button
      type="button"
      disabled
      aria-label="Microphone recording not yet available"
      title="Microphone recording will be enabled in Phase 1.6D"
      className="rounded-xl border border-border bg-surface p-3 text-muted"
    >
      <Mic size={20} />
    </button>
  ); // Render the microphone placeholder without requesting browser permissions
}
