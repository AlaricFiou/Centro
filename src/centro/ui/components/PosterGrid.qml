import QtQuick
import Centro.Ui

FocusScope {
    id: root

    property alias model: repeater.model
    property int columns: 4
    property int currentIndex: 0

    signal activated(int index)
    signal focusMoved(Item item)

    implicitWidth: grid.implicitWidth
    implicitHeight: grid.implicitHeight

    function focusIndex(index) {
        const item = repeater.itemAt(index)
        if (!item) return
        currentIndex = index
        item.forceActiveFocus()
        focusMoved(item)
    }

    function focusFirst() { focusIndex(0) }
    function restoreFocus() { focusIndex(currentIndex) }

    function move(from, direction) {
        const last = repeater.count - 1
        let target = from
        if (direction === "left" && from % columns > 0)
            target = from - 1
        else if (direction === "right" && from % columns < columns - 1)
            target = from + 1
        else if (direction === "up")
            target = from - columns
        else if (direction === "down") {
            target = from + columns
            // partial last row: land on the last item instead of nowhere
            if (target > last && Math.floor(from / columns) < Math.floor(last / columns))
                target = last
        }
        focusIndex(target)
    }

    Grid {
        id: grid
        columns: root.columns
        spacing: Theme.spacing.medium

        Repeater {
            id: repeater
            delegate: PosterCard {
                onNavigate: direction => root.move(index, direction)
                onActivated: root.activated(index)
            }
        }
    }
}
