"""Reporting of CI activities outcomes."""

from . import cli

__all__ = [
    "cli",  # needed to use `from . import xxx; xxx.cli.main()``
]
