"""Add TMDB details to movies and episodes, and covers to music tracks

Movies and episodes get a poster, a background, a summary, genres, runtime and main actors.
Tracks get the picture stored in the file, or the cover image of their folder, with no network.
"""

from __future__ import annotations

import hashlib
import shutil
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from centro.core.database import Database, default_path
from centro.core.models import MediaItem, MediaKind
from centro.core.tags import find_cover_file, read_cover
from centro.core.tmdb import TmdbClient, TmdbMatch

Download = Callable[[str, Path], None]


@dataclass(frozen=True)
class EnrichReport:
    enriched: int = 0
    not_found: int = 0
    failed: int = 0  # network or API error, tried again next time
    covers: int = 0  # tracks that got an album cover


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
    db: Database, client: TmdbClient | None, cache_dir: Path, download: Download | None = None
) -> EnrichReport:
    """Only media never looked up are processed, so it is cheap to run after each scan

    Without a TMDB client (no API key) only the album covers are done.
    """
    download = download or _download
    shows: dict[str, TmdbMatch | None] = {}
    enriched = not_found = failed = covers = 0

    for item in db.media_to_enrich():
        if item.kind == MediaKind.TRACK:
            cover = _cached_cover(Path(item.path), cache_dir)
            db.save_cover(item.id, cover)
            covers += cover is not None
            continue
        if client is None:
            continue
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
        kind = "movie" if is_movie else "show"
        db.save_enrichment(
            item.id,
            match.tmdb_id,
            # An episode keeps its own title and gets the poster of its show
            title=match.title if is_movie else item.title,
            year=match.year if is_movie else item.year,
            overview=match.overview,
            poster=_cached_image(
                match.poster_url, cache_dir / f"{kind}-{match.tmdb_id}.jpg", download
            ),
            backdrop=_cached_image(
                match.backdrop_url, cache_dir / f"{kind}-{match.tmdb_id}-backdrop.jpg", download
            ),
            genres=match.genres,
            runtime=match.runtime,
            cast=match.cast,
        )
        enriched += 1

    return EnrichReport(enriched=enriched, not_found=not_found, failed=failed, covers=covers)


def _find(
    item: MediaItem, client: TmdbClient, shows: dict[str, TmdbMatch | None]
) -> TmdbMatch | None:
    if item.kind == MediaKind.MOVIE:
        match = client.search_movie(item.title, item.year)
        return client.with_details(match, "movie") if match else None
    if not item.show_title:
        return None
    # All the episodes of a show share one search
    key = item.show_title.lower()
    if key not in shows:
        match = client.search_show(item.show_title)
        shows[key] = client.with_details(match, "tv") if match else None
    return shows[key]


def _cached_image(url: str | None, target: Path, download: Download) -> str | None:
    if not url:
        return None
    if not target.exists():
        try:
            download(url, target)
        except OSError:
            # No image is not a reason to lose the summary
            return None
    return str(target)


def _cached_cover(track: Path, cache_dir: Path) -> str | None:
    """Tracks of one album share the same picture, so it is saved once under its hash"""
    data = read_cover(track)
    if data is None:
        image = find_cover_file(track.parent)
        if image is None:
            return None
        try:
            data = image.read_bytes()
        except OSError:
            return None
    suffix = ".png" if data.startswith(b"\x89PNG") else ".jpg"
    target = cache_dir / f"cover-{hashlib.sha1(data).hexdigest()[:16]}{suffix}"
    if not target.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    return str(target)
