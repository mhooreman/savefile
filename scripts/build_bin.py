#!/usr/bin/env python3

"""Helper to create distributable binary."""

import pathlib
import platform
import subprocess  # ruff: ignore[suspicious-subprocess-import]
import tempfile
import tomllib


def main() -> None:
    """Create the distributable binary."""
    project = tomllib.loads(
        pathlib.Path("pyproject.toml").read_text(encoding="utf-8")
    )["project"]

    name = project["name"]
    module, function = project["scripts"][name].split(":", 1)

    version = project["version"]

    system = platform.system().lower()
    system = {"darwin": "macos"}.get(system, system)

    machine = platform.machine().lower()
    machine = {
        "amd64": "x86_64",
        "aarch64": "arm64",
    }.get(machine, machine)

    python_version = platform.python_version()
    binary_name = f"{name}-{version}-{system}-{machine}-py{python_version}"

    with tempfile.TemporaryDirectory() as tmp:
        entrypoint = pathlib.Path(tmp) / "entrypoint.py"
        with entrypoint.open("w", encoding="utf-8") as fh:
            print("import sys", file=fh)
            print(f"import {module} as app", file=fh)
            print(f"sys.exit(app.{function}())", file=fh)
        cmdline = [
            "uv", "run", "--group", "binbuild", "pyinstaller",
            "--onefile",
            "--clean",
            "--noconfirm",
            "--copy-metadata", name,
            "--name", binary_name,
            str(entrypoint)
        ]
        subprocess.run(cmdline, check=True)  # ruff: ignore[subprocess-without-shell-equals-true]


if __name__ == "__main__":
    main()
