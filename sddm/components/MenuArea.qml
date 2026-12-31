import QtQuick
import QtQuick.Controls
import QtQuick.VirtualKeyboard.Settings

Item {
    id: menuArea
    anchors.fill: parent

    function currentLayoutShortName() {
        if (keyboard && keyboard.layouts && keyboard.currentLayout >= 0 && keyboard.currentLayout < keyboard.layouts.length)
            return keyboard.layouts[keyboard.currentLayout].shortName;
        return "";
    }

    component MenuPopup: Popup {
        id: menuPopup
        property bool alignEnd: false
        padding: 12
        modal: true
        dim: true
        popupType: Popup.Item
        closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutside
        focus: visible
        x: alignEnd && parent ? -width + parent.width : 0
        y: -height - 8
        background: PixelFrame { fill: Config.paper }
        Overlay.modal: Rectangle {
            color: "transparent"
            MouseArea {
                anchors.fill: parent
                onClicked: function (event) {
                    menuPopup.close();
                    event.accepted = true;
                }
            }
        }
        onOpened: loginScreen.state = "popup"
        onClosed: loginScreen.state = "normal"
    }

    // Bottom-left: session selector
    Row {
        spacing: 12
        anchors.bottom: parent.bottom
        anchors.left: parent.left
        anchors.margins: 48

        IconButton {
            id: sessionButton
            framed: true
            preferredWidth: 424
            height: 48 * Config.scale
            active: sessionPopup.visible
            enabled: loginScreen.state === "normal" || sessionPopup.visible
            activeFocusOnTab: true
            tooltipText: "Change session"
            onClicked: sessionPopup.open()

            MenuPopup {
                id: sessionPopup
                parent: sessionButton
                SessionSelector {
                    focus: sessionPopup.focus
                    onSessionChanged: function (newSessionIndex, sessionIcon, sessionLabel) {
                        loginScreen.sessionIndex = newSessionIndex;
                        sessionButton.icon = sessionIcon;
                        sessionButton.label = sessionLabel;
                    }
                    onClose: sessionPopup.close()
                }
            }
        }
    }

    // Bottom-right: keyboard layout, virtual keyboard, power menu
    Row {
        spacing: 12
        anchors.bottom: parent.bottom
        anchors.right: parent.right
        anchors.margins: 48

        IconButton {
            id: layoutButton
            framed: true
            height: 48 * Config.scale
            icon: Config.getIcon("language.svg")
            active: layoutPopup.visible
            enabled: loginScreen.state === "normal" || layoutPopup.visible
            activeFocusOnTab: true
            tooltipText: "Change keyboard layout"
            label: menuArea.currentLayoutShortName().toUpperCase()
            onClicked: layoutPopup.open()

            Connections {
                target: loginScreen
                function onToggleLayoutPopup() {
                    if (layoutPopup.visible) layoutPopup.close();
                    else layoutPopup.open();
                }
            }

            MenuPopup {
                id: layoutPopup
                parent: layoutButton
                alignEnd: true
                LayoutSelector {
                    focus: layoutPopup.focus
                    onLayoutChanged: {
                        var shortName = menuArea.currentLayoutShortName();
                        layoutButton.label = shortName.toUpperCase();
                        VirtualKeyboardSettings.locale = Languages.getKBCodeFor(shortName);
                    }
                    onClose: layoutPopup.close()
                }
            }
        }

        IconButton {
            framed: true
            width: 48 * Config.scale
            height: 48 * Config.scale
            icon: Config.getIcon("keyboard.svg")
            active: loginScreen.showKeyboard
            enabled: loginScreen.showKeyboard || loginScreen.state === "normal"
            activeFocusOnTab: true
            tooltipText: "Toggle virtual keyboard"
            onClicked: loginScreen.showKeyboard = !loginScreen.showKeyboard
        }

        IconButton {
            id: powerButton
            framed: true
            width: 48 * Config.scale
            height: 48 * Config.scale
            icon: Config.getIcon("power.svg")
            active: powerPopup.visible
            enabled: loginScreen.state === "normal" || powerPopup.visible
            activeFocusOnTab: true
            tooltipText: "Power options"
            onClicked: powerPopup.open()

            MenuPopup {
                id: powerPopup
                parent: powerButton
                alignEnd: true
                PowerMenu {
                    focus: powerPopup.focus
                    onClose: powerPopup.close()
                }
            }
        }
    }
}
