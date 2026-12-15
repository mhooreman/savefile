"""Provide the core features."""

import dataclasses
import functools
import io
from typing import TYPE_CHECKING

from .path_processor import (
    PathProcessor,
    PathProcessorResponse,
    PathProcessorStatus,
)

if TYPE_CHECKING:
    import pathlib


@dataclasses.dataclass(frozen=True)
class SaveFile:
    """The application core."""

    paths: tuple[pathlib.Path, ...]

    @functools.cached_property
    def _responses(self) -> tuple[PathProcessorResponse, ...]:
        return tuple(PathProcessor(p)() for p in self.paths)

    @property
    def _has_errors(self) -> bool:
        return any(
            r.status != PathProcessorStatus.OK for r in self._responses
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
            if response.status == PathProcessorStatus.OK:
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
