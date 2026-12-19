
import asyncio  # Import asynchronous execution support
import math  # Import numerical validation

from concurrent.futures import ThreadPoolExecutor  # Import dedicated worker thread support
from statistics import mean  # Import arithmetic mean calculation
from time import perf_counter  # Import monotonic timing

from benchmarks.resource_monitor import ResourceMonitor  # Import system monitoring foundation
from benchmarks.ollama_process_monitor import OllamaProcessMonitor  # Import Ollama process monitoring


class AsyncResourceMonitor:

    def __init__(self, interval_seconds=1.0, max_samples=600):

        if (
            type(interval_seconds) not in (int, float)
            or not math.isfinite(interval_seconds)
            or interval_seconds < 0.1
        ):

            raise ValueError("Invalid sampling interval.")  # Reject invalid sampling intervals

        if type(max_samples) is not int or max_samples < 1:

            raise ValueError("Invalid maximum sample count.")  # Reject invalid sample limits

        self.interval_seconds = float(interval_seconds)  # Preserve the sampling interval

        self.max_samples = max_samples  # Limit resource dataset growth

        self.system_monitor = ResourceMonitor()  # Initialize system resource monitoring

        self.process_monitor = OllamaProcessMonitor()  # Initialize process resource monitoring

        self.samples = []  # Initialize resource sample storage

        self.errors = []  # Preserve monitoring failures

        self.executor = None  # Initialize the worker executor reference

        self.task = None  # Initialize the asynchronous monitoring task

        self.stop_event = None  # Initialize the stop signal

        self.started_at = None  # Initialize monitoring start time

        self.finished_at = None  # Initialize monitoring completion time

        self.skipped_intervals = 0  # Count missed sampling deadlines

        self.sample_limit_reached = False  # Track sample limit exhaustion

        self.used = False  # Prevent reuse of completed monitoring sessions

    def _prime(self):

        self.system_monitor.prime_cpu()  # Initialize system CPU measurements in the worker thread

        self.process_monitor.capture()  # Initialize process CPU measurements

    def _capture(self):

        started = perf_counter()  # Record complete snapshot start time

        snapshot = self.system_monitor.capture_snapshot()  # Collect system resource measurements

        snapshot["ollama"] = self.process_monitor.capture()  # Collect Ollama process measurements

        snapshot["monitor_elapsed_seconds"] = (
            perf_counter() - self.started_at
        )  # Align measurements with monitoring start time

        snapshot["combined_capture_duration_seconds"] = (
            perf_counter() - started
        )  # Measure combined snapshot collection duration

        return snapshot  # Return the complete monitoring snapshot

    async def _run_worker(self, function):

        loop = asyncio.get_running_loop()  # Retrieve the active event loop

        return await loop.run_in_executor(
            self.executor,
            function,
        )  # Execute blocking monitoring operations outside the event loop

    async def _sampling_loop(self):

        deadline = (
            self.started_at + self.interval_seconds
        )  # Schedule the first resource sample

        while not self.stop_event.is_set():

            delay = max(
                0.0,
                deadline - perf_counter(),
            )  # Calculate the remaining time before the next sample

            try:

                await asyncio.wait_for(
                    self.stop_event.wait(),
                    timeout=delay,
                )  # Wait for either the sampling deadline or stop signal

                break  # Exit when monitoring is stopped

            except asyncio.TimeoutError:

                pass  # Continue when the sampling deadline arrives

            if self.stop_event.is_set():

                break  # Avoid starting new samples after shutdown

            try:

                snapshot = await self._run_worker(
                    self._capture
                )  # Capture resource measurements in the dedicated worker

                snapshot["sample_number"] = (
                    len(self.samples) + 1
                )  # Assign a sequential sample number

                self.samples.append(snapshot)  # Preserve the completed resource snapshot

            except Exception as exc:

                self.errors.append({
                    "error_type": type(exc).__name__,
                    "error_message": str(exc),
                })  # Preserve monitoring failures without crashing inference

                break  # Stop monitoring after an unexpected collection failure

            if len(self.samples) >= self.max_samples:

                self.sample_limit_reached = True  # Record that the configured sample limit was reached

                break  # Prevent unbounded memory consumption

            deadline += self.interval_seconds  # Advance the fixed-rate sampling schedule

            now = perf_counter()  # Retrieve the current monotonic time

            if deadline <= now:

                missed = int(
                    (now - deadline) / self.interval_seconds
                ) + 1  # Calculate missed sampling intervals

                self.skipped_intervals += missed  # Preserve missed sampling information

                deadline += (
                    missed * self.interval_seconds
                )  # Skip overdue intervals instead of creating a sampling burst

    async def start(self):

        if self.used:

            raise RuntimeError("Monitoring sessions cannot be reused.")  # Prevent duplicate monitoring sessions

        self.used = True  # Mark this monitoring session as used

        self.stop_event = asyncio.Event()  # Create the asynchronous stop signal

        self.executor = ThreadPoolExecutor(
            max_workers=1,
            thread_name_prefix="voxeval-monitor",
        )  # Create one dedicated monitoring worker

        try:

            await self._run_worker(
                self._prime
            )  # Initialize CPU sampling in the dedicated worker

            self.started_at = perf_counter()  # Record monitoring start time

            self.task = asyncio.create_task(
                self._sampling_loop()
            )  # Start asynchronous resource sampling

        except BaseException:

            await asyncio.to_thread(
                self.executor.shutdown,
                wait=True,
            )  # Release worker resources if initialization fails

            self.executor = None  # Clear the executor reference

            raise  # Preserve the original initialization failure

    async def stop(self):

        if self.task is None:

            return self.summary()  # Return existing results if monitoring is not active

        self.stop_event.set()  # Signal the monitoring task to stop

        try:

            await self.task  # Wait for any active resource collection to finish

        finally:

            self.finished_at = perf_counter()  # Record monitoring completion time

            await asyncio.to_thread(
                self.executor.shutdown,
                wait=True,
            )  # Release the dedicated monitoring worker

            self.executor = None  # Clear the executor reference

            self.task = None  # Clear the completed monitoring task

        return self.summary()  # Return the completed monitoring statistics

    @staticmethod
    def summarize_values(values):

        valid = [
            value
            for value in values
            if type(value) in (int, float)
            and math.isfinite(value)
        ]  # Preserve valid numerical resource measurements

        return {
            "count": len(valid),
            "mean": mean(valid) if valid else None,
            "minimum": min(valid) if valid else None,
            "maximum": max(valid) if valid else None,
        }  # Return descriptive resource statistics

    def summary(self):

        duration = (
            self.finished_at - self.started_at
            if self.started_at is not None
            and self.finished_at is not None
            else None
        )  # Calculate the completed monitoring duration

        return {
            "sample_count": len(self.samples),
            "sampling_interval_seconds": self.interval_seconds,
            "monitoring_duration_seconds": duration,
            "skipped_intervals": self.skipped_intervals,
            "sample_limit_reached": self.sample_limit_reached,
            "monitoring_errors": self.errors.copy(),
            "system_cpu_percent": self.summarize_values([
                item["system_cpu_percent"]
                for item in self.samples
            ]),
            "system_memory_percent": self.summarize_values([
                item["memory_percent"]
                for item in self.samples
            ]),
            "available_memory_mib": self.summarize_values([
                item["memory_available_mib"]
                for item in self.samples
            ]),
            "ollama_cpu_percent_normalized": self.summarize_values([
                item["ollama"]["total_cpu_percent_normalized"]
                for item in self.samples
            ]),
            "ollama_rss_mib": self.summarize_values([
                item["ollama"]["total_rss_mib"]
                for item in self.samples
            ]),
            "capture_duration_seconds": self.summarize_values([
                item["combined_capture_duration_seconds"]
                for item in self.samples
            ]),
        }  # Return the complete monitoring summary
