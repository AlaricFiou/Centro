"""Add posters and summaries from TMDB to the movies and episodes of the library"""

from __future__ import annotations

import shutil
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from centro.core.database import Database, default_path
from centro.core.models import MediaItem, MediaKind
from centro.core.tmdb import TmdbClient, TmdbMatch

Download = Callable[[str, Path], None]


@dataclass(frozen=True)
class EnrichReport:
    enriched: int = 0
    not_found: int = 0
    failed: int = 0  # network or API error, tried again next time


def default_cache_dir() -> Path:
    """Posters are kept next to the database so the library works offline"""
    return default_path().parent / "posters"


def _download(url: str, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_name(target.name + ".part")
    with urllib.request.urlopen(url, timeout=15) as response, partial.open("wb") as out:
        shutil.copyfileobj(response, out)
    partial.rename(target)


def enrich(
    db: Database, client: TmdbClient, cache_dir: Path, download: Download | None = None
) -> EnrichReport:
    """Only media never looked up are processed, so it is cheap to run after each scan"""
    download = download or _download
    shows: dict[str, TmdbMatch | None] = {}
    enriched = not_found = failed = 0

    for item in db.media_to_enrich():
        try:
            match = _find(item, client, shows)
        except (OSError, ValueError):
            # Offline or TMDB down: the library still works and we try again later
            failed += 1
            continue
        if match is None:
            db.mark_enriched(item.id)
            not_found += 1
            continue

        is_movie = item.kind == MediaKind.MOVIE
        poster = _cached_poster(match, "movie" if is_movie else "show", cache_dir, download)
        db.save_enrichment(
            item.id,
            match.tmdb_id,
            # An episode keeps its own title and gets the poster of its show
            title=match.title if is_movie else item.title,
            year=match.year if is_movie else item.year,
            overview=match.overview,
            poster=poster,
        )
        enriched += 1

    return EnrichReport(enriched=enriched, not_found=not_found, failed=failed)


def _find(
    item: MediaItem, client: TmdbClient, shows: dict[str, TmdbMatch | None]
) -> TmdbMatch | None:
    if item.kind == MediaKind.MOVIE:
        return client.search_movie(item.title, item.year)
    if not item.show_title:
        return None
    # All the episodes of a show share one search
    key = item.show_title.lower()
    if key not in shows:
        shows[key] = client.search_show(item.show_title)
    return shows[key]


def _cached_poster(match: TmdbMatch, kind: str, cache_dir: Path, download: Download) -> str | None:
    if not match.poster_url:
        return None
    target = cache_dir / f"{kind}-{match.tmdb_id}.jpg"
    if not target.exists():
        try:
            download(match.poster_url, target)
        except OSError:
            # No poster is not a reason to lose the summary
            return None
    return str(target)
