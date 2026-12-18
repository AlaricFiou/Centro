# ADR 0005 — FastAPI control API and web remote control

**Status**: accepted · **Date**: 2026-11-19

- Status: accepted
- Date: 2026-12-17

## Context

The phone remote is a web page served by the media center. It must send commands, show the playback state in real time, and only paired phones may control the player.

## Options

1. FastAPI and uvicorn, with HTTP and WebSocket.
2. Qt HTTP and WebSocket server modules, in the UI thread.
3. The Python standard library `http.server`, with polling only.

## Decision

FastAPI and uvicorn, already project dependencies, plus `websockets`.

- HTTP for pairing and commands, WebSocket for the state, sent every second.
- A 6-digit PIN, new at each launch, gives a random token. Five wrong PINs lock pairing for one minute.
- The server runs in its own thread. Commands reach the Qt thread through a signal.

## Consequences

- The API is testable without Qt or a display.
- Traffic is plain HTTP: someone listening on the local network could read the PIN or a token.
- Tokens are kept in memory, so phones pair again after a restart.
- The state can be up to one second late.
