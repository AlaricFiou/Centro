# ADR 0005 — FastAPI control API and web remote control

**Status**: accepted · **Date**: 2026-11-19

## Context
The phone controls the media center from its browser, with no installation, on the local network: navigation, playback, volume, library, real-time state, secure pairing.

## Options
| Option | Pros | Cons |
| --- | --- | --- |
| **FastAPI + uvicorn, static page** | HTTP and WebSocket in one tool; automatic validation and OpenAPI docs; page served by the same server | Extra dependencies |
| Flask + Socket.IO | Familiar | Proprietary protocol, extra client |
| aiohttp | Lightweight | No automatic validation or docs |
| Front-end framework (React…) | Comfort | Build step for a simple page |

## Decision
- **API**: FastAPI in a dedicated thread; commands over HTTP (allow-list), state over WebSocket.
- **Pairing**: 6-digit code shown on screen, single use, replaced after 5 failures; in exchange, a random token sent as `Authorization: Bearer`. Tokens are persisted and revocable.
- **Remote control**: semantic HTML, CSS and JavaScript with no framework or build step.
- **Navigation**: phone commands are converted into real key events on the UI side (same path as a physical remote, same accessibility).

## Consequences
- No TLS on the local network; documented as a known limitation.
- Token passed in the WebSocket URL: keep it out of logs; alternative to study (authentication in the first message).
- Target compatibility: Safari iOS and Chrome Android, verified by tests.
