"""The application and related stuffs."""

import dataclasses
import pathlib
import shutil
import tempfile

from .._abc_app import ABCApp, ExitStatus

_EXCLUDE = (".gitignore", )


@dataclasses.dataclass(frozen=True, kw_only=True)
class Application(ABCApp):
    """The BOM creation core."""

    def _add_files(self, tmp_path: pathlib.Path) -> None:
        srcs = list(self.context.info.dist_path.glob("*"))
        srcs.append(self.context.info.ci_overall_report_html_path)
        for src in srcs:
            if src.name in _EXCLUDE:
                continue
            self.context.logger.info(f"Adding {src.name} to BOM")
            src.copy(tmp_path / src.name)

    def _make_archive(self, tmp_path: pathlib.Path) -> None:
        self.context.logger.info("Compressing BOM")
        shutil.make_archive(
            base_name=str(tmp_path),
            format="zip",
            root_dir=tmp_path.parent,
            base_dir=tmp_path.name,
        )
        src = pathlib.Path(f"{tmp_path}.zip")
        dst = self.context.info.dist_path.joinpath(src.name)
        self.context.logger.info(f"Copying BOM to {dst}")
        src.move(dst)

    def __call__(self) -> ExitStatus:
        """Execute the application."""
        with tempfile.TemporaryDirectory() as tmp_parent_dir:
            tmp_path = pathlib.Path(tmp_parent_dir).joinpath(
                self.context.info.bom_stem
            )
            tmp_path.mkdir(exist_ok=True, parents=True)
            self._add_files(tmp_path)
            self._make_archive(tmp_path)
        return ExitStatus.SUCCESS
