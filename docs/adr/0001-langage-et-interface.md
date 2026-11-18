# ADR 0001 — Python and Qt 6 / QML (PySide6)

**Status**: accepted · **Date**: 2026-11-19

## Context
Fullscreen Linux desktop application, navigable with arrow keys, with a very visible focus and screen-reader support (Orca). Team of 2, about 4 months, plus a network API, extensions and a web remote control.

## Options
| Option | Pros | Cons |
| --- | --- | --- |
| **Python + PySide6 (QML)** | Qt handles focus, keyboard and accessibility (AT-SPI); fast development of the API, scan and extensions; PySide6 ships its own Qt | Lower raw performance; video integration more hand-made than in C++; heavier packaging |
| C++ + Qt/QML | Language mastery; ready-made MpvQt wrapper (requires Qt ≥ 6.5) | Much more code for HTTP, WebSocket, JSON, SMB, extensions |
| Electron / Tauri | Same tech as the remote control | Weaker Orca accessibility; browser player forbidden, so mpv must be embedded anyway |
| GTK4 | Good Linux accessibility | Less suited to an animated living-room interface |

## Decision
Python 3.12 for the core, Qt 6 / QML via PySide6 for the view. Dependencies managed with `uv`, versions locked in `uv.lock`.

## Consequences
- The main project risk is functional breadth, not performance: Python shortens development time.
- Business code (`core`, `player`, `api`) stays testable without a display.
- Learning curve in Python for members more comfortable in C++: code kept deliberately simple, typed, checked by ruff.
- If a module becomes too slow (e.g. scanning 1,000 files), we measure it, then optimise it or rewrite that module alone.
