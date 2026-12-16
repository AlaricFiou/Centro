import QtQuick
import QtQuick.Controls
import Centro.Ui

FocusScope {
    id: root

    property string heading: ""

    Accessible.role: Accessible.Pane
    Accessible.name: heading + qsTr(" : bientôt disponible")

    StackView.onActivated: root.forceActiveFocus()

    Text {
        anchors.centerIn: parent
        text: root.heading + "\n" + qsTr("Bientôt disponible")
        horizontalAlignment: Text.AlignHCenter
        color: Theme.colors.textMuted
        font.family: Theme.fonts.family
        font.pixelSize: Theme.fonts.sizeTitle
        Accessible.ignored: true
    }
}
