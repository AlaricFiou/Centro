# Changelog

All notable changes are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added
- Repository skeleton, tooling (ruff, pre-commit, pytest) and CI.
- Draft `LibraryService` and `PlayerService` contracts with in-memory fakes.
- `LibraryService`: `add_source`, `list_sources`, `scan` (returns a `ScanReport`) and `episodes`.
- `PlaybackStatus`: `ENDED` and `ERROR`; `PlaybackState.error`.
- Ten-foot home screen with keyboard navigation.
- Films screen, media details, play button and playback resume.
- Real SQLite library in the app, with a `--source` option and a background scan.
- Series and music screens.
- Code of conduct.
- libmpv player (`MpvPlayer`) with pause, seek, volume, end of file and error handling.
- SQLite library with versioned migrations, incremental scan and file name recognition (movies, shows S01E02 and 1x02).
- Music tags with mutagen: title, artist, album, track number and year.
- TMDB enrichment in the background: poster, background, summary, genres, runtime and main actors, cached for offline use.
- Album covers from the music files or the album folder.
- Posters, covers and TMDB details in the cards and the detail screen.
- Play queue: the next episode or the next album track starts automatically, with next and previous.
- Legal demo library with an install script and the license of each media.
- `.env` file for the TMDB API key.

### Changed
- "Recently added" is sorted by the date media were added.

### Fixed
- Black window left after quitting the player.
- Pause and seek keys in the player.
- The scan never deletes media when a share is unmounted, a folder is unreadable or a file fails during the scan.
- Nested sources no longer crash the scan.