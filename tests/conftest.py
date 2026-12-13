import dataclasses
import pathlib
import shutil
import typing
from collections.abc import Callable, Iterator

import pytest


@dataclasses.dataclass(frozen=True, kw_only=True)
class DataPathMeta:
    path: pathlib.Path | str
    mod: int | None = None
    data: str | bytes | None = None
    is_dir: bool = False
    _root_path: pathlib.Path | None = dataclasses.field(
        init=False, default=None
    )

    def __post_init__(self) -> None:
        if not isinstance(self.path, pathlib.PurePath):
            object.__setattr__(self, "path", pathlib.Path(self.path))
        if self.is_dir and self.data is not None:
            msg = "Data is not allowed for directories."
            raise ValueError(msg)

    def set_root_path(self, value: pathlib.Path) -> None:
        object.__setattr__(self, "_root_path", value)  # ruff: ignore[unnecessary-dunder-call]

    @property
    def real_path(self) -> pathlib.Path:
        if self._root_path is None:
            msg = "Root path not set yet; use self.set_root_path before"
            raise RuntimeError(msg)
        return self._root_path / self.path


type TDataPathFactory = Callable[
    [tuple[DataPathMeta, ...]], tuple[DataPathMeta, ...]
]


@pytest.fixture
def data_path_factory(
    tmp_path_factory: pytest.TempPathFactory
) -> Iterator[TDataPathFactory]:
    root = tmp_path_factory.mktemp("test_data")

    def create(files: tuple[DataPathMeta, ...]) -> tuple[DataPathMeta, ...]:
        def gen() -> typing.Iterator[DataPathMeta]:
            for entry in files:
                path = root / entry.path
                if entry.is_dir:
                    path.mkdir(parents=True, exist_ok=True)
                else:
                    path.parent.mkdir(parents=True, exist_ok=True)
                    if isinstance(entry.data, str):
                        path.write_text(entry.data, encoding="utf-8")
                    elif isinstance(entry.data, bytes) or (entry.data is None):
                        path.write_bytes(entry.data or b"")
                    else:
                        msg = f"{entry.data} is neither bytes nor str nor None"
                        raise TypeError(msg)
                if entry.mod is not None:
                    path.chmod(entry.mod)
                entry.set_root_path(root)
                yield entry
        return tuple(gen())
    try:
        yield create
    finally:
        shutil.rmtree(root)
