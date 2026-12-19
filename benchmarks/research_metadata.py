
import platform  # Import operating system and processor information
import sys  # Import Python runtime information
import subprocess  # Import local command execution support

from datetime import datetime, timezone  # Import UTC timestamp generation
from importlib.metadata import version, PackageNotFoundError  # Import package version inspection
from uuid import uuid4  # Import unique experiment identifier generation

import psutil  # Import hardware information collection


class ResearchMetadata:  # Define the research metadata collection service

    @staticmethod
    def package_version(package: str) -> str | None:  # Retrieve an installed package version

        try:  # Attempt to inspect the installed package
            return version(package)  # Return the installed version

        except PackageNotFoundError:  # Handle unavailable packages
            return None  # Explicitly indicate an unavailable package


    @staticmethod
    def command_output(command: list[str]) -> str | None:  # Retrieve local command output safely

        try:  # Attempt to execute the requested command

            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=10,
                check=True,
            )  # Execute the command with a bounded timeout

            return result.stdout.strip() or None  # Return available standard output

        except (OSError, subprocess.SubprocessError):  # Handle unavailable or unsuccessful commands
            return None  # Preserve unavailable metadata without guessing


    def collect(
        self,
        experiment_name: str,
        model: str,
        configuration: dict,
    ) -> dict:  # Collect reproducibility information for an experiment

        memory = psutil.virtual_memory()  # Retrieve installed system memory information

        packages = [
            "fastapi",
            "httpx",
            "numpy",
            "scipy",
            "psutil",
            "pydantic",
            "pytest",
        ]  # Define relevant research dependency packages

        return {
            "schema_version": "1.0",
            "experiment_id": str(uuid4()),
            "experiment_name": experiment_name,
            "created_at_utc": datetime.now(timezone.utc).isoformat(),
            "model": model,
            "configuration": configuration,
            "hardware": {
                "processor": platform.processor() or None,
                "architecture": platform.machine(),
                "physical_cpu_cores": psutil.cpu_count(logical=False),
                "logical_cpu_cores": psutil.cpu_count(logical=True),
                "total_ram_bytes": memory.total,
                "total_ram_gib": round(memory.total / (1024 ** 3), 2),
            },
            "environment": {
                "operating_system": platform.system(),
                "operating_system_release": platform.release(),
                "operating_system_version": platform.version(),
                "python_version": platform.python_version(),
                "python_implementation": platform.python_implementation(),
                "python_platform": sys.platform,
                "ollama_version": self.command_output(
                    ["ollama", "--version"]
                ),
                "git_commit": self.command_output(
                    ["git", "rev-parse", "HEAD"]
                ),
                "git_worktree_status": self.command_output(
                    ["git", "status", "--porcelain"]
                ),
                "packages": {
                    package: self.package_version(package)
                    for package in packages
                },
            },
        }  # Return structured research reproducibility metadata


research_metadata = ResearchMetadata()  # Create the reusable metadata collection service
