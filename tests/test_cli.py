from click.testing import CliRunner

from savefile import cli


def test_invoke_no_arg() -> None:
    res = CliRunner().invoke(cli.main, [])
    assert res.exit_code == 2  # ruff: ignore[magic-value-comparison]
    expected = (
        "Error: "
        "Invalid value for paths: "
        "At least one path must be provided"
    )
    assert expected in res.output
