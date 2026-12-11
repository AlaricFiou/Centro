import QtQuick
import Centro.Ui
import "screens"

Window {
    visible: true
    visibility: windowed ? Window.Windowed : Window.FullScreen
    width: 1280
    height: 720
    title: "Centro"
    color: Theme.colors.background

    HomeScreen {
        anchors.fill: parent
        focus: true
    }
}
