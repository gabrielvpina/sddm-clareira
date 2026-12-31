import QtQuick
import QtQuick.Controls

Item {
    id: input

    signal accepted

    property string placeholder: ""
    property alias input: textField
    property bool isPassword: false
    property alias text: textField.text
    property string icon: ""

    width: 296 * Config.scale
    height: 56 * Config.scale

    TextField {
        id: textField
        renderType: Text.NativeRendering
        antialiasing: false
        anchors.fill: parent
        color: masked ? "transparent" : Config.ink
        enabled: input.enabled
        echoMode: input.isPassword ? TextInput.Password : TextInput.Normal
        passwordCharacter: "•"
        maximumLength: 256
        activeFocusOnTab: true
        selectByMouse: !input.isPassword
        verticalAlignment: TextField.AlignVCenter
        font.family: Config.font
        font.pixelSize: 20 * Config.scale
        font.letterSpacing: masked ? 6 : 0
        readonly property bool masked: input.isPassword && text.length > 0
        leftPadding: placeholderLabel.x
        rightPadding: 10
        onAccepted: input.accepted()

        cursorDelegate: Item {
            id: cursorItem
            visible: textField.activeFocus
            width: 4
            Rectangle {
                width: 4
                height: 24
                y: Math.round((textField.cursorRectangle.height - height) / 2)
                color: Config.ink
                SequentialAnimation on opacity {
                    running: cursorItem.visible && Config.animations
                    loops: Animation.Infinite
                    PropertyAction { value: 1.0 }
                    PauseAnimation { duration: 550 }
                    PropertyAction { value: 0.0 }
                    PauseAnimation { duration: 450 }
                }
            }
        }

        background: PixelFrame {
            fill: Config.field
            ink: textField.activeFocus ? Config.focus : Config.ink
            sunken: true
        }

        // Password drawn as pixel squares instead of font glyphs
        Item {
            anchors.fill: parent
            anchors.leftMargin: textField.leftPadding
            anchors.rightMargin: textField.rightPadding
            clip: true
            visible: textField.masked
            Repeater {
                model: textField.masked ? textField.length : 0
                Rectangle {
                    readonly property real step: textField.contentWidth / Math.max(1, textField.length)
                    x: Math.round(textField.cursorRectangle.x - textField.leftPadding - (textField.cursorPosition - index) * step)
                    anchors.verticalCenter: parent.verticalCenter
                    width: 8
                    height: 8
                    color: Config.ink
                }
            }
        }

        Row {
            anchors.fill: parent
            spacing: 0
            leftPadding: 4

            Item {
                height: parent.height
                width: height
                PixelIcon {
                    anchors.centerIn: parent
                    source: input.icon
                    width: 24 * Config.scale
                    height: width
                    color: Config.ink
                    opacity: input.enabled ? 1.0 : 0.3
                }
            }

            Text {
                id: placeholderLabel
                renderType: Text.NativeRendering
                textFormat: Text.PlainText
                antialiasing: false
                anchors.verticalCenter: parent.verticalCenter
                visible: textField.text.length === 0 && (!textField.preeditText || textField.preeditText.length === 0)
                text: input.placeholder
                color: Config.ink
                font.pixelSize: Math.max(8, textField.font.pixelSize || 12)
                font.family: textField.font.family || "sans-serif"
                opacity: 0.6
            }
        }
    }
}
