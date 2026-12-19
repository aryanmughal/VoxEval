
import math  # Import numerical validation
import platform  # Import operating system and hardware information

from datetime import datetime, timezone  # Import UTC timestamp support
from time import perf_counter  # Import high-resolution monotonic timing

import psutil  # Import system resource monitoring


class ResourceMonitor:  # Define the reusable resource monitoring foundation

    def __init__(self):

        self.started_at = perf_counter()  # Record the monitoring initialization time

        self.cpu_primed = False  # Track CPU sampling initialization

    @staticmethod
    def utc_now():

        return datetime.now(timezone.utc).isoformat()  # Return the current UTC timestamp

    @staticmethod
    def bytes_to_mib(value):

        if type(value) not in (int, float):

            raise ValueError("Invalid memory value.")  # Reject non-numerical memory measurements

        if not math.isfinite(value) or value < 0:

            raise ValueError("Invalid memory value.")  # Reject negative or non-finite memory values

        return round(value / (1024 ** 2), 4)  # Convert bytes into mebibytes

    @staticmethod
    def bytes_to_gib(value):

        if type(value) not in (int, float):

            raise ValueError("Invalid memory value.")  # Reject non-numerical memory measurements

        if not math.isfinite(value) or value < 0:

            raise ValueError("Invalid memory value.")  # Reject negative or non-finite memory values

        return round(value / (1024 ** 3), 4)  # Convert bytes into gibibytes

    @staticmethod
    def get_cpu_frequency():

        try:

            frequency = psutil.cpu_freq()  # Retrieve available CPU frequency information

        except (OSError, NotImplementedError, AttributeError):

            return None  # Preserve unsupported hardware measurements as unavailable

        if frequency is None:

            return None  # Handle unavailable CPU frequency information

        return {
            "current_mhz": frequency.current,
            "minimum_mhz": frequency.min,
            "maximum_mhz": frequency.max,
        }  # Return operating system-reported CPU frequency information

    @staticmethod
    def get_temperature():

        sensor_function = getattr(
            psutil,
            "sensors_temperatures",
            None,
        )  # Detect temperature monitoring support

        if not callable(sensor_function):

            return None  # Handle unsupported operating systems

        try:

            sensors = sensor_function()  # Retrieve available temperature sensors

        except (OSError, NotImplementedError, AttributeError):

            return None  # Preserve unavailable sensor measurements

        if not sensors:

            return None  # Handle systems without accessible temperature sensors

        return {
            name: [
                {
                    "label": sensor.label,
                    "current_celsius": sensor.current,
                    "high_celsius": sensor.high,
                    "critical_celsius": sensor.critical,
                }
                for sensor in readings
            ]
            for name, readings in sensors.items()
        }  # Preserve available temperature sensor information

    def get_hardware_info(self):

        memory = psutil.virtual_memory()  # Retrieve physical memory information

        return {
            "timestamp_utc": self.utc_now(),
            "operating_system": platform.system(),
            "os_release": platform.release(),
            "os_version": platform.version(),
            "architecture": platform.machine(),
            "processor": platform.processor(),
            "physical_cpu_cores": psutil.cpu_count(logical=False),
            "logical_cpu_cores": psutil.cpu_count(logical=True),
            "total_memory_bytes": memory.total,
            "total_memory_gib": self.bytes_to_gib(memory.total),
            "cpu_frequency": self.get_cpu_frequency(),
            "temperature_sensors": self.get_temperature(),
            "psutil_version": psutil.__version__,
        }  # Return static hardware and monitoring information

    def prime_cpu(self):

        psutil.cpu_percent(interval=None)  # Initialize system-wide CPU measurement

        psutil.cpu_percent(
            interval=None,
            percpu=True,
        )  # Initialize per-core CPU measurement

        self.cpu_primed = True  # Mark CPU monitoring as initialized

    def capture_snapshot(self):

        if not self.cpu_primed:

            raise RuntimeError(
                "CPU monitoring must be initialized using prime_cpu()."
            )  # Prevent uninitialized CPU measurements

        capture_started = perf_counter()  # Record the snapshot start time

        cpu_percent = psutil.cpu_percent(
            interval=None,
        )  # Retrieve non-blocking system-wide CPU utilization

        per_core_percent = psutil.cpu_percent(
            interval=None,
            percpu=True,
        )  # Retrieve non-blocking per-core CPU utilization

        memory = psutil.virtual_memory()  # Retrieve current physical memory utilization

        swap = psutil.swap_memory()  # Retrieve current swap or pagefile utilization

        frequency = self.get_cpu_frequency()  # Retrieve reported CPU frequency

        snapshot = {
            "timestamp_utc": self.utc_now(),
            "elapsed_seconds": round(
                perf_counter() - self.started_at,
                6,
            ),
            "system_cpu_percent": cpu_percent,
            "per_core_cpu_percent": per_core_percent,
            "memory_total_bytes": memory.total,
            "memory_available_bytes": memory.available,
            "memory_used_bytes": memory.used,
            "memory_available_mib": self.bytes_to_mib(memory.available),
            "memory_used_mib": self.bytes_to_mib(memory.used),
            "memory_percent": memory.percent,
            "swap_total_bytes": swap.total,
            "swap_used_bytes": swap.used,
            "swap_percent": swap.percent,
            "cpu_frequency": frequency,
        }  # Preserve the complete resource snapshot

        snapshot["capture_duration_seconds"] = round(
            perf_counter() - capture_started,
            6,
        )  # Measure resource snapshot collection overhead

        return snapshot  # Return the recorded resource measurements
