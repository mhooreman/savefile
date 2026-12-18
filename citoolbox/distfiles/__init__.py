"""Creation of archive of distribution files."""

from . import cli

__all__ = [
    "cli",  # needed to use `from . import xxx; xxx.cli.main()``
]
