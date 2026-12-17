#!/usr/bin/env python3

"""Create a self-contained release archive from CI artifacts.

Note: This is AI generated (github copilot) with some manual changes based
      on linting.
"""

import argparse
import hashlib
import html
import json
import pathlib
import tomllib
import xml.etree.ElementTree as ET  # ruff: ignore[suspicious-xml-etree-import]
import zipfile


def sha256(path: pathlib.Path) -> str:
    """Return the SHA-256 digest of a file."""
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def unique_files(root: pathlib.Path) -> list[pathlib.Path]:
    """Find unique regular files under root."""
    seen: set[str] = set()
    unique: list[pathlib.Path] = []
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        digest = sha256(path)
        if digest not in seen:
            seen.add(digest)
            unique.append(path)
    return unique


def project_version() -> str:
    """Read the complete project version."""
    with pathlib.Path("pyproject.toml").open("rb") as stream:
        return str(tomllib.load(stream)["project"]["version"])


def parse_test_results(root: pathlib.Path) -> dict[str, dict[str, int]]:
    """Read pytest JUnit reports into a matrix."""
    reports: dict[str, dict[str, int]] = {}
    for path in root.rglob("test-results.xml"):
        try:
            parsed = ET.parse(path).getroot()  # ruff: ignore[suspicious-xml-element-tree-usage]
        except (ET.ParseError, OSError):
            continue
        suites = (
            [parsed]
            if parsed.tag == "testsuite"
            else list(parsed.findall(".//testsuite"))
        )
        totals = {"tests": 0, "failures": 0, "errors": 0, "skipped": 0}
        for suite in suites:
            for name in totals:
                totals[name] += int(suite.attrib.get(name, 0))
        key = path.parent.name
        reports[key] = totals
    return reports


def parse_coverage(root: pathlib.Path) -> dict[str, str]:
    """Read coverage XML reports into a matrix."""
    reports: dict[str, str] = {}
    for path in root.rglob("coverage.xml"):
        try:
            parsed = ET.parse(path).getroot()  # ruff: ignore[suspicious-xml-element-tree-usage]
            line_rate = float(parsed.attrib["line-rate"]) * 100
            reports[path.parent.name] = f"{line_rate:.1f}%"
        except (ET.ParseError, OSError, KeyError, ValueError):
            continue
    return reports


def load_ci_results(root: pathlib.Path) -> list[dict[str, object]]:
    """Load JSON CI result records."""
    results: list[dict[str, object]] = []
    for path in sorted(root.rglob("ci-*.json")):
        try:
            value = json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            continue
        if isinstance(value, dict):
            results.append(value)
    return results


def status_badge(status: object) -> str:
    """Create a styled status label."""
    value = str(status).lower()
    css = "passed" if value == "passed" else "failed"
    return f'<span class="status {css}">{html.escape(value)}</span>'


def ci_report(
    version: str,
    ci_root: pathlib.Path,
) -> str:
    """Build a standalone HTML CI report."""
    results = load_ci_results(ci_root)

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
            status = status_badge(check.get("status", "failed"))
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


def main() -> int:
    """Create the release archive."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--artifacts", type=pathlib.Path, required=True)
    parser.add_argument("--ci-results", type=pathlib.Path, required=True)
    parser.add_argument("--output", type=pathlib.Path, required=True)
    parser.add_argument("--version")
    args = parser.parse_args()

    version = args.version or project_version()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    report = ci_report(version, args.ci_results)

    with zipfile.ZipFile(args.output, "w", zipfile.ZIP_DEFLATED) as archive:
        used_names: set[str] = set()
        for path in unique_files(args.artifacts):
            name = path.name
            if name in used_names:
                stem = path.stem
                suffix = path.suffix
                index = 2
                while f"{stem}-{index}{suffix}" in used_names:
                    index += 1
                name = f"{stem}-{index}{suffix}"
            used_names.add(name)
            archive.write(path, arcname=name)
        archive.writestr("ci_report.html", report)

    print(args.output)  # ruff: ignore[print]
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
