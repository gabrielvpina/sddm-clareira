import QtQuick
import QtQuick.VirtualKeyboard
import QtQuick.VirtualKeyboard.Settings

InputPanel {
    id: inputPanel

    width: Math.min(loginScreen && loginScreen.width ? loginScreen.width / 2 : 800, 600) * Config.scale
    active: Qt.inputMethod.visible
    visible: loginScreen && loginScreen.showKeyboard && loginScreen.state !== "selectingUser" && loginScreen.state !== "authenticating"
    opacity: visible ? 1.0 : 0.0
    externalLanguageSwitchEnabled: true
    onExternalLanguageSwitch: loginScreen.toggleLayoutPopup()

    Component.onCompleted: VirtualKeyboardSettings.styleName = "vkeyboardStyle"

    x: (parent.width - width) / 2
    y: parent.height - height - 48

    Behavior on opacity {
        enabled: Config.animations
        NumberAnimation { duration: 250 }
    }

    MouseArea {
        anchors.fill: parent
        acceptedButtons: Qt.MiddleButton
        drag.target: inputPanel
        cursorShape: pressed ? Qt.ClosedHandCursor : (loginScreen.userNeedsPassword ? Qt.ArrowCursor : Qt.ForbiddenCursor)
    }
}
