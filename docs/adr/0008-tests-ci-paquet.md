# ADR 0008 — Tests, CI/CD and package

**Status**: accepted, package to be confirmed by a spike · **Date**: 2026-11-19

## Context

Mandatory tests with no network and no display, a single command, CI on every pull request, a Linux package produced on every merge to `main`.

## Decisions

**Tests**: `pytest` (one command: `uv run pytest`).

- Unit: recognition (set of hard cases), incremental scan, playback resume, extension permissions and lifecycle..
- Interface: `pytest-qt` with `QT_QPA_PLATFORM=offscreen`.
- API and pairing: FastAPI test client.
- Remote control: Playwright + axe-core.
- External network: `respx` (no real calls). The player is mocked: libmpv is not required.

**Quality**: `ruff` (lint + format), `pre-commit`, Conventional Commits, tagged SemVer versions, protected `main` branch, mandatory review.

**CI/CD** (GitHub Actions): lint → tests (media center, extensions, remote control) → build. A failing pipeline blocks the merge. Every merge to `main` publishes a package as an artifact. Secrets live in GitHub secrets.

**Package: AppImage** (Python and PySide6 application bundled, libmpv included).

- Rejected: Flatpak (runtime and manifest take longer to master), `.deb` (less portable; remains the fallback).

## Consequences

- Spike: an AppImage that starts on a clean Ubuntu 24.04. Fallback: `.deb`.
- Scan time for 1,000 files measured by a performance test.

## Spike result (SP4, 2026-12-05)

**Decision**: AppImage built with PyInstaller + appimagetool, kept as the package format.
`libmpv` is **not bundled**: it stays a system dependency (`libmpv2`) until playback is
integrated. Bundling it is a possible later improvement.

| Test | Result |
| --- | --- |
| Reproducible build script | OK (~170 MB) |
| Starts on a clean `ubuntu:24.04` (offscreen smoke test) | OK, with the system libraries listed in `packaging/README.md` |
| Graphics stack bundled | No: it must come from the host |

**Limits**: the smoke test validates loading, not rendering on a real display.
