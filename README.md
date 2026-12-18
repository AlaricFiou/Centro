# Centro

An extensible living-room media center for Linux, controlled from a smartphone browser.
Centro manages a media library (movies, series, music) stored locally or on an SMB network share,
automatically enriches it (posters, synopses, cast) and plays media with libmpv.
The "10-foot" interface is built with Qt/QML. The remote control is a web page served by
Centro: open it by scanning a QR code, nothing to install.

Epitech PGE3 project ("EpiKodi" brief), 2026-2027.

> **Status: design phase (Follow-up 1).** This README describes the target product. The technical choices and
> their justification are in [docs/technique/choix-techniques.md](docs/technique/choix-techniques.md).
> The installation and launch commands below will apply once the code is in place.

<!-- Add the CI badge as soon as the GitHub repository and workflow exist. -->

## Features

- **Playback**: video (MP4, MKV, WebM) and music through libmpv, audio track selection,
  SRT subtitles, resume where you stopped, automatic next episode.
- **Media library**: local folders and SMB shares, incremental scan, file name recognition
  (`Serie.S01E02.mkv`, `1x02`, `Film (2008)`), enrichment through TMDB and MusicBrainz,
  manual correction, offline cache.
- **Living-room interface**: readable from 3 metres, fully navigable with arrow keys, Enter and Back.
- **Remote control**: web page with code pairing, directional pad, library browsing,
  real-time playback tracking.
- **Extensions**: packages with a manifest and permissions, run in a separate process,
  installable without a restart.
- **Accessibility**: Orca-compatible, WCAG 2.2 AA contrast, focus always visible.

| Milestone | Content | Status |
| --- | --- | --- |
| Follow-up 1 | Stack, playback engine, ADRs, repository, CI | 🟡 in progress |
| Follow-up 2 | Media library and playback, Linux package | ⚪ planned |
| Follow-up 3 | Remote control, pairing, extensions, graphic charter | ⚪ planned |
| Follow-up 4 | Two extensions, accessibility audit, complete documentation | ⚪ planned |

## Tech stack

| Area | Choice |
| --- | --- |
| Language, dependencies | Python 3.12, `uv` |
| Interface | Qt 6 / QML (PySide6) |
| Playback | libmpv (`python-mpv`) |
| Data | SQLite, TMDB, MusicBrainz |
| Network | SMB (`smbprotocol`), credentials in the system keyring |
| API and remote control | FastAPI (HTTP + WebSocket), framework-free web page |
| Extensions | Subprocesses, JSON-RPC, manifest and permissions |
| Quality | pytest, ruff, pre-commit, GitHub Actions, AppImage |

Detailed justification: [technical choices](docs/technique/choix-techniques.md) and [ADRs](docs/adr/).

## Requirements

