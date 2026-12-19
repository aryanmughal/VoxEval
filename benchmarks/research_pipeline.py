import math  # Import numerical validation
import time  # Import experiment runtime measurement

from datetime import datetime, timezone  # Import UTC timestamp support

import httpx  # Import asynchronous HTTP communication

from backend.app.core.config import settings  # Import the existing application configuration

from benchmarks.cold_warm_benchmark import ColdWarmBenchmark  # Import the verified benchmark engine
from benchmarks.research_metadata import research_metadata  # Import metadata collection
from benchmarks.research_exporter import research_exporter  # Import dataset export services
from benchmarks.statistical_analysis import statistical_analysis  # Import statistical analysis


RESEARCH_METRICS = (
    "ttft_approximation_seconds",
    "total_latency_seconds",
    "model_load_time_seconds",
    "prompt_processing_seconds",
    "generation_time_seconds",
    "tokens_per_second",
    "generated_tokens",
)  # Define the primary research metrics


class ResearchPipeline:  # Define the automatic research experiment pipeline

    def __init__(
        self,
        exporter=None,
        metadata_service=None,
        analysis_service=None,
    ):  # Initialize reusable research services

        self.exporter = exporter if exporter is not None else research_exporter  # Configure the dataset exporter

        self.metadata = metadata_service if metadata_service is not None else research_metadata  # Configure metadata collection

        self.analysis = analysis_service if analysis_service is not None else statistical_analysis  # Configurestatistical analysis


    async def get_model_identity(self, model: str) -> dict:  # Retrieve the installed model identity

        identity = {
            "name": model,
            "digest": None,
            "size_bytes": None,
            "details": None,
            "verified": False,
        }  # Initialize explicitly unavailable model metadata

        try:  # Attempt to retrieve installed Ollama model information

            async with httpx.AsyncClient(timeout=10.0) as client:  # Create a bounded HTTP client

                response = await client.get(
                    f"{settings.ollama_base_url.rstrip('/')}/api/tags"
                )  # Retrieve installed model metadata

                response.raise_for_status()  # Reject unsuccessful HTTP responses

                payload = response.json()  # Decode the Ollama model information

            for item in payload.get("models", []):  # Inspect installed language models

                if model in (item.get("name"), item.get("model")):  # Locate the requested language model       

                    identity.update({
                        "digest": item.get("digest"),
                        "size_bytes": item.get("size"),
                        "details": item.get("details"),
                        "verified": bool(item.get("digest")),
                    })  # Preserve the available model identity

                    break  # Stop after locating the requested model

        except (httpx.HTTPError, ValueError, TypeError, AttributeError) as exc:  # Handle unavailable model metadata

            identity["metadata_error"] = str(exc)  # Record the reason metadata could not be verified

        return identity  # Return the model identification record


    @staticmethod
    def valid_number(value) -> bool:  # Validate a numerical research measurement

        return (
            isinstance(value, (int, float))
            and not isinstance(value, bool)
            and math.isfinite(value)
        )  # Accept only finite numerical measurements


    def complete_observations(
        self,
        observations: list[dict],
        expected_pairs: int,
    ) -> list[dict]:  # Preserve missing experiment conditions explicitly

        indexed = {}  # Initialize the observation index

        for record in observations:  # Inspect every collected observation

            pair = record["pair_number"]  # Extract the experiment pair identifier

            condition = record["condition"]  # Extract the experimental condition

            key = (pair, condition)  # Construct the unique observation identifier

            if not 1 <= pair <= expected_pairs:  # Validate the experiment pair number

                raise ValueError("Invalid experiment pair number.")  # Reject incorrectly labelled observations 

            if condition not in ("cold", "warm"):  # Validate the experimental condition

                raise ValueError("Invalid experiment condition.")  # Reject unknown conditions

            if key in indexed:  # Detect duplicate observations

                raise ValueError("Duplicate experiment observation.")  # Prevent duplicate statistical samples  

            indexed[key] = record  # Preserve the original observation

        completed = []  # Initialize the complete experiment dataset

        for pair in range(1, expected_pairs + 1):  # Inspect every planned experiment pair

            for condition in ("cold", "warm"):  # Inspect both experimental conditions

                key = (pair, condition)  # Construct the expected observation identifier

                if key in indexed:  # Detect an existing observation

                    completed.append(indexed[key])  # Preserve the complete original record

                else:  # Handle an unrecorded experimental condition

                    completed.append({
                        "pair_number": pair,
                        "condition": condition,
                        "success": False,
                        "metrics": {},
                        "model_loaded_before": None,
                        "model_loaded_after": None,
                        "error_type": "MissingObservation",
                        "error_message": "No completed observation was recorded.",
                    })  # Preserve missing conditions without inventing measurements

        return completed  # Return all planned experiment conditions


    def analyze(self, observations: list[dict]) -> dict:  # Calculate matched research statistics

        cold = {}  # Initialize successful cold observations

        warm = {}  # Initialize successful warm observations

        for record in observations:  # Inspect every research observation

            if not record.get("success"):  # Detect failed or missing observations

                continue  # Exclude unsuccessful observations from numerical analysis

            pair = record["pair_number"]  # Extract the matched experiment identifier

            if record["condition"] == "cold":  # Detect cold inference

                cold[pair] = record  # Index the successful cold observation

            elif record["condition"] == "warm":  # Detect warm inference

                warm[pair] = record  # Index the successful warm observation

        valid_pairs = sorted(cold.keys() & warm.keys())  # Identify complete successful experiment pairs        

        summary = {
            "total_observations": len(observations),
            "successful_observations": sum(
                bool(record.get("success")) for record in observations
            ),
            "unsuccessful_observations": sum(
                not bool(record.get("success")) for record in observations
            ),
            "successful_cold_observations": len(cold),
            "successful_warm_observations": len(warm),
            "complete_successful_pairs": len(valid_pairs),
            "valid_pair_numbers": valid_pairs,
            "metrics": {},
        }  # Initialize the complete statistical research summary

        for metric in RESEARCH_METRICS:  # Analyze every supported research metric

            baseline = []  # Initialize matched cold measurements

            comparison = []  # Initialize matched warm measurements

            included_pairs = []  # Preserve the exact statistical sample identifiers

            for pair in valid_pairs:  # Examine complete successful experiment pairs

                cold_value = cold[pair].get("metrics", {}).get(metric)  # Extract the cold measurement

                warm_value = warm[pair].get("metrics", {}).get(metric)  # Extract the warm measurement

                if not self.valid_number(cold_value):  # Detect an unavailable cold measurement

                    continue  # Exclude the entire pair for this metric

                if not self.valid_number(warm_value):  # Detect an unavailable warm measurement

                    continue  # Preserve correct statistical pairing

                baseline.append(cold_value)  # Preserve the matched cold measurement

                comparison.append(warm_value)  # Preserve the matched warm measurement

                included_pairs.append(pair)  # Preserve the included pair identifier

            metric_summary = {
                "included_pair_numbers": included_pairs,
                "pair_count": len(included_pairs),
                "cold": self.analysis.summarize(baseline) if baseline else None,
                "warm": self.analysis.summarize(comparison) if comparison else None,
                "paired_analysis": None,
            }  # Preserve descriptive statistics and sample availability

            if len(included_pairs) >= 2:  # Verify sufficient observations for paired analysis

                metric_summary["paired_analysis"] = self.analysis.compare_paired(
                    baseline,
                    comparison,
                )  # Execute the verified paired statistical analysis

            summary["metrics"][metric] = metric_summary  # Preserve the complete metric analysis

        return summary  # Return all statistical research results


    async def run_cold_warm(
        self,
        config,
        prompt,
    ) -> dict:  # Execute and export a complete live paired experiment

        configuration = {
            "benchmark": config.model_dump(mode="json"),
            "prompt": prompt.model_dump(mode="json"),
            "streaming_policy": config.streaming_policy.model_dump(mode="json"),  # Record the research deadlines
            "design": "paired_cold_warm",
            "execution_order": ["cold", "warm"],
            "data_source": "live_benchmark",
            "cold_definition": "model_not_resident_in_ollama",
            "warm_definition": "model_resident_in_ollama",
            "os_cache_controlled": False,
            "prompt_cache_controlled": False,
            "statistical_analysis": "exploratory",
        }  # Preserve the actual experimental configuration

        metadata = self.metadata.collect(
            experiment_name=config.experiment_name,
            model=config.model,
            configuration=configuration,
        )  # Capture reproducibility metadata before inference

        metadata["model_identity"] = await self.get_model_identity(
            config.model
        )  # Retrieve the installed model digest and details

        metadata["experiment_started_at_utc"] = datetime.now(
            timezone.utc
        ).isoformat()  # Record the actual inference experiment start time

        observations = []  # Initialize an externally accessible observation collection

        execution_error = None  # Initialize unexpected execution error information

        started = time.perf_counter()  # Start measuring benchmark runtime

        benchmark = ColdWarmBenchmark(config)  # Initialize the existing paired benchmark

        benchmark.benchmark.experiment_id = metadata["experiment_id"]  # Synchronize cold/warm observation identity

        try:  # Execute the controlled benchmark

            await benchmark.run(
                prompt=prompt,
                results=observations,
            )  # Preserve completed observations directly in the external collection

        except Exception as exc:  # Preserve unexpected benchmark failures

            execution_error = {
                "error_type": type(exc).__name__,
                "error_message": str(exc),
            }  # Record the unexpected experiment failure

        elapsed = time.perf_counter() - started  # Measure the actual benchmark runtime

        metadata["experiment_finished_at_utc"] = datetime.now(
            timezone.utc
        ).isoformat()  # Record the experiment completion timestamp

        metadata["experiment_runtime_seconds"] = round(elapsed, 4)  # Preserve benchmark execution duration     

        metadata["execution_error"] = execution_error  # Preserve any unexpected benchmark failure

        observations = self.complete_observations(
            observations,
            config.repetitions,
        )  # Explicitly represent every planned experimental condition

        for record in observations:
            record.setdefault("experiment_id", metadata["experiment_id"])  # Identify missing planned records
            if record["experiment_id"] != metadata["experiment_id"]:
                raise ValueError("Observation experiment identity mismatch.")  # Reject inconsistent provenance

        statistics = self.analyze(
            observations
        )  # Calculate matched research statistics

        complete = (
            execution_error is None
            and statistics["complete_successful_pairs"] == config.repetitions
        )  # Determine whether all planned experiment pairs succeeded

        metadata["experiment_status"] = (
            "completed" if complete else "incomplete"
        )  # Record the final experiment execution status

        directory = self.exporter.export(
            metadata=metadata,
            observations=observations,
            statistics=statistics,
        )  # Automatically export the complete live research dataset

        integrity = self.exporter.verify_export(
            directory
        )  # Verify every generated research file

        if not integrity:  # Detect an unsuccessful integrity verification

            raise RuntimeError("Research dataset integrity verification failed.")  # Reject an invalid export   

        return {
            "experiment_id": metadata["experiment_id"],
            "directory": directory,
            "metadata": metadata,
            "observations": observations,
            "statistics": statistics,
            "integrity": integrity,
            "success": complete,
        }  # Return the complete verified research experiment


research_pipeline = ResearchPipeline()  # Create the reusable automatic research pipeline