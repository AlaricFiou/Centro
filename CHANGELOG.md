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

### Changed

- "Recently added" is sorted by the date media were added.

### Fixed

- Black window left after quitting the player.
- Pause and seek keys in the player.
