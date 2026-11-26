"""In-memory library with hard-coded data, to build clients before the real one exists."""

from __future__ import annotations

from dataclasses import replace

from centro.core.models import MediaItem, MediaKind

_SAMPLE = [
    MediaItem("m1", MediaKind.MOVIE, "Big Buck Bunny", "/media/Big.Buck.Bunny.2008.mp4", 2008),
    MediaItem("m2", MediaKind.MOVIE, "Sintel", "/media/Sintel.2010.mkv", 2010),
    MediaItem("m3", MediaKind.MOVIE, "Tears of Steel", "/media/Tears.of.Steel.2012.mkv", 2012),
    MediaItem("e1", MediaKind.EPISODE, "Pilot", "/media/Demo.S01E01.mkv", None, "Demo", 1, 1),
    MediaItem("e2", MediaKind.EPISODE, "Second", "/media/Demo.S01E02.mkv", None, "Demo", 1, 2),
    MediaItem("t1", MediaKind.TRACK, "Opening Theme", "/media/music/opening.flac"),
]


class FakeLibraryService:
    def __init__(self) -> None:
        self._items = {item.id: item for item in _SAMPLE}
        self._resume: dict[str, float] = {}

    def list_items(self, kind: MediaKind | None = None) -> list[MediaItem]:
        items = [i for i in self._items.values() if kind is None or i.kind == kind]
        return sorted(items, key=lambda i: i.title.lower())

    def search(self, query: str) -> list[MediaItem]:
        q = query.lower()
        return [i for i in self.list_items() if q in i.title.lower()]

    def get(self, item_id: str) -> MediaItem | None:
        return self._items.get(item_id)

    def set_watched(self, item_id: str, watched: bool) -> None:
        self._items[item_id] = replace(self._items[item_id], watched=watched)

    def get_resume_position(self, item_id: str) -> float:
        return self._resume.get(item_id, 0.0)

    def set_resume_position(self, item_id: str, seconds: float) -> None:
        self._resume[item_id] = seconds
