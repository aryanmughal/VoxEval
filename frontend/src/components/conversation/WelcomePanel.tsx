
import {
    AudioWaveform,
    MessageSquare,
    Mic,
    ChartNoAxesCombined,
    SlidersHorizontal,
  } from "lucide-react"; // Import conversation feature icons

  interface WelcomePanelProps {
    conversationTitle: string | null; // Receive the selected conversation title
  }

  const features = [
    {
      title: "Text Conversation",
      description: "Interact with conversational language models.",
      icon: MessageSquare,
      color: "text-primary",
    },
    {
      title: "Voice Conversation",
      description: "Record speech and receive spoken AI responses.",
      icon: Mic,
      color: "text-success",
    },
    {
      title: "Research Metrics",
      description: "Measure latency and inference performance.",
      icon: ChartNoAxesCombined,
      color: "text-info",
    },
    {
      title: "Model Configuration",
      description: "Configure model and speech generation parameters.",
      icon: SlidersHorizontal,
      color: "text-warning",
    },
  ] as const; // Define the planned application capabilities

  export default function WelcomePanel({
    conversationTitle,
  }: WelcomePanelProps) {
    return (
      <section className="flex min-h-full items-center justify-center px-5 py-10">

        <div className="w-full max-w-3xl">

          {/* Display the conversation introduction */}
          <div className="mb-10 text-center">

            <div className="mx-auto mb-6 flex h-24 w-24 items-center justify-center rounded-3xl border border-primary/30 bg-primary/5">
              <AudioWaveform
                size={52}
                className="text-primary"
              />
            </div>

            <p className="mb-3 text-xs font-semibold tracking-widest text-primary">
              CONVERSATIONAL AI LABORATORY
            </p>

            <h2 className="break-words text-3xl font-bold tracking-tight sm:text-4xl">
              {conversationTitle ?? "Welcome to VoxEval AI"}
            </h2>

            <p className="mx-auto mt-4 max-w-xl text-sm leading-relaxed text-muted sm:text-base">
              Explore, measure and evaluate speech conversational
              intelligence through a unified research workspace.
            </p>
          </div>

          {/* Display the planned research capabilities */}
          <div className="grid gap-4 sm:grid-cols-2">

            {features.map((feature) => {
              const FeatureIcon = feature.icon; // Select the corresponding feature icon

              return (
                <article
                  key={feature.title}
                  className="rounded-2xl border border-border bg-surface p-5 transition-colors hover:border-primary/30"
                >
                  <FeatureIcon
                    size={25}
                    className={feature.color}
                  />

                  <h3 className="mt-4 font-semibold text-foreground">
                    {feature.title}
                  </h3>

                  <p className="mt-2 text-sm leading-relaxed text-muted">
                    {feature.description}
                  </p>
                </article>
              ); // Render an individual research capability card
            })}
          </div>

          {/* Explain the current development stage */}
          <p className="mt-8 text-center text-xs leading-relaxed text-muted">
            Interface demonstration. Conversation messages,
            microphone recording and live inference metrics
            will be connected in subsequent development stages.
          </p>
        </div>
      </section>
    ); // Render the selected conversation welcome panel
  }
