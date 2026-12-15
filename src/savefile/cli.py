"""Provide the command line interface."""

import enum
import pathlib
import typing

import click

from .core import SaveFile


class ExitCode(enum.IntEnum):
    """The application exit status code."""

    SUCCESS = 0
    USAGE_ERROR = click.exceptions.UsageError.exit_code  # From click
    PROCESSING_FAILURE = enum.auto()


def _ensure_path_not_ending_with_dot(
    ctx: click.Context,  # ruff: ignore[unused-function-parameter]
    param: click.Parameter,  # ruff: ignore[unused-function-parameter]
    value: tuple[pathlib.Path, ...]
) -> tuple[pathlib.Path, ...]:
    """Paths ending with dot are making confusion for suffix.

    We don't support them.
    """
    def gen() -> typing.Iterator[pathlib.Path]:
        for path in value:
            if path.name == "." or not path.name:
                msg = "Path cannot be ."
                raise click.BadParameter(msg)
            elif path.name[-1] == ".":  # Will crash if ".", so separated
                msg = "Path cannot end with a ."
                raise click.BadParameter(msg)
            yield path
    return tuple(gen())


@click.command(name="savefile")
@click.version_option()
@click.argument(
    "paths", nargs=-1,
    type=click.Path(  # type: ignore[type-var]
        # We don't resolve paths as we don't want to follow symlinks
        exists=True, file_okay=True, dir_okay=True, readable=True,
        resolve_path=False, allow_dash=False, path_type=pathlib.Path,
    ),
    callback=_ensure_path_not_ending_with_dot
)
def main(paths: tuple[pathlib.Path, ...]) -> typing.Never:
    """Make a backup copy of the path(s) provided as argument.

    Every path is copied on the same directory, with the user name and
    timestamp between the file stem and suffix.

    If a path is provided multiple times, it will only be processed one time.

    Attention: path ending with . (including . and ..) are not supported.
    """  # ruff: ignore[undocumented-raised-exception]
    if not paths:
        msg = "At least one path must be provided"
        raise click.BadParameter(msg, param_hint="paths")
    # deduplicating, but set breaks the order... so dict.fromkeys
    pruned_paths = tuple(dict.fromkeys(paths))
    sf = SaveFile(pruned_paths)
    click.echo(sf.report)
    raise SystemExit(
        ExitCode.SUCCESS if sf.all_successful else ExitCode.PROCESSING_FAILURE
    )
