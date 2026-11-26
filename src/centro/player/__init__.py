"""Playback (wraps libmpv). Never depends on `ui`, `api` or `extensions`."""

from centro.player.base import PlaybackState, PlaybackStatus, PlayerService

__all__ = ["PlaybackState", "PlaybackStatus", "PlayerService"]
