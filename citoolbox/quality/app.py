"""The application and related stuffs."""

import dataclasses
import io
import json
import shlex
import subprocess  # ruff: ignore[suspicious-subprocess-import]
import sys
import xml.etree.ElementTree as ET  # ruff: ignore[suspicious-xml-etree-import]
from typing import TYPE_CHECKING

import rich.console
import rich.markdown

from .._abc_app import ABCApp, ExitStatus

if TYPE_CHECKING:
    import pathlib


@dataclasses.dataclass(frozen=True, kw_only=True)
class Application(ABCApp):
    """The cireport application core."""

    output_path: pathlib.Path | None

    def __call__(self) -> ExitStatus:
        """Execute the application."""
        st = self._run_all_checks()
        self._show_summary()
        return st

    def _show_summary(self) -> None:
        def _count_test_results() -> tuple[int, int, int, int]:
            tests = failures = errors = skipped = 0
            root = ET.parse(  # ruff: ignore[suspicious-xml-element-tree-usage]
                self.context.info.tests_results_xml_path
            ).getroot()
            suites = (
                [root]
                if root.tag == "testsuite"
                else list(root.findall(".//testsuite"))
            )
            for suite in suites:
                tests += int(suite.attrib.get("tests", 0))
                failures += int(suite.attrib.get("failures", 0))
                errors += int(suite.attrib.get("errors", 0))
                skipped += int(suite.attrib.get("skipped", 0))
            return tests, failures, errors, skipped

        try:
            tests, failures, errors, skipped = _count_test_results()
        except (FileNotFoundError, ET.ParseError):
            tests = failures = errors = skipped = 0

        coverage = "Unavailable"
        try:
            root = ET.parse(  # ruff: ignore[suspicious-xml-element-tree-usage]
                self.context.info.coverage_results_xml_path
            ).getroot()
            coverage = f'{float(root.attrib["line-rate"]) * 100:.1f}%'
        except (FileNotFoundError, ET.ParseError, KeyError, ValueError):
            pass

        passed = tests - failures - errors - skipped

        sio = io.StringIO()
        sio.write("## Test results and coverage\n\n")
        sio.write("| Metric | Result |\n")
        sio.write("|---|---:|\n")
        sio.write(f"| Tests | {tests} |\n")
        sio.write(f"| Passed | {passed} |\n")
        sio.write(f"| Failed | {failures + errors} |\n")
        sio.write(f"| Skipped | {skipped} |\n")
        sio.write(f"| Coverage | {coverage} |\n")

        if self.output_path is not None:
            self.context.logger.info(
                f"Adding unit tests summary to {self.output_path!s}"
            )
            with self.output_path.open("a", encoding="utf-8") as fh:
                fh.write(sio.getvalue())
        else:
            console = rich.console.Console()
            md = rich.markdown.Markdown(sio.getvalue())
            console.print(md)

    def _run_all_checks(self) -> ExitStatus:
        checks = [
            self._run_check(
                "ruff",
                ["ruff", "check"]
            ),
            self._run_check(
                "mypy",
                ["mypy"]
            ),
            self._run_check(
                "pytest",
                [
                    "pytest",
                    f"--junitxml={self.context.info.tests_results_xml_path!s}",
                    (
                        "--cov-report=xml:"
                        f"{self.context.info.coverage_results_xml_path!s}"
                    ),
                    (
                        f"--cov-report=html:"
                        f"{self.context.info.coverage_results_html_path!s}"
                    ),
                ],
            ),
        ]
        pytest_check = next(
            check for check in checks if check["name"] == "pytest"
        )
        pytest_check.update(self._pytest_summary)

        result = {
            "platform": self.context.info.os,
            "python": self.context.info.python_version,
            "checks": checks,
        }
        self.context.info.ci_single_report_json_path.write_text(
            json.dumps(result, indent=2),
            encoding="utf-8",
        )

        failed = [
            str(check["name"])
            for check in checks
            if check["status"] == "failed"
        ]
        if failed:
            self.context.logger.error(
                f"CI checks failed: {', '.join(failed)}", file=sys.stderr
            )
            return ExitStatus.CI_CHECKS_FAILED
        self.context.logger.info("All checks successful")
        return ExitStatus.SUCCESS

    def _run_check(self, name: str, command: list[str]) -> dict[str, object]:
        """Run one check and return its status and output."""
        self.context.logger.info(f"Running {name}")
        self.context.logger.debug(shlex.join(command))
        result = subprocess.run(  # ruff: ignore[subprocess-without-shell-equals-true]
            command,
            cwd=self.context.info.project_path,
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

    @property
    def _pytest_summary(self) -> dict[str, object]:
        """Summarize the pytest JUnit and coverage reports."""
        summary: dict[str, object] = {
            "tests": 0,
            "passed": 0,
            "failed": 0,
            "skipped": 0,
            "coverage": "Unavailable",
        }
        junit = self.context.info.tests_results_xml_path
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

        coverage = self.context.info.coverage_results_xml_path
        try:
            root = ET.parse(coverage).getroot()  # ruff: ignore[suspicious-xml-element-tree-usage]
            summary["coverage"] = (
                f'{float(root.attrib["line-rate"]) * 100:.1f}%'
            )
        except (ET.ParseError, OSError, KeyError, ValueError):
            pass
        return summary
