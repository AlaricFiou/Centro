"""Music tags: real ID3 tags are written in small fake MP3 files, no audio needed"""

from __future__ import annotations

import sqlite3
from pathlib import Path

from mutagen.id3 import ID3, TALB, TDRC, TIT2, TPE1, TRCK

from centro.core.database import Database
from centro.core.library import SqliteLibraryService
from centro.core.models import MediaKind
from centro.core.tags import TrackInfo, read_track


def tagged_mp3(path: Path, **frames: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"\x00" * 64)
    tags = ID3()
    kinds = {"title": TIT2, "artist": TPE1, "album": TALB, "number": TRCK, "year": TDRC}
    for name, text in frames.items():
        tags.add(kinds[name](encoding=3, text=text))
    tags.save(path)
    return path


def test_tags_give_title_artist_album_number_and_year(tmp_path: Path) -> None:
    song = tagged_mp3(
        tmp_path / "whatever.mp3",
        title="Acid Trumpet",
        artist="Kevin MacLeod",
        album="Oddities",
        number="3/12",
        year="2009",
    )
    assert read_track(song) == TrackInfo("Acid Trumpet", "Kevin MacLeod", "Oddities", 3, 2009)


def test_without_tags_the_file_name_is_split(tmp_path: Path) -> None:
    song = tmp_path / "Kevin MacLeod - Acid Trumpet.mp3"
    song.write_bytes(b"not really audio")
    assert read_track(song) == TrackInfo("Acid Trumpet", "Kevin MacLeod")


def test_a_track_number_at_the_start_of_the_name_is_removed(tmp_path: Path) -> None:
    song = tmp_path / "03 - Night_Walk.ogg"
    song.write_bytes(b"")
    assert read_track(song) == TrackInfo("Night Walk", number=3)


def test_a_missing_tag_is_taken_from_the_name(tmp_path: Path) -> None:
    song = tagged_mp3(tmp_path / "Kevin MacLeod - Corncob.mp3", album="Oddities")
    assert read_track(song) == TrackInfo("Corncob", "Kevin MacLeod", "Oddities")


def test_the_scan_saves_the_tags_and_search_finds_artists(tmp_path: Path) -> None:
    tagged_mp3(tmp_path / "music" / "a.mp3", title="Corncob", artist="Kevin MacLeod")
    library = SqliteLibraryService(Database())
    library.add_source(str(tmp_path / "music"))
    library.scan()
    [track] = library.list_items(MediaKind.TRACK)
    assert (track.title, track.artist) == ("Corncob", "Kevin MacLeod")
    assert library.search("macleod") == [track]


def test_tracks_of_an_old_database_are_read_again_and_keep_their_data(tmp_path: Path) -> None:
    music = tmp_path / "music"
    song = tagged_mp3(music / "Kevin MacLeod - Corncob.mp3", album="Oddities")
    db_path = tmp_path / "centro.db"
    library = SqliteLibraryService(Database(db_path))
    library.add_source(str(music))
    library.scan()
    track = library.list_items()[0]
    library.set_resume_position(track.id, 30.0)

    # Go back to version 2: no album column filled, like before this change
    conn = sqlite3.connect(db_path)
    conn.execute("UPDATE media SET album = NULL, mtime = ?", (song.stat().st_mtime,))
    conn.execute("PRAGMA user_version = 2")
    conn.commit()
    conn.close()
    # Columns added by version 3 and later
    for column in (
        "artist",
        "album",
        "track_number",
        "backdrop",
        "genres",
        "runtime",
        "cast_names",
    ):
        _drop_column(db_path, column)

    again = SqliteLibraryService(Database(db_path))
    assert again.scan().modified == 1
    same = again.get(track.id)
    assert same.album == "Oddities"
    assert again.get_resume_position(track.id) == 30.0


def _drop_column(db_path: Path, column: str) -> None:
    conn = sqlite3.connect(db_path)
    conn.execute(f"ALTER TABLE media DROP COLUMN {column}")
    conn.commit()
    conn.close()
