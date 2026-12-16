"""SQLite storage for the sources and the media of the library"""

from __future__ import annotations

import json
import os
import sqlite3
import threading
import time
import uuid
from dataclasses import dataclass
from pathlib import Path

from centro.core.models import MediaItem, MediaKind, Source

# Increase it and add a step in _migrate when the tables change
SCHEMA_VERSION = 4

_SCHEMA = """
CREATE TABLE source (
    id   TEXT PRIMARY KEY,
    path TEXT NOT NULL UNIQUE
);

CREATE TABLE media (
    id         TEXT PRIMARY KEY,
    source_id  TEXT NOT NULL REFERENCES source(id) ON DELETE CASCADE,
    path       TEXT NOT NULL UNIQUE,
    size       INTEGER NOT NULL,
    mtime      REAL NOT NULL,
    kind       TEXT NOT NULL,
    title      TEXT NOT NULL,
    year       INTEGER,
    show_title TEXT,
    season     INTEGER,
    episode    INTEGER,
    watched    INTEGER NOT NULL DEFAULT 0,
    resume     REAL NOT NULL DEFAULT 0,
    added_at   REAL NOT NULL
);

CREATE INDEX media_source ON media(source_id);
CREATE INDEX media_kind ON media(kind);
"""

# Version 2: what the enrichment found on TMDB
_MIGRATION_2 = """
ALTER TABLE media ADD COLUMN tmdb_id INTEGER;
ALTER TABLE media ADD COLUMN overview TEXT;
ALTER TABLE media ADD COLUMN poster TEXT;
ALTER TABLE media ADD COLUMN enriched_at REAL;
"""

# Version 3: music tags. Tracks are read again at the next scan to fill them
_MIGRATION_3 = """
ALTER TABLE media ADD COLUMN artist TEXT;
ALTER TABLE media ADD COLUMN album TEXT;
ALTER TABLE media ADD COLUMN track_number INTEGER;
UPDATE media SET mtime = -1 WHERE kind = 'track';
"""

# Version 4: more TMDB details and album covers. Found media are looked up again to get them
_MIGRATION_4 = """
ALTER TABLE media ADD COLUMN backdrop TEXT;
ALTER TABLE media ADD COLUMN genres TEXT;
ALTER TABLE media ADD COLUMN runtime INTEGER;
ALTER TABLE media ADD COLUMN cast_names TEXT;
UPDATE media SET enriched_at = NULL WHERE tmdb_id IS NOT NULL;
"""


@dataclass(frozen=True)
class FileState:
    """What the scan needs to know about a file it has already seen"""

    media_id: str
    size: int
    mtime: float


def default_path() -> Path:
    """Where the database lives: CENTRO_DATA_DIR or ~/.local/share/centro"""
    folder = os.environ.get("CENTRO_DATA_DIR") or Path.home() / ".local" / "share" / "centro"
    return Path(folder) / "centro.db"


