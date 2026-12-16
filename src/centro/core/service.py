"""Contract between the media library (core) and its clients (UI, API, extensions).

DRAFT: agree on it together before implementing the real service.
"""

from __future__ import annotations

from typing import Protocol

from centro.core.models import MediaItem, MediaKind, ScanReport, Source


class LibraryService(Protocol):
    # --- Browsing ---------------------------------------------------------------------

    def list_items(self, kind: MediaKind | None = None) -> list[MediaItem]:
        """All items, optionally filtered by kind, sorted by title."""

    def search(self, query: str) -> list[MediaItem]:
        """Items whose title contains `query` (case-insensitive)."""

    def get(self, item_id: str) -> MediaItem | None:
        """One item, or None if it does not exist."""

    def episodes(self, show_title: str) -> list[MediaItem]:
        """Episodes of a series (title match is case-insensitive), sorted by season then episode."""

    # --- Sources and scan -------------------------------------------------------------

    def add_source(self, path: str) -> Source:
        """Register a folder. A path that is already registered returns the existing source."""

    def list_sources(self) -> list[Source]:
        """All registered sources, in the order they were added."""

    def scan(self, source_id: str | None = None) -> ScanReport:
        """Scan one source, or all of them when `source_id` is None.

        Incremental: the report counts only files added, modified or removed since the last scan.
        Raises KeyError if `source_id` is unknown.
        """

    # --- Viewing state ----------------------------------------------------------------

    def set_watched(self, item_id: str, watched: bool) -> None:
        """Mark an item as watched or not."""

    def get_resume_position(self, item_id: str) -> float:
        """Where playback stopped, in seconds (0.0 if never played)."""

    def set_resume_position(self, item_id: str, seconds: float) -> None:
        """Remember where playback stopped."""
