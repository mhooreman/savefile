import datetime
import os
import pathlib

import pytest

from savefile.path_processor import PathProcessor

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
    entry: InputFileSystemEntry
) -> None:
    now = datetime.datetime.now()
    result = PathProcessor(source=entry.path, now=now)()

    # Access denied
    if not entry.path.stat().st_mode & 0o0400:
        assert result.status.name == "FAILED"
        return

    # Successful copy
    assert result.status.name == "OK"

    src = result.source
    dst = result.target

    # Same type
    assert dst.exists()
    assert src.is_dir() == dst.is_dir() == entry.is_dir

    # Same data
    if dst.is_dir():
        assert {
            p.relative_to(src) for p in src.glob("**/*")
        } == {
            p.relative_to(dst) for p in dst.glob("**/*")
        }
    else:
        assert src.open("rb").read() == dst.open("rb").read()

    # Same eligible stats
    attrs = ["st_mode", "st_mtime_ns"]
    if not entry.is_dir:
        attrs.append("st_size")
    for attr in attrs:
        assert getattr(src.stat(), attr) == getattr(dst.stat(), attr)

    # Correct path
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
    entry: InputFileSystemEntry
) -> None:
    now = datetime.datetime.now()
    result = PathProcessor(source=entry.path, now=now)()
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
def test_directory_with_unreadable_file(
    entry: InputFileSystemEntry
) -> None:
    now = datetime.datetime.now()
    result = PathProcessor(source=entry.path, now=now)()
    assert result.status.name == "FAILED"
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
    entry: InputFileSystemEntry
) -> None:
    now = datetime.datetime.now()
    processor = PathProcessor(source=entry.path, now=now)
    target = processor.target
    target.touch()
    result = processor()
    assert result.status.name == "FAILED"
    assert result.target.exists()
