"""Composition root: the only module that knows every other one."""

from __future__ import annotations

import argparse
import locale
import os
import sys
from pathlib import Path
from typing import TYPE_CHECKING

from centro import __version__
from centro.ui.catalog import CatalogData

if TYPE_CHECKING:
    from centro.core.library import SqliteLibraryService

QML_MAIN = Path(__file__).parent / "ui" / "main.qml"


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="centro", description="Living-room media center")
    parser.add_argument("--version", action="version", version=f"centro {__version__}")
    parser.add_argument("--windowed", action="store_true", help="run in a window (development)")
    parser.add_argument(
        "--smoke-test", action="store_true", help="start the UI, then exit immediately (CI)"
    )
    parser.add_argument("--source", action="append", default=[], help="media folder to add")
    parser.add_argument(
        "--media-dir",
        default=os.environ.get("CENTRO_MEDIA_DIR", "demo-media"),
        help="folder with films, shows and music (default: CENTRO_MEDIA_DIR or demo-media)",
    )
    return parser.parse_args(argv)


def open_library(db_path: Path, media_dir: Path) -> SqliteLibraryService:
    """Open the saved library and scan the media folder for new or removed files"""
    from centro.core.database import Database
    from centro.core.library import SqliteLibraryService

    library = SqliteLibraryService(Database(db_path))
    library.add_source(str(media_dir.expanduser().resolve()))
    library.scan()
    return library


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    # Qt is imported late so that `--version` stays instant and never needs a display.
    import threading

    from PySide6.QtCore import QObject, QTimer, QUrl, Signal
    from PySide6.QtGui import QGuiApplication
    from PySide6.QtQml import QQmlApplicationEngine

    from centro.core.database import Database, default_path
    from centro.core.library import SqliteLibraryService
    from centro.core.database import default_path
    from centro.player.mpv import MpvPlayer
    from centro.ui.home import HomeData
    from centro.ui.playback import PlaybackController
    from centro.ui.theme import load_theme
    from centro.ui.theme_bridge import register_theme

    class ScanDone(QObject):
        done = Signal()

    app = QGuiApplication(sys.argv[:1])
    locale.setlocale(locale.LC_NUMERIC, "C")
    register_theme(load_theme(), parent=app)

    # ? Chargement de la librairie
    library = SqliteLibraryService(Database(default_path()))
    for folder in args.source:
        path = Path(folder).expanduser().resolve()
        if path.is_dir():
            library.add_source(str(path))
        else:
            print(f"Dossier introuvable : {path}", file=sys.stderr)
    library = open_library(default_path(), Path(args.media_dir))
    home = HomeData(library, parent=app)

    def make_player() -> MpvPlayer:
        return MpvPlayer(fullscreen="no" if args.windowed else "yes", force_window="yes")

    playback = PlaybackController(library, make_player, parent=app)

    app.aboutToQuit.connect(playback.shutdown)
    catalog = CatalogData(library, parent=app)

    # ? Scanner
    scan_done = ScanDone(app)
    scan_done.done.connect(home.refresh)
    scan_done.done.connect(catalog.refresh)

    def scan() -> None:
        try:
            library.scan()
        finally:
            scan_done.done.emit()

    threading.Thread(target=scan, daemon=True).start()

    engine = QQmlApplicationEngine()
    engine.rootContext().setContextProperty("home", home)
    engine.rootContext().setContextProperty("catalog", catalog)
    engine.rootContext().setContextProperty("windowed", args.windowed)
    engine.rootContext().setContextProperty("playback", playback)

    qml_errors: list[str] = []
    engine.warnings.connect(lambda warnings: qml_errors.extend(w.toString() for w in warnings))

    engine.load(QUrl.fromLocalFile(str(QML_MAIN)))
    if not engine.rootObjects():
        return 1
    if args.smoke_test:
        QTimer.singleShot(0, app.quit)
        code = app.exec()
        for message in qml_errors:
            print(message, file=sys.stderr)
        return 1 if qml_errors else code
    return app.exec()
