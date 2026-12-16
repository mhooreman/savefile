import getpass
import pathlib
import re
import tempfile
import typing

import pytest
from click.testing import CliRunner

from savefile import cli


@pytest.fixture
def temp_dir() -> typing.Iterator[pathlib.Path]:
    # Not using tmp_path_factory fixture as we don't want them to be kept
    with tempfile.TemporaryDirectory() as tmp:
        yield (pathlib.Path(tmp))


def test_invoke_no_arg() -> None:
    res = CliRunner().invoke(cli.main, [])
    assert res.exit_code == cli.ExitCode.USAGE_ERROR
    expected = (
        "Error: "
        "Invalid value for paths: "
        "At least one path must be provided"
    )
    assert expected in res.output


@pytest.mark.parametrize(
    "elt", [
        "a.",
        "toto/a.",
    ],
)
def test_forbidden_name(
    elt: str,
    temp_dir: pathlib.Path,
) -> None:
    p = temp_dir.joinpath(elt)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.touch()
    res = CliRunner().invoke(cli.main, [str(p)])
    assert res.exit_code == cli.ExitCode.USAGE_ERROR
    expected = "Path cannot end with a ."
    assert expected in res.output


_BACKUP_FILE_REXP: typing.Final[re.Pattern[str]] = re.compile(
    "^(?P<stem_no_bak>.*)(-bak_" +
    getpass.getuser() +
    r"_\d{4}(?:-\d{2}){5})"
)


@pytest.mark.parametrize(
    "args", [
        ("a.txt", ),
        ("a.txt", "b.txt"),
        ("a", ".a"),
        ("toto./a", )  # parent ends with a dot, which is accepted
    ],
    ids=str
)
def test_with_empty_files(
        args: tuple[str, ...],
        temp_dir: pathlib.Path,
        subtests: pytest.Subtests
) -> None:
    # This is a very limited test which checks for successful execution
    # of the command line and ensure that the file exists as expected.
    # Detailed tests on files properties are delegated to test_path_processor.

    def pathlbl(p: pathlib.Path) -> str:
        return str(p.relative_to(temp_dir))

    def gen_stem_mapping(
        elts: typing.Iterable[pathlib.Path]
    ) -> typing.Iterator[tuple[str, pathlib.Path]]:
        for elt in elts:
            with subtests.test(msg="Checking target stem", elt=pathlbl(elt)):
                match = _BACKUP_FILE_REXP.match(elt.stem)
                assert match is not None
                yield match.group("stem_no_bak"), elt

    sources = [temp_dir / arg for arg in args]
    for src in sources:
        src.parent.mkdir(exist_ok=True, parents=True)
        src.touch()

    before_paths = set(temp_dir.glob("**/*"))

    with subtests.test(msg="Check successful execution"):
        res = CliRunner().invoke(cli.main, [str(src) for src in sources])
        assert res.exit_code == cli.ExitCode.SUCCESS

    with subtests.test(msg="Check targets present"):
        new_paths = set(temp_dir.glob("**/*")) - before_paths
        assert len(new_paths) == len(sources)

    stem_mapping = dict(gen_stem_mapping(new_paths))

    for src in sources:
        with subtests.test(
            msg="Checking target corresponds to source", src=pathlbl(src)
        ):
            assert src.stem in stem_mapping
        if src.stem not in stem_mapping:
            continue
        dst = stem_mapping[src.stem]
        with subtests.test(
            msg="Check target suffix", src=pathlbl(src)
        ):
            assert dst.suffix == src.suffix
        with subtests.test(
            msg="Check target in same directory than source",
            src=pathlbl(src)
        ):
            assert dst.parent.samefile(src.parent)


@pytest.mark.parametrize(
    "args",
    [
        ("a.txt", "a.txt"),
        ("a.txt", "b.txt", "a.txt", "b.txt"),
    ],
    ids=str,
)
def test_with_duplicate_arguments(
    args: tuple[str, ...],
    temp_dir: pathlib.Path,
    subtests: pytest.Subtests,
) -> None:
    sources = [temp_dir / arg for arg in args]
    for src in dict.fromkeys(sources):
        src.touch()
    before_paths = set(temp_dir.glob("*"))
    unique_sources = dict.fromkeys(sources)
    expected_count = len(unique_sources)

    with subtests.test(msg="Check successful execution"):
        res = CliRunner().invoke(
            cli.main,
            [str(src) for src in sources],
        )
        assert res.exit_code == cli.ExitCode.SUCCESS

    with subtests.test(msg="Check only unique targets exist"):
        new_paths = set(temp_dir.glob("*")) - before_paths
        assert len(new_paths) == expected_count

    with subtests.test(msg="Check report counts unique paths"):
        expected = (
            f"{expected_count} paths processed: "
            f"{expected_count} successful, 0 failed"
        )
        assert expected in res.output
