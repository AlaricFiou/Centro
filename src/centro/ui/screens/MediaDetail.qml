import QtQuick
import QtQuick.Controls
import Centro.Ui
import "../components"

FocusScope {
    id: root

    property var item: ({})

    Accessible.role: Accessible.Pane
    Accessible.name: item.title ? item.title : ""
    Accessible.description: item.overview ? item.overview : ""

    property real resumeAt: 0

    function refreshResume() {
        resumeAt = root.item.itemId ? playback.resumePosition(root.item.itemId) : 0
    }

    Connections {
        target: playback
        function onStateChanged() { root.refreshResume() }
    }

    StackView.onActivated: {
        refreshResume()
        playButton.forceActiveFocus()
    }

    // TMDB background, faded so the text stays readable on top of it
    Image {
        anchors.fill: parent
        source: root.item.backdrop ? root.item.backdrop : ""
        fillMode: Image.PreserveAspectCrop
        asynchronous: true
        opacity: 0.25
        Accessible.ignored: true
    }

    Item {
        id: content
        anchors.centerIn: parent
        width: poster.width + Theme.spacing.large + info.width
        height: Math.max(poster.height, info.height)

        Rectangle {
            id: poster
            anchors.verticalCenter: parent.verticalCenter
            width: Theme.sizes.cardWidth * 1.5
            height: Theme.sizes.cardHeight * 1.5
            radius: Theme.radius.card
            color: Theme.colors.surface
            Accessible.ignored: true

            Image {
                id: posterImage
                anchors.fill: parent
                source: root.item.poster ? root.item.poster : ""
                fillMode: root.item.kind === "track" ? Image.PreserveAspectFit
                                                     : Image.PreserveAspectCrop
                asynchronous: true
                clip: true
                Accessible.ignored: true
            }

            // First letter when there is no poster
            Text {
                visible: posterImage.status !== Image.Ready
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
            // Genres and runtime, for example "Animation · Fantastique · 15 min"
            Text {
                width: parent.width
                visible: text !== ""
                text: root.item.details ? root.item.details : ""
                color: Theme.colors.textMuted
                font.family: Theme.fonts.family
                font.pixelSize: Theme.fonts.sizeBody
                wrapMode: Text.WordWrap
                Accessible.ignored: true
            }
            Text {
                width: parent.width
                visible: text !== ""
                text: root.item.overview ? root.item.overview : ""
                color: Theme.colors.text
                font.family: Theme.fonts.family
                font.pixelSize: Theme.fonts.sizeBody
                wrapMode: Text.WordWrap
                maximumLineCount: 6
                elide: Text.ElideRight
                Accessible.ignored: true
            }
            Text {
                width: parent.width
                visible: root.item.cast ? true : false
                text: root.item.cast ? qsTr("Avec ") + root.item.cast : ""
                color: Theme.colors.textMuted
                font.family: Theme.fonts.family
                font.pixelSize: Theme.fonts.sizeBody
                wrapMode: Text.WordWrap
                Accessible.ignored: true
            }
            ActionButton {
                id: playButton
                text: root.resumeAt > 5 ? qsTr("Reprendre") : qsTr("Lire")
                description: root.item.title ? root.item.title + ", " + root.item.subtitle : ""
                onActivated: playback.play(root.item.itemId)
            }
            Text {
                width: parent.width
                visible: playback.error !== ""
                text: playback.error
                color: Theme.colors.error
                font.family: Theme.fonts.family
                font.pixelSize: Theme.fonts.sizeBody
                wrapMode: Text.WordWrap
            }
        }
    }
}
