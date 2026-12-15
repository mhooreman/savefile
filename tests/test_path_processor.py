import datetime
import os
import pathlib
import secrets

import pytest

from savefile.path_processor import PathProcessor, SourcePathEndsWithDotError

from ._helpers import (
    InputFileSystemEntry,
    InputFileSystemEntryParameters,
    expected_backup_path,
)


@pytest.mark.parametrize(
    "entry",
    [
        pytest.param(
            (
                InputFileSystemEntryParameters(
                    path=pathlib.Path("simple.txt"),
                    data="1234567890",
                ),
            )
        ),
        pytest.param(
            (
                InputFileSystemEntryParameters(
                    path=pathlib.Path("simple.bin"),
                    data=os.urandom(1024)
                ),
            ),
        ),
        pytest.param(
            (
                InputFileSystemEntryParameters(
                    path=pathlib.Path("empty.dat"),
                ),
            ),
        ),
        pytest.param(
            (
                InputFileSystemEntryParameters(
                    path=pathlib.Path("read_not_allowed.dat"),
                    mode=0o000,
                ),
            ),
        ),
        pytest.param(
            (
                InputFileSystemEntryParameters(
                    path=pathlib.Path("simple_dir"),
                    is_dir=True
                ),
            )
        ),
    ],
    indirect=True,
    ids=lambda x: str(x[0].path)
)
def test_simple_entries(
    entry: InputFileSystemEntry,
    subtests: pytest.Subtests
) -> None:
    now = datetime.datetime.now()
    result = PathProcessor(source=entry.path, now=now)()

    with subtests.test(msg="Checking versus potential access denied"):
        if not entry.path.stat().st_mode & 0o0400:
            assert result.status.name == "FAILED"
            return

    with subtests.test(msg="Checking successful execution"):
        assert result.status.name == "OK"

    src = result.source
    dst = result.target

    with subtests.test(msg="Checking target exists"):
        assert dst.exists()

    with subtests.test(msg="Checking both are same type (dir vs file)"):
        assert src.is_dir() == dst.is_dir() == entry.is_dir

    # Same data
    with subtests.test(msg="Checking same content"):
        if dst.is_dir():
            assert {
                p.relative_to(src) for p in src.glob("**/*")
            } == {
                p.relative_to(dst) for p in dst.glob("**/*")
            }
        else:
            assert src.open("rb").read() == dst.open("rb").read()

    with subtests.test(msg="Checking same access mode and modification time"):
        attrs = ["st_mode", "st_mtime_ns"]
        if not entry.is_dir:
            attrs.append("st_size")
        for attr in attrs:
            assert getattr(src.stat(), attr) == getattr(dst.stat(), attr)

    with subtests.test(msg="Checking path of target"):
        assert dst.name == expected_backup_path(src, now).name


@pytest.mark.parametrize(
    "entry",
    [
        pytest.param(
            (
                InputFileSystemEntryParameters(
                    path=pathlib.Path("dir_with_file"),
                    is_dir=True
                ),
                InputFileSystemEntryParameters(
                    path=pathlib.Path("dir_with_file/test.txt"),
                    data="hello, world"
                ),
            )
        ),
    ],
    indirect=True,
    ids=lambda x: str(x[0].path)
)
def test_directory_with_files(
    entry: InputFileSystemEntry,
    subtests: pytest.Subtests,
) -> None:
    now = datetime.datetime.now()
    with subtests.test(msg="Checking correct execution"):
        result = PathProcessor(source=entry.path, now=now)()

    with subtests.test(msg="Checking target directory content"):
        expected = sorted(["test.txt"])
        actual = [
            f.relative_to(result.target).as_posix()
            for f in result.target.glob("**/*")
        ]
        assert expected == actual


@pytest.mark.parametrize(
    "entry",
    [
        pytest.param(
            (
                InputFileSystemEntryParameters(
                    path=pathlib.Path("dir_with_denied_file"),
                    is_dir=True
                ),
                InputFileSystemEntryParameters(
                    path=pathlib.Path("dir_with_denied_file/denied"),
                    mode=0o0000
                ),
                InputFileSystemEntryParameters(
                    path=pathlib.Path("dir_with_denied_file/ok"),
                ),
            )
        ),
    ],
    indirect=True,
    ids=lambda x: str(x[0].path)
)
@pytest.mark.skipif(
    os.name == "nt",
    reason="Unreadable-file behavior depends on POSIX permissions",
)
def test_directory_with_unreadable_file(
    entry: InputFileSystemEntry,
    subtests: pytest.Subtests,

) -> None:
    now = datetime.datetime.now()
    with subtests.test(msg="Checking failed execution"):
        result = PathProcessor(source=entry.path, now=now)()
        assert result.status.name == "FAILED"
    with subtests.test(msg="Checking non existing target"):
        assert not result.target.exists()


@pytest.mark.parametrize(
    "entry",
    [
        pytest.param(
            (
                InputFileSystemEntryParameters(
                    path=pathlib.Path("already_existing_target.txt"),
                ),
            )
        ),
    ],
    indirect=True,
    ids=lambda x: str(x[0].path)
)
def test_already_existing_target(
    entry: InputFileSystemEntry,
    subtests: pytest.Subtests,
) -> None:
    now = datetime.datetime.now()
    processor = PathProcessor(source=entry.path, now=now)
    target = processor.target
    initial_data = secrets.token_bytes(1024)
    with target.open("wb") as fh:
        fh.write(initial_data)
    initial_stats = target.stat()
    result = processor()
    with subtests.test(msg="Checking failed execution"):
        assert result.status.name == "FAILED"
    with subtests.test(msg="Checking previously existing file is kept"):
        assert target.exists()
    with subtests.test(msg="Checking previously existing file not changed"):
        assert target.stat() == initial_stats
        with target.open("rb") as fh:
            assert fh.read() == initial_data


@pytest.mark.parametrize(
    "entry",
    [
        pytest.param(
            (
                InputFileSystemEntryParameters(
                    path=pathlib.Path("a."),
                ),
            )
        ),
    ],
    indirect=True,
    ids=lambda x: str(x[0].path)
)
def test_file_ending_with_dot(
    entry: InputFileSystemEntry,
) -> None:
    now = datetime.datetime.now()
    with pytest.raises(SourcePathEndsWithDotError):
        PathProcessor(source=entry.path, now=now)()
