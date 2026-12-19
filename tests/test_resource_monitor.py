
from types import SimpleNamespace  # Import lightweight synthetic measurement objects

from unittest.mock import patch  # Import hardware measurement mocking

import pytest  # Import automated testing support

from benchmarks.resource_monitor import ResourceMonitor  # Import the monitoring foundation


@pytest.fixture
def monitor():

    return ResourceMonitor()  # Initialize an independent resource monitor


def test_bytes_to_mib(monitor):

    assert monitor.bytes_to_mib(1048576) == 1.0  # Verify one MiB conversion


def test_bytes_to_gib(monitor):

    assert monitor.bytes_to_gib(1073741824) == 1.0  # Verify one GiB conversion


def test_zero_memory(monitor):

    assert monitor.bytes_to_mib(0) == 0.0  # Verify zero MiB conversion

    assert monitor.bytes_to_gib(0) == 0.0  # Verify zero GiB conversion


@pytest.mark.parametrize(
    "value",
    [-1, True, "1024", float("nan"), float("inf")],
)
def test_invalid_memory(monitor, value):

    with pytest.raises(ValueError):

        monitor.bytes_to_mib(value)  # Reject invalid MiB conversion input

    with pytest.raises(ValueError):

        monitor.bytes_to_gib(value)  # Reject invalid GiB conversion input


def test_cpu_frequency_available(monitor):

    frequency = SimpleNamespace(
        current=2400.0,
        min=800.0,
        max=3500.0,
    )  # Construct synthetic CPU frequency information

    with patch(
        "benchmarks.resource_monitor.psutil.cpu_freq",
        return_value=frequency,
    ):

        result = monitor.get_cpu_frequency()  # Retrieve synthetic frequency information

    assert result["current_mhz"] == 2400.0  # Verify current CPU frequency

    assert result["maximum_mhz"] == 3500.0  # Verify maximum CPU frequency


def test_cpu_frequency_unavailable(monitor):

    with patch(
        "benchmarks.resource_monitor.psutil.cpu_freq",
        return_value=None,
    ):

        assert monitor.get_cpu_frequency() is None  # Preserve unavailable frequency information


def test_cpu_frequency_error(monitor):

    with patch(
        "benchmarks.resource_monitor.psutil.cpu_freq",
        side_effect=OSError("Unavailable"),
    ):

        assert monitor.get_cpu_frequency() is None  # Handle unsupported frequency measurements


def test_temperature_unavailable(monitor):

    with patch(
        "benchmarks.resource_monitor.psutil.sensors_temperatures",
        None,
        create=True,
    ):

        assert monitor.get_temperature() is None  # Handle unsupported temperature sensors


def test_cpu_initialization(monitor):

    assert monitor.cpu_primed is False  # Verify initial monitoring state

    with patch(
        "benchmarks.resource_monitor.psutil.cpu_percent",
        return_value=0.0,
    ) as mocked_cpu:

        monitor.prime_cpu()  # Initialize CPU monitoring

    assert monitor.cpu_primed is True  # Verify initialized monitoring state

    assert mocked_cpu.call_count == 2  # Verify system and per-core initialization


def test_snapshot_without_initialization(monitor):

    with pytest.raises(RuntimeError):

        monitor.capture_snapshot()  # Reject uninitialized CPU monitoring


def test_complete_resource_snapshot(monitor):

    memory = SimpleNamespace(
        total=8 * 1024 ** 3,
        available=3 * 1024 ** 3,
        used=5 * 1024 ** 3,
        percent=62.5,
    )  # Construct synthetic physical memory measurements

    swap = SimpleNamespace(
        total=4 * 1024 ** 3,
        used=1 * 1024 ** 3,
        percent=25.0,
    )  # Construct synthetic swap measurements

    with patch(
        "benchmarks.resource_monitor.psutil.cpu_percent",
        side_effect=[0.0, [0.0, 0.0], 45.0, [40.0, 50.0]],
    ), patch(
        "benchmarks.resource_monitor.psutil.virtual_memory",
        return_value=memory,
    ), patch(
        "benchmarks.resource_monitor.psutil.swap_memory",
        return_value=swap,
    ), patch.object(
        monitor,
        "get_cpu_frequency",
        return_value=None,
    ):

        monitor.prime_cpu()  # Initialize synthetic CPU monitoring

        snapshot = monitor.capture_snapshot()  # Collect a synthetic resource snapshot

    assert snapshot["system_cpu_percent"] == 45.0  # Verify system CPU utilization

    assert snapshot["per_core_cpu_percent"] == [40.0, 50.0]  # Verify per-core utilization

    assert snapshot["memory_percent"] == 62.5  # Verify physical memory utilization

    assert snapshot["memory_available_mib"] == 3072.0  # Verify available memory conversion

    assert snapshot["swap_percent"] == 25.0  # Verify swap utilization

    assert snapshot["capture_duration_seconds"] >= 0  # Verify monitoring collection duration

    assert snapshot["timestamp_utc"]  # Verify snapshot timestamp availability
