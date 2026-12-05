import QtQuick
import Centro.Ui
import "../components"

FocusScope {
    id: root

    function visibleRows() {
        return [resumeRow, recentRow, sectionsRow].filter(r => r.visible)
    }

    function ensureVisible(item) {
        const margin = Theme.spacing.medium
        if (item.y < scroller.contentY)
            scroller.contentY = item.y - margin
        else if (item.y + item.height > scroller.contentY + scroller.height)
            scroller.contentY = item.y + item.height - scroller.height + margin
    }

    function moveRow(from, step) {
        const rows = visibleRows()
        const target = rows.indexOf(from) + step
        if (target < 0 || target >= rows.length) return
        rows[target].focusAt(from.currentIndex)   // keep the column when possible
        ensureVisible(rows[target])
    }

    Component.onCompleted: visibleRows()[0].focusAt(0)

    ListModel {
        id: sections
        ListElement { title: "Films"; subtitle: "Ouvrir la rubrique" }
        ListElement { title: "Séries"; subtitle: "Ouvrir la rubrique" }
        ListElement { title: "Musique"; subtitle: "Ouvrir la rubrique" }
        ListElement { title: "Extensions"; subtitle: "Ouvrir la rubrique" }
        ListElement { title: "Paramètres"; subtitle: "Ouvrir la rubrique" }
    }

    Flickable {
        id: scroller
        anchors.fill: parent
        interactive: false
        contentWidth: width
        contentHeight: column.height + 2 * Theme.spacing.large
        Behavior on contentY { NumberAnimation { duration: 150 } }

        Column {
            id: column
            x: Theme.spacing.large
            y: Theme.spacing.large
            width: scroller.width - 2 * Theme.spacing.large
            spacing: Theme.spacing.medium

            PosterRow {
                id: resumeRow
                width: parent.width
                heading: "Reprendre la lecture"
                model: home.resume
                visible: count > 0
                onMoveRow: step => root.moveRow(resumeRow, step)
            }
            PosterRow {
                id: recentRow
                width: parent.width
                heading: "Derniers ajouts"
                model: home.recent
                visible: count > 0
                onMoveRow: step => root.moveRow(recentRow, step)
            }
            PosterRow {
                id: sectionsRow
                width: parent.width
                heading: "Parcourir"
                model: sections
                itemHeight: Theme.sizes.cardHeight / 3
                onMoveRow: step => root.moveRow(sectionsRow, step)
            }
        }
    }
}
