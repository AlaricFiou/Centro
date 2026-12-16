"""Find the media files of a source and keep the database in sync with them"""

from __future__ import annotations

import os
import uuid
from pathlib import Path

from centro.core.database import Database
from centro.core.models import MediaItem, MediaKind, ScanReport, Source
from centro.core.recognition import ParsedEpisode, parse_filename
from centro.core.tags import read_track

VIDEO_EXTENSIONS = {".mkv", ".mp4", ".avi", ".webm", ".mov", ".m4v", ".ogv"}
AUDIO_EXTENSIONS = {".mp3", ".flac", ".ogg", ".opus", ".m4a", ".wav"}


def scan_source(db: Database, source: Source) -> ScanReport:
    """Only new, modified and deleted files are processed

    A file is removed from the library only when its folder was read without error.
    So an unplugged share, an unreadable folder or a cut during the scan never deletes
    media, and their watched status and resume position are kept.
    """
    root = Path(source.path)
    # A folder that cannot be reached must not empty the library
    if not root.is_dir():
        return ScanReport()

    known = db.files_of_source(source.id)
    files, unreadable = _list_files(root)
    # An unmounted share often leaves its mount point as an empty folder
    if known and not files and not unreadable and _is_empty(root):
        return ScanReport()
    # With nested sources like /a and /a/b, a file belongs to the first source that saw it
    other_sources = db.paths_of_other_sources(source.id)

    seen: set[str] = set()
    added = modified = 0
    for path in files:
        kind = _kind_of(path)
        key = str(path)
        if kind is None or key in other_sources:
            continue
        try:
            stat = _stat(path)
        except OSError:
            # Gone or unreadable in the middle of the scan: keep what we knew
            unreadable.append(path)
            continue
        seen.add(key)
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

    removed = [
        state.media_id
        for path, state in known.items()
        if path not in seen and not _inside_any(Path(path), unreadable)
    ]
    db.delete_media(removed)
    return ScanReport(added=added, modified=modified, removed=len(removed))


def _list_files(root: Path) -> tuple[list[Path], list[Path]]:
    """All files under root, and the folders that could not be read"""
    files: list[Path] = []
    unreadable: list[Path] = []

    def on_error(error: OSError) -> None:
        unreadable.append(Path(error.filename) if error.filename else root)

    for folder, _subfolders, names in os.walk(root, onerror=on_error):
        files.extend(Path(folder) / name for name in names)
    return sorted(files), unreadable


def _stat(path: Path) -> os.stat_result:
    return path.stat()


def _is_empty(folder: Path) -> bool:
    try:
        return not any(folder.iterdir())
    except OSError:
        return True


def _inside_any(path: Path, folders: list[Path]) -> bool:
    return any(path == folder or folder in path.parents for folder in folders)


def _kind_of(path: Path) -> MediaKind | None:
    suffix = path.suffix.lower()
    if suffix in VIDEO_EXTENSIONS:
        return MediaKind.MOVIE
    if suffix in AUDIO_EXTENSIONS:
        return MediaKind.TRACK
    return None


def _recognize(media_id: str, path: Path, kind: MediaKind) -> MediaItem:
    if kind == MediaKind.TRACK:
        track = read_track(path)
        return MediaItem(
            media_id,
            MediaKind.TRACK,
            track.title,
            str(path),
            track.year,
            artist=track.artist,
            album=track.album,
            track_number=track.number,
        )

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
