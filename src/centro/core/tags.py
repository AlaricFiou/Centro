"""Read the title, artist and album written inside music files (ID3, Vorbis, MP4 tags)"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import mutagen
from mutagen.easyid3 import EasyID3
from mutagen.id3 import ID3

# Image files often left next to the tracks of an album
COVER_NAMES = ("cover", "folder", "front", "album")
COVER_SUFFIXES = (".jpg", ".jpeg", ".png")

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


def read_cover(path: Path) -> bytes | None:
    """Picture stored inside the music file (MP3, FLAC, M4A), or None"""
    try:
        audio = mutagen.File(path)
    except (mutagen.MutagenError, OSError, ValueError):
        audio = None
    for picture in getattr(audio, "pictures", None) or []:
        return picture.data
    tags = getattr(audio, "tags", None)
    if tags is not None and hasattr(tags, "getall"):
        for frame in tags.getall("APIC"):
            return frame.data
    if tags is not None and "covr" in tags:
        return bytes(tags["covr"][0])
    if path.suffix.lower() == ".mp3":
        # Same reason as in _read_tags: the audio part may not be readable
        try:
            for frame in ID3(path).getall("APIC"):
                return frame.data
        except (mutagen.MutagenError, OSError, ValueError):
            pass
    return None


def find_cover_file(folder: Path) -> Path | None:
    """An image like cover.jpg or folder.png next to the tracks"""
    try:
        images = sorted(p for p in folder.iterdir() if p.suffix.lower() in COVER_SUFFIXES)
    except OSError:
        return None
    for image in images:
        if image.stem.lower() in COVER_NAMES:
            return image
    return images[0] if len(images) == 1 else None
