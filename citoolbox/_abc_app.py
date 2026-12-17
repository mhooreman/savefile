"""Abstract base class for applications and related stuffs."""

import abc
import dataclasses
import enum
import functools
import typing

if typing.TYPE_CHECKING:
    import datetime as dt
    import pathlib

    import loguru

    from . import Context


class ExitStatus(enum.IntEnum):
    """Exit codes for the application."""

    SUCCESS = 0
    _ROOM_FOR_OTHERS_DO_NOT_USE = 9
    TOOL_EXECUTION_FAILED = enum.auto()
    TARGET_MISSING = enum.auto()
    CI_CHECKS_FAILED = enum.auto()


@dataclasses.dataclass(kw_only=True, frozen=True)
class ABCApp(metaclass=abc.ABCMeta):
    """Abstract base class for a citoolbox application."""

    context: typing.Final[Context] = dataclasses.field(repr=False)

    @functools.cached_property
    def ci_results_dir(self) -> pathlib.Path:
        ret = self.context.info.project_path / "ci-results"
        ret.mkdir(parents=True, exist_ok=True)
        return ret

    @property
    def test_results_junit_path(self) -> pathlib.Path:
        return self.ci_results_dir / "test-results.xml"

    @property
    def coverage_xml_path(self) -> pathlib.Path:
        return self.ci_results_dir / "coverage.xml"

    @property
    def coverage_html_report_path(self) -> pathlib.Path:
        return self.ci_results_dir / "htmlcov"

    @property
    def logger(self) -> loguru.Logger:
        """Provide the logger."""
        return self.context.logger

    @property
    def started_at(self) -> dt.datetime:
        """When the application has started."""
        return self.context.started_at

    @property
    def ci_report_path(self) -> pathlib.Path:
        os = self.context.info.os.lower()
        python = self.context.info.python_version
        return self.ci_results_dir / (
            f"ci-{os}-py{python}.json"
        )

    @abc.abstractmethod
    def __call__(self) -> ExitStatus:
        """Execute the application."""
        ...
