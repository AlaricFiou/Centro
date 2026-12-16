import QtQuick
import Centro.Ui

Rectangle {
    id: card

    required property int index
    required property string title
    required property string subtitle
    // The whole row of the model. Rows without kind or poster (like the menu) still work
    required property var model
    readonly property string kind: model.kind ?? ""
    // file:// address of the poster or album cover, empty when there is none
    readonly property string poster: model.poster ?? ""

    signal navigate(string direction)
    signal activated()

    readonly property bool hasPicture: picture.status === Image.Ready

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

    Image {
        id: picture
        // Inside the focus border so the border stays visible
        anchors.fill: parent
        anchors.margins: card.border.width
        source: card.poster
        // Posters fill the card, square album covers are shown whole
        fillMode: card.kind === "track" ? Image.PreserveAspectFit : Image.PreserveAspectCrop
        asynchronous: true
        clip: true
        visible: card.hasPicture
        Accessible.ignored: true
    }

    // A music cover does not show the track name, so the title stays under it
    Rectangle {
        visible: card.hasPicture && card.kind === "track"
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        anchors.margins: card.border.width
        height: trackTitle.implicitHeight + 2 * Theme.spacing.small
        color: Theme.colors.surface
        Accessible.ignored: true

        Text {
            id: trackTitle
            anchors.centerIn: parent
            width: parent.width - 2 * Theme.spacing.small
            text: card.title
            color: Theme.colors.text
            font.family: Theme.fonts.family
            font.pixelSize: Theme.fonts.sizeCaption
            font.bold: true
            elide: Text.ElideRight
            horizontalAlignment: Text.AlignHCenter
            Accessible.ignored: true
        }
    }

    Column {
        visible: !card.hasPicture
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
