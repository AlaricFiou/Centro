"""Find the media files of a source and keep the database in sync with them"""

from __future__ import annotations

import uuid
from pathlib import Path

from centro.core.database import Database
from centro.core.models import MediaItem, MediaKind, ScanReport, Source
from centro.core.recognition import ParsedEpisode, parse_filename

VIDEO_EXTENSIONS = {".mkv", ".mp4", ".avi", ".webm", ".mov", ".m4v", ".ogv"}
AUDIO_EXTENSIONS = {".mp3", ".flac", ".ogg", ".opus", ".m4a", ".wav"}


def scan_source(db: Database, source: Source) -> ScanReport:
    """Only new, modified and deleted files are processed"""
    root = Path(source.path)
    # A folder that cannot be reached must not empty the library
    if not root.is_dir():
        return ScanReport()

    known = db.files_of_source(source.id)
    seen: set[str] = set()
    added = modified = 0

    for path in sorted(root.rglob("*")):
        kind = _kind_of(path)
        if kind is None or not path.is_file():
            continue
        key = str(path)
        seen.add(key)
        stat = path.stat()
        before = known.get(key)
        if before and before.size == stat.st_size and before.mtime == stat.st_mtime:
            continue
        # A modified file keeps its id so watched and resume are not lost
        media_id = before.media_id if before else uuid.uuid4().hex
        db.save_media(_recognize(media_id, path, kind), source.id, stat.st_size, stat.st_mtime)
        if before:
            modified += 1
        else:
            added += 1

    removed = [state.media_id for path, state in known.items() if path not in seen]
    db.delete_media(removed)
    return ScanReport(added=added, modified=modified, removed=len(removed))


def _kind_of(path: Path) -> MediaKind | None:
    suffix = path.suffix.lower()
    if suffix in VIDEO_EXTENSIONS:
        return MediaKind.MOVIE
    if suffix in AUDIO_EXTENSIONS:
        return MediaKind.TRACK
    return None


def _recognize(media_id: str, path: Path, kind: MediaKind) -> MediaItem:
    if kind == MediaKind.TRACK:
        # Artist and album will come from the audio tags in a next step
        title = path.stem.replace("_", " ").replace(".", " ").strip()
        return MediaItem(media_id, MediaKind.TRACK, title, str(path))

    parsed = parse_filename(path)
    if isinstance(parsed, ParsedEpisode):
        return MediaItem(
            media_id,
            MediaKind.EPISODE,
            f"Épisode {parsed.episode}",
            str(path),
            show_title=parsed.show or None,
            season=parsed.season,
            episode=parsed.episode,
        )
    return MediaItem(media_id, MediaKind.MOVIE, parsed.title or path.stem, str(path), parsed.year)
