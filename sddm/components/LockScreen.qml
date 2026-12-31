import QtQuick
import QtQuick.Layouts

Item {
    id: lockScreen
    signal loginRequested

    readonly property var locale: Config.dateLocale ? Qt.locale(Config.dateLocale) : Qt.locale()

    ColumnLayout {
        anchors.top: parent.top
        anchors.topMargin: 1
        anchors.horizontalCenter: parent.horizontalCenter
        spacing: -60

        Text {
            id: timeText
            renderType: Text.NativeRendering
            textFormat: Text.PlainText
            antialiasing: false
            Layout.alignment: Qt.AlignHCenter
            font.pixelSize: 160 * Config.scale
            font.family: Config.font
            color: Config.light

            Text {
                renderType: Text.NativeRendering
                textFormat: Text.PlainText
                antialiasing: false
                z: -1
                x: 8
                y: 8
                text: parent.text
                font: parent.font
                color: Config.ink
            }
        }

        Text {
            id: dateText
            renderType: Text.NativeRendering
            textFormat: Text.PlainText
            antialiasing: false
            Layout.alignment: Qt.AlignHCenter
            font.pixelSize: 30 * Config.scale
            font.family: Config.font
            color: Config.light

            Text {
                renderType: Text.NativeRendering
                textFormat: Text.PlainText
                antialiasing: false
                z: -1
                x: 3
                y: 3
                text: parent.text
                font: parent.font
                color: Config.ink
            }
        }

        Timer {
            interval: 1000
            repeat: true
            running: lockScreen.enabled
            triggeredOnStart: true
            onTriggered: {
                var now = new Date();
                timeText.text = now.toLocaleString(lockScreen.locale, Config.clockFormat);
                dateText.text = now.toLocaleString(lockScreen.locale, Config.dateFormat);
            }
        }
    }

    ColumnLayout {
        anchors.bottom: parent.bottom
        anchors.bottomMargin: lockScreen.height > 0 ? lockScreen.height / 10 : 50
        anchors.horizontalCenter: parent.horizontalCenter
        spacing: 8

        PixelIcon {
            Layout.alignment: Qt.AlignHCenter
            source: Config.getIcon("enter.svg")
            width: 24 * Config.scale
            height: width
            color: Config.light
        }

        Text {
            renderType: Text.NativeRendering
            textFormat: Text.PlainText
            antialiasing: false
            Layout.alignment: Qt.AlignHCenter
            font.pixelSize: 20 * Config.scale
            font.family: Config.font
            color: Config.light
            text: Config.lockMessage

            Text {
                renderType: Text.NativeRendering
                textFormat: Text.PlainText
                antialiasing: false
                z: -1
                x: 2
                y: 2
                text: parent.text
                font: parent.font
                color: Config.ink
            }

            SequentialAnimation on opacity {
                running: Config.animations && lockScreen.enabled
                loops: Animation.Infinite
                PauseAnimation { duration: 900 }
                PropertyAction { value: 0.35 }
                PauseAnimation { duration: 500 }
                PropertyAction { value: 1.0 }
            }
        }
    }

    MouseArea {
        z: -1
        anchors.fill: parent
        onClicked: lockScreen.loginRequested()
    }

    Keys.onPressed: function (event) {
        if (event.key === Qt.Key_CapsLock)
            root.capsLockOn = !root.capsLockOn;
        if (event.key === Qt.Key_Escape) {
            event.accepted = false;
            return;
        }
        lockScreen.loginRequested();
        event.accepted = true;
    }
}
