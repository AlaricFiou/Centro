# ADR 0002 — libmpv as the playback engine

**Status**: accepted, embedded rendering to be confirmed by a spike · **Date**: 2026-11-19

## Context
The brief requires a real playback library (never a browser player). We need MP4, MKV, WebM, audio track selection, SRT subtitles, seek, volume, and real-time state for the remote control.

## Options
| Option | Pros | Cons |
| --- | --- | --- |
| **libmpv** (`python-mpv`) | Wide format support (FFmpeg), observable properties, built-in audio tracks and subtitles | Embedding rendering in Qt takes work |
| libVLC | Mature | Less rich state API, heavier packaging |
| GStreamer | Modular | More code for the same features |

## Decision
libmpv through `python-mpv`, behind a single `Player` class (no other module imports `mpv`). Target: render the video **inside the QML scene** with mpv's render API, so the interface (and its accessibility) stays in charge of the display.

## Consequences
- Spike before Follow-up 2: UI smoothness during video (a naive render can tie the UI frame rate to the video's) and behaviour under Wayland.
- **Fallback**: separate fullscreen mpv window driven by the application. The playback screen then loses Qt accessibility.
- `locale.setlocale(LC_NUMERIC, "C")` is required after Qt initialisation, otherwise mpv crashes.
- System dependency: `libmpv2`.