| | Linux (target: Ubuntu 24.04) |
| --- | --- |
| Python | 3.12 or later |
| [uv](https://docs.astral.sh/uv/) | `curl -LsSf https://astral.sh/uv/install.sh \| sh` |
| libmpv | `sudo apt install libmpv2` (Debian/Ubuntu), `sudo dnf install mpv-libs` (Fedora) |
| System keyring | GNOME Keyring or KWallet, for network share credentials |
| Docker (optional) | to simulate an SMB share with the demo library |
| To run the AppImage | `sudo apt install libfuse2t64`, or set `APPIMAGE_EXTRACT_AND_RUN=1` |

uv installs the Python dependencies (PySide6, python-mpv…) at the versions locked in `uv.lock`.

## Install and run

```sh
git clone https://github.com/AlaricFiou/Centro.git
cd Centro
uv sync
uv run python -m centro --windowed   # development window
uv run python -m centro              # fullscreen
```

Controls: arrow keys to move, Enter to open, Esc or Backspace to go back.
Contributors: run `uv run pre-commit install` once.

## Demo Media Library

```sh
    uv run python scripts/install_demo.py
    uv run python -m centro --windowed --source demo-media
```

Player controls: Space bar (pause), left/right arrows (±10 s), q (exit).

## Controls

| Action | Key |
| --- | --- |
| Move | Arrow keys |
| Confirm | Enter |
| Go back | Esc |
| Play / pause | Space |
| Skip forward / back 10 s | Right / Left (during playback) |
| Volume | `9` / `0` |
| Stop playback | `q` |

## Configuration

Configuration lives in `.env` (documented template: `.env.example`). The `.env` file is never committed.

| Variable | Purpose | Default |
| --- | --- | --- |
| `CENTRO_DATA_DIR` | folder for the SQLite database and image cache | `~/.local/share/centro` |
| `CENTRO_DEMO_FILE` | media played by the "Resume" tile (Follow-up 1 demo) | none |
| `TMDB_API_KEY` | TheMovieDB API key used for enrichment | none (enrichment disabled) |

## Remote Control (API)

Upon launch, the media center listens on port 8765 and displays a PIN code on the device. The phone must be on the same network.
The remote control page is not yet available.

## Architecture

```txt
src/centro/
  core/         media library: sources, scan, recognition, enrichment, SQLite database
  player/       playback (wraps libmpv)
  ui/           living-room interface (Python + QML)
  api/          HTTP / WebSocket control API and pairing
  remote/       web remote control (HTML/CSS/JS served by the API)
  extensions/   loading, permissions and isolation of extensions
tests/          pytest tests
docs/           documentation (user, technical, extensions, ADRs)
```

The rule: `core` and `player` never depend on `ui` or `api`. The interface and the
remote control are two clients of the same core. Extensions reach the product only through
the API exposed to them, within the limits of their manifest permissions.

Full diagram and flows: [architecture](docs/technique/architecture.md).
Technical choices are justified in the [ADRs](docs/adr/).

## Tests

```sh
uv run pytest               # all tests, with coverage
uv run ruff check .         # lint
uv run ruff format .        # formatting
```

Tests need neither a display nor libmpv: the playback engine and the external APIs
(TMDB, MusicBrainz) are mocked. They pass without an internet connection.

## Package

CI builds an AppImage on every pull request and every merge, available as a pipeline
artifact. See [`packaging/README.md`](packaging/README.md).

## Documentation

- [User documentation](docs/utilisateur/): install, add sources, use the remote control
- [Extension developer guide](docs/extensions/): API, manifest, permissions, tutorial
- [Technical documentation](docs/technique/): [technical choices](docs/technique/choix-techniques.md), [architecture](docs/technique/architecture.md), data model, control API, CI/CD
- [Architecture decision records (ADRs)](docs/adr/)
- [Brand guide](docs/brand-guide.md)

## Contributing

Every task is an issue on the GitHub Projects board linked to the repository.
One branch per issue (`feat/12-incremental-scan`), commits in
[Conventional Commits](https://www.conventionalcommits.org/en/) format (`feat: add incremental scan`)
and a pull request linked to the issue (`Closes #12`), reviewed by the other member before merging.
The `main` branch is protected. On every pull request, CI (GitHub Actions) runs lint,
tests and build: a PR whose CI fails cannot be merged.
Details are in [CONTRIBUTING.md](CONTRIBUTING.md).

## Use of AI tools

We used Claude (Anthropic) as an assistant for: reviewing the code, make tests.
Everything it produced was reviewed, tested and committed by us, and each member can
explain any part of the code.

## License and credits

- Code under the [GPL-3.0](LICENSE) license.
- Demo media: free works (Blender Foundation, public domain, Creative Commons),
  licenses detailed in the demo library.
- This product uses the TMDB API but is not endorsed or certified by TMDB.

## Team

- **Romain Bourreau** (media library and playback): <romain.bourreau@epitech.eu>
- **Alaric Fiou** (interface, remote control and extensions): <alaric.fiou@epitech.eu>
