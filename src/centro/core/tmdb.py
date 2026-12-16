"""Search movies and shows on The Movie Database (TMDB)

This product uses the TMDB API but is not endorsed or certified by TMDB.
"""

from __future__ import annotations

import json
import urllib.parse
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass, replace

API = "https://api.themoviedb.org/3"
IMAGES = "https://image.tmdb.org/t/p/w500"
# Backgrounds fill a TV screen, so they are bigger than the posters
BACKDROPS = "https://image.tmdb.org/t/p/w1280"
CAST_SIZE = 5

FetchJson = Callable[[str], dict]


@dataclass(frozen=True)
class TmdbMatch:
    tmdb_id: int
    title: str
    year: int | None
    overview: str
    poster_url: str | None
    backdrop_url: str | None = None
    genres: tuple[str, ...] = ()
    runtime: int | None = None  # minutes, one episode for a show
    cast: tuple[str, ...] = ()


def _fetch_json(url: str) -> dict:
    with urllib.request.urlopen(url, timeout=15) as response:
        return json.load(response)


class TmdbClient:
    def __init__(
        self, api_key: str, language: str = "fr-FR", fetch_json: FetchJson = _fetch_json
    ) -> None:
        self._api_key = api_key
        self._language = language
        self._fetch_json = fetch_json

    def search_movie(self, title: str, year: int | None = None) -> TmdbMatch | None:
        """Best match for a movie, or None. Network errors are raised as OSError"""
        best = None
        if year:
            results = self._search("movie", {"query": title, "year": str(year)})
            best = _pick(results, title, "title", "release_date", year)
        if best is None:
            # A wrong year in the file name must not hide the movie
            results = self._search("movie", {"query": title})
            best = _pick(results, title, "title", "release_date", year, strict=True)
        if best is None:
            return None
        return TmdbMatch(
            tmdb_id=best["id"],
            title=best.get("title") or title,
            year=_year(best.get("release_date")),
            overview=best.get("overview") or "",
            poster_url=_image(best.get("poster_path")),
        )

    def search_show(self, name: str) -> TmdbMatch | None:
        results = self._search("tv", {"query": name})
        best = _pick(results, name, "name", "first_air_date", None, strict=True)
        if best is None:
            return None
        return TmdbMatch(
            tmdb_id=best["id"],
            title=best.get("name") or name,
            year=_year(best.get("first_air_date")),
            overview=best.get("overview") or "",
            poster_url=_image(best.get("poster_path")),
        )

    def with_details(self, match: TmdbMatch, kind: str) -> TmdbMatch:
        """Add background, genres, runtime and main actors. kind is "movie" or "tv" """
        query = {"api_key": self._api_key, "language": self._language}
        query["append_to_response"] = "credits"
        url = f"{API}/{kind}/{match.tmdb_id}?{urllib.parse.urlencode(query)}"
        data = self._fetch_json(url)
        runtime = data.get("runtime")
        if runtime is None and data.get("episode_run_time"):
            runtime = data["episode_run_time"][0]
        actors = (data.get("credits") or {}).get("cast") or []
        return replace(
            match,
            backdrop_url=_image(data.get("backdrop_path"), BACKDROPS),
            genres=tuple(g["name"] for g in data.get("genres") or [] if g.get("name")),
            runtime=runtime or None,
            cast=tuple(a["name"] for a in actors[:CAST_SIZE] if a.get("name")),
        )

    def _search(self, kind: str, params: dict[str, str]) -> list[dict]:
        query = {**params, "api_key": self._api_key, "language": self._language}
        url = f"{API}/search/{kind}?{urllib.parse.urlencode(query)}"
        return self._fetch_json(url).get("results") or []


def _pick(
    results: list[dict],
    title: str,
    title_key: str,
    date_key: str,
    year: int | None,
    strict: bool = False,
) -> dict | None:
    """Choose a result, or None rather than a wrong one

    Without strict, TMDB already filtered on the year so the first result is trusted.
    With strict, only the same title is accepted, and close to the year when there is one.
    """
    if not results:
        return None
    same_title = [r for r in results if _normalize(r.get(title_key, "")) == _normalize(title)]
    if year:
        same_title = [
            r
            for r in same_title
            if (found := _year(r.get(date_key))) is not None and abs(found - year) <= 1
        ]
    if same_title:
        return same_title[0]
    return None if strict else results[0]


def _normalize(text: str) -> str:
    return " ".join("".join(c for c in text.lower() if c.isalnum() or c == " ").split())


def _year(date: str | None) -> int | None:
    # TMDB dates look like 2010-09-27, and can be empty
    return int(date[:4]) if date and date[:4].isdigit() else None


def _image(path: str | None, base: str = IMAGES) -> str | None:
    return f"{base}{path}" if path else None
