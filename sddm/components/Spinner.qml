import QtQuick

Item {
    id: spinnerContainer
    property int step: 0
    width: content.width
    height: content.height

    Timer {
        interval: 160
        repeat: true
        running: spinnerContainer.visible && Config.animations
        onTriggered: spinnerContainer.step = (spinnerContainer.step + 1) % 4
    }

    Column {
        id: content
        spacing: 4
        Row {
            anchors.horizontalCenter: parent.horizontalCenter
            spacing: 8
            topPadding: 8
            Repeater {
                model: 4
                Item {
                    width: 12
                    height: 12
                    Rectangle {
                        width: 12
                        height: 12
                        y: spinnerContainer.step === index ? -8 : 0
                        color: spinnerContainer.step === index ? Config.accentDark : Config.ink
                    }
                }
            }
        }
        Text {
            renderType: Text.NativeRendering
            textFormat: Text.PlainText
            antialiasing: false
            anchors.horizontalCenter: parent.horizontalCenter
            text: Config.spinnerText
            color: Config.ink
            font.pixelSize: 20 * Config.scale
            font.family: Config.font
        }
    }
}
