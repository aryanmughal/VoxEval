
from collections import Counter  # Import experimental frequency counting

import pytest  # Import automated testing support
from pydantic import ValidationError  # Import configuration validation errors

from benchmarks.context_config import ContextBenchmarkConfig  # Import context configuration
from benchmarks.context_generator import ContextGenerator  # Import the controlled context generator


@pytest.fixture
def generator():

    return ContextGenerator()  # Create an independent generator for each test


def test_default_configuration():

    config = ContextBenchmarkConfig()  # Create the default configuration

    assert config.context_window == 4096  # Verify the requested context capacity

    assert config.target_context_tokens == (128, 256, 512, 1024, 2048)  # Verify context targets


def test_empty_context_targets():

    with pytest.raises(ValidationError):

        ContextBenchmarkConfig(target_context_tokens=())  # Reject empty context levels


def test_duplicate_context_targets():

    with pytest.raises(ValidationError):

        ContextBenchmarkConfig(target_context_tokens=(128, 128))  # Reject duplicate context levels


def test_unsorted_context_targets():

    with pytest.raises(ValidationError):

        ContextBenchmarkConfig(target_context_tokens=(512, 128))  # Reject unordered context levels


def test_context_budget_exceeded():

    with pytest.raises(ValidationError):

        ContextBenchmarkConfig(
            context_window=1024,
            target_context_tokens=(2048,)
        )  # Reject insufficient context capacity


def test_small_context_target():

    with pytest.raises(ValidationError):

        ContextBenchmarkConfig(target_context_tokens=(16,))  # Reject impractical context targets


def test_token_estimation(generator):

    assert generator.estimate_tokens("abcdefgh") == 2  # Verify approximate token estimation


def test_token_estimation_rounding(generator):

    assert generator.estimate_tokens("abcde") == 2  # Verify upward token rounding


def test_deterministic_generation(generator):

    first = generator.generate(512)  # Generate the first controlled context

    second = generator.generate(512)  # Generate the identical context again

    assert first == second  # Verify reproducible generation


def test_different_seeds(generator):

    first = generator.generate(512, seed=42)  # Generate context using the first seed

    second = generator.generate(512, seed=43)  # Generate context using another seed

    assert first["context_hash"] != second["context_hash"]  # Verify different generated content


def test_increasing_context_lengths(generator):

    lengths = [
        generator.generate(target)["total_characters"]
        for target in generator.config.target_context_tokens
    ]  # Generate all planned context lengths

    assert all(
        first < second
        for first, second in zip(lengths, lengths[1:])
    )  # Verify strictly increasing input length


def test_fixed_question(generator):

    for target in generator.config.target_context_tokens:

        result = generator.generate(target)  # Generate the experimental context

        assert result["messages"][-1]["content"].endswith(
            generator.config.research_question
        )  # Verify unchanged research question


def test_fixed_system_prompt(generator):

    result = generator.generate(1024)  # Generate a longer experimental context

    assert result["messages"][0]["content"] == generator.config.system_prompt  # Verify fixed system instructions


def test_expected_answer(generator):

    result = generator.generate(128)  # Generate a controlled context

    assert result["expected_answer"] == "Paris"  # Verify the fixed expected answer


def test_actual_tokens_unavailable(generator):

    result = generator.generate(256)  # Generate an uncalibrated context

    assert result["actual_prompt_tokens"] is None  # Prevent fabricated token measurements


def test_context_hash(generator):

    result = generator.generate(512)  # Generate controlled context

    assert len(result["context_hash"]) == 64  # Verify SHA-256 hash length

    assert result["context_hash"] == generator.calculate_hash(
        result["messages"][-1]["content"]
    )  # Verify prompt checksum accuracy


def test_invalid_target(generator):

    with pytest.raises(ValueError):

        generator.generate(300)  # Reject an unsupported experimental target


def test_negative_seed(generator):

    with pytest.raises(ValueError):

        generator.generate(128, seed=-1)  # Reject an invalid seed


def test_negative_character_budget(generator):

    with pytest.raises(ValueError):

        generator.build_background(-1, 42)  # Reject a negative background budget


def test_custom_character_budget(generator):

    result = generator.generate(
        512,
        character_budget=1000
    )  # Generate context using a calibration override

    assert result["background_characters"] <= 1000  # Verify character budget enforcement


def test_empty_background(generator):

    assert generator.build_background(0, 42) == ""  # Verify zero-length background handling


def test_schedule_count(generator):

    schedule = generator.build_schedule()  # Generate the complete research schedule

    assert len(schedule) == 25  # Verify the expected observation count


def test_schedule_reproducibility(generator):

    assert generator.build_schedule() == generator.build_schedule()  # Verify deterministic randomization


def test_balanced_schedule(generator):

    schedule = generator.build_schedule()  # Generate the experimental schedule

    counts = Counter(
        record["target_tokens"] for record in schedule
    )  # Count each experimental context level

    assert all(count == 5 for count in counts.values())  # Verify balanced context coverage

    assert len(counts) == 5  # Verify all planned context levels


def test_complete_repetition_blocks(generator):

    schedule = generator.build_schedule()  # Generate randomized repetition blocks

    for repetition in range(1, 6):

        block = [
            record for record in schedule
            if record["repetition"] == repetition
        ]  # Retrieve a single repetition block

        assert len(block) == 5  # Verify the complete block size

        assert {
            record["target_tokens"] for record in block
        } == set(generator.config.target_context_tokens)  # Verify every context level appears once

        assert [
            record["order_position"] for record in block
        ] == list(range(1, 6))  # Verify sequential execution positions
