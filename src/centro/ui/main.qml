import QtQuick
import Centro.Ui
import QtQuick.Window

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

    ListModel {
        id: demoModel
        ListElement { title: "Big Buck Bunny"; subtitle: "Film, 2008" }
        ListElement { title: "Sintel"; subtitle: "Film, 2010" }
        ListElement { title: "Tears of Steel"; subtitle: "Film, 2012" }
        ListElement { title: "Elephants Dream"; subtitle: "Film, 2006" }
        ListElement { title: "Spring"; subtitle: "Film, 2019" }
    }

    PosterGrid {
        id: grid
        anchors.centerIn: parent
        model: demoModel
        Component.onCompleted: focusFirst()
    }
}
