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

    def album_tracks(self, track: MediaItem) -> list[MediaItem]:
        """Tracks of the same album, in the order of the album"""
        key = _album_key(track)
        found = [t for t in self._db.list_media(MediaKind.TRACK) if _album_key(t) == key]
        return sorted(found, key=lambda t: (t.track_number or 0, t.title.lower(), t.path))

    def following(self, item_id: str) -> list[MediaItem]:
        """What plays after this item: the next episodes of the show or the next album tracks"""
        item = self._db.get_media(item_id)
        if item is None or item.kind == MediaKind.MOVIE:
            return []
        if item.kind == MediaKind.EPISODE:
            group = self.episodes(item.show_title) if item.show_title else []
        else:
            group = self.album_tracks(item)
        ids = [i.id for i in group]
        return group[ids.index(item_id) + 1 :] if item_id in ids else []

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


def _album_key(track: MediaItem) -> tuple[str, str]:
    # Without an album tag, the tracks of one folder make one album
    if track.album:
        return ((track.artist or "").lower(), track.album.lower())
    return ("", str(Path(track.path).parent))
