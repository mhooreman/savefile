import pathlib

from .conftest import DataPathMeta, TDataPathFactory


def test_copy(data_path_factory: TDataPathFactory) -> None:
    paths = data_path_factory((
        DataPathMeta(path=pathlib.Path("a.txt"), data="Hello"),
        DataPathMeta(path=pathlib.Path(".hidden")),
        DataPathMeta(path=pathlib.Path("readonly"), mod=0o444),
        DataPathMeta(path=pathlib.Path("unreadable"), mod=0o000),
        DataPathMeta(path=pathlib.Path("subdir/b.txt"), data="World"),
        DataPathMeta(path=pathlib.Path("empty_dir"), data=None),
    ))
    msg = f"Perform tests using created files: {paths}"
    raise NotImplementedError(msg)  # TODO (#6): Test using files  # ruff: ignore[line-contains-todo]
