"""Qt list model over MediaItem, consumed by the QML rows and grids."""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import (
    QAbstractListModel,
    QByteArray,
    QModelIndex,
    QObject,
    QPersistentModelIndex,
    Qt,
    QUrl,
    Slot,
)

from centro.core.models import MediaItem, MediaKind

_NO_PARENT = QModelIndex()


def describe(item: MediaItem) -> str:
    """Text shown under a card and read by the screen reader."""
    match item.kind:
        case MediaKind.MOVIE:
            return f"Film, {item.year}" if item.year else "Film"
        case MediaKind.EPISODE:
            parts = [
                item.show_title,
                f"saison {item.season}" if item.season is not None else None,
                f"épisode {item.episode}" if item.episode is not None else None,
            ]
            return ", ".join(p for p in parts if p)
        case MediaKind.TRACK:
            return ", ".join(p for p in (item.artist, item.album) if p) or "Morceau"
    return ""


def details(item: MediaItem) -> str:
    """Genres and runtime on one line, for the detail screen."""
    parts = list(item.genres)
    if item.runtime:
        parts.append(f"{item.runtime} min")
    return " · ".join(parts)


def image_url(path: str | None) -> str:
    """QML needs a file:// address to load a picture from the disk."""
    return QUrl.fromLocalFile(path).toString() if path else ""


class MediaListModel(QAbstractListModel):
    ItemIdRole = Qt.ItemDataRole.UserRole + 1
    TitleRole = Qt.ItemDataRole.UserRole + 2
    SubtitleRole = Qt.ItemDataRole.UserRole + 3
    KindRole = Qt.ItemDataRole.UserRole + 4
    WatchedRole = Qt.ItemDataRole.UserRole + 5
    PosterRole = Qt.ItemDataRole.UserRole + 6

    def __init__(self, items: list[MediaItem] | None = None, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._items = list(items or [])

    def rowCount(self, parent: QModelIndex | QPersistentModelIndex = _NO_PARENT) -> int:
        return 0 if parent.isValid() else len(self._items)

    def data(
        self,
        index: QModelIndex | QPersistentModelIndex,
        role: int = Qt.ItemDataRole.DisplayRole,
    ) -> Any:
        if not index.isValid() or not 0 <= index.row() < len(self._items):
            return None
        item = self._items[index.row()]
        if role in (Qt.ItemDataRole.DisplayRole, self.TitleRole):
            return item.title
        if role == self.ItemIdRole:
            return item.id
        if role == self.SubtitleRole:
            return describe(item)
        if role == self.KindRole:
            return str(item.kind)
        if role == self.WatchedRole:
            return item.watched
        if role == self.PosterRole:
            return image_url(item.poster)
        return None

    def roleNames(self) -> dict[int, QByteArray]:
        return {
            self.ItemIdRole: QByteArray(b"itemId"),
            self.TitleRole: QByteArray(b"title"),
            self.SubtitleRole: QByteArray(b"subtitle"),
            self.KindRole: QByteArray(b"kind"),
            self.WatchedRole: QByteArray(b"watched"),
            self.PosterRole: QByteArray(b"poster"),
        }

    def set_items(self, items: list[MediaItem]) -> None:
        self.beginResetModel()
        self._items = list(items)
        self.endResetModel()

    def item_at(self, row: int) -> MediaItem | None:
        return self._items[row] if 0 <= row < len(self._items) else None

    @Slot(int, result="QVariantMap")
    def get(self, row: int) -> dict[str, Any]:
        item = self.item_at(row)
        if item is None:
            return {}
        return {
            "itemId": item.id,
            "title": item.title,
            "subtitle": describe(item),
            "kind": str(item.kind),
            "year": item.year or 0,
            "watched": item.watched,
            "poster": image_url(item.poster),
            "backdrop": image_url(item.backdrop),
            "overview": item.overview or "",
            "details": details(item),
            "cast": ", ".join(item.cast),
            # Only movies and shows come from TMDB, album covers are local
            "fromTmdb": item.kind != MediaKind.TRACK and bool(item.overview or item.genres),
        }
