
import csv  # Import CSV validation
import json  # Import JSON validation

import pytest  # Import automated testing support

from benchmarks.research_consolidator import ResearchConsolidator  # Import research consolidation
from benchmarks.research_visualizer import ResearchVisualizer  # Import research visualization


@pytest.fixture
def engine(tmp_path):

    return ResearchConsolidator(
        root=tmp_path
    )  # Initialize an isolated research output directory


@pytest.fixture
def observation():

    return {
        "success": True,
        "eligible_for_analysis": True,
        "target_tokens": 512,
        "measured_prompt_tokens": 507,
        "requested_model": "qwen2.5:3b",
        "metrics": {
            "ttft_approximation_seconds": 2.0,
            "total_latency_seconds": 3.0,
            "tokens_per_second": 5.0,
        },
    }  # Construct a synthetic inference observation


def test_checksum_verification(engine, tmp_path):

    path = tmp_path / "sample.json"  # Define a synthetic dataset path

    path.write_text(
        '{"success": true}',
        encoding="utf-8",
    )  # Save synthetic research data

    checksum = engine.calculate_checksum(path)  # Calculate dataset integrity

    result = engine.load_verified_json(
        path,
        checksum,
    )  # Load the verified research dataset

    assert result["success"] is True  # Verify successful dataset loading


def test_checksum_mismatch(engine, tmp_path):

    path = tmp_path / "sample.json"  # Define a synthetic dataset path

    path.write_text(
        '{"success": true}',
        encoding="utf-8",
    )  # Save synthetic research data

    with pytest.raises(ValueError, match="Checksum mismatch"):

        engine.load_verified_json(
            path,
            "0" * 64,
        )  # Reject incorrect dataset integrity


def test_normalized_inference(engine, observation):

    result = engine.normalize_observation(
        observation,
        "context_length",
        "experiment-1",
        "full_experiment",
    )  # Normalize a synthetic inference observation

    assert result["target_tokens"] == 512  # Verify context target preservation

    assert result["ttft_seconds"] == 2.0  # Verify first-text latency preservation

    assert result["total_latency_seconds"] == 3.0  # Verify total latency preservation


def test_missing_resource_values(engine, observation):

    result = engine.normalize_observation(
        observation,
        "context_length",
        "experiment-1",
        "full_experiment",
    )  # Normalize an uninstrumented observation

    assert result["mean_system_cpu_percent"] is None  # Preserve unavailable CPU measurements

    assert result["peak_ollama_rss_mib"] is None  # Preserve unavailable memory measurements


def test_resource_preservation(engine, observation):

    observation["resource_monitoring"] = {
        "eligible_for_resource_analysis": True,
        "summary": {
            "sample_count": 5,
            "system_cpu_percent": {"mean": 80.0},
            "system_memory_percent": {"maximum": 90.0},
            "ollama_cpu_percent_normalized": {"mean": 70.0},
            "ollama_rss_mib": {"maximum": 2048.0},
        },
    }  # Construct synthetic resource measurements

    result = engine.normalize_observation(
        observation,
        "instrumented_context",
        "pilot-1",
        "pilot",
    )  # Normalize an instrumented pilot observation

    assert result["resource_sample_count"] == 5  # Verify resource sample preservation

    assert result["mean_system_cpu_percent"] == 80.0  # Verify CPU measurement preservation

    assert result["peak_ollama_rss_mib"] == 2048.0  # Verify memory measurement preservation


def test_empty_export(engine):

    with pytest.raises(ValueError):

        engine.export(
            [],
            [],
        )  # Reject empty research exports


def test_json_export(engine, observation):

    result = engine.normalize_observation(
        observation,
        "context_length",
        "experiment-1",
        "full_experiment",
    )  # Normalize synthetic research data

    directory, summary = engine.export(
        [],
        [result],
    )  # Generate a synthetic research export

    data = json.loads(
        (directory / "research.json").read_text(
            encoding="utf-8"
        )
    )  # Load the generated JSON report

    assert summary["observation_count"] == 1  # Verify observation accounting

    assert data["observations"][0]["target_tokens"] == 512  # Verify exported context data


def test_csv_export(engine, observation):

    result = engine.normalize_observation(
        observation,
        "context_length",
        "experiment-1",
        "full_experiment",
    )  # Normalize synthetic research data

    directory, _ = engine.export(
        [],
        [result],
    )  # Generate a synthetic CSV report

    with (directory / "research.csv").open(
        encoding="utf-8-sig",
        newline="",
    ) as file:

        rows = list(
            csv.DictReader(file)
        )  # Read exported research observations

    assert len(rows) == 1  # Verify CSV observation count

    assert rows[0]["target_tokens"] == "512"  # Verify exported CSV data


def test_pilot_exclusion_from_context_chart(engine, observation):

    full = engine.normalize_observation(
        observation,
        "context_length",
        "experiment-1",
        "full_experiment",
    )  # Normalize a full experiment observation

    pilot = full.copy()  # Create a synthetic pilot observation

    pilot["study_role"] = "pilot"  # Mark the observation as exploratory

    pilot["total_latency_seconds"] = 100.0  # Simulate a different pilot latency

    groups = ResearchVisualizer.context_groups(
        [full, pilot]
    )  # Calculate full-experiment chart statistics

    assert groups[0]["count"] == 1  # Verify pilot exclusion

    assert groups[0]["mean_latency"] == 3.0  # Verify unaffected full-experiment statistics


def test_html_report(engine, observation):

    result = engine.normalize_observation(
        observation,
        "context_length",
        "experiment-1",
        "full_experiment",
    )  # Normalize synthetic research data

    directory, summary = engine.export(
        [],
        [result],
    )  # Generate synthetic research artifacts

    path = ResearchVisualizer().render(
        directory,
        summary,
        [result],
    )  # Generate the HTML research report

    content = path.read_text(
        encoding="utf-8"
    )  # Read the generated HTML report

    assert "VoxEval AI" in content  # Verify report identity

    assert "512 tokens" in content  # Verify context chart generation

    assert "Research Limitations" in content  # Verify limitations disclosure
