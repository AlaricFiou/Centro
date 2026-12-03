import QtQuick

Window {
    id: root
    visible: true
    width: 1280; height: 720
    color: "#101418"
    title: "Centro"

    readonly property int cols: 4

    ListModel {
        id: movies
        ListElement { title: "Big Buck Bunny"; year: 2008 }
        ListElement { title: "Sintel"; year: 2010 }
        ListElement { title: "Tears of Steel"; year: 2012 }
        ListElement { title: "Elephants Dream"; year: 2006 }
        ListElement { title: "Cosmos Laundromat"; year: 2015 }
        ListElement { title: "Spring"; year: 2019 }
        ListElement { title: "Sprite Fright"; year: 2021 }
        ListElement { title: "Charge"; year: 2022 }
    }

    FocusScope {
        id: scope
        anchors.fill: parent
        focus: true

        function move(from, delta) {
            const target = rep.itemAt(from + delta)
            if (target) target.forceActiveFocus()
        }

        Component.onCompleted: rep.itemAt(0).forceActiveFocus()

        Grid {
            anchors.centerIn: parent
            columns: root.cols
            spacing: 28

            Repeater {
                id: rep
                model: movies
                delegate: Rectangle {
                    required property int index
                    required property string title
                    required property int year

                    width: 240; height: 160; radius: 12
                    color: "#1e2630"
                    border.width: activeFocus ? 6 : 0
                    border.color: "#ffd166"
                    scale: activeFocus ? 1.08 : 1.0
                    activeFocusOnTab: true

                    Accessible.role: Accessible.Button
                    Accessible.name: title
                    Accessible.description: qsTr("Film, %1").arg(year)
                    Accessible.focusable: true

                    Keys.onLeftPressed: if (index % root.cols > 0) scope.move(index, -1)
                    Keys.onRightPressed: if (index % root.cols < root.cols - 1) scope.move(index, 1)
                    Keys.onUpPressed: scope.move(index, -root.cols)
                    Keys.onDownPressed: scope.move(index, root.cols)

                    Text {
                        anchors.centerIn: parent
                        text: title
                        color: "white"
                        font.pixelSize: 24
                    }
                }
            }
        }
    }
}
