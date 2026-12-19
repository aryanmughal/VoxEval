
import asyncio  # Import asynchronous testing support

from time import perf_counter  # Import monotonic timing
from unittest.mock import Mock, AsyncMock, patch  # Import synthetic test objects

import pytest  # Import automated testing support

from benchmarks.ollama_process_monitor import OllamaProcessMonitor  # Import process monitoring
from benchmarks.async_resource_monitor import AsyncResourceMonitor  # Import asynchronous monitoring
from benchmarks.instrumented_context_benchmark import InstrumentedContextBenchmark  # Import benchmark integration


@pytest.mark.parametrize(
    "name",
    ["ollama", "ollama.exe", "ollama_llama_server.exe", "Ollama App.exe"],
)
def test_ollama_process_names(name):

    assert OllamaProcessMonitor.is_ollama_process(name) is True  # Verify supported Ollama executable names


@pytest.mark.parametrize(
    "name",
    ["python.exe", "chrome.exe", "", None],
)
def test_unrelated_process_names(name):

    assert OllamaProcessMonitor.is_ollama_process(name) is False  # Reject unrelated process names


def test_process_cpu_normalization():

    monitor = OllamaProcessMonitor()  # Initialize process monitoring

    monitor.logical_cores = 4  # Simulate four logical CPU cores

    process = Mock()  # Create a synthetic Ollama process

    process.pid = 100  # Assign a synthetic process identifier

    process.name.return_value = "ollama.exe"  # Assign the executable name

    process.cpu_percent.return_value = 240.0  # Simulate multi-core CPU utilization

    process.memory_info.return_value = Mock(
        rss=1024 ** 3
    )  # Simulate one GiB of resident memory

    with patch.object(
        monitor,
        "discover_processes",
        return_value={(100, 123.0): process},
    ):

        first = monitor.capture()  # Initialize process CPU measurement

        second = monitor.capture()  # Collect initialized CPU measurement

    assert first["total_cpu_percent_raw"] is None  # Reject the first uninitialized CPU measurement

    assert second["total_cpu_percent_raw"] == 240.0  # Verify raw process CPU utilization

    assert second["total_cpu_percent_normalized"] == 60.0  # Verify normalized CPU utilization

    assert second["total_rss_mib"] == 1024.0  # Verify aggregate resident memory


def test_no_ollama_processes():

    monitor = OllamaProcessMonitor()  # Initialize process monitoring

    with patch.object(
        monitor,
        "discover_processes",
        return_value={},
    ):

        result = monitor.capture()  # Simulate an unavailable Ollama process

    assert result["measured_process_count"] == 0  # Verify zero measured processes

    assert result["total_cpu_percent_raw"] is None  # Preserve unavailable CPU measurements

    assert result["total_rss_mib"] is None  # Preserve unavailable memory measurements


@pytest.mark.parametrize(
    "interval",
    [0, -1, True, float("nan")],
)
def test_invalid_sampling_interval(interval):

    with pytest.raises(ValueError):

        AsyncResourceMonitor(
            interval_seconds=interval
        )  # Reject invalid monitoring intervals


def test_invalid_sample_limit():

    with pytest.raises(ValueError):

        AsyncResourceMonitor(
            max_samples=0
        )  # Reject invalid sample limits


def test_empty_resource_summary():

    monitor = AsyncResourceMonitor()  # Initialize monitoring without collecting samples

    summary = monitor.summary()  # Retrieve an empty resource summary

    assert summary["sample_count"] == 0  # Verify no samples were collected

    assert summary["system_cpu_percent"]["mean"] is None  # Preserve unavailable measurements


def test_resource_statistics():

    result = AsyncResourceMonitor.summarize_values(
        [10.0, 20.0, 30.0, None]
    )  # Calculate statistics with one unavailable measurement

    assert result["count"] == 3  # Verify valid sample count

    assert result["mean"] == 20.0  # Verify arithmetic mean

    assert result["minimum"] == 10.0  # Verify minimum measurement

    assert result["maximum"] == 30.0  # Verify maximum measurement


