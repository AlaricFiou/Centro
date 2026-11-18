# ADR 0003 — Media library: SQLite, custom parser, enrichment APIs

**Status**: accepted · **Date**: 2026-11-19

## Context
Initial then incremental scan, file name recognition (movie and year, series, season, episode, audio tags), automatic enrichment, cache to work offline, manual correction.

## Decisions

**Storage: SQLite** (`sqlite3` module, numbered SQL migrations via `PRAGMA user_version`).
- The incremental scan becomes a row comparison (path, size, modification time).
- No server, a single file, easy to test in memory.
- Rejected: ORM (extra layer to explain for little gain), JSON files (no queries, slow scan).

**Recognition: custom parser** (regular expressions) + a corpus of hard cases in the tests; `mutagen` for audio tags.
- This is the functional core of the brief: everyone must be able to explain it.
- Rejected: `guessit` (effective, but a black box to defend; can still serve as a reference in the tests).

**Enrichment**:
- Movies and series: TMDB (API key in `.env`, attribution required).
- Music: MusicBrainz (1 request per second, identified `User-Agent`) and Cover Art Archive for covers.
- `httpx` client; images and metadata cached (disk + SQLite); tests use `respx` (no real network calls).

## Consequences
- The library stays browsable offline: only enrichment depends on the network.
- Manual corrections are stored separately and are **never overwritten** by a new scan.
- The scan time for 1,000 files is measured and documented.
