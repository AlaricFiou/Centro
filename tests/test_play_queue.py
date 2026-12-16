"""What plays next: the following episodes of a show and the following tracks of an album"""

from __future__ import annotations

import pytest

from centro.core.database import Database
from centro.core.library import SqliteLibraryService
from centro.core.models import MediaItem, MediaKind


def episode(n: int, season: int = 1, show: str = "Caminandes") -> MediaItem:
    return MediaItem(
        f"{show}-{season}-{n}",
        MediaKind.EPISODE,
        f"Épisode {n}",
        f"/s/{show}/S{season}E{n}.mkv",
        show_title=show,
        season=season,
        episode=n,
    )


def track(n: int, album: str | None = "Oddities", folder: str = "/music/a") -> MediaItem:
    return MediaItem(
        f"{album}-{folder}-{n}",
        MediaKind.TRACK,
        f"Song {n}",
        f"{folder}/{n:02}.mp3",
        artist="Kevin MacLeod" if album else None,
        album=album,
        track_number=n,
    )


@pytest.fixture
def library() -> SqliteLibraryService:
    return SqliteLibraryService(Database())


def add(library: SqliteLibraryService, *items: MediaItem) -> None:
    source = library.add_source("/").id
    for item in items:
        library._db.save_media(item, source, size=1, mtime=1.0)


def ids(items: list[MediaItem]) -> list[str]:
    return [i.id for i in items]


def test_next_episodes_follow_season_and_number(library: SqliteLibraryService) -> None:
    add(library, episode(2, season=2), episode(3), episode(1), episode(2), episode(1, show="Other"))
    following = library.following(episode(2).id)
    assert ids(following) == [episode(3).id, episode(2, season=2).id]


def test_last_episode_and_movies_have_nothing_after(library: SqliteLibraryService) -> None:
    movie = MediaItem("m1", MediaKind.MOVIE, "Sintel", "/m/sintel.mkv")
    add(library, episode(1), episode(2), movie)
    assert library.following(episode(2).id) == []
    assert library.following("m1") == []
    assert library.following("unknown") == []


def test_album_tracks_follow_the_track_number(library: SqliteLibraryService) -> None:
    add(library, track(3), track(1), track(2), track(1, album="Jazz Sampler", folder="/music/j"))
    assert ids(library.following(track(1).id)) == [track(2).id, track(3).id]


def test_tracks_without_album_tag_are_grouped_by_folder(library: SqliteLibraryService) -> None:
    add(library, track(1, None), track(2, None), track(1, None, folder="/music/b"))
    assert ids(library.following(track(1, None).id)) == [track(2, None).id]
