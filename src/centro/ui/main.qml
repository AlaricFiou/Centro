import QtQuick
import QtQuick.Controls
import Centro.Ui
import "screens"

Window {
    visible: true
    visibility: windowed ? Window.Windowed : Window.FullScreen
    width: 1280
    height: 720
    title: "Centro"
    color: Theme.colors.background

    StackView {
        id: stack
        anchors.fill: parent
        focus: true
        initialItem: HomeScreen {}

        function back() {
            if (depth > 1) pop()
        }

        Keys.onEscapePressed: back()
        Keys.onBackPressed: back()
        Keys.onPressed: event => {
            if (event.key === Qt.Key_Backspace) {
                back()
                event.accepted = true
            }
        }
    }
}
