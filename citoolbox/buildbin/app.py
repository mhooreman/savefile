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
            "pyinstaller",
            "--onefile",
            "--clean",
            "--noconfirm",
            "--copy-metadata", self.context.info.project_name,
            "--name", f"{self.context.info.standalone_binary_path!s}",
            str(entrypoint_path)
        ]

    def __call__(self) -> ExitStatus:
        """Execute the application."""
        binpath = self.context.info.standalone_binary_path
        if binpath.exists():
            self.context.logger.warning(
                f"Dropping previouly existing {binpath}"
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

        if not binpath.exists():
            self.context.logger.critical(
                f"Standalone binary {binpath} not found"
            )
            return ExitStatus.TARGET_MISSING

        self.context.logger.info(
            f"Standalone binary available in {binpath}"
        )
        return ExitStatus.SUCCESS
