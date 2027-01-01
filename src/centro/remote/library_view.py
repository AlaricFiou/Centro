"""What the phone sees of the library: a searchable flat list"""

from __future__ import annotations

import unicodedata
from collections.abc import Iterable
from pathlib import PurePath
from typing import Any

_LIMIT = 200


def _normalize(text: str) -> str:
    plain = unicodedata.normalize("NFKD", text.casefold())
    return "".join(c for c in plain if not unicodedata.combining(c))


def _subtitle(item: Any) -> str:
    kind = item.kind.name.lower()
    if kind == "episode" and item.show_title:
        return f"{item.show_title} S{item.season or 0:02d}E{item.episode or 0:02d}"
    if kind == "track":
        return PurePath(item.path).parent.name  # the album, until audio tags are read
    return ""


def browse(items: Iterable[Any], query: str = "", kind: str | None = None) -> list[dict]:
    """Items of one kind whose title or series contains the query, ready for JSON"""
    words = _normalize(query).split()
    found = []
    for item in items:
        if kind and item.kind.name.lower() != kind:
            continue
        text = _normalize(f"{item.title} {item.show_title or ''}")
        if all(word in text for word in words):
            found.append(item)
    found.sort(
        key=lambda i: (
            _normalize(i.show_title or i.title),
            i.season or 0,
            i.episode or 0,
            _normalize(i.title),
        )
    )
    return [
        {"id": i.id, "kind": i.kind.name.lower(), "title": i.title, "subtitle": _subtitle(i)}
        for i in found[:_LIMIT]
    ]
