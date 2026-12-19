
from time import perf_counter  # Import monotonic experiment timing

from benchmarks.context_benchmark import ContextBenchmark  # Import the existing context benchmark
from benchmarks.async_resource_monitor import AsyncResourceMonitor  # Import concurrent resource monitoring


class InstrumentedContextBenchmark:

    def __init__(
        self,
        benchmark=None,
        interval_seconds=1.0,
        monitor_factory=AsyncResourceMonitor,
    ):

        self.benchmark = (
            benchmark if benchmark is not None else ContextBenchmark()
        )  # Reuse the existing context inference benchmark

        self.interval_seconds = interval_seconds  # Preserve the monitoring interval

        self.monitor_factory = monitor_factory  # Support replaceable monitoring implementations

    async def run_single(self, prepared):

        monitor = self.monitor_factory(
            interval_seconds=self.interval_seconds
        )  # Create an independent monitoring session

        await monitor.start()  # Start concurrent resource monitoring

        inference_started = perf_counter()  # Record the inference observation start time

        try:

            observation = await self.benchmark.run_single(
                prepared
            )  # Execute the existing context benchmark

        finally:

            inference_finished = perf_counter()  # Record the inference observation completion time

            resource_summary = await monitor.stop()  # Stop monitoring and release worker resources

        observation["resource_monitoring"] = {
            "enabled": True,
            "sampling_interval_seconds": self.interval_seconds,
            "observation_runtime_seconds": (
                inference_finished - inference_started
            ),
            "observation_start_offset_seconds": (
                inference_started - monitor.started_at
            ),
            "observation_end_offset_seconds": (
                inference_finished - monitor.started_at
            ),
            "summary": resource_summary,
            "samples": monitor.samples.copy(),
        }  # Attach resource measurements without modifying inference metrics

        observation["resource_monitoring"]["eligible_for_resource_analysis"] = (
            observation.get("eligible_for_analysis") is True
            and resource_summary["sample_count"] >= 2
            and not resource_summary["monitoring_errors"]
            and not resource_summary["sample_limit_reached"]
        )  # Require sufficient valid monitoring coverage

        return observation  # Return the combined inference and resource observation
