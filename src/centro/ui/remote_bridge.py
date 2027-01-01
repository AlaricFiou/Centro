"""Passes the commands of the remote from the server thread to the UI thread"""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import QObject, Signal, Slot

from centro.remote.library_view import browse
from centro.ui.playback import PlaybackController


class RemoteBridge(QObject):
    _requested = Signal(str, object)

    def __init__(
        self, playback: PlaybackController, library: Any, parent: QObject | None = None
    ) -> None:
        super().__init__(parent)
        self._playback = playback
        self._library = library
        self._requested.connect(self._run)

    def state(self) -> dict:
        return self._playback.snapshot()

    def library(self, query: str, kind: str | None) -> list[dict]:
        return browse(self._library.list_items(), query, kind)

    def command(self, name: str, value: float | str | None) -> None:
        self._requested.emit(name, value)

    @Slot(str, object)
    def _run(self, name: str, value: float | str | None) -> None:
        player = self._playback
        if name == "play":
            player.play(value)
        elif name == "seek":
            player.seek(value)
        elif name == "volume":
            player.setVolume(int(value))
        else:
            {
                "toggle": player.togglePause,
                "stop": player.stop,
                "next": player.next,
                "previous": player.previous,
            }[name]()
