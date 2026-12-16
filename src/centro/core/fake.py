"""In-memory library with hard-coded data, to build clients before the real one exists."""

from __future__ import annotations

from dataclasses import replace

from centro.core.models import MediaItem, MediaKind, ScanReport, Source

# Deliberately not in season/episode order, to check that `episodes()` sorts.
_SAMPLE = [
    MediaItem("m1", MediaKind.MOVIE, "Babagirl", "/media/Babagirl.2008.mp4", 2008),
    MediaItem("m2", MediaKind.MOVIE, "Bababoy", "/media/Bababoy.2010.mkv", 2010),
    MediaItem(
        "m3",
        MediaKind.MOVIE,
        "The revenge of Bababoy",
        "/media/The.Revenge.of.Bababoy.2012.mkv",
        2012,
    ),
    MediaItem("e4", MediaKind.EPISODE, "Bababoy 2", "/media/Demo.S02E01.mkv", None, "Demo", 2, 1),
    MediaItem(
        "e3", MediaKind.EPISODE, "Bababoy Prequel", "/media/Demo.S01E10.mkv", None, "Demo", 1, 10
    ),
    MediaItem(
        "e2", MediaKind.EPISODE, "Sons of Bababoy", "/media/Demo.S01E02.mkv", None, "Demo", 1, 2
    ),
    MediaItem(
        "e1", MediaKind.EPISODE, "Bababoy vs Babagirl", "/media/Demo.S01E01.mkv", None, "Demo", 1, 1
    ),
    MediaItem("t1", MediaKind.TRACK, "Bababoy OST", "/media/music/opening.flac"),
]


class FakeLibraryService:
    def __init__(self) -> None:
        self._items = {item.id: item for item in _SAMPLE}
        self._resume: dict[str, float] = {}
        self._sources: list[Source] = []
        self._scanned: set[str] = set()

    def list_items(self, kind: MediaKind | None = None) -> list[MediaItem]:
        items = [i for i in self._items.values() if kind is None or i.kind == kind]
        return sorted(items, key=lambda i: i.title.lower())

    def search(self, query: str) -> list[MediaItem]:
        q = query.lower()
        return [i for i in self.list_items() if q in i.title.lower()]

    def get(self, item_id: str) -> MediaItem | None:
        return self._items.get(item_id)

    def episodes(self, show_title: str) -> list[MediaItem]:
        wanted = show_title.lower()
        found = [
            i
            for i in self._items.values()
            if i.kind == MediaKind.EPISODE and (i.show_title or "").lower() == wanted
        ]
        return sorted(found, key=lambda i: (i.season or 0, i.episode or 0))

    def add_source(self, path: str) -> Source:
        for source in self._sources:
            if source.path == path:
                return source
        source = Source(id=f"s{len(self._sources) + 1}", path=path)
        self._sources.append(source)
        return source

    def list_sources(self) -> list[Source]:
        return list(self._sources)

    def scan(self, source_id: str | None = None) -> ScanReport:
        """First scan of a source reports every sample item as added, later scans report nothing."""
        if source_id is None:
            targets = list(self._sources)
        else:
            targets = [s for s in self._sources if s.id == source_id]
            if not targets:
                raise KeyError(source_id)
        added = 0
        for source in targets:
            if source.id not in self._scanned:
                self._scanned.add(source.id)
                added += len(self._items)
        return ScanReport(added=added)

    def set_watched(self, item_id: str, watched: bool) -> None:
        self._items[item_id] = replace(self._items[item_id], watched=watched)

    def get_resume_position(self, item_id: str) -> float:
        return self._resume.get(item_id, 0.0)

    def set_resume_position(self, item_id: str, seconds: float) -> None:
        self._resume[item_id] = seconds

    def recently_added(self, limit: int = 20) -> list[MediaItem]:
        return list(self._items.values())[:limit]
