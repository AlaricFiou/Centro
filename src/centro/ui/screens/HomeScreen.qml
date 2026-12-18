import QtQuick
import QtQuick.Controls
import Centro.Ui
import "../components"

FocusScope {
    id: root

    property Item lastRow: null

    Accessible.role: Accessible.Pane
    Accessible.name: qsTr("Accueil")

    StackView.onActivated: {
        home.refresh()
        restoreFocus()
    }

    function visibleRows() {
        return [resumeRow, recentRow, sectionsRow].filter(r => r.visible)
    }

    function restoreFocus() {
        const row = (lastRow && lastRow.visible) ? lastRow : visibleRows()[0]
        row.focusAt(row.currentIndex)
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

    function openItem(item) {
        root.StackView.view.push(Qt.resolvedUrl("MediaDetail.qml"), { item: item })
    }

    function openSection(entry) {
        const stack = root.StackView.view
        if (entry.section === "movies")
            stack.push(Qt.resolvedUrl("FilmsScreen.qml"))
        else if (entry.section === "series")
            stack.push(Qt.resolvedUrl("GridScreen.qml"), { heading: entry.title, model: catalog.shows, group: "show" })
        else if (entry.section === "music")
            stack.push(Qt.resolvedUrl("GridScreen.qml"), { heading: entry.title, model: catalog.albums, group: "album" })
        else if (entry.section === "remote")
            stack.push(Qt.resolvedUrl("RemoteScreen.qml"))
        else
            stack.push(Qt.resolvedUrl("PlaceholderScreen.qml"), { heading: entry.title })
    }

    ListModel {
        id: sections
        ListElement { title: "Films"; subtitle: "Ouvrir la rubrique"; section: "movies" }
        ListElement { title: "Séries"; subtitle: "Ouvrir la rubrique"; section: "series" }
        ListElement { title: "Musique"; subtitle: "Ouvrir la rubrique"; section: "music" }
        ListElement { title: "Extensions"; subtitle: "Ouvrir la rubrique"; section: "extensions" }
        ListElement { title: "Télécommande"; subtitle: "Appairer un téléphone"; section: "remote" }
        ListElement { title: "Paramètres"; subtitle: "Ouvrir la rubrique"; section: "settings" }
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
                onActiveFocusChanged: if (activeFocus) root.lastRow = resumeRow
                onActivated: index => root.openItem(home.resume.get(index))
            }
            PosterRow {
                id: recentRow
                width: parent.width
                heading: "Derniers ajouts"
                model: home.recent
                visible: count > 0
                onMoveRow: step => root.moveRow(recentRow, step)
                onActiveFocusChanged: if (activeFocus) root.lastRow = recentRow
                onActivated: index => root.openItem(home.recent.get(index))
            }
            PosterRow {
                id: sectionsRow
                width: parent.width
                heading: "Parcourir"
                model: sections
                itemHeight: Theme.sizes.cardHeight / 3
                onMoveRow: step => root.moveRow(sectionsRow, step)
                onActiveFocusChanged: if (activeFocus) root.lastRow = sectionsRow
                onActivated: index => root.openSection(sections.get(index))
            }
        }
    }
}
