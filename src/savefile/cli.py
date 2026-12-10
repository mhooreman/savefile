"""Provide the command line interface."""

import pathlib
import typing

import click

from .core import SaveFile

_EXIT_SUCCESS: typing.Final[int] = 0
_EXIT_PROCESSING_FAILURE: typing.Final[int] = 10


@click.command(name="savefile")
@click.version_option()
@click.argument(
    "paths", nargs=-1,
    type=click.Path(  # type: ignore[type-var]
        # We don't resolve paths as we don't want to follow symlinks
        exists=True, file_okay=True, dir_okay=True, readable=True,
        resolve_path=False, allow_dash=False, path_type=pathlib.Path
    )
)
def main(paths: tuple[pathlib.Path, ...]) -> typing.Never:
    """Make a backup copy of the path(s) provided as argument.

    Every path is copied on the same directory, with the user name and
    timestamp between the file stem and suffix.

    If a path is provided multiple times, it will only be processed one time.
    """  # ruff: ignore[docstring-missing-exception]
    if not paths:
        msg = "At least one path must be provided"
        raise click.BadParameter(msg, param_hint="paths")
    # deduplicating, but set breaks the order... so dict.fromkeys
    pruned_paths = tuple(dict.fromkeys(paths))
    sf = SaveFile(pruned_paths)
    click.secho(sf.report, fg="blue")
    raise SystemExit(
        _EXIT_SUCCESS if sf.all_successful else _EXIT_PROCESSING_FAILURE
    )
