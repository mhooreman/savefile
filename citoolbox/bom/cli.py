"""The bill of material command line interface."""

import sys

import click

from .app import Application


@click.command(name="bom")
@click.pass_context
def main(ctx: click.Context) -> None:
    """Create ZIP archive of bill of material elements.

    The content of this archive has, for example, to be attached to the
    git hub release, as artifacts.
    """
    app = Application(context=ctx.obj)
    st = app()
    sys.exit(st.value)
