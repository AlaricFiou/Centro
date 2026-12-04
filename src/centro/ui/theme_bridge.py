"""Exposes the validated theme to QML as the `Theme` singleton."""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import Property, QObject
from PySide6.QtQml import qmlRegisterSingletonInstance

from centro.ui.theme import Theme

QML_URI = "Centro.Ui"


class ThemeBridge(QObject):
    def __init__(self, theme: Theme, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._theme = theme

    @Property("QVariantMap", constant=True)
    def colors(self) -> dict[str, Any]:
        return self._theme["colors"]

    @Property("QVariantMap", constant=True)
    def fonts(self) -> dict[str, Any]:
        return self._theme["fonts"]

    @Property("QVariantMap", constant=True)
    def sizes(self) -> dict[str, Any]:
        return self._theme["sizes"]

    @Property("QVariantMap", constant=True)
    def spacing(self) -> dict[str, Any]:
        return self._theme["spacing"]

    @Property("QVariantMap", constant=True)
    def radius(self) -> dict[str, Any]:
        return self._theme["radius"]


def register_theme(theme: Theme, parent: QObject | None = None) -> ThemeBridge:
    """Register the `Theme` singleton; `parent` owns it and keeps it alive."""
    bridge = ThemeBridge(theme, parent)
    qmlRegisterSingletonInstance(ThemeBridge, QML_URI, 1, 0, "Theme", bridge)
    return bridge
