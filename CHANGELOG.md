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
