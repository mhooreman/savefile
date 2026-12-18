"""The application and related stuffs."""

import dataclasses

from .._abc_app import ABCApp, ExitStatus


@dataclasses.dataclass(frozen=True, kw_only=True)
class Application(ABCApp):
    """The distfiles application core."""

    def __call__(self) -> ExitStatus:
        """Execute the application."""
        return ExitStatus.SUCCESS
