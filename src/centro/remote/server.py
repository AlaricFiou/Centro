"""Local HTTP/WebSocket control API. Only paired phones can read or control"""

from __future__ import annotations

import asyncio
import secrets
import threading
import time
from pathlib import Path
from typing import Literal, Protocol

import uvicorn
from fastapi import (
    Depends,
    FastAPI,
    Header,
    HTTPException,
    Query,
    WebSocket,
    WebSocketDisconnect,
)
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

_PAGE = Path(__file__).parent / "web" / "index.html"
_MAX_FAILURES = 5
_LOCK_SECONDS = 60.0


class Control(Protocol):
    def state(self) -> dict: ...
    def command(self, name: str, value: float | str | None) -> None: ...
    def library(self, query: str, kind: str | None) -> list[dict]: ...


class PairRequest(BaseModel):
    pin: str


class Command(BaseModel):
    name: Literal["play", "toggle", "stop", "seek", "next", "previous", "volume"]
    value: float | str | None = None


def new_pin() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


def create_app(pin: str, control: Control) -> FastAPI:
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    tokens: set[str] = set()  # in memory: phones pair again after a restart
    failures = 0
    locked_until = 0.0

    def paired(authorization: str = Header("")) -> None:
        if authorization.removeprefix("Bearer ") not in tokens:
            raise HTTPException(401, "Phone not paired")

    @app.get("/", response_class=HTMLResponse)
    async def page() -> str:
        return _PAGE.read_text(encoding="utf-8")

    @app.post("/api/pair")
    async def pair(request: PairRequest) -> dict:
        nonlocal failures, locked_until
        if time.monotonic() < locked_until:
            raise HTTPException(429, "Too many attempts, wait one minute")
        if not secrets.compare_digest(request.pin.encode(), pin.encode()):
            failures += 1
            if failures >= _MAX_FAILURES:
                failures, locked_until = 0, time.monotonic() + _LOCK_SECONDS
            raise HTTPException(403, "Wrong PIN")
        failures = 0
        token = secrets.token_urlsafe(32)
        tokens.add(token)
        return {"token": token}

    @app.get("/api/state", dependencies=[Depends(paired)])
    async def state() -> dict:
        return control.state()

    @app.get("/api/library", dependencies=[Depends(paired)])
    async def library(
        q: str = "", kind: str | None = Query(None, pattern="^(movie|episode|track)$")
    ) -> list[dict]:
        return control.library(q, kind)

    @app.post("/api/command", dependencies=[Depends(paired)], status_code=202)
    async def command(body: Command) -> None:
        if body.name in ("seek", "volume") and not isinstance(body.value, float):
            raise HTTPException(422, f"{body.name} needs a number")
        if body.name == "play" and not isinstance(body.value, str):
            raise HTTPException(422, "play needs a media id")
        control.command(body.name, body.value)

    @app.websocket("/ws")
    async def updates(socket: WebSocket) -> None:
        await socket.accept()
        try:
            # The token is sent as the first message so it never appears in a URL
            if await socket.receive_text() not in tokens:
                await socket.close(code=1008)
                return
            while True:
                await socket.send_json(control.state())
                await asyncio.sleep(1)
        except (WebSocketDisconnect, RuntimeError):
            pass

    return app


def start_server(app: FastAPI, port: int = 8765) -> None:
    config = uvicorn.Config(app, host="0.0.0.0", port=port, log_level="warning")
    threading.Thread(target=uvicorn.Server(config).run, name="remote", daemon=True).start()
