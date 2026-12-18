"""The report command line interface."""

import sys

import click

from .app import Application


@click.command(name="report")
@click.pass_context
def main(ctx: click.Context) -> None:
    """Create report of CI activities outcomes.

    It is intended to be executed after the quality aspects have been executed
    on all the indented combinations.
    """
    app = Application(context=ctx.obj)
    st = app()
    sys.exit(st.value)
