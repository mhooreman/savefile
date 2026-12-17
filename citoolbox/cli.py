"""The citoolbox command line interface."""

import click

from . import Context, buildbin


@click.group(name="citoolbox")
@click.version_option()
@click.pass_context
def main(ctx: click.Context) -> None:
    """Provide the continuous integration helping toolbox."""
    ctx.obj = Context()


main.add_command(buildbin.cli.main)
