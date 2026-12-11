import QtQuick
import QtQuick.Controls
import Centro.Ui
import "../components"

FocusScope {
    id: root

    property var item: ({})

    Accessible.role: Accessible.Pane
    Accessible.name: item.title ? item.title : ""

    StackView.onActivated: playButton.forceActiveFocus()

    Item {
        id: content
        anchors.centerIn: parent
        width: poster.width + Theme.spacing.large + info.width
        height: poster.height

        // Fallback visual until enrichment provides a real poster.
        Rectangle {
            id: poster
            width: Theme.sizes.cardWidth * 1.5
            height: Theme.sizes.cardHeight * 1.5
            radius: Theme.radius.card
            color: Theme.colors.surface
            Accessible.ignored: true

            Text {
                anchors.centerIn: parent
                text: root.item.title ? root.item.title.charAt(0) : ""
                color: Theme.colors.textMuted
                font.family: Theme.fonts.family
                font.pixelSize: Theme.fonts.sizeTitle * 3
                font.bold: true
                Accessible.ignored: true
            }
        }

        Column {
            id: info
            x: poster.width + Theme.spacing.large
            width: Theme.sizes.cardWidth * 3
            anchors.verticalCenter: parent.verticalCenter
            spacing: Theme.spacing.medium

            Text {
                width: parent.width
                text: root.item.title ? root.item.title : ""
                color: Theme.colors.text
                font.family: Theme.fonts.family
                font.pixelSize: Theme.fonts.sizeTitle
                font.bold: true
                wrapMode: Text.WordWrap
                Accessible.ignored: true
            }
            Text {
                width: parent.width
                text: root.item.subtitle ? root.item.subtitle : ""
                color: Theme.colors.textMuted
                font.family: Theme.fonts.family
                font.pixelSize: Theme.fonts.sizeBody
                Accessible.ignored: true
            }
            ActionButton {
                id: playButton
                text: qsTr("Lire")
                // The title is read with the button: the screen reader user arrives straight on it.
                description: root.item.title ? root.item.title + ", " + root.item.subtitle : ""
                // onActivated: wired to the player once P01 is merged
            }
        }
    }
}
