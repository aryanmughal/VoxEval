
import csv  # Import CSV dataset inspection
import json  # Import JSON dataset inspection

from uuid import uuid4  # Import unique test experiment identifiers

import pytest  # Import automated testing support

from benchmarks.research_exporter import ResearchExporter  # Import the research export engine
from benchmarks.research_metadata import ResearchMetadata  # Import the metadata collection engine


@pytest.fixture
def exporter(tmp_path):  # Create an isolated research export environment

    return ResearchExporter(tmp_path)  # Prevent tests from modifying actual research datasets


@pytest.fixture
def metadata():  # Create valid test experiment metadata

    return {
        "experiment_id": str(uuid4()),
        "experiment_name": "Automated Export Test",
    }  # Return unique test metadata


@pytest.fixture
def observations():  # Create deterministic synthetic test observations

    return [
        {"condition": "cold", "metrics": {"latency": 10.0}},
        {"condition": "warm", "metrics": {"latency": 2.0}},
    ]  # Return synthetic observations for software testing only


def test_export_files(exporter, metadata, observations):  # Verify complete dataset generation

    directory = exporter.export(metadata, observations, {})  # Generate the test dataset

    assert len(list(directory.iterdir())) == 5  # Verify all five required files exist


def test_json_roundtrip(exporter, metadata, observations):  # Verify original observation preservation

    directory = exporter.export(metadata, observations, {})  # Generate the test dataset

    saved = json.loads(
        (directory / "observations.json").read_text(encoding="utf-8")
    )  # Read exported JSON observations

    assert saved == observations  # Verify exact observation reconstruction


def test_csv_rows(exporter, metadata, observations):  # Verify tabular dataset generation

    directory = exporter.export(metadata, observations, {})  # Generate the test dataset

    with (directory / "observations.csv").open(
        encoding="utf-8-sig",
        newline="",
    ) as file:  # Open the exported CSV dataset

        rows = list(csv.DictReader(file))  # Read the exported observations

    assert len(rows) == 2  # Verify both observations were exported

    assert rows[0]["metrics.latency"] == "10.0"  # Verify flattened research metrics


def test_flatten_nested_record():  # Verify recursive record flattening

    result = ResearchExporter.flatten_record(
        {"metrics": {"timing": {"latency": 2.5}}}
    )  # Flatten a nested research record

    assert result["metrics.timing.latency"] == 2.5  # Verify hierarchical column naming


def test_empty_observations(exporter, metadata):  # Verify empty dataset rejection

    with pytest.raises(ValueError):  # Expect an invalid dataset error

        exporter.export(metadata, [], {})  # Attempt to export an empty dataset


def test_invalid_observation(exporter, metadata):  # Verify invalid observation rejection

    with pytest.raises(ValueError):  # Expect an invalid observation error

        exporter.export(metadata, ["invalid"], {})  # Submit an invalid observation


def test_duplicate_experiment(exporter, metadata, observations):  # Verify overwrite protection

    exporter.export(metadata, observations, {})  # Generate the initial research dataset

    with pytest.raises(FileExistsError):  # Expect duplicate experiment rejection

        exporter.export(metadata, observations, {})  # Attempt to overwrite the dataset


def test_invalid_experiment_id(exporter, observations):  # Verify experiment identifier validation

    with pytest.raises(ValueError):  # Expect an invalid identifier error

        exporter.export(
            {"experiment_id": "../invalid"},
            observations,
            {},
        )  # Reject an unsafe experiment identifier


def test_checksum_verification(exporter, metadata, observations):  # Verify successful file integrity checks

    directory = exporter.export(metadata, observations, {})  # Generate the research dataset

    assert exporter.verify_export(directory) is True  # Verify all recorded checksums


def test_modified_file_detection(exporter, metadata, observations):  # Verify corruption detection

    directory = exporter.export(metadata, observations, {})  # Generate the research dataset

    (directory / "observations.json").write_text(
        "modified",
        encoding="utf-8",
    )  # Modify a generated research file

    assert exporter.verify_export(directory) is False  # Verify corruption detection


def test_missing_file_detection(exporter, metadata, observations):  # Verify missing file detection

    directory = exporter.export(metadata, observations, {})  # Generate the research dataset

    (directory / "statistics.json").unlink()  # Remove a required research file

    assert exporter.verify_export(directory) is False  # Verify incomplete dataset rejection


def test_invalid_manifest(exporter, metadata, observations):  # Verify malformed manifest detection

    directory = exporter.export(metadata, observations, {})  # Generate the research dataset

    (directory / "manifest.json").write_text(
        "{}",
        encoding="utf-8",
    )  # Replace the manifest with incomplete information

    assert exporter.verify_export(directory) is False  # Verify malformed manifest rejection


def test_failed_export_cleanup(exporter, metadata):  # Verify incomplete export cleanup

    with pytest.raises(ValueError):  # Expect invalid JSON data rejection

        exporter.export(
            metadata,
            [{"latency": float("nan")}],
            {},
        )  # Attempt to export nonfinite research data

    assert not list(exporter.output_dir.iterdir())  # Verify incomplete files were removed


def test_metadata_collection():  # Verify research metadata collection

    service = ResearchMetadata()  # Initialize the metadata collection service

    result = service.collect(
        "Metadata Test",
        "test-model",
        {"temperature": 0.1},
    )  # Collect test environment metadata

    assert result["experiment_id"]  # Verify a unique experiment identifier exists

    assert result["hardware"]["total_ram_bytes"] > 0  # Verify system memory information

    assert result["environment"]["python_version"]  # Verify Python runtime metadata


def test_unique_experiment_ids():  # Verify unique experiment identifier generation

    service = ResearchMetadata()  # Initialize the metadata collection service

    first = service.collect("First", "test-model", {})  # Create the first experiment metadata

    second = service.collect("Second", "test-model", {})  # Create the second experiment metadata

    assert first["experiment_id"] != second["experiment_id"]  # Verify unique experiment identifiers
