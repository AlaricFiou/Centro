"""Composition root: the only module that knows every other one."""

from __future__ import annotations

import argparse
import locale
import sys
from pathlib import Path

from centro import __version__
from centro.ui.catalog import CatalogData

QML_MAIN = Path(__file__).parent / "ui" / "main.qml"


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="centro", description="Living-room media center")
    parser.add_argument("--version", action="version", version=f"centro {__version__}")
    parser.add_argument("--windowed", action="store_true", help="run in a window (development)")
    parser.add_argument(
        "--smoke-test", action="store_true", help="start the UI, then exit immediately (CI)"
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    # Qt is imported late so that `--version` stays instant and never needs a display.
    from PySide6.QtCore import QTimer, QUrl
    from PySide6.QtGui import QGuiApplication
    from PySide6.QtQml import QQmlApplicationEngine

    from centro.core.fake import FakeLibraryService
    from centro.player.mpv import MpvPlayer
    from centro.ui.home import HomeData
    from centro.ui.playback import PlaybackController
    from centro.ui.theme import load_theme
    from centro.ui.theme_bridge import register_theme

    app = QGuiApplication(sys.argv[:1])
    locale.setlocale(locale.LC_NUMERIC, "C")
    register_theme(load_theme(), parent=app)

    library = FakeLibraryService()  #! TEMPORARY replaced by the real service once it exists
    library.set_resume_position("m2", 600.0)  #! TEMPORARY: shows the "resume" row in the demo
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
