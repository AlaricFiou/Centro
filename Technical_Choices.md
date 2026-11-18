# Technical choices

This document summarises the chosen stack and why. Each decision (context, options, choice, consequences) is detailed in the [ADRs](../adr/). The target architecture is in [architecture.md](architecture.md).

## Selection criteria

A technology is kept when it meets at least 3 of these 4 criteria:

1. the project brief requires or favours it;
2. it reduces risk for 2 people over about 4 months;
3. it can be tested in CI, with no display and no internet connection;
4. every team member can explain it at the defence.

The main risk of the project is its **breadth** (media library, network, API, extensions, accessibility, CI, packaging), not performance. The choices therefore favour development speed and testability.

## Summary

| Area | Choice | Rejected alternatives | ADR |
| --- | --- | --- | --- |
| Language, dependencies | Python 3.12, `uv` + `uv.lock` | C++ | [0001](../adr/0001-langage-et-interface.md) |
| User interface | Qt 6 / QML via PySide6 | GTK4, Electron/Tauri | [0001](../adr/0001-langage-et-interface.md) |
| Playback | libmpv (`python-mpv`), rendering embedded in QML | libVLC, GStreamer | [0002](../adr/0002-moteur-de-lecture.md) |
| Database | SQLite (`sqlite3`) | ORM, JSON files | [0003](../adr/0003-mediatheque.md) |
| File name recognition | Custom parser + `mutagen` (audio tags) | `guessit` | [0003](../adr/0003-mediatheque.md) |
| Metadata enrichment | TMDB, MusicBrainz, Cover Art Archive, `httpx` | Scraping | [0003](../adr/0003-mediatheque.md) |
| Network sources | `smbprotocol` + local HTTP proxy; secrets in `keyring` | cifs mount, direct `smb://` in mpv | [0004](../adr/0004-sources-reseau.md) |
| Control API | FastAPI + uvicorn (HTTP + WebSocket) | Flask, aiohttp | [0005](../adr/0005-api-et-telecommande.md) |
| Remote control | Plain HTML/CSS/JS, no framework or build step | React, native app | [0005](../adr/0005-api-et-telecommande.md) |
| Extensions | Subprocesses, JSON-RPC 2.0 over stdio, JSON manifest | In-process modules, WASM | [0006](../adr/0006-extensions.md) |
| Theme | JSON + schema, loaded by a QML singleton | Constants in QML | [0007](../adr/0007-theme-et-accessibilite.md) |
| Accessibility | Qt Accessibility (AT-SPI, Orca); axe-core, Lighthouse | — | [0007](../adr/0007-theme-et-accessibilite.md) |
| Tests | pytest, pytest-qt, Playwright + axe, `respx` | — | [0008](../adr/0008-tests-ci-paquet.md) |
| Quality, CI/CD | ruff, pre-commit, Conventional Commits, GitHub Actions | — | [0008](../adr/0008-tests-ci-paquet.md) |
| Package | AppImage | Flatpak, `.deb` | [0008](../adr/0008-tests-ci-paquet.md) |
| Demo | Samba in Docker, free-media download script | — | [0004](../adr/0004-sources-reseau.md) |
| Documentation | Markdown in `/docs`, Mermaid diagrams | MkDocs | — |

## Technical risks and verification plan

Five points are uncertain. Each one gets a **spike** (a short, time-boxed experiment) before Follow-up 2, with a fallback plan.

| Risk | Spike | Fallback if it fails |
| --- | --- | --- |
| mpv rendering embedded in the QML scene (smoothness, Wayland) | One video in a QML component, with a button on top | Separate fullscreen mpv window driven by the application |
| Orca on the QML interface | Walk through the home grid with Orca | Built-in speech synthesis of the selected items (allowed by the brief) |
| Playing an SMB file through the local proxy | Play and seek in a 1 GB MKV on a Samba Docker container | Direct `smb://` in mpv, or a system mount |
| Building the AppImage (PySide6 + libmpv) | An AppImage that starts on a clean Ubuntu 24.04 | `.deb` package |
| OS-level extension isolation (bubblewrap) | An extension without the network permission that fails to open a connection | Resource limits + permissions enforced by the API only (limit documented) |
