# Target architecture

Design document: it describes what will be built, not what already exists.

## Overview

```mermaid
flowchart LR
    subgraph TV["Living-room machine"]
        subgraph MAIN["Main process (Python)"]
            UI["ui/<br/>Qt / QML"]
            APP["app.py<br/>composition root"]
            CORE["core/<br/>media library, SQLite,<br/>scan, enrichment"]
            PLAYER["player/<br/>libmpv wrapper"]
            API["api/<br/>FastAPI HTTP + WebSocket"]
            EXTH["extensions/<br/>host, permissions"]
        end
        MPV[("libmpv")]
        SRC[("Local folders<br/>SMB shares")]
        EXT1["Extension A<br/>(process)"]
        EXT2["Extension B<br/>(process)"]
    end
    PHONE["Phone<br/>remote/ (web page)"]
    NET["TMDB, MusicBrainz"]

    UI <--> APP
    APP --> CORE
    APP --> PLAYER --> MPV
    APP <--> API
    APP <--> EXTH
    CORE --> SRC
    CORE --> NET
    PHONE <-- "HTTP + WebSocket (LAN)" --> API
    EXTH <-- "JSON-RPC (stdio)" --> EXT1
    EXTH <-- "JSON-RPC (stdio)" --> EXT2
```

## Dependency rules

| Module | May depend on | Never depends on |
| --- | --- | --- |
| `core`, `player` | third-party libraries | `ui`, `api`, `extensions` |
| `api`, `extensions` | callbacks and interfaces provided by `app.py` | `ui` |
| `ui` | the controller exposed by `app.py` | `api` |
| `app.py` | everything | — |

The UI and the remote control are two clients of the same core. Extensions reach the product only through the API exposed to them.

## Threading model

| Thread / process | Role |
| --- | --- |
| Qt thread (main) | Interface, displayed state |
| "Services" asyncio thread | HTTP/WebSocket API, `httpx` calls (TMDB, MusicBrainz), SMB proxy |
| Thread pool | File scanning, blocking SMB reads |
| mpv thread | Playback events (position, pause) |
| Extension process | One per active extension |

Threads communicate through **Qt signals** (cross-thread queues): no locks to manage on the UI side.

## Main flows

1. **Navigation from the phone**: HTTP command → Qt signal → key event sent to the window. A single navigation path, whether keyboard or phone.
2. **Playback**: the UI requests playback of a media item; `player` drives libmpv; mpv properties (position, pause, duration) flow back to the UI and to the phone over WebSocket.
3. **Scan**: compare the state of the disk with the database (path, size, modification time); only additions, changes and removals are processed; enrichment then runs in the background and feeds the cache.
4. **Pairing**: code shown on screen → token → every request and the WebSocket are authenticated.
5. **Extension**: the host starts the process, reads its manifest, checks the permissions accepted by the user and answers only authorised calls.

## Repository layout

```txt
src/centro/
  core/         media library: sources, scan, recognition, enrichment, SQLite
  player/       playback (wraps libmpv)
  ui/           living-room interface (Python + QML, theme)
  api/          HTTP / WebSocket control API and pairing
  remote/       web remote control (HTML/CSS/JS served by the API)
  extensions/   host: loading, permissions, isolation
tests/          pytest tests
docs/           documentation (user, technical, extensions, ADRs)
```
