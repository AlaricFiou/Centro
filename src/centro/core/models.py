from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class MediaKind(StrEnum):
    MOVIE = "movie"
    EPISODE = "episode"
    TRACK = "track"


@dataclass(frozen=True)
class MediaItem:
    """One playable item of the library (a movie, an episode or a music track)."""

    id: str
    kind: MediaKind
    title: str
    path: str
    year: int | None = None
    show_title: str | None = None  # episodes only
    season: int | None = None  # episodes only
    episode: int | None = None  # episodes only
    watched: bool = False
