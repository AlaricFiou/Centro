"""Playback engine backed by libmpv (python-mpv). Implements `PlayerService`."""

from __future__ import annotations

import threading
from collections.abc import Callable
from dataclasses import replace
from typing import Any

from centro.player.base import PlaybackState, PlaybackStatus

# Value of mpv.MpvEventEndFile.ERROR, copied so tests do not need libmpv.
_END_FILE_ERROR = 4


def _create_mpv(**options: Any) -> Any:
    # Imported here: python-mpv loads libmpv on import, which fails on machines without it (CI).
    import mpv

    return mpv.MPV(**options)


class MpvPlayer:
    def __init__(self, mpv_factory: Callable[..., Any] = _create_mpv, **mpv_options: Any) -> None:
        options = {
            "keep_open": "yes",  # stay on the last frame at the end, so we can report ENDED
            "input_default_bindings": True,
            "input_vo_keyboard": True,
        }
        options.update(mpv_options)
        self._mpv = mpv_factory(**options)
        self._state = PlaybackState()
        self._subscribers: list[Callable[[PlaybackState], None]] = []
        self._lock = threading.Lock()
        self._alive = True  # False once mpv has shut down (e.g. "q" pressed in its window)
        self._closed = False

        self._mpv.observe_property("time-pos", self._on_position)
        self._mpv.observe_property("duration", self._on_duration)
        self._mpv.observe_property("pause", self._on_pause)
        self._mpv.observe_property("eof-reached", self._on_eof)
        self._mpv.event_callback("end-file")(self._on_end_file)
        self._mpv.event_callback("shutdown")(self._on_shutdown)

    # --- PlayerService ----------------------------------------------------------------

    @property
    def state(self) -> PlaybackState:
        return self._state

    def play(self, path: str, start: float = 0.0) -> None:
        self._update(
            status=PlaybackStatus.PLAYING, path=path, position=start, duration=0.0, error=None
        )
        self._mpv.pause = False
        self._mpv.loadfile(path, start=str(start))

    def pause(self) -> None:
        if self._state.status == PlaybackStatus.PLAYING:
            self._mpv.pause = True
            self._update(status=PlaybackStatus.PAUSED)

    def resume(self) -> None:
        if self._state.status == PlaybackStatus.PAUSED:
            self._mpv.pause = False
            self._update(status=PlaybackStatus.PLAYING)

    def seek(self, delta: float) -> None:
        if self._state.status in (PlaybackStatus.PLAYING, PlaybackStatus.PAUSED):
            self._mpv.seek(delta, reference="relative")

    def set_volume(self, volume: int) -> None:
        volume = min(max(volume, 0), 100)
        self._mpv.volume = volume
        self._update(volume=volume)

    def stop(self) -> None:
        if self._alive:
            self._mpv.stop()
        self._update(
            status=PlaybackStatus.STOPPED, path=None, position=0.0, duration=0.0, error=None
        )

    def subscribe(self, callback: Callable[[PlaybackState], None]) -> Callable[[], None]:
        self._subscribers.append(callback)
        return lambda: self._subscribers.remove(callback)

    # --- Not in PlayerService ---------------------------------------------------------

    def close(self) -> None:
        """Release libmpv. The player cannot be used afterwards."""
        if not self._closed:
            self._closed = True
            self._alive = False
            self._mpv.terminate()  # also safe after a shutdown: frees libmpv

    # --- Internals --------------------------------------------------------------------

    def _update(self, **changes: Any) -> None:
        with self._lock:
            self._state = replace(self._state, **changes)
            state = self._state
        for callback in list(self._subscribers):
            callback(state)

    def _is_active(self) -> bool:
        return self._state.status in (PlaybackStatus.PLAYING, PlaybackStatus.PAUSED)

    # The handlers below are called by mpv on its own thread.

    def _on_position(self, _name: str, value: float | None) -> None:
        if value is not None and self._is_active():
            self._update(position=value)

    def _on_duration(self, _name: str, value: float | None) -> None:
        if value is not None and self._is_active():
            self._update(duration=value)

    def _on_pause(self, _name: str, value: bool | None) -> None:
        # mpv also pauses by itself at the end of a file (keep_open): ignore it then.
        if not self._is_active() or value is None:
            return
        status = PlaybackStatus.PAUSED if value else PlaybackStatus.PLAYING
        if status != self._state.status:
            self._update(status=status)

    def _on_eof(self, _name: str, value: bool | None) -> None:
        if value and self._is_active():
            self._update(status=PlaybackStatus.ENDED, position=self._state.duration)

    def _on_end_file(self, event: Any) -> None:
        data = event.data
        if data is not None and data.reason == _END_FILE_ERROR:
            self._update(
                status=PlaybackStatus.ERROR,
                error=f"Impossible de lire ce fichier (erreur mpv {data.error}).",
            )

    def _on_shutdown(self, _event: Any) -> None:
        # mpv was closed from its own window: nothing can be played any more.
        self._alive = False
        self._update(
            status=PlaybackStatus.STOPPED, path=None, position=0.0, duration=0.0, error=None
        )