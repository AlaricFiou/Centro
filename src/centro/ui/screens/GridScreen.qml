import QtQuick
import QtQuick.Controls
import Centro.Ui
import "../components"

FocusScope {
    id: root

    property string heading: ""
    property var model
    property string group: ""   // "show", "album", or "" for playable items

    Accessible.role: Accessible.Pane
    Accessible.name: heading

    StackView.onActivated: grid.restoreFocus()

    function open(index) {
        const entry = root.model.get(index)
        const stack = root.StackView.view
        if (root.group === "")
            stack.push(Qt.resolvedUrl("MediaDetail.qml"), { item: entry })
        else
            stack.push(Qt.resolvedUrl("GridScreen.qml"), {
                heading: entry.title,
                model: root.group === "show" ? catalog.episodes(entry.itemId)
                                             : catalog.tracks(entry.itemId)
            })
    }

    function ensureVisible(item) {
        const y = item.mapToItem(scroller.contentItem, 0, 0).y
        const margin = Theme.spacing.medium
        if (y < scroller.contentY)
            scroller.contentY = y - margin
        else if (y + item.height > scroller.contentY + scroller.height)
            scroller.contentY = y + item.height - scroller.height + margin
    }

    Text {
        id: title
        x: Theme.spacing.large
        y: Theme.spacing.large
        text: root.heading
        color: Theme.colors.text
        font.family: Theme.fonts.family
        font.pixelSize: Theme.fonts.sizeTitle
        font.bold: true
        Accessible.role: Accessible.Heading
        Accessible.name: text
    }

    Flickable {
        id: scroller
        anchors.top: title.bottom
        anchors.topMargin: Theme.spacing.medium
        anchors.left: parent.left
        anchors.leftMargin: Theme.spacing.large
        anchors.right: parent.right
        anchors.rightMargin: Theme.spacing.large
        anchors.bottom: parent.bottom
        clip: true
        interactive: false
        contentWidth: width
        contentHeight: grid.height + 2 * Theme.spacing.medium
        Behavior on contentY { NumberAnimation { duration: 150 } }

        PosterGrid {
            id: grid
            x: Theme.spacing.medium
            y: Theme.spacing.medium
            columns: Math.max(1, Math.floor(
                (scroller.width - Theme.spacing.medium) / (Theme.sizes.cardWidth + Theme.spacing.medium)))
            model: root.model
            onFocusMoved: item => root.ensureVisible(item)
            onActivated: index => root.open(index)
        }
    }
}
