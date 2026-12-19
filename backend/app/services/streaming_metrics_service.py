
import math  # Import mathematical validation utilities

import statistics  # Import statistical calculation utilities

from backend.app.schemas.streaming import (
    StreamChunkEvent,
    StreamCompletionEvent,
    StreamingResearchMetrics,
)  # Import streaming event and research metrics schemas


class StreamingMetricsService:  # Define the reusable research metrics processor

    @staticmethod
    def nanoseconds_to_seconds(value) -> float | None:

        if value is None:  # Detect an unavailable duration measurement

            return None  # Preserve missing data

        if isinstance(value, bool) or not isinstance(value, (int, float)):  # Validate the numeric duration type

            raise ValueError("Invalid duration metric.")  # Reject malformed duration values

        if not math.isfinite(value) or value < 0:  # Reject negative or non-finite durations

            raise ValueError("Duration must be finite and non-negative.")  # Report invalid duration

        return value / 1_000_000_000  # Convert nanoseconds into seconds


    @staticmethod
    def validate_token_count(value) -> int | None:

        if value is None:  # Detect an unavailable token count

            return None  # Preserve missing token information

        if isinstance(value, bool) or not isinstance(value, int) or value < 0:  # Validate the token count

            raise ValueError("Invalid token count.")  # Reject malformed token counts

        return value  # Return the validated token count


    @staticmethod
    def percentile(values: list[float], percentage: float) -> float | None:

        if not 0 <= percentage <= 100:  # Validate the requested percentile

            raise ValueError("Percentile must be between 0 and 100.")  # Reject invalid percentile values

        if not values:  # Detect an empty measurement collection

            return None  # Return no percentile when measurements are unavailable

        ordered = sorted(values)  # Arrange measurements in ascending order

        rank = (len(ordered) - 1) * percentage / 100  # Calculate the fractional percentile position

        lower = math.floor(rank)  # Identify the lower measurement position

        upper = math.ceil(rank)  # Identify the upper measurement position

        if lower == upper:  # Detect an exact measurement position

            return ordered[lower]  # Return the exact percentile measurement

        fraction = rank - lower  # Calculate the fractional interpolation distance

        return ordered[lower] + (
            ordered[upper] - ordered[lower]
        ) * fraction  # Calculate the linearly interpolated percentile


    def calculate(
        self,
        chunks: list[StreamChunkEvent],
        completion: StreamCompletionEvent,
    ) -> StreamingResearchMetrics:

        if not chunks:  # Verify that generated text chunks exist

            raise ValueError("No streaming chunks available.")  # Reject an empty streaming experiment

        if len(chunks) != completion.chunk_count:  # Compare actual and reported chunk counts

            raise ValueError("Streaming chunk count mismatch.")  # Reject inconsistent chunk counts

        for index, chunk in enumerate(chunks, start=1):  # Inspect every received streaming event

            if chunk.chunk_index != index:  # Verify sequential chunk numbering

                raise ValueError("Invalid streaming chunk sequence.")  # Reject missing or reordered chunks

        reconstructed = "".join(
            chunk.content for chunk in chunks
        )  # Reconstruct the generated response

        if reconstructed != completion.response:  # Compare the reconstructed and completed responses

            raise ValueError("Streaming response reconstruction mismatch.")  # Reject inconsistent response content

        timestamps = [
            chunk.elapsed_seconds for chunk in chunks
        ]  # Extract client-observed chunk arrival timestamps

        if not all(math.isfinite(value) for value in timestamps):  # Validate the chunk arrival timestamps

            raise ValueError("Invalid chunk timestamp.")  # Reject non-finite timestamps

        if not math.isfinite(completion.total_latency_seconds):  # Validate the total latency

            raise ValueError("Invalid total latency.")  # Reject non-finite latency

        if not math.isfinite(completion.ttft_approximation_seconds):  # Validate first-text latency

            raise ValueError("Invalid first-text latency.")  # Reject non-finite first-text latency

        if not math.isclose(
            timestamps[0],
            completion.ttft_approximation_seconds,
            abs_tol=0.0001,
        ):  # Compare the first chunk timestamp with the reported TTFT

            raise ValueError("First-text latency mismatch.")  # Reject inconsistent first-text timing

        if timestamps[-1] > completion.total_latency_seconds:  # Verify that the final chunk arrived before completion

            raise ValueError("Chunk arrived after stream completion.")  # Reject inconsistent completion timing

        intervals = [
            current - previous
            for previous, current in zip(timestamps, timestamps[1:])
        ]  # Calculate successive inter-chunk arrival intervals

        if any(interval < 0 for interval in intervals):  # Verify chronological chunk arrival

            raise ValueError("Streaming timestamps are not chronological.")  # Reject reversed timestamps

        raw = completion.raw_metrics  # Retrieve the original Ollama measurements

        server_duration = self.nanoseconds_to_seconds(
            raw.get("total_duration")
        )  # Convert total server duration

        model_load = self.nanoseconds_to_seconds(
            raw.get("load_duration")
        )  # Convert model loading duration

        prompt_duration = self.nanoseconds_to_seconds(
            raw.get("prompt_eval_duration")
        )  # Convert prompt processing duration

        generation_duration = self.nanoseconds_to_seconds(
            raw.get("eval_duration")
        )  # Convert model generation duration

        prompt_tokens = self.validate_token_count(
            raw.get("prompt_eval_count")
        )  # Validate the prompt token count

        generated_tokens = self.validate_token_count(
            raw.get("eval_count")
        )  # Validate the generated token count

        throughput = None  # Initialize generation throughput as unavailable

        if (
            generated_tokens is not None
            and generation_duration is not None
            and generation_duration > 0
        ):  # Verify that throughput can be calculated safely

            throughput = generated_tokens / generation_duration  # Calculate generated tokens per second

        duration_difference = (
            completion.total_latency_seconds - server_duration
            if server_duration is not None
            else None
        )  # Calculate the signed client-server timing difference

        reason = completion.completion_reason  # Retrieve the model termination reason

        truncated = (
            True if reason == "length"
            else False if reason == "stop"
            else None
        )  # Identify token-limit truncation without guessing unknown reasons

        return StreamingResearchMetrics(
            model=completion.model,
            ttft_approximation_seconds=completion.ttft_approximation_seconds,
            total_latency_seconds=completion.total_latency_seconds,
            server_total_duration_seconds=server_duration,
            model_load_time_seconds=model_load,
            prompt_processing_seconds=prompt_duration,
            generation_time_seconds=generation_duration,
            prompt_tokens=prompt_tokens,
            generated_tokens=generated_tokens,
            tokens_per_second=throughput,
            chunk_count=len(chunks),
            inter_chunk_samples=len(intervals),
            mean_inter_chunk_seconds=(
                statistics.mean(intervals) if intervals else None
            ),
            median_inter_chunk_seconds=(
                statistics.median(intervals) if intervals else None
            ),
            p95_inter_chunk_seconds=self.percentile(intervals, 95),
            max_inter_chunk_seconds=(
                max(intervals) if intervals else None
            ),
            client_server_duration_difference_seconds=duration_difference,
            response_characters=len(reconstructed),
            completion_reason=reason,
            response_truncated=truncated,
            streaming_success=True,
        )  # Return the validated and normalized research measurements


streaming_metrics_service = StreamingMetricsService()  # Create the reusable metrics processor
