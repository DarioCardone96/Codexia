"""Sandbox adapter based on Docker.

Each run starts a brand new container from the sandbox image and removes it
when it ends. The container is locked down (Bulkhead and Least Privilege):
no network, read-only file system, unprivileged user, limits on memory, CPU,
number of processes and time. The job goes in through standard input and the
result comes back on standard output, so nothing is mounted from the host.
"""

import json
import subprocess
import uuid

from app.domain.challenge import CaseOutcome, SandboxResult
from app.orchestration.ports import SandboxError

# Extra seconds allowed on top of the test timeout, to create and remove the container.
CONTAINER_OVERHEAD_SECONDS = 15
OUT_OF_MEMORY_EXIT_CODE = 137


class DockerSandboxRunner:
    def __init__(self, image: str, timeout_seconds: int = 5, memory: str = "128m", cpus: str = "0.5", max_processes: int = 64):
        self._image = image
        self._timeout_seconds = timeout_seconds
        self._memory = memory
        self._cpus = cpus
        self._max_processes = max_processes

    def run(self, solution: str, tests: str) -> SandboxResult:
        container_name = f"codexia-run-{uuid.uuid4().hex[:12]}"
        command = [
            "docker", "run", "--rm", "-i",
            "--name", container_name,
            "--network", "none",  # no network at all
            "--read-only",  # the image cannot be modified
            "--tmpfs", "/work:uid=10001,gid=10001,size=16m",  # small in-memory scratch folder
            "--memory", self._memory,
            "--memory-swap", self._memory,
            "--cpus", self._cpus,
            "--pids-limit", str(self._max_processes),
            "--cap-drop", "ALL",
            "--security-opt", "no-new-privileges",
            self._image,
        ]
        job = json.dumps({"solution": solution, "tests": tests, "timeout_seconds": self._timeout_seconds})

        try:
            process = subprocess.run(
                command,
                input=job,
                capture_output=True,
                text=True,
                timeout=self._timeout_seconds + CONTAINER_OVERHEAD_SECONDS,
            )
        except subprocess.TimeoutExpired:
            subprocess.run(["docker", "rm", "-f", container_name], capture_output=True)
            return SandboxResult(status="timeout")
        except OSError as error:
            raise SandboxError(f"cannot start the sandbox: {error}") from error

        if process.returncode == OUT_OF_MEMORY_EXIT_CODE:
            return SandboxResult(status="error", output="The code used more memory than allowed.")
        if process.returncode != 0:
            raise SandboxError(f"sandbox exited with code {process.returncode}: {process.stderr.strip()[:500]}")
        return self._parse(process.stdout)

    @staticmethod
    def _parse(stdout: str) -> SandboxResult:
        """The runner prints its JSON result as the last line of its output."""
        lines = stdout.strip().splitlines()
        try:
            data = json.loads(lines[-1])
            return SandboxResult(
                status=data["status"],
                passed=int(data["passed"]),
                failed=int(data["failed"]),
                total=int(data["total"]),
                cases=tuple(CaseOutcome(case["name"], case["outcome"], case["message"]) for case in data["tests"]),
                output=data["output"],
            )
        except (IndexError, KeyError, TypeError, ValueError) as error:
            raise SandboxError(f"unreadable sandbox result: {error}") from error
