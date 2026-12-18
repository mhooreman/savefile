"""Creation of standalone binary."""

from . import cli

__all__ = [
    "cli",  # needed to use `from . import xxx; xxx.cli.main()``
]
