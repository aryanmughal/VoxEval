
import csv  # Import CSV dataset generation
import json  # Import structured JSON dataset generation
import hashlib  # Import SHA-256 file integrity calculation
import shutil  # Import incomplete export cleanup

from pathlib import Path  # Import filesystem path management
from uuid import UUID  # Import experiment identifier validation


PROJECT_ROOT = Path(__file__).resolve().parents[1]  # Locate the VoxEval AI project root

DEFAULT_OUTPUT_DIR = PROJECT_ROOT / "reports" / "generated" / "experiments"  # Define the research dataset output directory


class ResearchExporter:  # Define the reusable research dataset exporter

    def __init__(self, output_dir: Path | str | None = None):  # Initialize the export service

        self.output_dir = (
            Path(output_dir) if output_dir is not None
            else DEFAULT_OUTPUT_DIR
        )  # Preserve the configured research output directory


    @staticmethod
    def write_json(path: Path, data) -> None:  # Write structured JSON research data

        with path.open("w", encoding="utf-8") as file:  # Open the JSON output file

            json.dump(
                data,
                file,
                indent=4,
                ensure_ascii=False,
                allow_nan=False,
            )  # Write standards-compliant JSON research data


    @staticmethod
    def flatten_record(record: dict, prefix: str = "") -> dict:  # Convert nested research fields into CSV columns

        flattened = {}  # Initialize the flattened observation

        for key, value in record.items():  # Examine every observation field

            column = f"{prefix}.{key}" if prefix else key  # Construct the hierarchical column name

            if isinstance(value, dict):  # Detect nested research metrics

                nested = ResearchExporter.flatten_record(
                    value,
                    column,
                )  # Recursively flatten nested research metrics

                flattened.update(nested)  # Merge the flattened metrics

            elif isinstance(value, (list, tuple)):  # Detect collection-valued fields

                flattened[column] = json.dumps(
                    value,
                    ensure_ascii=False,
                    allow_nan=False,
                )  # Preserve collections as JSON strings inside CSV cells

            else:  # Handle ordinary scalar values

                flattened[column] = value  # Preserve the original observation value

        return flattened  # Return the CSV-compatible observation


    def write_csv(self, path: Path, observations: list[dict]) -> None:  # Generate a tabular research dataset

        rows = [
            self.flatten_record(record)
            for record in observations
        ]  # Convert nested observations into tabular records

        columns = sorted({
            key
            for row in rows
            for key in row
        })  # Collect every available research column

        with path.open(
            "w",
            encoding="utf-8-sig",
            newline="",
        ) as file:  # Create an Excel-compatible UTF-8 CSV file

            writer = csv.DictWriter(
                file,
                fieldnames=columns,
            )  # Initialize the CSV dataset writer

            writer.writeheader()  # Write the research column names

            writer.writerows(rows)  # Write all experimental observations


    @staticmethod
    def calculate_checksum(path: Path) -> str:  # Calculate a file integrity checksum

        digest = hashlib.sha256()  # Initialize the SHA-256 algorithm

        with path.open("rb") as file:  # Open the file in binary mode

            for block in iter(lambda: file.read(65536), b""):  # Read the file in bounded blocks

                digest.update(block)  # Update the file integrity digest

        return digest.hexdigest()  # Return the SHA-256 checksum


    def export(
        self,
        metadata: dict,
        observations: list[dict],
        statistics: dict,
    ) -> Path:  # Export a complete research experiment dataset

        if not observations:  # Detect an empty research dataset

            raise ValueError(
                "Research observations cannot be empty."
            )  # Reject incomplete experiment data

        if not all(isinstance(record, dict) and record for record in observations):  # Validate observation records

            raise ValueError(
                "Every observation must be a nonempty dictionary."
            )  # Reject invalid observation structures

        experiment_id = str(
            UUID(str(metadata["experiment_id"]))
        )  # Validate and normalize the unique experiment identifier

        self.output_dir.mkdir(
            parents=True,
            exist_ok=True,
        )  # Ensure the research output directory exists

        experiment_dir = self.output_dir / experiment_id  # Construct the unique experiment directory

        experiment_dir.mkdir(
            exist_ok=False,
        )  # Prevent accidental overwriting of previous experiments

        try:  # Begin the complete dataset export operation

            self.write_json(
                experiment_dir / "metadata.json",
                metadata,
            )  # Export reproducibility metadata

            self.write_json(
                experiment_dir / "observations.json",
                observations,
            )  # Export original nested research observations

            self.write_csv(
                experiment_dir / "observations.csv",
                observations,
            )  # Export flattened research observations

            self.write_json(
                experiment_dir / "statistics.json",
                statistics,
            )  # Export statistical research results

            files = {}  # Initialize the research integrity manifest

            for path in sorted(experiment_dir.iterdir()):  # Inspect every generated research file

                files[path.name] = {
                    "sha256": self.calculate_checksum(path),
                    "size_bytes": path.stat().st_size,
                }  # Preserve file integrity and size information

            manifest = {
                "schema_version": "1.0",
                "experiment_id": experiment_id,
                "observation_count": len(observations),
                "files": files,
            }  # Construct the experiment integrity manifest

            self.write_json(
                experiment_dir / "manifest.json",
                manifest,
            )  # Write the final dataset completion manifest

        except BaseException:  # Handle failed or interrupted dataset exports

            shutil.rmtree(experiment_dir)  # Remove the incomplete experiment directory

            raise  # Preserve the original export error

        return experiment_dir  # Return the completed research dataset location


    def verify_export(self, experiment_dir: Path | str) -> bool:  # Verify generated research dataset integrity

        directory = Path(experiment_dir)  # Normalize the experiment directory

        expected_files = {
            "metadata.json",
            "observations.json",
            "observations.csv",
            "statistics.json",
        }  # Define the required research dataset files

        try:  # Attempt to verify the complete dataset

            with (directory / "manifest.json").open(
                encoding="utf-8"
            ) as file:  # Open the experiment integrity manifest

                manifest = json.load(file)  # Read the recorded file integrity information

            if set(manifest["files"]) != expected_files:  # Detect missing or unexpected manifest entries

                return False  # Reject an incomplete manifest

            for filename, information in manifest["files"].items():  # Verify every required dataset file

                path = directory / filename  # Locate the research file

                if not path.is_file():  # Detect missing research files

                    return False  # Reject an incomplete dataset

                if path.stat().st_size != information["size_bytes"]:  # Verify the recorded file size

                    return False  # Reject modified research files

                if self.calculate_checksum(path) != information["sha256"]:  # Verify the recorded checksum

                    return False  # Reject corrupted research files

            return True  # Confirm successful dataset integrity verification

        except (OSError, ValueError, KeyError, TypeError):  # Handle malformed or unavailable dataset files

            return False  # Report unsuccessful integrity verification


research_exporter = ResearchExporter()  # Create the reusable research dataset exporter
