
from collections import Counter  # Import experimental frequency counting

from benchmarks.context_config import context_config  # Import the default research configuration
from benchmarks.context_generator import context_generator  # Import the controlled context generator


def main():

    print("\n===== VOXEVAL AI CONTEXT GENERATOR =====")  # Display verification heading

    print("Model:", context_config.model)  # Display the selected language model

    print("Context window:", context_config.context_window)  # Display the requested context capacity

    print("Context targets:", context_config.target_context_tokens)  # Display the planned context levels

    print("Research question:", context_config.research_question)  # Display the fixed research task

    previous_length = -1  # Initialize context growth verification

    for target in context_config.target_context_tokens:

        result = context_generator.generate(target)  # Generate a controlled context

        duplicate = context_generator.generate(target)  # Regenerate the same controlled context

        assert result == duplicate  # Verify deterministic generation

        assert result["total_characters"] > previous_length  # Verify increasing input length

        assert result["actual_prompt_tokens"] is None  # Verify unmeasured token counts remain unavailable

        assert result["messages"][-1]["content"].endswith(
            context_config.research_question
        )  # Verify the fixed research question

        previous_length = result["total_characters"]  # Preserve the current input length

        print(f"\n--- Target: {target} tokens ---")  # Display the experimental context level

        print("Estimated tokens:", result["estimated_tokens"])  # Display approximate token count

        print("Actual prompt tokens:", result["actual_prompt_tokens"])  # Display unavailable actual measurement

        print("Background characters:", result["background_characters"])  # Display background length

        print("Total characters:", result["total_characters"])  # Display complete input length

        print("Context hash:", result["context_hash"])  # Display reproducible prompt identity

        print("Deterministic generation: PASS")  # Confirm reproducibility

    schedule = context_generator.build_schedule()  # Generate the randomized research schedule

    expected_count = (
        len(context_config.target_context_tokens)
        * context_config.repetitions
    )  # Calculate the expected observation count

    assert len(schedule) == expected_count  # Verify experiment completeness

    assert schedule == context_generator.build_schedule()  # Verify reproducible scheduling

    counts = Counter(
        record["target_tokens"] for record in schedule
    )  # Count observations per context level

    assert all(
        count == context_config.repetitions
        for count in counts.values()
    )  # Verify balanced context coverage

    print("\n===== RANDOMIZED EXPERIMENT SCHEDULE =====")  # Display schedule heading

    for record in schedule:

        print(record)  # Display each planned research observation

    print("\nTotal planned observations:", len(schedule))  # Display the complete experiment size

    print("Context coverage:", dict(sorted(counts.items())))  # Display balanced experimental coverage

    print("\n[PASS] Controlled context generation verified.")  # Confirm successful verification


if __name__ == "__main__":

    main()  # Execute the verification script
