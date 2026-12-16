"""Composition root: the only module that knows every other one."""

from __future__ import annotations

import argparse
import locale
import os
import sys
import threading
from pathlib import Path
from typing import TYPE_CHECKING

from centro import __version__
from centro.ui.catalog import CatalogData

if TYPE_CHECKING:
    from collections.abc import Callable

    from centro.core.library import SqliteLibraryService
    from centro.core.tmdb import TmdbClient

QML_MAIN = Path(__file__).parent / "ui" / "main.qml"


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="centro", description="Living-room media center")
    parser.add_argument("--version", action="version", version=f"centro {__version__}")
    parser.add_argument("--windowed", action="store_true", help="run in a window (development)")
    parser.add_argument(
        "--smoke-test", action="store_true", help="start the UI, then exit immediately (CI)"
    )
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


def load_env_file(path: Path) -> None:
    """Read KEY=value lines from a .env file. A variable already set is not replaced"""
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip("\"'"))


def start_enrichment(
    library: SqliteLibraryService,
    api_key: str | None,
    make_client: Callable[[str], TmdbClient] | None = None,
) -> threading.Thread | None:
    """Look up new films and shows on TMDB in the background, so the UI opens at once

    Without a key nothing happens. Without network the media are tried again next launch.
    """
    if not api_key:
        return None
    if make_client is None:
        from centro.core.tmdb import TmdbClient

        make_client = TmdbClient

    def run() -> None:
        try:
            report = library.enrich(make_client(api_key))
            print(f"TMDB: {report}", file=sys.stderr)
        except Exception as error:
            # The app must keep working whatever goes wrong with TMDB
            print(f"TMDB: skipped ({error})", file=sys.stderr)

    thread = threading.Thread(target=run, name="tmdb-enrichment", daemon=True)
    thread.start()
    return thread


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    # Qt is imported late so that `--version` stays instant and never needs a display.
    from PySide6.QtCore import QTimer, QUrl
    from PySide6.QtGui import QGuiApplication
    from PySide6.QtQml import QQmlApplicationEngine

    from centro.core.database import default_path
    from centro.player.mpv import MpvPlayer
    from centro.ui.home import HomeData
    from centro.ui.playback import PlaybackController
    from centro.ui.theme import load_theme
    from centro.ui.theme_bridge import register_theme

    app = QGuiApplication(sys.argv[:1])
    locale.setlocale(locale.LC_NUMERIC, "C")
    register_theme(load_theme(), parent=app)

    load_env_file(Path(".env"))
    library = open_library(default_path(), Path(args.media_dir))
    # New titles, summaries and posters show up on the next launch
    start_enrichment(library, os.environ.get("TMDB_API_KEY"))
    home = HomeData(library, parent=app)

    def make_player() -> MpvPlayer:
        return MpvPlayer(fullscreen="no" if args.windowed else "yes")

    playback = PlaybackController(library, make_player, parent=app)

    app.aboutToQuit.connect(playback.shutdown)
    catalog = CatalogData(library, parent=app)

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
