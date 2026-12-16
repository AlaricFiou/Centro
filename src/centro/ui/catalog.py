"""Data behind the catalogue screens (movies for now; series and albums later)."""

from __future__ import annotations

from typing import Protocol

from PySide6.QtCore import Property, QObject

from centro.core.models import MediaItem, MediaKind
from centro.ui.media_model import MediaListModel


class CatalogLibrary(Protocol):
    def list_items(self, kind: MediaKind | None = None) -> list[MediaItem]: ...


class CatalogData(QObject):
    def __init__(self, library: CatalogLibrary, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._movies = MediaListModel(library.list_items(MediaKind.MOVIE), self)

    @Property(QObject, constant=True)
    def movies(self) -> QObject:
        return self._movies
