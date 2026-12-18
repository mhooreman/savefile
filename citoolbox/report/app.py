"""The application and related stuffs."""

import dataclasses
import functools
import html
import json

from .._abc_app import ABCApp, ExitStatus


@dataclasses.dataclass(frozen=True, kw_only=True)
class Application(ABCApp):
    """The cireport application core."""

    def __call__(self) -> ExitStatus:
        """Execute the application."""
        self.context.logger.info("Building overall CI report content")
        html = self._ci_report_html
        path = self.context.info.ci_overall_report_html_path
        self.context.logger.info(f"Exporting overall CI report to {path}")
        with path.open("w") as fh:
            fh.write(html)
        return ExitStatus.SUCCESS

    @functools.cached_property
    def _ci_results(self) -> list[dict[str, object]]:
        """Provide JSON CI result records."""
        results: list[dict[str, object]] = []
        root = self.context.info.ci_results_path
        for path in sorted(root.rglob("ci-*.json")):
            try:
                value = json.loads(path.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                continue
            if isinstance(value, dict):
                results.append(value)
        return results

    @staticmethod
    def _get_status_badge(status: object) -> str:
        """Create a styled status label."""
        value = str(status).lower()
        css = "passed" if value == "passed" else "failed"
        return f'<span class="status {css}">{html.escape(value)}</span>'

    @property
    def _ci_report_html(self) -> str:
        """Build a standalone HTML CI report."""
        results = self._ci_results
        version = self.context.info.project_version

        rows: list[str] = []
        for result in results:
            platform = html.escape(str(result.get("platform", "Unknown")))
            python = html.escape(str(result.get("python", "Unknown")))
            checks = result.get("checks", [])
            if not isinstance(checks, list):
                checks = []
            check_cells = []
            for check in checks:
                if not isinstance(check, dict):
                    continue
                name = html.escape(str(check.get("name", "Unknown")))  # ruff: ignore[unused-variable]
                status = self._get_status_badge(check.get("status", "failed"))
                output = html.escape(str(check.get("output", "")))
                check_cells.append(
                    f"<td>{status}<details><summary>Output</summary>"
                    f"<pre>{output}</pre></details></td>"
                )
            pytest_check = next(
                (
                    check
                    for check in checks
                    if isinstance(check, dict)
                    and check.get("name") == "pytest"
                ),
                {},
            )
            if (
                isinstance(pytest_check, dict) and
                pytest_check.get("tests") is not None
            ):
                test_text = (
                    f"{pytest_check.get('tests', 0)} total, "
                    f"{pytest_check.get('passed', 0)} passed, "
                    f"{pytest_check.get('failed', 0)} failed, "
                    f"{pytest_check.get('skipped', 0)} skipped"
                )
                coverage = str(pytest_check.get("coverage", "Unavailable"))
            else:
                test_text = "Unavailable"
                coverage = "Unavailable"
            rows.append(
                "<tr>"
                f"<td><strong>{platform}</strong></td>"
                f"<td>{python}</td>"
                f"{''.join(check_cells)}"
                f"<td>{html.escape(test_text)}</td>"
                f"<td>{html.escape(coverage or 'Unavailable')}</td>"
                "</tr>"
            )

        if not rows:
            rows.append(
                '<tr><td colspan="7">No CI result files were found.</td></tr>'
            )

        return f"""<!doctype html>
    <html lang="en">
    <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>savefile {html.escape(version)} CI report</title>
    <style>
        :root {{ color-scheme: light dark; }}
        body {{ max-width: 1100px; margin: 2rem auto; padding: 0 1rem;
                font-family: system-ui, sans-serif; line-height: 1.45; }}
        table {{ border-collapse: collapse; width: 100%; }}
        th, td {{ border: 1px solid #8885; padding: .65rem; text-align: left;
                vertical-align: top; }}
        th {{ background: #8882; }}
        .status {{ border-radius: 999px; padding: .15rem .55rem;
                font-weight: 700; }}
        .passed {{ background: #238636; color: white; }}
        .failed {{ background: #da3633; color: white; }}
        pre {{ max-height: 20rem; overflow: auto; white-space: pre-wrap; }}
    </style>
    </head>
    <body>
    <h1>savefile {html.escape(version)} - CI report</h1>
    <table>
        <thead><tr><th>Platform</th><th>Python</th><th>Ruff</th><th>Mypy</th>
        <th>Pytest</th><th>Tests</th><th>Coverage</th></tr></thead>
        <tbody>{''.join(rows)}</tbody>
    </table>
    </body>
    </html>
    """
