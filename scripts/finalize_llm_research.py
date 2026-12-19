
import json  # Import structured research data processing

from benchmarks.research_consolidator import ResearchConsolidator  # Import research consolidation
from benchmarks.research_visualizer import ResearchVisualizer  # Import research visualization


COLD_WARM_ID = "45875736-c0ca-435c-8198-08c23781c39a"  # Identify the completed cold-warm experiment

STREAMING_ID = "db0932dd-70c8-42ba-b27b-5db66e30c529"  # Identify the completed streaming comparison

CONTEXT_ID = "82e34d23-7ec5-4805-a085-610a1fefa141"  # Identify the full context benchmark

ANALYSIS_ID = "dc32017c-cb75-48f6-be45-7475a9b65eea"  # Identify the completed context analysis


def main():

    engine = ResearchConsolidator()  # Initialize research consolidation

    visualizer = ResearchVisualizer()  # Initialize research visualization

    sources = []  # Initialize research provenance records

    observations = []  # Initialize consolidated research observations

    for experiment_type, experiment_id in [
        ("cold_warm", COLD_WARM_ID),
        ("streaming_comparison", STREAMING_ID),
    ]:

        experiment = engine.load_exported_experiment(
            experiment_id
        )  # Load and verify an existing exported experiment

        sources.append({
            "experiment_type": experiment_type,
            "experiment_id": experiment_id,
            "study_role": "full_experiment",
            "verified_files": experiment["verified_files"],
            "metadata": experiment["metadata"],
            "statistics": experiment["statistics"],
        })  # Preserve source metadata and statistics

        observations.extend([
            engine.normalize_observation(
                item,
                experiment_type,
                experiment_id,
                "full_experiment",
            )
            for item in experiment["observations"]
        ])  # Consolidate verified experiment observations

        print(
            "[PASS]",
            experiment_type,
            len(experiment["observations"]),
            "observations",
        )  # Confirm successful experiment loading

    context = engine.load_checksum_dataset(
        engine.root / "context_benchmark" / CONTEXT_ID,
        "benchmark.json",
    )  # Load the verified full context benchmark

    context_data = context["data"]  # Retrieve context benchmark content

    if context_data["experiment_id"] != CONTEXT_ID:

        raise ValueError("Context experiment identity mismatch.")  # Verify context experiment identity

    if context_data["experiment_status"] != "completed":

        raise ValueError("Context experiment is incomplete.")  # Reject incomplete context experiments

    sources.append({
        "experiment_type": "context_length",
        "experiment_id": CONTEXT_ID,
        "study_role": "full_experiment",
        "sha256": context["sha256"],
        "metadata": context_data["metadata"],
    })  # Preserve context experiment provenance

    observations.extend([
        engine.normalize_observation(
            item,
            "context_length",
            CONTEXT_ID,
            "full_experiment",
        )
        for item in context_data["observations"]
    ])  # Consolidate full context benchmark observations

    print(
        "[PASS] Context benchmark:",
        len(context_data["observations"]),
        "observations",
    )  # Confirm context benchmark loading

    analysis = engine.load_checksum_dataset(
        engine.root / "context_analysis" / ANALYSIS_ID,
        "analysis.json",
    )  # Load the verified context statistical analysis

    analysis_data = analysis["data"]  # Retrieve statistical analysis content

    if analysis_data["analysis_id"] != ANALYSIS_ID:

        raise ValueError("Statistical analysis identity mismatch.")  # Verify statistical analysis identity

    if analysis_data["experiment_id"] != CONTEXT_ID:

        raise ValueError("Statistical source mismatch.")  # Verify the source experiment relationship

    if analysis_data["source_sha256"] != context["sha256"]:

        raise ValueError("Statistical source checksum mismatch.")  # Verify the analyzed dataset identity

    sources.append({
        "experiment_type": "context_statistical_analysis",
        "analysis_id": ANALYSIS_ID,
        "experiment_id": CONTEXT_ID,
        "study_role": "derived_analysis",
        "sha256": analysis["sha256"],
        "statistics": analysis_data,
    })  # Preserve statistical analysis without duplicating observations

    print("[PASS] Context statistical analysis verified.")  # Confirm statistical source integrity

    pilot_root = (
        engine.root / "instrumented_context_pilot"
    )  # Locate instrumented pilot datasets

    candidates = sorted(
        [
            path
            for path in pilot_root.iterdir()
            if path.is_dir()
            and (path / "pilot.json").is_file()
            and (path / "sha256.txt").is_file()
        ],
        key=lambda path: (
            path / "pilot.json"
        ).stat().st_mtime,
        reverse=True,
    )  # Locate available instrumented pilot exports

    if not candidates:

        raise FileNotFoundError(
            "No instrumented pilot dataset found."
        )  # Reject missing pilot research artifacts

    pilot = engine.load_checksum_dataset(
        candidates[0],
        "pilot.json",
    )  # Load the most recently modified complete pilot export

    pilot_data = pilot["data"]  # Retrieve instrumented pilot content

    if pilot_data["pilot_passed"] is not True:

        raise ValueError(
            "Selected instrumented pilot did not pass."
        )  # Reject an unsuccessful pilot

    pilot_id = pilot_data["experiment_id"]  # Retrieve the pilot experiment identity

    if pilot_id != candidates[0].name:

        raise ValueError(
            "Pilot experiment identity mismatch."
        )  # Verify the pilot directory identity

    sources.append({
        "experiment_type": "instrumented_context",
        "experiment_id": pilot_id,
        "study_role": "pilot",
        "sha256": pilot["sha256"],
        "sampling_interval_seconds": pilot_data[
            "sampling_interval_seconds"
        ],
    })  # Preserve instrumented pilot provenance

    observations.extend([
        engine.normalize_observation(
            item,
            "instrumented_context",
            pilot_id,
            "pilot",
        )
        for item in pilot_data["observations"]
    ])  # Consolidate pilot observations separately

    print(
        "[PASS] Instrumented pilot:",
        len(pilot_data["observations"]),
        "observations",
    )  # Confirm instrumented pilot loading

    if len(observations) != 70:

        raise ValueError(
            f"Expected 70 observations, found {len(observations)}."
        )  # Verify the expected research observation count

    directory, summary = engine.export(
        sources,
        observations,
    )  # Generate consolidated JSON and CSV reports

    report_path = visualizer.render(
        directory,
        summary,
        observations,
    )  # Generate the standalone research dashboard

    manifest = {
        "report_id": summary["report_id"],
        "files": {
            filename: {
                "sha256": engine.calculate_checksum(
                    directory / filename
                ),
                "size_bytes": (
                    directory / filename
                ).stat().st_size,
            }
            for filename in [
                "research.json",
                "research.csv",
                "research_report.html",
            ]
        },
    }  # Construct the consolidated integrity manifest

    (directory / "manifest.json").write_text(
        json.dumps(
            manifest,
            indent=4,
        ),
        encoding="utf-8",
    )  # Save the consolidated integrity manifest

    print("\n===== FINAL LLM RESEARCH SUMMARY =====")  # Display the final research summary

    print("Report ID:", summary["report_id"])  # Display the consolidated report identity

    print("Sources:", summary["source_count"])  # Display research source count

    print(
        "Total observations:",
        summary["observation_count"],
    )  # Display total consolidated observations

    print(
        "Successful observations:",
        summary["successful_observations"],
    )  # Display successful observation count

    print(
        "Full experiment observations:",
        summary["full_experiment_observations"],
    )  # Display full experiment observation count

    print(
        "Pilot observations:",
        summary["pilot_observations"],
    )  # Display exploratory pilot observation count

    print("Output:", directory.resolve())  # Display the generated research directory

    print("HTML report:", report_path.resolve())  # Display the generated dashboard location

    print(
        "[PASS] LLM research consolidation completed."
    )  # Confirm successful research integration


if __name__ == "__main__":

    main()  # Execute the final LLM research integration
