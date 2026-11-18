# ADR 0006 — Extensions: subprocesses, manifest, permissions

**Status**: accepted, OS-level isolation to be confirmed by a spike · **Date**: 2026-11-19

## Context
A system designed by the team: a package with a manifest and permissions, installable, disableable and removable without a restart, isolated in a separate process. A faulty extension must neither crash the product nor go beyond its permissions.

## Options
| Option | Pros | Cons |
| --- | --- | --- |
| **Subprocess + JSON-RPC 2.0 over stdio** | Real separation; extensions can be written in any language; the process can be killed | Protocol to define |
| Python modules in the same process | Very simple | No isolation |
| WebAssembly | Strong sandbox | Heavy ecosystem for 2 people |

## Decision
- **Package**: archive containing `manifest.json` (name, version, author, description, type, permissions) and the code; manifest validated by a JSON schema.
- **Initial permissions**: `network`, `library.read`, `home.widget`, `source.provide`. The user sees and accepts them at install time.
- **Host**: starts the process, checks every call against the granted permissions and refuses the rest. A watchdog detects crashes or hangs, stops the extension and informs the user.
- **Minimal API**: add a media source, show an item on the home screen.
- **Python SDK** provided to extension authors to hide the protocol.

## Consequences
- A plain Python subprocess does not stop a malicious extension from opening a connection itself: application-level refusal is not enough for the `network` permission.
- Spike: operating-system isolation (bubblewrap, network cut without the `network` permission). Fallback: resource limits and permissions enforced by the API, with this limit documented.
- Delivered extensions: a public-domain movie catalogue (source) and a home-screen widget.
