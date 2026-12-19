
"use client"; // Enable interactive parameter adjustment

import { useId } from "react"; // Import accessible identifier generation

interface ParameterSliderProps {
  label: string; // Store the parameter display name

  description: string; // Explain the scientific purpose of the parameter

  value: number; // Receive the current numeric parameter value

  min: number; // Define the minimum permitted value

  max: number; // Define the maximum permitted value

  step: number; // Define the adjustment increment

  displayValue: string; // Receive the formatted parameter value

  onChange: (value: number) => void; // Handle parameter changes
}

export default function ParameterSlider({
  label,
  description,
  value,
  min,
  max,
  step,
  displayValue,
  onChange,
}: ParameterSliderProps) {
  const inputId = useId(); // Generate a unique identifier for accessible input labeling

  const descriptionId =
    `${inputId}-description`; // Generate the parameter description identifier

  return (
    <div className="space-y-3">
      {/* Display the parameter name and current value */}
      <div className="flex items-center justify-between gap-3">
        <label
          htmlFor={inputId}
          className="text-sm font-medium text-foreground"
        >
          {label}
        </label>

        <output
          htmlFor={inputId}
          className="rounded-md bg-primary/10 px-3 py-1 font-mono text-sm text-primary"
        >
          {displayValue}
        </output>
      </div>

      {/* Render the accessible native range input */}
      <input
        id={inputId}
        type="range"
        min={min}
        max={max}
        step={step}
        value={value}
        aria-describedby={descriptionId}
        aria-valuetext={displayValue}
        onChange={(event) =>
          onChange(Number(event.target.value))
        }
        className="w-full cursor-pointer accent-primary"
      />

      {/* Display the permitted parameter boundaries */}
      <div className="flex justify-between font-mono text-xs text-muted">
        <span>{min}</span>
        <span>{max}</span>
      </div>

      {/* Explain the scientific purpose of this control */}
      <p
        id={descriptionId}
        className="text-xs leading-relaxed text-muted"
      >
        {description}
      </p>
    </div>
  );
}
