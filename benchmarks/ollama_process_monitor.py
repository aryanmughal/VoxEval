
import psutil  # Import process and system resource monitoring


class OllamaProcessMonitor:

    def __init__(self):

        self.processes = {}  # Preserve process objects between CPU measurements

        self.primed = set()  # Track processes with initialized CPU measurements

        self.logical_cores = psutil.cpu_count(logical=True) or 1  # Retrieve logical CPU capacity

    @staticmethod
    def is_ollama_process(name):

        normalized = (name or "").strip().lower()  # Normalize the executable name

        return (
            normalized == "ollama"
            or normalized == "ollama.exe"
            or normalized.startswith("ollama_")
            or normalized.startswith("ollama-")
            or normalized.startswith("ollama app")
        )  # Identify likely Ollama executable names

    def discover_processes(self):

        discovered = {}  # Initialize discovered process identities

        for process in psutil.process_iter(
            ["pid", "name", "create_time"]
        ):

            try:

                if not self.is_ollama_process(process.info["name"]):

                    continue  # Ignore unrelated executable names

                candidates = [
                    process,
                    *process.children(recursive=True),
                ]  # Include Ollama processes and their descendants

                for candidate in candidates:

                    identity = (
                        candidate.pid,
                        candidate.create_time(),
                    )  # Protect against operating system PID reuse

                    discovered[identity] = candidate  # Deduplicate discovered processes

            except (
                psutil.NoSuchProcess,
                psutil.AccessDenied,
                psutil.ZombieProcess,
            ):

                continue  # Handle processes that disappear or deny access

        return discovered  # Return the currently discoverable Ollama processes

    def capture(self):

        discovered = self.discover_processes()  # Discover current Ollama processes

        active = {}  # Initialize active process tracking

        measurements = []  # Initialize process resource observations

        unavailable = 0  # Count inaccessible process measurements

        for identity, candidate in discovered.items():

            process = self.processes.get(
                identity,
                candidate,
            )  # Reuse existing process objects for CPU measurements

            try:

                cpu = process.cpu_percent(
                    interval=None
                )  # Collect non-blocking process CPU utilization

                cpu_valid = identity in self.primed  # Identify initialized CPU measurements

                memory = process.memory_info()  # Retrieve process memory measurements

                measurements.append({
                    "pid": process.pid,
                    "name": process.name(),
                    "create_time": identity[1],
                    "cpu_percent_raw": cpu if cpu_valid else None,
                    "cpu_percent_normalized": (
                        cpu / self.logical_cores
                        if cpu_valid
                        else None
                    ),
                    "rss_bytes": memory.rss,
                    "rss_mib": memory.rss / (1024 ** 2),
                })  # Preserve individual process measurements

                active[identity] = process  # Preserve the process object

            except (
                psutil.NoSuchProcess,
                psutil.AccessDenied,
                psutil.ZombieProcess,
            ):

                unavailable += 1  # Record inaccessible process measurements

        self.processes = active  # Remove inactive process objects

        self.primed = set(active)  # Preserve initialized process identities

        valid_cpu = [
            item["cpu_percent_raw"]
            for item in measurements
            if item["cpu_percent_raw"] is not None
        ]  # Collect initialized CPU measurements

        cpu_complete = (
            bool(measurements)
            and len(valid_cpu) == len(measurements)
            and unavailable == 0
        )  # Determine whether aggregate CPU coverage is complete

        total_rss = sum(
            item["rss_bytes"]
            for item in measurements
        )  # Calculate aggregate process RSS

        return {
            "discovered_process_count": len(discovered),
            "measured_process_count": len(measurements),
            "unavailable_process_count": unavailable,
            "cpu_measurement_complete": cpu_complete,
            "total_cpu_percent_raw": (
                sum(valid_cpu) if cpu_complete else None
            ),
            "total_cpu_percent_normalized": (
                sum(valid_cpu) / self.logical_cores
                if cpu_complete
                else None
            ),
            "total_rss_bytes": (
                total_rss if measurements else None
            ),
            "total_rss_mib": (
                total_rss / (1024 ** 2)
                if measurements
                else None
            ),
            "processes": measurements,
        }  # Return process-level resource measurements
