"""Entry point: ``subtitle-advanced-tool [files...]``."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import APP_ID, APP_NAME, __version__


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog=APP_ID, description=f"{APP_NAME} {__version__}")
    p.add_argument("files", nargs="*", type=Path, help="MKV or subtitle files to open in the batch page")
    p.add_argument("--version", action="version", version=f"{APP_NAME} {__version__}")
    p.add_argument("--check-deps", action="store_true", help="print dependency status and exit")
    p.add_argument("--lang", choices=("es", "en"), help="force the interface language for this run")
    return p


def check_deps() -> int:
    from .utils.dependencies import check_dependencies

    bad = 0
    for d in check_dependencies():
        mark = "OK     " if d.ok else "MISSING"
        extra = d.path or f"install: {d.arch_package}"
        print(f"[{mark}] {d.name:<9} {extra} {d.version}".rstrip())
        bad += 0 if d.ok else 1
    return 1 if bad else 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.check_deps:
        return check_deps()

    from PySide6.QtGui import QIcon
    from PySide6.QtWidgets import QApplication

    from .core.context import AppContext
    from .localization.translations import translator
    from .ui.main_window import MainWindow
    from .utils.paths import icons_dir

    app = QApplication(sys.argv[:1])
    app.setApplicationName(APP_ID)
    app.setApplicationDisplayName(APP_NAME)
    app.setDesktopFileName(APP_ID)
    app.setWindowIcon(QIcon(str(icons_dir() / "subtitle-advanced-tool.svg")))

    ctx = AppContext()
    if args.lang:
        translator.set_language(args.lang)
    window = MainWindow(ctx)
    window.show()
    if args.files:
        window.pages["batch"].add_paths([f.absolute() for f in args.files])
        window.go("batch")
    code = app.exec()
    ctx.shutdown()
    return code


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
