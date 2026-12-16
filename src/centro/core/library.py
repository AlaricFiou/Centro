"""The real library: implements LibraryService with SQLite and the scanner"""

from __future__ import annotations

from pathlib import Path

from centro.core.database import Database
from centro.core.enrichment import EnrichReport, default_cache_dir, enrich
from centro.core.models import MediaItem, MediaKind, ScanReport, Source
from centro.core.scanner import scan_source
from centro.core.tmdb import TmdbClient


class SqliteLibraryService:
    def __init__(self, db: Database) -> None:
        self._db = db

    def list_items(self, kind: MediaKind | None = None) -> list[MediaItem]:
        return self._db.list_media(kind)

    def get(self, item_id: str) -> MediaItem | None:
        return self._db.get_media(item_id)

    def search(self, query: str) -> list[MediaItem]:
        wanted = query.lower()
        return [
            item
            for item in self._db.list_media()
            if any(
                wanted in (text or "").lower()
                for text in (item.title, item.show_title, item.artist, item.album)
            )
        ]

    def episodes(self, show_title: str) -> list[MediaItem]:
        wanted = show_title.lower()
        found = [
            item
            for item in self._db.list_media(MediaKind.EPISODE)
            if (item.show_title or "").lower() == wanted
        ]
        return sorted(found, key=lambda item: (item.season or 0, item.episode or 0))

    def recently_added(self, limit: int = 20) -> list[MediaItem]:
        return self._db.recently_added(limit)

    def add_source(self, path: str) -> Source:
        return self._db.add_source(path)

    def list_sources(self) -> list[Source]:
        return self._db.list_sources()

    def scan(self, source_id: str | None = None) -> ScanReport:
        """Blocking call: run it outside the UI thread on a large library"""
        if source_id is None:
            sources = self._db.list_sources()
        else:
            source = self._db.get_source(source_id)
            if source is None:
                raise KeyError(source_id)
            sources = [source]

        total = ScanReport()
        for source in sources:
            report = scan_source(self._db, source)
            total = ScanReport(
                added=total.added + report.added,
                modified=total.modified + report.modified,
                removed=total.removed + report.removed,
            )
        return total

    def enrich(
        self, client: TmdbClient | None = None, cache_dir: Path | None = None
    ) -> EnrichReport:
        """Blocking call that uses the network: run it outside the UI thread"""
        return enrich(self._db, client, cache_dir or default_cache_dir())

    def set_watched(self, item_id: str, watched: bool) -> None:
        self._db.set_watched(item_id, watched)

    def get_resume_position(self, item_id: str) -> float:
        return self._db.get_resume_position(item_id)

    def set_resume_position(self, item_id: str, seconds: float) -> None:
        self._db.set_resume_position(item_id, seconds)
