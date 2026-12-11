"""Guess what a media file is from its path"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from pathlib import PurePath

# S01E02 or s01.e02 or S01 E02
_EPISODE_SXXEYY = re.compile(r"[Ss](?P<season>\d{1,2})[ ._-]?[Ee](?P<episode>\d{1,3})")
# 1x02
_EPISODE_NXNN = re.compile(r"(?<!\d)(?P<season>\d{1,2})x(?P<episode>\d{2,3})(?!\d)")
# 2010 or (2010) or [2010]
_YEAR = re.compile(r"(?<!\d)[(\[]?(?P<year>(?:19|20)\d{2})[)\]]?(?!\d)")
# A year at the end of a show name
_YEAR_AT_END = re.compile(r"[(\[]?(?:19|20)\d{2}[)\]]?$")
# Technical words that are never part of a title
# Letters and digits around them are not allowed but _ is so bbb_1080p_ works
_NOISE = re.compile(
    r"(?<![a-z0-9])(\d{3,4}x\d{3,4}|2160p|1080p|720p|480p|\d{2}fps|x264|x265|h264|h265|hevc|"
    r"bluray|web-?dl|webrip|hdtv|multi|vostfr|french|truefrench)(?![a-z0-9])",
    re.IGNORECASE,
)
# Season folders like Season 1 or Saison 2
_SEASON_FOLDER = re.compile(r"^(season|saison)\s*\d+$", re.IGNORECASE)
_SEPARATORS = re.compile(r"[._\s]+")


@dataclass(frozen=True)
class ParsedMovie:
    title: str
    year: int | None = None


@dataclass(frozen=True)
class ParsedEpisode:
    show: str
    season: int
    episode: int


def parse_filename(path: str | PurePath) -> ParsedMovie | ParsedEpisode:
    """Return a movie or an episode guessed from the file path"""
    path = PurePath(path)
    name = path.stem

    for pattern in (_EPISODE_SXXEYY, _EPISODE_NXNN):
        match = pattern.search(name)
        if match:
            show = _clean(_cut_noise(name[: match.start()]))
            # Remove a year after the show name like Pioneer One 2010 S01E01
            show = _clean(_YEAR_AT_END.sub("", show)) or show or _show_from_folders(path)
            return ParsedEpisode(show, int(match["season"]), int(match["episode"]))

    name = _cut_noise(name)
    # Keep the last year so a title like 2001 A Space Odyssey 1968 stays correct
    for match in reversed(list(_YEAR.finditer(name))):
        year = int(match["year"])
        title = _clean(name[: match.start()])
        # A year alone is a title like 1917 and a future year is part of the title
        if title and year <= date.today().year + 1:
            return ParsedMovie(title, year)

    return ParsedMovie(_clean(name))


def _cut_noise(name: str) -> str:
    noise = _NOISE.search(name)
    return name[: noise.start()] if noise else name


def _clean(raw: str) -> str:
    title = _SEPARATORS.sub(" ", raw)
    return title.strip(" -_()[]")


def _show_from_folders(path: PurePath) -> str:
    # Used when the file is only named S01E02 so the show name is in a folder
    for folder in reversed(path.parent.parts):
        if folder and folder != "/" and not _SEASON_FOLDER.match(folder):
            return _clean(folder)
    return ""
