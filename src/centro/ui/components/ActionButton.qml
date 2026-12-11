import QtQuick
import Centro.Ui

Rectangle {
    id: button

    property string text
    property string description: ""
    signal activated()

    implicitWidth: label.implicitWidth + 2 * Theme.spacing.large
    implicitHeight: label.implicitHeight + 2 * Theme.spacing.medium
    radius: Theme.radius.card
    color: Theme.colors.surface
    border.width: activeFocus ? Theme.sizes.focusBorder : 0
    border.color: Theme.colors.focus
    scale: activeFocus ? Theme.sizes.focusScale : 1.0
    activeFocusOnTab: true

    Behavior on scale { NumberAnimation { duration: 120 } }

    Accessible.role: Accessible.ListItem   // same role as the cards (see SP2); to verify with Orca
    Accessible.name: text
    Accessible.description: description

    Keys.onReturnPressed: button.activated()
    Keys.onEnterPressed: button.activated()

    Text {
        id: label
        anchors.centerIn: parent
        text: button.text
        color: Theme.colors.text
        font.family: Theme.fonts.family
        font.pixelSize: Theme.fonts.sizeBody
        font.bold: true
        Accessible.ignored: true
    }
}
