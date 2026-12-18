"""Sandbox runner.

Reads a JSON job from standard input:
    {"solution": "<python code>", "tests": "<pytest code>", "timeout_seconds": 5}
runs the tests against the solution and prints a JSON result on standard output.

The code arrives on stdin, so the container needs no mounted folder and no network.
The tests import the code under test with:  from solution import ...
"""

import json
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

WORK_DIR = Path("/work")
REPORT_FILE = WORK_DIR / "report.xml"
DEFAULT_TIMEOUT_SECONDS = 5
MAX_OUTPUT_CHARS = 4000


def read_report() -> list[dict]:
    """Turn the JUnit XML report written by pytest into a list of test outcomes."""
    tests = []
    for case in ET.parse(REPORT_FILE).getroot().iter("testcase"):
        problem = case.find("failure")
        if problem is None:
            problem = case.find("error")
        tests.append(
            {
                "name": case.get("name", ""),
                "outcome": "passed" if problem is None else "failed",
                "message": "" if problem is None else (problem.get("message") or "")[:500],
            }
        )
    return tests


def run(job: dict) -> dict:
    (WORK_DIR / "solution.py").write_text(job["solution"], encoding="utf-8")
    (WORK_DIR / "test_solution.py").write_text(job["tests"], encoding="utf-8")
    timeout = job.get("timeout_seconds", DEFAULT_TIMEOUT_SECONDS)

    try:
        process = subprocess.run(
            [
                sys.executable, "-m", "pytest", "test_solution.py",
                "-q", "-p", "no:cacheprovider", f"--junitxml={REPORT_FILE}",
            ],
            cwd=WORK_DIR,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return {"status": "timeout", "passed": 0, "failed": 0, "total": 0, "tests": [], "output": ""}

    output = (process.stdout + process.stderr)[-MAX_OUTPUT_CHARS:]
    try:
        tests = read_report()
    except (OSError, ET.ParseError):
        tests = []
    if not tests:
        # pytest could not even collect the tests (for example a syntax error).
        return {"status": "error", "passed": 0, "failed": 0, "total": 0, "tests": [], "output": output}

    passed = sum(1 for test in tests if test["outcome"] == "passed")
    return {
        "status": "completed",
        "passed": passed,
        "failed": len(tests) - passed,
        "total": len(tests),
        "tests": tests,
        "output": output,
    }


def main() -> None:
    try:
        job = json.load(sys.stdin)
        result = run(job)
    except (json.JSONDecodeError, KeyError, TypeError) as error:
        result = {"status": "error", "passed": 0, "failed": 0, "total": 0, "tests": [], "output": f"invalid job: {error}"}
    print(json.dumps(result))


if __name__ == "__main__":
    main()