class Database:
    def __init__(self, path: str | Path = ":memory:") -> None:
        if path != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        # The scan runs in its own thread so the connection is shared behind a lock
        self._conn = sqlite3.connect(str(path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA foreign_keys = ON")
        self._lock = threading.Lock()
        self._migrate()

    def close(self) -> None:
        self._conn.close()

    def _migrate(self) -> None:
        # Each step brings an older database one version up, so no data is lost
        steps = {1: _SCHEMA, 2: _MIGRATION_2, 3: _MIGRATION_3, 4: _MIGRATION_4}
        version = self._conn.execute("PRAGMA user_version").fetchone()[0]
        for target in range(version + 1, SCHEMA_VERSION + 1):
            with self._conn:
                self._conn.executescript(steps[target])
                self._conn.execute(f"PRAGMA user_version = {target}")

    def add_source(self, path: str) -> Source:
        """Add a folder. Adding the same folder twice returns the existing source"""
        with self._lock, self._conn:
            row = self._conn.execute("SELECT * FROM source WHERE path = ?", (path,)).fetchone()
            if row:
                return _to_source(row)
            source = Source(id=uuid.uuid4().hex, path=path)
            self._conn.execute("INSERT INTO source VALUES (?, ?)", (source.id, source.path))
            return source

    def get_source(self, source_id: str) -> Source | None:
        with self._lock:
            row = self._conn.execute("SELECT * FROM source WHERE id = ?", (source_id,)).fetchone()
        return _to_source(row) if row else None

    def list_sources(self) -> list[Source]:
        with self._lock:
            rows = self._conn.execute("SELECT * FROM source ORDER BY rowid").fetchall()
        return [_to_source(row) for row in rows]

    def remove_source(self, source_id: str) -> None:
        """Remove a folder and all its media"""
        with self._lock, self._conn:
            self._conn.execute("DELETE FROM source WHERE id = ?", (source_id,))

    def save_media(self, item: MediaItem, source_id: str, size: int, mtime: float) -> None:
        """Add a media or update it if its id already exists"""
        with self._lock, self._conn:
            self._conn.execute(
                """
                INSERT INTO media (id, source_id, path, size, mtime, kind, title, year,
                                   show_title, season, episode, watched, added_at,
                                   artist, album, track_number)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    path = excluded.path, size = excluded.size, mtime = excluded.mtime,
                    kind = excluded.kind, title = excluded.title, year = excluded.year,
                    show_title = excluded.show_title, season = excluded.season,
                    episode = excluded.episode, artist = excluded.artist,
                    album = excluded.album, track_number = excluded.track_number,
                    enriched_at = NULL
                """,
                (
                    item.id,
                    source_id,
                    item.path,
                    size,
                    mtime,
                    str(item.kind),
                    item.title,
                    item.year,
                    item.show_title,
                    item.season,
                    item.episode,
                    int(item.watched),
                    time.time(),
                    item.artist,
                    item.album,
                    item.track_number,
                ),
            )

    def get_media(self, media_id: str) -> MediaItem | None:
        with self._lock:
            row = self._conn.execute("SELECT * FROM media WHERE id = ?", (media_id,)).fetchone()
        return _to_media(row) if row else None

    def list_media(self, kind: MediaKind | None = None) -> list[MediaItem]:
        """All media or only one kind, sorted by title"""
        query = "SELECT * FROM media"
        params: tuple[str, ...] = ()
        if kind is not None:
            query += " WHERE kind = ?"
            params = (str(kind),)
        query += " ORDER BY title COLLATE NOCASE"
        with self._lock:
            rows = self._conn.execute(query, params).fetchall()
        return [_to_media(row) for row in rows]

    def recently_added(self, limit: int) -> list[MediaItem]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM media ORDER BY added_at DESC, rowid DESC LIMIT ?", (limit,)
            ).fetchall()
        return [_to_media(row) for row in rows]

    def delete_media(self, media_ids: list[str]) -> None:
        with self._lock, self._conn:
            self._conn.executemany("DELETE FROM media WHERE id = ?", [(i,) for i in media_ids])

    def files_of_source(self, source_id: str) -> dict[str, FileState]:
        """Files already known for a source, by path. Used by the incremental scan"""
        with self._lock:
            rows = self._conn.execute(
                "SELECT id, path, size, mtime FROM media WHERE source_id = ?", (source_id,)
            ).fetchall()
        return {row["path"]: FileState(row["id"], row["size"], row["mtime"]) for row in rows}

    def paths_of_other_sources(self, source_id: str) -> set[str]:
        """Files already saved by the other sources, so nested sources do not clash"""
        with self._lock:
            rows = self._conn.execute(
                "SELECT path FROM media WHERE source_id != ?", (source_id,)
            ).fetchall()
        return {row["path"] for row in rows}

    def media_to_enrich(self) -> list[MediaItem]:
        """Media not looked up yet: movies and episodes on TMDB, tracks for their cover"""
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM media WHERE enriched_at IS NULL ORDER BY rowid"
            ).fetchall()
        return [_to_media(row) for row in rows]

    def save_enrichment(
        self,
        media_id: str,
        tmdb_id: int,
        title: str,
        year: int | None,
        overview: str,
        poster: str | None,
        backdrop: str | None = None,
        genres: tuple[str, ...] = (),
        runtime: int | None = None,
        cast: tuple[str, ...] = (),
    ) -> None:
        with self._lock, self._conn:
            self._conn.execute(
                """
                UPDATE media SET tmdb_id = ?, title = ?, year = ?, overview = ?, poster = ?,
                                 backdrop = ?, genres = ?, runtime = ?, cast_names = ?,
                                 enriched_at = ?
                WHERE id = ?
                """,
                (
                    tmdb_id,
                    title,
                    year,
                    overview,
                    poster,
                    backdrop,
                    json.dumps(list(genres)),
                    runtime,
                    json.dumps(list(cast)),
                    time.time(),
                    media_id,
                ),
            )

    def save_cover(self, media_id: str, cover: str | None) -> None:
        """Album cover of a track, found in the file or its folder"""
        with self._lock, self._conn:
            self._conn.execute(
                "UPDATE media SET poster = ?, enriched_at = ? WHERE id = ?",
                (cover, time.time(), media_id),
            )

    def mark_enriched(self, media_id: str) -> None:
        """Nothing was found on TMDB: do not look again until the file changes"""
        with self._lock, self._conn:
            self._conn.execute(
                "UPDATE media SET enriched_at = ? WHERE id = ?", (time.time(), media_id)
            )

    def set_watched(self, media_id: str, watched: bool) -> None:
        with self._lock, self._conn:
            self._conn.execute(
                "UPDATE media SET watched = ? WHERE id = ?", (int(watched), media_id)
            )

    def get_resume_position(self, media_id: str) -> float:
        with self._lock:
            row = self._conn.execute(
                "SELECT resume FROM media WHERE id = ?", (media_id,)
            ).fetchone()
        return row["resume"] if row else 0.0

    def set_resume_position(self, media_id: str, seconds: float) -> None:
        with self._lock, self._conn:
            self._conn.execute("UPDATE media SET resume = ? WHERE id = ?", (seconds, media_id))


def _to_source(row: sqlite3.Row) -> Source:
    return Source(id=row["id"], path=row["path"])


def _to_media(row: sqlite3.Row) -> MediaItem:
    return MediaItem(
        id=row["id"],
        kind=MediaKind(row["kind"]),
        title=row["title"],
        path=row["path"],
        year=row["year"],
        show_title=row["show_title"],
        season=row["season"],
        episode=row["episode"],
        watched=bool(row["watched"]),
        overview=row["overview"],
        poster=row["poster"],
        artist=row["artist"],
        album=row["album"],
        track_number=row["track_number"],
        backdrop=row["backdrop"],
        genres=_names(row["genres"]),
        runtime=row["runtime"],
        cast=_names(row["cast_names"]),
    )


def _names(text: str | None) -> tuple[str, ...]:
    return tuple(json.loads(text)) if text else ()
