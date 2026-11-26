import QtQuick
import QtQuick.Window

Window {
    visible: true
    visibility: windowed ? Window.Windowed : Window.FullScreen
    width: 1280
    height: 720
    title: "Centro"
    color: "#0f1115"

    Text {
        anchors.centerIn: parent
        text: "Centro"
        color: "white"
        font.pixelSize: 72
        font.bold: true
    }
}
