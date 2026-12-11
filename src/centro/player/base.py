"""Contract between the playback engine and its clients.

DRAFT: agree on it together before implementing the libmpv player.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol


class PlaybackStatus(StrEnum):
    STOPPED = "stopped"  # nothing loaded
    PLAYING = "playing"
    PAUSED = "paused"
    ENDED = "ended"  # the media reached its end (the UI may start the next episode)
    ERROR = "error"  # playback failed: see `PlaybackState.error`


@dataclass(frozen=True)
class PlaybackState:
    status: PlaybackStatus = PlaybackStatus.STOPPED
    path: str | None = None
    position: float = 0.0  # seconds
    duration: float = 0.0  # seconds
    volume: int = 100  # 0-100
    error: str | None = None  # human-readable reason, set only when status is ERROR


class PlayerService(Protocol):
    @property
    def state(self) -> PlaybackState:
        """Current playback state."""

    def play(self, path: str, start: float = 0.0) -> None:
        """Start playing `path`, `start` seconds in."""

    def pause(self) -> None: ...

    def resume(self) -> None: ...

    def seek(self, delta: float) -> None:
        """Jump by `delta` seconds (negative to go back)."""

    def set_volume(self, volume: int) -> None:
        """Set the volume, clamped to 0-100."""

    def stop(self) -> None:
        """Back to STOPPED, from any status (also clears ENDED and ERROR)."""

    def subscribe(self, callback: Callable[[PlaybackState], None]) -> Callable[[], None]:
        """Call `callback` on every state change. Returns a function that unsubscribes.

        Callbacks may run on a non-UI thread: clients must hop to their own thread.
        """
