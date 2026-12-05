import QtQuick
import Centro.Ui
import QtQuick.Window

import "screens"
import "components"

Window {
    visible: true
    visibility: windowed ? Window.Windowed : Window.FullScreen
    width: 1280
    height: 720
    title: "Centro"
    color: Theme.colors.background

    Text {
        anchors.centerIn: parent
        text: "Centro"
        color: "white"
        font.pixelSize: 72
        font.bold: true
    }

    PosterGrid {
        id: grid
        anchors.centerIn: parent
        model: demoModel
        Component.onCompleted: focusFirst()
    }

    HomeScreen {
        anchors.fill: parent
        focus: true
    }
}
