"""Composition root: the only module that knows every other one."""

from __future__ import annotations

import argparse
import locale
import os
import sys
import threading
from collections.abc import Iterable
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
    parser.add_argument("--source", action="append", default=[], help="other media folder to add")
    parser.add_argument(
        "--media-dir",
        default=os.environ.get("CENTRO_MEDIA_DIR", "demo-media"),
        help="folder with films, shows and music (default: CENTRO_MEDIA_DIR or demo-media)",
    )
    return parser.parse_args(argv)


def open_library(
    db_path: Path, media_dir: Path, sources: Iterable[str] = (), scan: bool = True
) -> SqliteLibraryService:
    """Open the saved library and add the media folders

    With scan=False the caller scans later, for example in the background.
    """
    from centro.core.database import Database
    from centro.core.library import SqliteLibraryService

    library = SqliteLibraryService(Database(db_path))
    library.add_source(str(media_dir.expanduser().resolve()))
    for folder in sources:
        path = Path(folder).expanduser().resolve()
        if path.is_dir():
            library.add_source(str(path))
        else:
            print(f"Folder not found: {path}", file=sys.stderr)
    if scan:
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


def run_enrichment(
    library: SqliteLibraryService,
    api_key: str | None,
    make_client: Callable[[str], TmdbClient] | None = None,
) -> None:
    """Add TMDB details and album covers. Blocking, so call it outside the UI thread

    Without a key only the album covers are done. Without network TMDB is tried next launch.
    """
    if make_client is None:
        from centro.core.tmdb import TmdbClient

        make_client = TmdbClient
    try:
        report = library.enrich(make_client(api_key) if api_key else None)
        print(f"Enrichment: {report}", file=sys.stderr)
    except Exception as error:
        # The app must keep working whatever goes wrong with TMDB
        print(f"Enrichment: skipped ({error})", file=sys.stderr)


def start_enrichment(
    library: SqliteLibraryService,
    api_key: str | None,
    make_client: Callable[[str], TmdbClient] | None = None,
) -> threading.Thread:
    """run_enrichment in a background thread, so the UI opens at once"""
    thread = threading.Thread(
        target=run_enrichment, args=(library, api_key, make_client), daemon=True
    )
    thread.start()
    return thread


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    # Qt is imported late so that `--version` stays instant and never needs a display.
    from PySide6.QtCore import QObject, QTimer, QUrl, Signal
    from PySide6.QtGui import QGuiApplication
    from PySide6.QtQml import QQmlApplicationEngine

    from centro.core.database import default_path
    from centro.player.mpv import MpvPlayer
    from centro.ui.home import HomeData
    from centro.ui.playback import PlaybackController
    from centro.ui.theme import load_theme
    from centro.ui.theme_bridge import register_theme

    class LibraryChanged(QObject):
        # Emitted from the background thread, Qt delivers it in the UI thread
        changed = Signal()

    app = QGuiApplication(sys.argv[:1])
    locale.setlocale(locale.LC_NUMERIC, "C")
    register_theme(load_theme(), parent=app)

    load_env_file(Path(".env"))
    # Load the saved library now, the scan runs in the background below
    library = open_library(default_path(), Path(args.media_dir), args.source, scan=False)
    home = HomeData(library, parent=app)

    def make_player() -> MpvPlayer:
        return MpvPlayer(
            fullscreen="no" if args.windowed else "yes",
            force_window="yes",
            on_request=playback.request,
        )

    playback = PlaybackController(library, make_player, parent=app)

    app.aboutToQuit.connect(playback.shutdown)
    catalog = CatalogData(library, parent=app)

    library_changed = LibraryChanged(app)
    library_changed.changed.connect(home.refresh)
    library_changed.changed.connect(catalog.refresh)

    def update_library() -> None:
        # Scan first so new files show up quickly, then add the TMDB details
        try:
            library.scan()
        finally:
            library_changed.changed.emit()
        run_enrichment(library, os.environ.get("TMDB_API_KEY"))
        library_changed.changed.emit()

    threading.Thread(target=update_library, name="library-update", daemon=True).start()

    from centro.remote.server import create_app, new_pin, start_server
    from centro.ui.pairing_info import PairingInfo
    from centro.ui.remote_bridge import RemoteBridge

    REMOTE_PORT = 8765
    pin = new_pin()
    pairing = PairingInfo(pin, REMOTE_PORT, parent=app)
    if not args.smoke_test:
        start_server(create_app(pin, RemoteBridge(playback, parent=app)), REMOTE_PORT)

    engine = QQmlApplicationEngine()
    engine.rootContext().setContextProperty("home", home)
    engine.rootContext().setContextProperty("catalog", catalog)
    engine.rootContext().setContextProperty("windowed", args.windowed)
    engine.rootContext().setContextProperty("playback", playback)
    engine.rootContext().setContextProperty("pairing", pairing)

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
