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
    overview: str | None = None  # summary from TMDB
    poster: str | None = None  # path of the poster or album cover in the local cache
    artist: str | None = None  # tracks only
    album: str | None = None  # tracks only
    track_number: int | None = None  # tracks only
    backdrop: str | None = None  # path of the background image in the local cache
    genres: tuple[str, ...] = ()
    runtime: int | None = None  # minutes
    cast: tuple[str, ...] = ()  # main actors


@dataclass(frozen=True)
class Source:
    """A folder registered in the library."""

    id: str
    path: str


@dataclass(frozen=True)
class ScanReport:
    """What one scan changed: the proof that the scan is incremental."""

    added: int = 0
    modified: int = 0
    removed: int = 0
