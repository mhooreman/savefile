"""Provide the core features."""

import dataclasses
import datetime as dt
import enum
import functools
import getpass
import io
import shutil
import typing

from . import logger

if typing.TYPE_CHECKING:
    import pathlib

_ME: typing.Final[str] = getpass.getuser()


@enum.unique
class _PathProcessorStatus(enum.IntEnum):
    OK = enum.auto()
    FAILED = enum.auto()


class _PathProcessorResponse(typing.NamedTuple):
    source: pathlib.Path
    target: pathlib.Path
    status: _PathProcessorStatus
    error: Exception | None = None


class TargetAlreadyExistsError(FileExistsError):
    """The target path already exists."""


@dataclasses.dataclass(frozen=True)
class _PathProcessor:
    """Processor for one single path.

    It provides callable instances; calling it starts the processing.
    """

    source: pathlib.Path
    now: dt.datetime = dataclasses.field(
        default_factory=dt.datetime.now
    )

    def __call__(self) -> _PathProcessorResponse:
        """Execute the instance: proceed to the copy."""  # ruff: ignore[docstring-missing-exception]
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

        try:
            if target_already_exists_before:
                msg = f"{self.target} already exists"
                # FileExistsError is a OSError, hence won't be raised
                raise TargetAlreadyExistsError(msg)
            self._copy()
            status = _PathProcessorStatus.OK
        except (OSError, RecursionError) as e:
            # TargetAlreadyExistsError inherits of FileExistsError, which
            # inherits of OSError, so not needed here. Anyway, that specific
            # kind of error makes the logging and reporting more understandable
            status = _PathProcessorStatus.FAILED
            error = e
            logger.error("Cannot copy {}: {!r}", self.source, e)
            _drop_target_if_existing()
        return _PathProcessorResponse(
            source=self.source, target=self.target, status=status, error=error
        )

    @property
    def _backup_label(self) -> str:
        tstmp = self.now.strftime("%Y-%m-%d-%H-%M-%S")
        return f"bak_{_ME}_{tstmp}"

    @property
    def _target_name(self) -> str:
        return f"{self.source.stem}-{self._backup_label}{self.source.suffix}"

    @property
    def target(self) -> pathlib.Path:
        """The target path (path to copy to)."""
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


@dataclasses.dataclass(frozen=True)
class SaveFile:
    """The application core."""

    paths: tuple[pathlib.Path, ...]

    @functools.cached_property
    def _responses(self) -> tuple[_PathProcessorResponse, ...]:
        return tuple(_PathProcessor(p)() for p in self.paths)

    @property
    def _has_errors(self) -> bool:
        return any(
            r.status != _PathProcessorStatus.OK for r in self._responses
        )

    @property
    def report(self) -> str:
        """Provide a text report.

        Side effect: performs the copies if not yet done.
        """
        sio = io.StringIO()
        print("Copy report", file=sio)
        print("-----------", file=sio)
        print(file=sio)
        n_ok = 0
        n_ko = 0
        for response in self._responses:
            if response.status == _PathProcessorStatus.OK:
                ccl = "OK"
                n_ok += 1
            else:
                ccl = f"Error: {response.error!r}"
                n_ko += 1
            print(
                f"- {response.source} -> {response.target}: {ccl}",
                file=sio
            )
        n_total = n_ok + n_ko
        print(file=sio)
        print(
            f"{n_total} paths processed: {n_ok} successful, {n_ko} failed",
            file=sio
        )
        return sio.getvalue().strip()

    @property
    def all_successful(self) -> bool:
        """True if all the copies are successful.

        Side effect: performs the copies if not yet done.
        """
        return not self._has_errors
