"""Read the title, artist and album written inside music files (ID3, Vorbis, MP4 tags)"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import mutagen
from mutagen.easyid3 import EasyID3

# "01 Title", "01 - Title" or "01. Title" at the start of a file name
_TRACK_PREFIX = re.compile(r"^(\d{1,3})\s*[-.]?\s+")


@dataclass(frozen=True)
class TrackInfo:
    title: str
    artist: str | None = None
    album: str | None = None
    number: int | None = None
    year: int | None = None


def read_track(path: Path) -> TrackInfo:
    """Tags first, then the file name like "Artist - Title" when a tag is missing"""
    tags = _read_tags(path)
    guess = _from_name(path.stem)
    return TrackInfo(
        title=_first(tags, "title") or guess.title,
        artist=_first(tags, "artist") or _first(tags, "albumartist") or guess.artist,
        album=_first(tags, "album"),
        number=_number(_first(tags, "tracknumber")) or guess.number,
        year=_number(_first(tags, "date")),
    )


def _read_tags(path: Path) -> dict[str, list[str]]:
    try:
        audio = mutagen.File(path, easy=True)
        if audio is not None and audio.tags is not None:
            return dict(audio.tags)
    except (mutagen.MutagenError, OSError, ValueError):
        pass
    # Some MP3 files have tags but a broken audio part: read the ID3 tags alone
    if path.suffix.lower() == ".mp3":
        try:
            return dict(EasyID3(path))
        except (mutagen.MutagenError, OSError, ValueError):
            pass
    return {}


def _from_name(stem: str) -> TrackInfo:
    name = stem.replace("_", " ").strip()
    number = None
    if match := _TRACK_PREFIX.match(name):
        number = int(match.group(1))
        name = name[match.end() :]
    if " - " in name:
        artist, title = name.split(" - ", 1)
        return TrackInfo(title.strip(), artist.strip() or None, number=number)
    return TrackInfo(name, number=number)


def _first(tags: dict[str, list[str]], key: str) -> str | None:
    values = tags.get(key) or []
    value = str(values[0]).strip() if values else ""
    return value or None


def _number(text: str | None) -> int | None:
    # Tags look like "3", "3/12" or "2009-05-01"
    match = re.match(r"\d+", text or "")
    return int(match.group()) if match else None
