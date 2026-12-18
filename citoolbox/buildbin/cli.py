"""The citoolbox command line interface."""

import sys

import click

from .app import Application


@click.command(name="buildbin")
@click.pass_context
def main(ctx: click.Context) -> None:
    """Build standalone binary file."""
    app = Application(context=ctx.obj)
    st = app()
    sys.exit(st.value)
