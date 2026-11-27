"""Deterministic in-memory player, to build clients before libmpv is wired in."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace

from centro.player.base import PlaybackState, PlaybackStatus

FAKE_DURATION = 5400.0


class FakePlayer:
    def __init__(self) -> None:
        self._state = PlaybackState()
        self._subscribers: list[Callable[[PlaybackState], None]] = []

    @property
    def state(self) -> PlaybackState:
        return self._state

    def _update(self, **changes) -> None:
        self._state = replace(self._state, **changes)
        for callback in list(self._subscribers):
            callback(self._state)

    def play(self, path: str, start: float = 0.0) -> None:
        self._update(
            status=PlaybackStatus.PLAYING,
            path=path,
            position=start,
            duration=FAKE_DURATION,
            error=None,
        )

    def pause(self) -> None:
        if self._state.status == PlaybackStatus.PLAYING:
            self._update(status=PlaybackStatus.PAUSED)

    def resume(self) -> None:
        if self._state.status == PlaybackStatus.PAUSED:
            self._update(status=PlaybackStatus.PLAYING)

    def seek(self, delta: float) -> None:
        if self._state.status in (PlaybackStatus.PLAYING, PlaybackStatus.PAUSED):
            position = min(max(self._state.position + delta, 0.0), self._state.duration)
            self._update(position=position)

    def set_volume(self, volume: int) -> None:
        self._update(volume=min(max(volume, 0), 100))

    def stop(self) -> None:
        self._update(
            status=PlaybackStatus.STOPPED, path=None, position=0.0, duration=0.0, error=None
        )

    # Fake-only helpers (not part of PlayerService): let clients simulate these events.

    def finish(self) -> None:
        """Simulate the media reaching its end."""
        self._update(status=PlaybackStatus.ENDED, position=self._state.duration)

    def fail(self, message: str) -> None:
        """Simulate a playback error."""
        self._update(status=PlaybackStatus.ERROR, error=message)

    def subscribe(self, callback: Callable[[PlaybackState], None]) -> Callable[[], None]:
        self._subscribers.append(callback)
        return lambda: self._subscribers.remove(callback)
