"""Single path processing."""

import dataclasses
import datetime as dt
import enum
import functools
import getpass
import shutil
import typing

from . import logger

if typing.TYPE_CHECKING:
    import pathlib

_ME: typing.Final[str] = getpass.getuser()


@enum.unique
class PathProcessorStatus(enum.IntEnum):
    """Execution status for a path processor."""

    OK = enum.auto()
    FAILED = enum.auto()


class PathProcessorResponse(typing.NamedTuple):
    """Response of a path processor exectution.

    Note: it includes the execution status.
    """

    source: pathlib.Path
    target: pathlib.Path
    status: PathProcessorStatus
    error: Exception | None = None
    rollback_error: Exception | None = None


class TargetAlreadyExistsError(FileExistsError):
    """The target path already exists."""


class SourcePathEndsWithDotError(NotImplementedError):
    """A source path ends with a dot, which is not supported."""

    def __init__(self, path: pathlib.Path) -> None:
        """Initialize the instance."""
        super().__init__(path)


@dataclasses.dataclass(frozen=True)
class PathProcessor:
    """Processor for one single path.

    It provides callable instances; calling it starts the processing.
    """

    source: pathlib.Path
    now: dt.datetime = dataclasses.field(
        default_factory=dt.datetime.now
    )

    def __post_init__(self) -> None:
        """Post initialization.

        Additional controls on the source path (forbidden to end with .)
        """  # ruff: ignore[undocumented-raised-exception]
        if self.source.name == "." or not self.source.name:
            raise SourcePathEndsWithDotError(self.source)
        if self.source.name[-1] == ".":  # Will crash if ".", so separated
            raise SourcePathEndsWithDotError(self.source)

    def __call__(self) -> PathProcessorResponse:
        """Execute the instance: proceed to the copy."""
        logger.info("Copying {} to {}", self.source, self.target)
        target_already_exists_before = self.target.exists(
            follow_symlinks=False
        )

        def _drop_target_if_existing() -> None:
            if self.target.exists(
                follow_symlinks=False
            ) and (
                not target_already_exists_before
            ):
                msg = f"Incomplete copy {self.target} exists; dropping."
                logger.warning(msg)
                if self.target.is_dir(follow_symlinks=False):
                    shutil.rmtree(self.target)
                else:
                    self.target.unlink()

        error: Exception | None = None
        rollback_error: Exception | None = None

        try:
            self._copy()
            status = PathProcessorStatus.OK
        except (OSError, RecursionError) as e:
            # TargetAlreadyExistsError inherits of FileExistsError, which
            # inherits of OSError, so not needed here. Anyway, that specific
            # kind of error makes the logging and reporting more understandable
            status = PathProcessorStatus.FAILED
            error = e
            logger.error("Cannot copy {}: {!r}", self.source, e)
            try:
                _drop_target_if_existing()
            except (OSError, RecursionError) as e2:
                logger.error(
                    "Dropping of incomplete copy of {} failed: {!r}",
                    self.source, e2
                )
                rollback_error = e2

        return PathProcessorResponse(
            source=self.source, target=self.target, status=status, error=error,
            rollback_error=rollback_error
        )

    @property
    def _backup_label(self) -> str:
        tstmp = self.now.strftime("%Y-%m-%d-%H-%M-%S")
        return f"bak_{_ME}_{tstmp}"

    @property
    def _target_name(self) -> str:
        return f"{self.source.stem}-{self._backup_label}{self.source.suffix}"

    @functools.cached_property
    def target(self) -> pathlib.Path:
        """The target path (path to copy to)."""
        # Attention: it cannot be created while computing because this value
        # is used by the unit tests while testing the behavior when the
        # target already exists...
        return self.source.parent / self._target_name

    def _copy(self) -> None:
        try:
            # path.exists() returns False also in case of system error
            self.target.lstat()
            raise TargetAlreadyExistsError(self.target)
        except FileNotFoundError:
            pass

        self.source.copy(
            self.target,
            follow_symlinks=False, preserve_metadata=True
        )
