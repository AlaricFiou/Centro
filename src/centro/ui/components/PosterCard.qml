import QtQuick
import Centro.Ui

Rectangle {
    id: card

    required property int index
    required property string title
    required property string subtitle

    signal navigate(string direction)
    signal activated()

    width: Theme.sizes.cardWidth
    height: Theme.sizes.cardHeight
    radius: Theme.radius.card
    color: Theme.colors.surface
    border.width: activeFocus ? Theme.sizes.focusBorder : 0
    border.color: Theme.colors.focus
    scale: activeFocus ? Theme.sizes.focusScale : 1.0
    z: activeFocus ? 1 : 0
    activeFocusOnTab: true

    Behavior on scale { NumberAnimation { duration: 120 } }

    Accessible.role: Accessible.ListItem
    Accessible.name: title
    Accessible.description: subtitle

    Keys.onLeftPressed: card.navigate("left")
    Keys.onRightPressed: card.navigate("right")
    Keys.onUpPressed: card.navigate("up")
    Keys.onDownPressed: card.navigate("down")
    Keys.onReturnPressed: card.activated()
    Keys.onEnterPressed: card.activated()

    Column {
        anchors.centerIn: parent
        width: parent.width - 2 * Theme.spacing.medium
        spacing: Theme.spacing.small

        Text {
            width: parent.width
            text: card.title
            color: Theme.colors.text
            font.family: Theme.fonts.family
            font.pixelSize: Theme.fonts.sizeBody
            font.bold: true
            wrapMode: Text.WordWrap
            horizontalAlignment: Text.AlignHCenter
            Accessible.ignored: true
        }
        Text {
            width: parent.width
            text: card.subtitle
            color: Theme.colors.textMuted
            font.family: Theme.fonts.family
            font.pixelSize: Theme.fonts.sizeCaption
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
            Accessible.ignored: true
        }
    }
}
