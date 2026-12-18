"""Context management."""

import dataclasses
import datetime as dt
import functools
import pathlib
import platform
import tomllib
import typing

import loguru


def _logger_factory() -> loguru.Logger:
    return loguru.logger


def _get_mapped_os() -> str:
    initial = platform.system().lower()
    mapping = {
        "darwin": "macos",
    }
    return mapping.get(initial, initial)


def _get_mapped_machine() -> str:
    initial = platform.machine().lower()
    mapping = {
        "amd64": "x86_64",
        "aarch64": "arm64"
    }
    return mapping.get(initial, initial)


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True)
class _Info:
    """Provide information about the package."""

    project_path: pathlib.Path
    project_name: str
    project_version: str
    entrypoint_module: str
    entrypoint_function: str
    python_version: str = dataclasses.field(
        init=False, default_factory=platform.python_version
    )
    os: str = dataclasses.field(
        init=False, default_factory=_get_mapped_os
    )
    machine: str = dataclasses.field(
        init=False, default_factory=_get_mapped_machine
    )

    @property
    def dist_path(self) -> pathlib.Path:
        return self.project_path / "dist"

    @property
    def ci_results_path(self) -> pathlib.Path:
        me = __name__.partition(".")[0]
        ret = self.project_path / f"{me}-data"
        ret.mkdir(parents=True, exist_ok=True)
        return ret

    @property
    def tests_results_xml_path(self) -> pathlib.Path:
        """Location of the tests results."""
        return self.ci_results_path / "test-results.xml"

    @property
    def coverage_results_xml_path(self) -> pathlib.Path:
        return self.ci_results_path / "coverage.xml"

    @property
    def coverage_results_html_path(self) -> pathlib.Path:
        return self.ci_results_path / "htmlcov"

    @property
    def ci_single_report_json_path(self) -> pathlib.Path:
        os = self.os.lower()
        python = self.python_version
        return self.ci_results_path / f"ci-{os}-py{python}.json"

    @property
    def ci_overall_report_html_path(self) -> pathlib.Path:
        return self.ci_results_path / "ci_report.html"

    @property
    def bom_stem(self) -> str:
        return f"{self.project_name}-{self.project_version}-bom"

    @property
    def bom_path(self) -> pathlib.Path:
        return self.ci_results_path / f"{self.bom_stem}.zip"

    @property
    def standalone_binary_path(self) -> pathlib.Path:
        name = "-".join([
            self.project_name,
            self.project_version,
            self.os,
            self.machine,
            "py" + self.python_version
        ])
        if self.os == "windows":
            name += ".exe"
        return self.dist_path / name


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True)
class _InfoFactory:
    """Provide information about the package (callable instances)."""

    @property
    def _project_path(self) -> pathlib.Path:
        return pathlib.Path(__file__).parent.parent

    @functools.cached_property
    def _project_info(self) -> dict[str, typing.Any]:
        with self._project_path.joinpath("pyproject.toml").open("rb") as fh:
            return typing.cast(
                "dict[str, typing.Any]",
                tomllib.load(fh)["project"]
            )

    def _get_project_info_value[T](
        self, which: str,
        value_type: type[T]  # ruff: ignore[unused-method-parameter]
    ) -> T:
        return typing.cast("T", self._project_info[which])

    @property
    def _project_name(self) -> str:
        return self._get_project_info_value("name", str)

    @property
    def _project_version(self) -> str:
        return self._get_project_info_value("version", str)

    @property
    def _module_and_function(self) -> tuple[str, str]:
        script = self._get_project_info_value(
            # Could be multiple, but we expect exactly one
            "scripts",
            dict[str, str]
        )
        if not isinstance(script, dict):
            msg = f"Expecting exactly one entry point, got {script}"
            raise TypeError(msg)
        m, f = script[self._project_name].split(":", 1)
        return m, f

    @property
    def _entrypoint_module(self) -> str:
        return self._module_and_function[0]

    @property
    def _entrypoint_function(self) -> str:
        return self._module_and_function[1]

    @property
    def _package_version(self) -> str:
        return self._get_project_info_value("version", str)

    def __call__(self) -> _Info:
        """Extract the package information and return them."""
        return _Info(
            project_path=self._project_path,
            project_name=self._project_name,
            project_version=self._project_version,
            entrypoint_module=self._entrypoint_module,
            entrypoint_function=self._entrypoint_function,
        )


class _ContextSingletonMeta(type):
    _instance: typing.ClassVar[Context | None] = None

    def __call__(cls) -> Context:
        # Access _instance through the metaclass itself rather than cls,
        # which is an instance of the metaclass, to comply with ClassVar
        # semantics and avoid shadowing the metaclass attribute.
        if _ContextSingletonMeta._instance is None:
            _ContextSingletonMeta._instance = super().__call__()
        return _ContextSingletonMeta._instance


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True)
class Context(metaclass=_ContextSingletonMeta):
    """Provide overall execution context."""

    logger: typing.Final[loguru.Logger] = dataclasses.field(
        default_factory=_logger_factory, init=False
    )
    started_at: typing.Final[dt.datetime] = dataclasses.field(
        default_factory=dt.datetime.now, init=False
    )
    info: typing.Final[_Info] = dataclasses.field(
        default_factory=_InfoFactory(), init=False
    )