def test_async_sampling_and_cleanup():

    async def scenario():

        monitor = AsyncResourceMonitor(
            interval_seconds=0.1,
            max_samples=2,
        )  # Initialize a short synthetic monitoring session

        snapshot = {
            "system_cpu_percent": 40.0,
            "memory_percent": 60.0,
            "memory_available_mib": 2048.0,
            "combined_capture_duration_seconds": 0.001,
            "ollama": {
                "total_cpu_percent_normalized": 25.0,
                "total_rss_mib": 1024.0,
            },
        }  # Construct a synthetic resource snapshot

        with patch.object(
            monitor,
            "_prime",
        ), patch.object(
            monitor,
            "_capture",
            side_effect=lambda: snapshot.copy(),
        ):

            await monitor.start()  # Start asynchronous monitoring

            try:

                await asyncio.wait_for(
                    asyncio.shield(monitor.task),
                    timeout=5.0,
                )  # Wait for the configured sample limit

            finally:

                summary = await monitor.stop()  # Stop monitoring and release worker resources

        assert summary["sample_count"] == 2  # Verify the configured sample limit

        assert summary["sample_limit_reached"] is True  # Verify sample limit tracking

        assert monitor.executor is None  # Verify worker cleanup

        assert monitor.task is None  # Verify asynchronous task cleanup

    asyncio.run(scenario())  # Execute the asynchronous monitoring test


def test_monitoring_failure_recorded():

    async def scenario():

        monitor = AsyncResourceMonitor(
            interval_seconds=0.1
        )  # Initialize a synthetic monitoring session

        with patch.object(
            monitor,
            "_prime",
        ), patch.object(
            monitor,
            "_capture",
            side_effect=RuntimeError("Synthetic monitoring failure"),
        ):

            await monitor.start()  # Start asynchronous monitoring

            try:

                await asyncio.wait_for(
                    asyncio.shield(monitor.task),
                    timeout=5.0,
                )  # Wait for the synthetic monitoring failure

            finally:

                summary = await monitor.stop()  # Release worker resources

        assert len(summary["monitoring_errors"]) == 1  # Verify monitoring failure preservation

        assert summary["sample_count"] == 0  # Verify no fabricated resource samples

        assert monitor.executor is None  # Verify cleanup after monitoring failure

    asyncio.run(scenario())  # Execute the asynchronous failure test


def test_instrumented_benchmark_success():

    async def scenario():

        benchmark = Mock()  # Create a synthetic inference benchmark

        benchmark.run_single = AsyncMock(
            return_value={
                "success": True,
                "eligible_for_analysis": True,
                "metrics": {"total_latency_seconds": 3.0},
            }
        )  # Simulate successful context inference

        monitor = Mock()  # Create a synthetic resource monitor

        monitor.started_at = perf_counter()  # Initialize synthetic monitoring timing

        monitor.start = AsyncMock()  # Simulate successful monitoring initialization

        monitor.stop = AsyncMock(
            return_value={
                "sample_count": 3,
                "monitoring_errors": [],
                "sample_limit_reached": False,
            }
        )  # Simulate sufficient resource measurements

        monitor.samples = [{}, {}, {}]  # Preserve synthetic resource snapshots

        instrumented = InstrumentedContextBenchmark(
            benchmark=benchmark,
            monitor_factory=lambda **kwargs: monitor,
        )  # Inject synthetic monitoring and inference implementations

        result = await instrumented.run_single(
            {"target_tokens": 512}
        )  # Execute the integrated benchmark

        assert result["success"] is True  # Verify inference success

        assert result["resource_monitoring"]["eligible_for_resource_analysis"] is True  # Verify resource eligibility

        monitor.start.assert_awaited_once()  # Verify monitoring initialization

        monitor.stop.assert_awaited_once()  # Verify monitoring cleanup

    asyncio.run(scenario())  # Execute the integration test


def test_instrumented_benchmark_cleanup_on_failure():

    async def scenario():

        benchmark = Mock()  # Create a synthetic inference benchmark

        benchmark.run_single = AsyncMock(
            side_effect=RuntimeError("Synthetic inference failure")
        )  # Simulate an inference failure

        monitor = Mock()  # Create a synthetic resource monitor

        monitor.started_at = perf_counter()  # Initialize synthetic monitoring timing

        monitor.start = AsyncMock()  # Simulate monitoring initialization

        monitor.stop = AsyncMock(
            return_value={}
        )  # Simulate monitoring cleanup

        instrumented = InstrumentedContextBenchmark(
            benchmark=benchmark,
            monitor_factory=lambda **kwargs: monitor,
        )  # Initialize the synthetic integration

        with pytest.raises(
            RuntimeError,
            match="Synthetic inference failure",
        ):

            await instrumented.run_single(
                {"target_tokens": 512}
            )  # Preserve the original inference failure

        monitor.stop.assert_awaited_once()  # Verify cleanup despite inference failure

    asyncio.run(scenario())  # Execute the failure cleanup test
