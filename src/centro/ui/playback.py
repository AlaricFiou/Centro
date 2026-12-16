"""Bridges the player service and the library to QML: play, resume, state."""

from __future__ import annotations

from collections.abc import Callable
from contextlib import suppress
from typing import Protocol

from PySide6.QtCore import Property, QObject, Signal, Slot

from centro.core.models import MediaItem
from centro.player.base import PlaybackState, PlaybackStatus, PlayerService

_SAVE_EVERY = 5.0  # seconds of playback between two saves of the resume position
_MIN_RESUME = 5.0  # below this, there is nothing worth resuming


class PlaybackLibrary(Protocol):
    def get(self, item_id: str) -> MediaItem | None: ...
    def get_resume_position(self, item_id: str) -> float: ...
    def set_resume_position(self, item_id: str, seconds: float) -> None: ...
    def set_watched(self, item_id: str, watched: bool) -> None: ...


class PlaybackController(QObject):
    stateChanged = Signal()
    _received = Signal(object)  # player callbacks may come from mpv's thread

    def __init__(
        self,
        library: PlaybackLibrary,
        player_factory: Callable[[], PlayerService],
        parent: QObject | None = None,
    ) -> None:
        super().__init__(parent)
        self._library = library
        self._factory = player_factory
        self._player: PlayerService | None = None
        self._unsubscribe: Callable[[], None] | None = None
        self._state = PlaybackState()
        self._item: MediaItem | None = None
        self._last_saved = 0.0
        self._error = ""
        self._received.connect(self._apply)

    @Property(str, notify=stateChanged)
    def status(self) -> str:
        return str(self._state.status)

    @Property(str, notify=stateChanged)
    def error(self) -> str:
        return self._error

    @Slot(str)
    def play(self, item_id: str) -> None:
        item = self._library.get(item_id)
        if item is None:
            return
        self._set_error("")
        self._item = item
        start = self._library.get_resume_position(item_id)
        self._last_saved = start
        for _ in range(2):
            player = self._ensure_player()
            if player is None:
                return
            try:
                player.play(item.path, start)
                return
            except Exception:
                # A libmpv closed from its own window cannot play again: replace it once.
                self._drop_player()
        self._set_error("Lecture impossible.")

    @Slot()
    def togglePause(self) -> None:
        if self._player is None:
            return
        if self._state.status == PlaybackStatus.PLAYING:
            self._player.pause()
        elif self._state.status == PlaybackStatus.PAUSED:
            self._player.resume()

    @Slot(float)
    def seek(self, delta: float) -> None:
        if self._player is not None:
            self._player.seek(delta)

    @Slot()
    def stop(self) -> None:
        self._save_position()  # before stop(): the player resets its position to 0
        if self._player is not None:
            self._player.stop()

    @Slot(str, result=float)
    def resumePosition(self, item_id: str) -> float:
        return self._library.get_resume_position(item_id)

    @Slot()
    def shutdown(self) -> None:
        self._save_position()
        self._drop_player()

    @Slot(object)
    def _apply(self, state: PlaybackState) -> None:
        previous = (self._state.status, self._error)
        self._state = state
        if state.status == PlaybackStatus.STOPPED:
            self._drop_player()
        if state.status == PlaybackStatus.ERROR:
            self._error = state.error or "Lecture impossible."
        elif state.status != PlaybackStatus.STOPPED or self._error.startswith("Impossible"):
            self._error = ""

        item = self._item
        if item is not None:
            if state.status == PlaybackStatus.ENDED:
                self._library.set_resume_position(item.id, 0.0)
                self._library.set_watched(item.id, True)
                self._last_saved = 0.0
            elif state.status == PlaybackStatus.PAUSED or (
                state.status == PlaybackStatus.PLAYING
                and state.position - self._last_saved >= _SAVE_EVERY
            ):
                self._save_position()

        # Only status and error are exposed: position updates must not wake up QML.
        if (self._state.status, self._error) != previous:
            self.stateChanged.emit()

        if state.status == PlaybackStatus.ENDED and self._player is not None:
            self._player.stop()  # closes the mpv window: back to the interface

    def _save_position(self) -> None:
        if self._item is None or self._state.status not in (
            PlaybackStatus.PLAYING,
            PlaybackStatus.PAUSED,
        ):
            return
        if self._state.position < _MIN_RESUME:
            return
        self._library.set_resume_position(self._item.id, self._state.position)
        self._last_saved = self._state.position

    def _ensure_player(self) -> PlayerService | None:
        if self._player is None:
            try:
                self._player = self._factory()
            except (ImportError, OSError):
                self._set_error("Lecture impossible : libmpv est introuvable (paquet libmpv2).")
                return None
            self._unsubscribe = self._player.subscribe(self._received.emit)
        return self._player

    def _drop_player(self) -> None:
        if self._unsubscribe is not None:
            with suppress(ValueError):
                self._unsubscribe()
        close = getattr(self._player, "close", None)
        if close is not None:
            with suppress(Exception):
                close()
        self._player = None
        self._unsubscribe = None

    def _set_error(self, message: str) -> None:
        if message != self._error:
            self._error = message
            self.stateChanged.emit()
