import QtQuick
import QtQuick.Controls
import Centro.Ui

FocusScope {
    id: root

    Accessible.role: Accessible.Pane
    Accessible.name: qsTr("Télécommande")

    StackView.onActivated: root.forceActiveFocus()

    Row {
        anchors.centerIn: parent
        spacing: Theme.spacing.large * 2

        Image {
            width: 360
            height: 360
            source: pairing.qrCode
            sourceSize: Qt.size(360, 360)
            smooth: false
            Accessible.role: Accessible.Graphic
            Accessible.name: qsTr("QR code vers %1").arg(pairing.url)
        }

        Column {
            anchors.verticalCenter: parent.verticalCenter
            spacing: Theme.spacing.medium

            Text {
                text: qsTr("Télécommande")
                color: Theme.colors.text
                font.family: Theme.fonts.family
                font.pixelSize: Theme.fonts.sizeTitle
                font.bold: true
                Accessible.role: Accessible.Heading
                Accessible.name: text
            }
            Text {
                width: 420
                wrapMode: Text.WordWrap
                text: qsTr("1. Connectez le téléphone au même réseau.\n2. Scannez le QR code ou ouvrez :\n%1\n3. Saisissez ce code :").arg(pairing.url)
                color: Theme.colors.text
                font.family: Theme.fonts.family
                font.pixelSize: Theme.fonts.sizeTitle * 0.6
                Accessible.name: text
            }
            Text {
                text: pairing.pin
                color: Theme.colors.text
                font.family: Theme.fonts.family
                font.pixelSize: Theme.fonts.sizeTitle * 1.6
                font.bold: true
                font.letterSpacing: 8
                Accessible.name: qsTr("Code : %1").arg(pairing.pin.split("").join(" "))
            }
        }
    }
}
