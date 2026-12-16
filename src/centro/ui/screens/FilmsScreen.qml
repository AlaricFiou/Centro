import QtQuick
import QtQuick.Controls
import Centro.Ui
import "../components"

FocusScope {
    id: root

    Accessible.role: Accessible.Pane
    Accessible.name: qsTr("Films")

    StackView.onActivated: grid.restoreFocus()

    function ensureVisible(item) {
        const y = item.mapToItem(scroller.contentItem, 0, 0).y
        const margin = Theme.spacing.medium
        if (y < scroller.contentY)
            scroller.contentY = y - margin
        else if (y + item.height > scroller.contentY + scroller.height)
            scroller.contentY = y + item.height - scroller.height + margin
    }

    Text {
        id: heading
        x: Theme.spacing.large
        y: Theme.spacing.large
        text: qsTr("Films")
        color: Theme.colors.text
        font.family: Theme.fonts.family
        font.pixelSize: Theme.fonts.sizeTitle
        font.bold: true
        Accessible.role: Accessible.Heading
        Accessible.name: text
    }

    Flickable {
        id: scroller
        anchors.top: heading.bottom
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
            x: Theme.spacing.medium      // room for the focus scale-up
            y: Theme.spacing.medium
            columns: Math.max(1, Math.floor(
                (scroller.width - Theme.spacing.medium) / (Theme.sizes.cardWidth + Theme.spacing.medium)))
            model: catalog.movies
            onFocusMoved: item => root.ensureVisible(item)
            onActivated: index => root.StackView.view.push(
                Qt.resolvedUrl("MediaDetail.qml"), { item: catalog.movies.get(index) })
        }
    }
}
