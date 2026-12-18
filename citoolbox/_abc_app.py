"""Abstract base class for applications and related stuffs."""

import abc
import dataclasses
import enum
import typing

if typing.TYPE_CHECKING:
    import datetime as dt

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

    @property
    def logger(self) -> loguru.Logger:
        """Provide the logger."""
        return self.context.logger

    @property
    def started_at(self) -> dt.datetime:
        """When the application has started."""
        return self.context.started_at

    @abc.abstractmethod
    def __call__(self) -> ExitStatus:
        """Execute the application."""
        ...
