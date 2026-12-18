"""The citoolbox command line interface."""

import click

from . import Context, bom, buildbin, distfiles, quality, report


@click.group(name="citoolbox")
@click.version_option()
@click.pass_context
def main(ctx: click.Context) -> None:
    """Provide the continuous integration helping toolbox."""
    ctx.obj = Context()


main.add_command(buildbin.cli.main)
main.add_command(quality.cli.main)
main.add_command(report.cli.main)
main.add_command(distfiles.cli.main)
main.add_command(bom.cli.main)
