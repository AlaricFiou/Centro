import QtQuick
import Centro.Ui

FocusScope {
    id: root

    property alias model: repeater.model
    property int columns: 4

    signal activated(int index)

    implicitWidth: grid.implicitWidth
    implicitHeight: grid.implicitHeight

    function focusFirst() {
        const first = repeater.itemAt(0)
        if (first) first.forceActiveFocus()
    }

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
        const item = repeater.itemAt(target)
        if (item) item.forceActiveFocus()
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
