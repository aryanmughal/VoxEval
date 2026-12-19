
"use client"; // Enable interactive tooltip behavior

import { useId, useState } from "react"; // Import React state and identifier utilities

import { Info } from "lucide-react"; // Import the information icon

interface MetricTooltipProps {
  description: string; // Store the scientific definition of the metric
}

export default function MetricTooltip({
  description,
}: MetricTooltipProps) {
  const [isOpen, setIsOpen] = useState(false); // Store tooltip visibility

  const tooltipId = useId(); // Generate a unique accessible tooltip identifier

  return (
    <div className="relative">
      <button
        type="button"
        aria-label="Show metric definition"
        aria-expanded={isOpen}
        aria-controls={tooltipId}
        onClick={() => setIsOpen((previous) => !previous)}
        onBlur={() => setIsOpen(false)}
        onKeyDown={(event) => {
          if (event.key === "Escape") {
            setIsOpen(false); // Close the tooltip using the Escape key
          }
        }}
        className="rounded-md p-1 text-muted transition-colors hover:bg-surface-hover hover:text-primary"
      >
        <Info size={16} />
      </button>

      {/* Display the scientific definition when requested */}
      {isOpen && (
        <div
          id={tooltipId}
          role="tooltip"
          className="absolute right-0 top-full z-30 mt-2 w-52 max-w-[75vw] rounded-lg border border-border bg-surface-raised p-3 text-left text-xs leading-relaxed text-foreground shadow-xl"
        >
          {description}
        </div>
      )}
    </div>
  );
}
