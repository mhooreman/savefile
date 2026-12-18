"""The quality command line interface."""

import pathlib
import sys

import click

from .app import Application


@click.command(name="quality")
@click.pass_context
@click.option(
    "--output",
    help="Output file for summary. Defaults to stdout.",
    type=click.Path(
        dir_okay=False,
        writable=True,
        readable=True,
        path_type=pathlib.Path,
    )
)
def main(ctx: click.Context, output: pathlib.Path | None) -> None:
    """Run linting, type checking, and unit tests."""
    app = Application(context=ctx.obj, output_path=output)
    st = app()
    sys.exit(st.value)
