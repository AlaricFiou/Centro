# ADR 0004 — SMB network sources

**Status**: accepted, playback to be confirmed by a spike · **Date**: 2026-11-19

## Context
Media is often on a NAS or an ISP box (SMB share). We must add a source from the UI, handle a slow, unreachable or removed share, and never store credentials in clear text.

## Options for reading an SMB file
| Option | Pros | Cons |
| --- | --- | --- |
| **`smbprotocol` + local HTTP proxy** | Pure Python, independent of how mpv is built, credentials stay inside the application | One more component to write (`Range` requests) |
| Direct `smb://` in mpv | Simple | Depends on SMB support in the machine's FFmpeg/mpv; credentials in the URL |
| System mount (cifs, GVfs) | Transparent for mpv | Root rights or a session needed, harder to manage cleanly from the application |

## Decision
- **Scan**: `smbprotocol` (`smbclient` API), in a thread pool with a timeout.
- **Playback**: a small HTTP server bound to `127.0.0.1` that reads the SMB file and answers `Range` requests; mpv reads a local URL with a random token.
- **Secrets**: system keyring through `keyring` (Secret Service, GNOME Keyring or KWallet). Never a password in SQLite or `.env`.
- **Errors**: a source has a state (available, slow, unreachable); the library stays browsable and the user is notified.
- **Demo**: Samba server in Docker.

## Consequences
- Spike: play and seek in a 1 GB file. Fallback: direct `smb://` or a system mount.
- Dependency on a system keyring; if it is missing, adding a source with credentials is refused with an explicit message (no clear-text fallback).
