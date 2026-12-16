"""Data behind the home screen: which rows exist and what they contain."""

from __future__ import annotations

from typing import Protocol

from PySide6.QtCore import Property, QObject, Slot

from centro.core.models import MediaItem
from centro.ui.media_model import MediaListModel


class HomeLibrary(Protocol):
    """What the home screen needs from the library (satisfied by any LibraryService)."""

    def list_items(self) -> list[MediaItem]: ...
    def get_resume_position(self, item_id: str) -> float: ...
    def recently_added(self) -> list[MediaItem]: ...


class HomeData(QObject):
    def __init__(self, library: HomeLibrary, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._library = library
        self._resume = MediaListModel(parent=self)
        self._recent = MediaListModel(parent=self)
        self.refresh()

    @Slot()
    def refresh(self) -> None:
        items = self._library.list_items()
        self._resume.set_items([i for i in items if self._library.get_resume_position(i.id) > 0])
        # Placeholder order: needs an "added at" date from the real library.
        self._recent.set_items(self._library.recently_added())

    @Property(QObject, constant=True)
    def resume(self) -> QObject:
        return self._resume

    @Property(QObject, constant=True)
    def recent(self) -> QObject:
        return self._recent
