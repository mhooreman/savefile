#!/usr/bin/env python3

"""Run the CI checks and record a machine-readable report.

Note: This is AI generated (github copilot) with some manual changes based
      on linting.
"""

import argparse
import json
import pathlib
import subprocess  # ruff: ignore[suspicious-subprocess-import]
import sys
import xml.etree.ElementTree as ET  # ruff: ignore[suspicious-xml-etree-import]


def run_check(name: str, command: list[str]) -> dict[str, object]:
    """Run one check and return its status and output."""
    result = subprocess.run(  # ruff: ignore[subprocess-without-shell-equals-true]
        command,
        check=False,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    return {
        "name": name,
        "status": "passed" if result.returncode == 0 else "failed",
        "exit_code": result.returncode,
        "output": result.stdout,
    }


def pytest_summary() -> dict[str, object]:
    """Summarize the pytest JUnit and coverage reports."""
    summary: dict[str, object] = {
        "tests": 0,
        "passed": 0,
        "failed": 0,
        "skipped": 0,
        "coverage": "Unavailable",
    }
    junit = pathlib.Path("ci-results/test-results.xml")
    try:  # ruff: ignore[too-many-statements-in-try-clause]
        root = ET.parse(junit).getroot()  # ruff: ignore[suspicious-xml-element-tree-usage]
        suites = (
            [root]
            if root.tag == "testsuite"
            else list(root.findall(".//testsuite"))
        )
        tests = failures = errors = skipped = 0
        for suite in suites:
            tests += int(suite.attrib.get("tests", 0))
            failures += int(suite.attrib.get("failures", 0))
            errors += int(suite.attrib.get("errors", 0))
            skipped += int(suite.attrib.get("skipped", 0))
        summary.update(
            {
                "tests": tests,
                "passed": tests - failures - errors - skipped,
                "failed": failures + errors,
                "skipped": skipped,
            }
        )
    except (ET.ParseError, OSError, ValueError):
        pass

    coverage = pathlib.Path("ci-results/coverage.xml")
    try:
        root = ET.parse(coverage).getroot()  # ruff: ignore[suspicious-xml-element-tree-usage]
        summary["coverage"] = f'{float(root.attrib["line-rate"]) * 100:.1f}%'
    except (ET.ParseError, OSError, KeyError, ValueError):
        pass
    return summary


def main() -> int:
    """Run all checks and write one result file."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--platform", required=True)
    parser.add_argument("--python", required=True)
    args = parser.parse_args()

    output_dir = pathlib.Path("ci-results")
    output_dir.mkdir(parents=True, exist_ok=True)

    checks = [
        run_check("ruff", ["uv", "run", "--locked", "ruff", "check", "."]),
        run_check("mypy", ["uv", "run", "--locked", "mypy"]),
        run_check(
            "pytest",
            [
                "uv",
                "run",
                "--locked",
                "pytest",
                "--junitxml=ci-results/test-results.xml",
                "--cov-report=xml:ci-results/coverage.xml",
                "--cov-report=html:ci-results/htmlcov",
            ],
        ),
    ]
    pytest_check = next(
        check for check in checks if check["name"] == "pytest"
    )
    pytest_check.update(pytest_summary())

    result = {
        "platform": args.platform,
        "python": args.python,
        "checks": checks,
    }
    report_name = (
        f"ci-{args.platform.lower()}-py{args.python}.json"
    )
    (output_dir / report_name).write_text(
        json.dumps(result, indent=2),
        encoding="utf-8",
    )

    failed = [
        str(check["name"])
        for check in checks
        if check["status"] == "failed"
    ]
    if failed:
        print(f"CI checks failed: {', '.join(failed)}", file=sys.stderr)  # ruff: ignore[print]
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
