import QtQuick
import Centro.Ui

FocusScope {
    id: row

    property string heading
    property alias model: list.model
    property real itemWidth: Theme.sizes.cardWidth
    property real itemHeight: Theme.sizes.cardHeight
    readonly property int count: list.count
    property alias currentIndex: list.currentIndex

    signal moveRow(int step)
    signal activated(int index)

    height: header.implicitHeight + Theme.spacing.small + list.height

    function focusAt(index) {
        if (list.count === 0) return
        list.currentIndex = Math.max(0, Math.min(index, list.count - 1))
        list.positionViewAtIndex(list.currentIndex, ListView.Contain)
        if (list.currentItem) list.currentItem.forceActiveFocus()
    }

    function handle(index, direction) {
        if (direction === "left") focusAt(index - 1)
        else if (direction === "right") focusAt(index + 1)
        else if (direction === "up") moveRow(-1)
        else if (direction === "down") moveRow(1)
    }

    Text {
        id: header
        text: row.heading
        color: Theme.colors.text
        font.family: Theme.fonts.family
        font.pixelSize: Theme.fonts.sizeTitle
        font.bold: true
        Accessible.role: Accessible.Heading
        Accessible.name: text
    }

    ListView {
        id: list
        anchors.top: header.bottom
        anchors.topMargin: Theme.spacing.small
        width: row.width
        height: row.itemHeight * Theme.sizes.focusScale + 2 * Theme.spacing.small
        orientation: ListView.Horizontal
        spacing: Theme.spacing.medium
        leftMargin: Theme.spacing.medium
        rightMargin: Theme.spacing.medium
        keyNavigationEnabled: false
        highlightMoveDuration: 0

        delegate: PosterCard {
            width: row.itemWidth
            height: row.itemHeight
            y: (list.height - height) / 2
            onNavigate: direction => row.handle(index, direction)
            onActivated: row.activated(index)
        }
    }
}
