"""The distfiles command line interface."""

import sys

import click

from .app import Application


@click.command(name="distfiles")
@click.pass_context
def main(ctx: click.Context) -> None:
    """Creation of bundle of distribution files, incl. reporting.

    It is intended to be executed when all the build and quality activities,
    including the reporting, have been executed on the various systems
    combinations.
    """
    app = Application(context=ctx.obj)
    st = app()
    sys.exit(st.value)
