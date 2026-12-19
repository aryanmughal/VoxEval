
import csv  # Import CSV research dataset support
import hashlib  # Import dataset integrity hashing
import json  # Import structured JSON processing

from datetime import datetime, timezone  # Import UTC timestamp support
from pathlib import Path  # Import filesystem path management
from uuid import uuid4  # Import unique research report identifiers


class ResearchConsolidator:

    def __init__(self, root=None):

        self.root = Path(root or "reports/generated")  # Locate generated research artifacts

    @staticmethod
    def calculate_checksum(path):

        return hashlib.sha256(
            Path(path).read_bytes()
        ).hexdigest()  # Calculate the SHA-256 checksum of a file

    def load_verified_json(self, path, expected_checksum):

        path = Path(path)  # Normalize the research dataset path

        raw = path.read_bytes()  # Read the original research dataset bytes

        actual_checksum = hashlib.sha256(raw).hexdigest()  # Calculate dataset integrity

        if actual_checksum.lower() != expected_checksum.strip().lower():

            raise ValueError(
                f"Checksum mismatch: {path}"
            )  # Reject modified or corrupted research datasets

        data = json.loads(raw)  # Decode the verified research dataset

        if not isinstance(data, dict):

            raise ValueError(
                "Expected a JSON research object."
            )  # Reject invalid research dataset structures

        return data  # Return the verified research dataset

    def load_checksum_dataset(self, directory, filename):

        directory = Path(directory)  # Normalize the research directory

        path = directory / filename  # Locate the research JSON file

        checksum = (
            directory / "sha256.txt"
        ).read_text(
            encoding="utf-8"
        ).strip()  # Retrieve the stored research checksum

        data = self.load_verified_json(
            path,
            checksum,
        )  # Load the verified research dataset

        return {
            "path": str(path),
            "sha256": checksum,
            "data": data,
        }  # Preserve dataset provenance

    def load_exported_experiment(self, experiment_id):

        directory = (
            self.root / "experiments" / experiment_id
        )  # Locate the exported research experiment

        manifest = json.loads(
            (directory / "manifest.json").read_text(
                encoding="utf-8"
            )
        )  # Load the experiment integrity manifest

        if manifest["experiment_id"] != experiment_id:

            raise ValueError(
                "Experiment identity mismatch."
            )  # Reject inconsistent experiment identities

        required_files = {
            "metadata.json",
            "observations.json",
            "observations.csv",
            "statistics.json",
        }  # Define the required research export files

        if set(manifest["files"]) != required_files:

            raise ValueError(
                "Unexpected experiment manifest files."
            )  # Verify the complete export structure

        verified_files = {}  # Initialize verified research file storage

        for filename, details in manifest["files"].items():

            path = directory / filename  # Locate the current research artifact

            actual = self.calculate_checksum(path)  # Calculate the artifact checksum

            if actual != details["sha256"]:

                raise ValueError(
                    f"Experiment checksum mismatch: {filename}"
                )  # Reject corrupted experiment artifacts

            verified_files[filename] = actual  # Preserve verified file integrity

        metadata = json.loads(
            (directory / "metadata.json").read_text(
                encoding="utf-8"
            )
        )  # Load verified experiment metadata

        observations = json.loads(
            (directory / "observations.json").read_text(
                encoding="utf-8"
            )
        )  # Load verified inference observations

        statistics = json.loads(
            (directory / "statistics.json").read_text(
                encoding="utf-8"
            )
        )  # Load verified experiment statistics

        if metadata["experiment_id"] != experiment_id:

            raise ValueError(
                "Metadata experiment identity mismatch."
            )  # Verify metadata identity

        if not isinstance(observations, list):

            raise ValueError(
                "Expected an observation list."
            )  # Verify the observation dataset structure

        if len(observations) != manifest["observation_count"]:

            raise ValueError(
                "Observation count mismatch."
            )  # Verify research observation coverage

        return {
            "experiment_id": experiment_id,
            "metadata": metadata,
            "observations": observations,
            "statistics": statistics,
            "verified_files": verified_files,
        }  # Return the verified experiment

    @staticmethod
    def normalize_observation(
        observation,
        experiment_type,
        experiment_id,
        study_role,
    ):

        metrics = observation.get("metrics") or {}  # Retrieve available inference metrics

        resources = (
            observation.get("resource_monitoring") or {}
        )  # Retrieve available resource monitoring results

        summary = resources.get("summary") or {}  # Retrieve resource statistics

        return {
            "experiment_id": experiment_id,
            "source_run_id": observation.get("run_id"),
            "experiment_type": experiment_type,
            "study_role": study_role,
            "prompt_id": observation.get("prompt_id"),
            "condition": observation.get("condition"),
            "mode": observation.get("mode"),
            "repetition": observation.get("repetition"),
            "target_tokens": observation.get("target_tokens"),
            "measured_prompt_tokens": observation.get(
                "measured_prompt_tokens"
            ),
            "model": (
                observation.get("requested_model")
                or observation.get("model")
                or metrics.get("model")
            ),
            "success": observation.get("success"),
            "eligible_for_analysis": observation.get(
                "eligible_for_analysis"
            ),
            "answer_correct": observation.get("answer_correct"),
            "ttft_seconds": metrics.get(
                "ttft_approximation_seconds"
            ),
            "client_first_text_seconds": metrics.get(
                "client_first_text_seconds"
            ),
            "total_latency_seconds": metrics.get(
                "total_latency_seconds"
            ),
            "prompt_processing_seconds": metrics.get(
                "prompt_processing_seconds"
            ),
            "generation_time_seconds": metrics.get(
                "generation_time_seconds"
            ),
            "generated_tokens": metrics.get(
                "generated_tokens"
            ),
            "tokens_per_second": metrics.get(
                "tokens_per_second"
            ),
            "resource_sample_count": summary.get(
                "sample_count"
            ),
            "mean_system_cpu_percent": (
                summary.get("system_cpu_percent") or {}
            ).get("mean"),
            "peak_system_memory_percent": (
                summary.get("system_memory_percent") or {}
            ).get("maximum"),
            "mean_ollama_cpu_percent": (
                summary.get("ollama_cpu_percent_normalized") or {}
            ).get("mean"),
            "peak_ollama_rss_mib": (
                summary.get("ollama_rss_mib") or {}
            ).get("maximum"),
            "resource_eligible": resources.get(
                "eligible_for_resource_analysis"
            ),
            "error_type": observation.get("error_type"),
            "error_message": observation.get("error_message"),
        }  # Normalize common research fields without fabricating missing values

    def export(self, sources, observations):

        if not observations:

            raise ValueError(
                "No research observations available."
            )  # Reject empty research exports

        report_id = str(uuid4())  # Generate a unique consolidated report identity

        directory = (
            self.root / "consolidated_research" / report_id
        )  # Define the consolidated research output directory

        directory.mkdir(
            parents=True,
            exist_ok=False,
        )  # Create an independent research report directory

        summary = {
            "schema_version": "1.0",
            "report_id": report_id,
            "created_at_utc": datetime.now(
                timezone.utc
            ).isoformat(),
            "source_count": len(sources),
            "observation_count": len(observations),
            "successful_observations": sum(
                item["success"] is True
                for item in observations
            ),
            "full_experiment_observations": sum(
                item["study_role"] == "full_experiment"
                for item in observations
            ),
            "pilot_observations": sum(
                item["study_role"] == "pilot"
                for item in observations
            ),
            "sources": sources,
            "limitations": [
                "Different experiment designs must not be pooled blindly.",
                "Pilot observations are exploratory.",
                "Prompt caching was not fully controlled.",
                "Aggregate process RSS may include shared memory.",
                "Resource measurements cover the broader benchmark operation.",
                "Full instrumented resource experiments remain deferred.",
            ],
        }  # Construct consolidated research metadata

        json_path = directory / "research.json"  # Define the JSON export path

        json_path.write_text(
            json.dumps(
                {
                    "summary": summary,
                    "observations": observations,
                },
                indent=4,
                ensure_ascii=False,
                allow_nan=False,
            ),
            encoding="utf-8",
        )  # Save consolidated research observations

        csv_path = directory / "research.csv"  # Define the CSV export path

        fields = sorted({
            key
            for observation in observations
            for key in observation
        })  # Collect all normalized research fields

        with csv_path.open(
            "w",
            newline="",
            encoding="utf-8-sig",
        ) as file:

            writer = csv.DictWriter(
                file,
                fieldnames=fields,
            )  # Initialize the research CSV writer

            writer.writeheader()  # Write research column names

            writer.writerows(observations)  # Write normalized research observations

        return directory, summary  # Return the completed research export
