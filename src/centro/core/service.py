"""Contract between the media library (core) and its clients (UI, API, extensions).

DRAFT: agree on it together before implementing the real service.
"""

from __future__ import annotations

from typing import Protocol

from centro.core.models import MediaItem, MediaKind


class LibraryService(Protocol):
    def list_items(self, kind: MediaKind | None = None) -> list[MediaItem]:
        """All items, optionally filtered by kind, sorted by title."""

    def search(self, query: str) -> list[MediaItem]:
        """Items whose title contains `query` (case-insensitive)."""

    def get(self, item_id: str) -> MediaItem | None:
        """One item, or None if it does not exist."""

    def set_watched(self, item_id: str, watched: bool) -> None:
        """Mark an item as watched or not."""

    def get_resume_position(self, item_id: str) -> float:
        """Where playback stopped, in seconds (0.0 if never played)."""

    def set_resume_position(self, item_id: str, seconds: float) -> None:
        """Remember where playback stopped."""
