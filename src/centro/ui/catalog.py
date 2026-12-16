"""Data behind the catalogue screens: movies, series and albums."""

from __future__ import annotations

from pathlib import PurePath
from typing import Protocol

from PySide6.QtCore import Property, QObject, Slot

from centro.core.models import MediaItem, MediaKind
from centro.ui.media_model import MediaListModel


class CatalogLibrary(Protocol):
    def list_items(self, kind: MediaKind | None = None) -> list[MediaItem]: ...


def _album_key(track: MediaItem) -> str:
    # The folder is the album until audio tags are read (C03.3)
    return str(PurePath(track.path).parent)


def _group(key: str, title: str, subtitle: str | None = None) -> MediaItem:
    """A card standing for a whole series or album, never played itself."""
    return MediaItem(key, MediaKind.EPISODE, title, "", show_title=subtitle)


class CatalogData(QObject):
    def __init__(self, library: CatalogLibrary, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._library = library
        self._movies = MediaListModel(parent=self)
        self._shows = MediaListModel(parent=self)
        self._albums = MediaListModel(parent=self)
        self._episodes = MediaListModel(parent=self)
        self._tracks = MediaListModel(parent=self)
        self.refresh()

    @Slot()
    def refresh(self) -> None:
        self._movies.set_items(self._library.list_items(MediaKind.MOVIE))

        names = {e.show_title for e in self._library.list_items(MediaKind.EPISODE) if e.show_title}
        self._shows.set_items([_group(n, n) for n in sorted(names, key=str.lower)])

        keys = {_album_key(t) for t in self._library.list_items(MediaKind.TRACK)}
        albums = [_group(k, PurePath(k).name, PurePath(k).parent.name) for k in keys]
        self._albums.set_items(sorted(albums, key=lambda a: a.title.lower()))

    @Slot(str, result=QObject)
    def episodes(self, show: str) -> QObject:
        found = [e for e in self._library.list_items(MediaKind.EPISODE) if e.show_title == show]
        found.sort(key=lambda e: (e.season or 0, e.episode or 0))
        self._episodes.set_items(found)
        return self._episodes

    @Slot(str, result=QObject)
    def tracks(self, album: str) -> QObject:
        found = [t for t in self._library.list_items(MediaKind.TRACK) if _album_key(t) == album]
        self._tracks.set_items(sorted(found, key=lambda t: t.path))
        return self._tracks

    @Property(QObject, constant=True)
    def movies(self) -> QObject:
        return self._movies

    @Property(QObject, constant=True)
    def shows(self) -> QObject:
        return self._shows

    @Property(QObject, constant=True)
    def albums(self) -> QObject:
        return self._albums
