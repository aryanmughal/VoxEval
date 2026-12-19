
import hashlib  # Import dataset integrity hashing
import json  # Import structured dataset processing
import re  # Import answer normalization support

from contextlib import aclosing  # Import safe asynchronous stream cleanup
from datetime import datetime, timezone  # Import UTC timestamps
from pathlib import Path  # Import filesystem path management
from time import perf_counter  # Import high-resolution performance measurement
from uuid import uuid4  # Import unique observation identifiers

from backend.app.core.streaming_policy import StreamingTimeoutPolicy  # Import streaming timeout configuration
from backend.app.schemas.streaming import StreamChunkEvent, StreamCompletionEvent  # Import streaming event schemas
from backend.app.services.ollama_stream_service import OllamaStreamService  # Import existing streaming inference
from backend.app.services.streaming_metrics_service import streaming_metrics_service  # Import research metrics
from benchmarks.context_config import ContextBenchmarkConfig, context_config  # Import context configuration
from benchmarks.context_generator import ContextGenerator  # Import deterministic context generation
from benchmarks.context_calibration import ContextCalibration  # Import token calibration boundaries
from benchmarks.model_residency import model_residency_service  # Import model residency verification


class ContextBenchmark:  # Define the context length benchmark engine

    def __init__(
        self,
        config: ContextBenchmarkConfig | None = None,
    ):

        self.config = (config or context_config).model_copy(deep=True)  # Preserve independent research configuration

        self.experiment_id = str(uuid4())  # Create a unique experiment identifier

        self.generator = ContextGenerator(self.config)  # Initialize deterministic context generation

        self.calibration = ContextCalibration(self.config)  # Initialize calibration validation

        self.residency = model_residency_service  # Reuse the existing model residency service

        self.metrics_service = streaming_metrics_service  # Reuse the existing streaming metrics service

        self.streaming_policy = StreamingTimeoutPolicy(
            first_text_timeout_seconds=120.0,
            idle_timeout_seconds=60.0,
            total_timeout_seconds=300.0,
        )  # Configure independent research streaming deadlines

        self.stream_service = OllamaStreamService(
            deadline_policy=self.streaming_policy
        )  # Initialize context-aware streaming inference


    @staticmethod
    def normalize_answer(answer: str) -> str:

        normalized = answer.strip().casefold()  # Normalize whitespace and letter case

        return re.sub(r"[.!?]+$", "", normalized).strip()  # Remove trailing sentence punctuation


    def answer_is_correct(self, answer: str) -> bool:

        return (
            self.normalize_answer(answer)
            == self.normalize_answer(self.config.expected_answer)
        )  # Evaluate the fixed-answer research task


    def validate_prepared_record(self, record: dict) -> None:

        target = record["target_tokens"]  # Retrieve the planned context length

        seed = record["seed"]  # Retrieve the experimental generation seed

        calibration = record["calibration"]  # Retrieve the preparation result

        if calibration["success"] is not True:
            raise ValueError("Context calibration was unsuccessful.")  # Reject unsuccessful preparation

        candidate = calibration["candidate"]  # Retrieve the calibrated candidate

        if candidate["target_tokens"] != target:
            raise ValueError("Context target mismatch.")  # Verify target identity

        if candidate["seed"] != seed:
            raise ValueError("Context seed mismatch.")  # Verify generation seed

        regenerated = self.generator.generate(
            target,
            seed=seed,
            character_budget=candidate["background_character_budget"],
        )  # Reconstruct the prepared context deterministically

        if regenerated["messages"] != candidate["messages"]:
            raise ValueError("Prepared message content mismatch.")  # Detect modified message content

        if regenerated["context_hash"] != candidate["context_hash"]:
            raise ValueError("Prepared context hash mismatch.")  # Verify context identity

        actual = candidate["actual_prompt_tokens"]  # Retrieve the calibration measurement

        lower, upper = self.calibration.token_bounds(target)  # Retrieve acceptable token boundaries

        if type(actual) is not int or not lower <= actual <= upper:
            raise ValueError("Prepared context is outside tolerance.")  # Reject invalid calibration counts

        if (
            actual
            + self.config.max_tokens
            + self.config.safety_margin_tokens
            > self.config.context_window
        ):
            raise ValueError("Prepared context exceeds capacity.")  # Verify the planned context budget


    def load_prepared_dataset(self, directory: Path) -> dict:

        directory = Path(directory)  # Normalize the dataset directory

        raw = (
            directory / "prepared_contexts.json"
        ).read_bytes()  # Read the prepared dataset

        expected_hash = (
            directory / "sha256.txt"
        ).read_text(encoding="utf-8").strip()  # Retrieve the stored checksum

        actual_hash = hashlib.sha256(raw).hexdigest()  # Calculate the actual dataset checksum

        if actual_hash != expected_hash:
            raise ValueError("Prepared dataset checksum mismatch.")  # Reject modified datasets

        dataset = json.loads(raw)  # Parse the verified dataset

        if dataset["dataset_id"] != directory.name:
            raise ValueError("Prepared dataset identity mismatch.")  # Verify dataset provenance

        if dataset["dataset_status"] != "completed":
            raise ValueError("Prepared dataset is incomplete.")  # Reject incomplete preparation

        if dataset["configuration"] != self.config.model_dump(mode="json"):
            raise ValueError("Prepared dataset configuration mismatch.")  # Verify configuration compatibility

        schedule = self.generator.build_schedule()  # Reconstruct the expected experiment schedule

        records = dataset["observations"]  # Retrieve prepared observations

        if len(records) != len(schedule):
            raise ValueError("Prepared observation count mismatch.")  # Verify experimental completeness

        for index, (record, planned) in enumerate(
            zip(records, schedule),
            start=1,
        ):

            if record["dataset_id"] != dataset["dataset_id"]:
                raise ValueError("Observation dataset identity mismatch.")  # Verify observation provenance

            if record["observation_number"] != index:
                raise ValueError("Observation number mismatch.")  # Verify observation ordering

            for key, value in planned.items():

                if record.get(key) != value:
                    raise ValueError(f"Schedule mismatch: {key}")  # Verify the planned execution schedule

            self.validate_prepared_record(record)  # Verify every calibrated context

        dataset["verified_sha256"] = actual_hash  # Preserve the independently verified checksum

        return dataset  # Return the validated research dataset


    async def warmup(self) -> None:

        messages = [
            {
                "role": "system",
                "content": self.config.system_prompt,
            },
            {
                "role": "user",
                "content": "Reply with the word Ready.",
            },
        ]  # Define an excluded warm-up request

        for _ in range(self.config.warmup_runs):

            completion = None  # Initialize the warm-up completion record

            async with aclosing(
                self.stream_service.stream_chat(
                    model=self.config.model,
                    messages=messages,
                    temperature=0.0,
                    max_tokens=8,
                    num_ctx=self.config.context_window,
                )
            ) as stream:

                async for event in stream:

                    if isinstance(event, StreamCompletionEvent):

                        completion = event  # Preserve successful warm-up completion

                        break  # Stop after receiving the final event

            if completion is None:
                raise RuntimeError("Model warm-up did not complete.")  # Reject incomplete warm-up

        if not await self.residency.is_loaded(self.config.model):
            raise RuntimeError("Model is not resident after warm-up.")  # Verify warm model availability


    async def run_single(self, prepared: dict) -> dict:

        self.validate_prepared_record(prepared)  # Validate the prepared context before inference

        candidate = prepared["calibration"]["candidate"]  # Retrieve calibrated conversation messages

        target = prepared["target_tokens"]  # Retrieve the planned context length

        lower, upper = self.calibration.token_bounds(target)  # Retrieve acceptable measured token boundaries

        started = perf_counter()  # Start observation timing

        chunks = []  # Initialize received streaming chunks

        completion = None  # Initialize final streaming completion

        record = {
            "experiment_id": self.experiment_id,
            "run_id": str(uuid4()),
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "preparation_dataset_id": prepared["dataset_id"],
            "observation_number": prepared["observation_number"],
            "repetition": prepared["repetition"],
            "order_position": prepared["order_position"],
            "seed": prepared["seed"],
            "target_tokens": target,
            "estimated_tokens": candidate["estimated_tokens"],
            "calibrated_prompt_tokens": candidate["actual_prompt_tokens"],
            "measured_prompt_tokens": None,
            "context_hash": candidate["context_hash"],
            "requested_context_window": self.config.context_window,
            "requested_model": self.config.model,
            "temperature": self.config.temperature,
            "max_tokens": self.config.max_tokens,
            "streaming_policy": self.streaming_policy.model_dump(mode="json"),
            "request_attempted": False,
            "success": False,
            "eligible_for_analysis": False,
            "within_token_tolerance": None,
            "answer_correct": None,
            "model_loaded_before": None,
            "model_loaded_after": None,
            "response": None,
            "metrics": None,
            "error_type": None,
            "error_message": None,
            "residency_error": None,
        }  # Initialize the complete research observation

        try:

            record["model_loaded_before"] = await self.residency.is_loaded(
                self.config.model
            )  # Verify model residency before inference

            if record["model_loaded_before"] is not True:
                raise RuntimeError("Model is not resident before inference.")  # Enforce warm inference conditions

            record["request_attempted"] = True  # Record the inference attempt

            async with aclosing(
                self.stream_service.stream_chat(
                    model=self.config.model,
                    messages=candidate["messages"],
                    temperature=self.config.temperature,
                    max_tokens=self.config.max_tokens,
                    num_ctx=self.config.context_window,
                )
            ) as stream:

                async for event in stream:

                    if isinstance(event, StreamChunkEvent):

                        chunks.append(event)  # Preserve each received text chunk

                    elif isinstance(event, StreamCompletionEvent):

                        completion = event  # Preserve final streaming completion

                        break  # Stop after receiving the completion event

            if completion is None:
                raise RuntimeError("Streaming inference did not complete.")  # Reject incomplete inference

            metrics = self.metrics_service.calculate(
                chunks,
                completion,
            )  # Calculate detailed streaming research metrics

            record["metrics"] = metrics.model_dump(
                mode="json"
            )  # Preserve measured performance metrics

            record["response"] = completion.response  # Preserve the generated answer

            actual = metrics.prompt_tokens  # Retrieve the reported prompt token count

            record["measured_prompt_tokens"] = actual  # Preserve the actual inference token measurement

            record["within_token_tolerance"] = (
                type(actual) is int
                and lower <= actual <= upper
            )  # Verify the measured context length

            record["answer_correct"] = self.answer_is_correct(
                completion.response
            )  # Evaluate the fixed-answer task

            record["success"] = True  # Record completed inference

        except Exception as exc:

            record["error_type"] = type(exc).__name__  # Preserve the failure category

            record["error_message"] = str(exc)  # Preserve the failure explanation

        if record["request_attempted"]:

            try:

                record["model_loaded_after"] = await self.residency.is_loaded(
                    self.config.model
                )  # Verify model residency after inference

            except Exception as exc:

                record["residency_error"] = str(exc)  # Preserve post-inference verification failure

        record["eligible_for_analysis"] = (
            record["success"] is True
            and record["within_token_tolerance"] is True
            and record["model_loaded_before"] is True
            and record["model_loaded_after"] is True
        )  # Determine performance analysis eligibility

        record["benchmark_elapsed_seconds"] = round(
            perf_counter() - started,
            4,
        )  # Preserve complete observation duration

        return record  # Return the individual research observation


context_benchmark = ContextBenchmark()  # Create the reusable context benchmark engine
