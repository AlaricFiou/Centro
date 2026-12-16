from PySide6.QtCore import QUrl
from PySide6.QtQml import QQmlComponent, QQmlEngine

from centro.ui.theme import load_theme
from centro.ui.theme_bridge import ThemeBridge, register_theme


def test_bridge_exposes_every_section(qapp) -> None:
    bridge = ThemeBridge(load_theme())
    assert bridge.property("colors")["text"] == "#F2F5F8"
    assert bridge.property("sizes")["focusScale"] == 1.08


def test_qml_reads_the_singleton(qapp) -> None:
    register_theme(load_theme(), parent=qapp)
    engine = QQmlEngine()
    component = QQmlComponent(engine)
    component.setData(
        b"import QtQuick\nimport Centro.Ui\nQtObject { property string c: Theme.colors.text }",
        QUrl(),
    )
    obj = component.create()
    assert obj is not None, component.errors()
    assert obj.property("c") == "#F2F5F8"
