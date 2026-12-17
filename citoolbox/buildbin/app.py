"""The application and related stuffs."""

import pathlib
import shlex
import subprocess  # ruff: ignore[suspicious-subprocess-import]
import tempfile

from .._abc_app import ABCApp, ExitStatus


class Application(ABCApp):
    """The buildbin application core."""

    def _get_cmdline(self, entrypoint_path: pathlib.Path) -> list[str]:
        return [
            "uv", "run", "--group", "buildbin", "pyinstaller",
            "--onefile",
            "--clean",
            "--noconfirm",
            "--copy-metadata", self.context.info.project_name,
            "--name", self._binary_name,
            str(entrypoint_path)
        ]

    @property
    def _binary_name(self) -> str:
        return "-".join([
            self.context.info.project_name,
            self.context.info.project_version,
            self.context.info.os,
            self.context.info.machine,
            "py" + self.context.info.python_version
        ])

    @property
    def binary_path(self) -> pathlib.Path:
        """The path of the build binary file."""
        return self.context.info.project_path / "dist" / self._binary_name

    def __call__(self) -> ExitStatus:
        """Execute the application."""
        if self.binary_path.exists():
            self.context.logger.warning(
                f"Dropping previouly existing {self.binary_path}"
            )

        with tempfile.TemporaryDirectory() as tmp:
            entrypoint_path = pathlib.Path(tmp) / "entrypoint.py"
            with entrypoint_path.open("w", encoding="utf-8") as fh:
                module = self.context.info.entrypoint_module
                function = self.context.info.entrypoint_function
                print("import sys", file=fh)
                print(f"import {module} as app", file=fh)
                print(f"sys.exit(app.{function}())", file=fh)
            cmdline = self._get_cmdline(entrypoint_path)
            self.context.logger.debug(f"Running: {shlex.join(cmdline)}")
            try:
                subprocess.run(cmdline, check=True)  # ruff: ignore[subprocess-without-shell-equals-true]
            except subprocess.CalledProcessError as e:
                self.context.logger.critical(f"Execution failed: {e!r}")
                return ExitStatus.TOOL_EXECUTION_FAILED

        if not self.binary_path.exists():
            self.context.logger.critical(
                f"Standalone binary {self.binary_path} not found"
            )
            return ExitStatus.TARGET_MISSING

        self.context.logger.info(
            f"Standalone binary available in {self.binary_path}"
        )
        return ExitStatus.SUCCESS
