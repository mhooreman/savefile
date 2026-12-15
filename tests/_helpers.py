import dataclasses
import getpass
import pathlib
import tempfile
import typing

import pytest

if typing.TYPE_CHECKING:
    import datetime


@dataclasses.dataclass(frozen=True, kw_only=True)
class InputFileSystemEntryParameters:
    path: pathlib.Path
    mode: int | None = None
    data: str | bytes | None = None
    is_dir: bool = False


@dataclasses.dataclass(frozen=True, kw_only=True)
class InputFileSystemEntry:
    __test__ = False  # So that pytest won't consider this as a test case.

    relative_path: pathlib.Path
    root_path: pathlib.Path
    path: pathlib.Path = dataclasses.field(init=False)
    mod: int | None = None
    data: str | bytes | None = None
    is_dir: bool = False

    def __post_init__(self) -> None:
        # Ensuring that a directory has no data
        if self.is_dir and self.data is not None:
            msg = "Data is not allowed for directories."
            raise ValueError(msg)

        # Checking relative path is relative
        if (
            self.relative_path.is_absolute() or
            ".." in self.relative_path.parts
        ):
            msg = f"Invalid relative path: {self.relative_path}"
            raise ValueError(msg)

        object.__setattr__(self, "path", self.root_path / self.relative_path)

        # Creating the filesystem self
        self._create()

    def _create(self) -> None:
        match self.data:
            case str():
                self.path.write_text(self.data, encoding="utf-8")
            case bytes():
                self.path.write_bytes(self.data)
            case None:
                if self.is_dir:
                    self.path.mkdir(parents=True, exist_ok=True)
                else:
                    self.path.touch()
            case _:
                msg = f"Invalid data type: {type(self.data).__name__}"
                raise TypeError(msg)
        if self.mod is not None:
            self.path.chmod(self.mod)


@pytest.fixture(name="entry")
def input_file_system_structure(
    request: pytest.FixtureRequest
) -> typing.Iterator[InputFileSystemEntry]:
    parameters: typing.Sequence[InputFileSystemEntryParameters] = request.param
    with tempfile.TemporaryDirectory() as root:
        p_root = pathlib.Path(root)
        all_entries = tuple(
            InputFileSystemEntry(
                relative_path=p.path,
                root_path=p_root,
                mod=p.mode,
                is_dir=p.is_dir,
                data=p.data,
            )
            for p in parameters
        )
        first_entry = all_entries[0]
        if not all(
            entry.path.is_relative_to(first_entry.path)
            for entry in all_entries
        ):
            msg = "All entries must belong to the first entry's subtree."
            raise ValueError(msg)
        yield first_entry


def expected_backup_path(
    old_path: pathlib.Path, when: datetime.datetime
) -> pathlib.Path:
    addnl = "-" + "_".join([
        "bak", getpass.getuser(), when.strftime(r"%Y-%m-%d-%H-%M-%S")
    ])
    return old_path.with_stem(old_path.stem + addnl)
