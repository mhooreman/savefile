"""The quality command line interface."""

import sys

import click

from .app import Application


@click.command(name="quality")
@click.pass_context
def main(ctx: click.Context) -> None:
    """Run linting, type checking, testing and build report."""
    app = Application(context=ctx.obj)
    st = app()
    sys.exit(st.value)
