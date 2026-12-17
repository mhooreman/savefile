"""CI and release helper script."""

from . import cli

__all__ = [
    "cli",  # needed to use `from . import xxx; xxx.cli.main()``
]
