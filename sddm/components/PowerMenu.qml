import QtQuick
import QtQuick.Layouts

ColumnLayout {
    id: selector
    width: 190 * Config.scale
    spacing: 2

    signal close

    onVisibleChanged: {
        if (!visible) return;
        if (suspendButton.enabled) suspendButton.forceActiveFocus();
        else if (rebootButton.enabled) rebootButton.forceActiveFocus();
        else if (shutdownButton.enabled) shutdownButton.forceActiveFocus();
    }

    component PowerOption: IconButton {
        preferredWidth: 190
        Layout.preferredWidth: 190 * Config.scale
        Layout.preferredHeight: 40 * Config.scale
        backgroundColor: "transparent"
        activeBackgroundColor: Config.accent
        contentColor: Config.ink
        activeContentColor: Config.light
        iconSize: 24
        fontSize: 20
    }

    PowerOption {
        id: suspendButton
        enabled: sddm.canSuspend
        icon: Config.getIcon("power-suspend.svg")
        label: textConstants.suspend
        KeyNavigation.up: shutdownButton
        KeyNavigation.down: rebootButton
        onClicked: { selector.close(); sddm.suspend(); }
    }

    PowerOption {
        id: rebootButton
        enabled: sddm.canReboot
        icon: Config.getIcon("power-reboot.svg")
        label: textConstants.reboot
        KeyNavigation.up: suspendButton
        KeyNavigation.down: shutdownButton
        onClicked: { selector.close(); sddm.reboot(); }
    }

    PowerOption {
        id: shutdownButton
        enabled: sddm.canPowerOff
        icon: Config.getIcon("power.svg")
        label: textConstants.shutdown
        KeyNavigation.up: rebootButton
        KeyNavigation.down: suspendButton
        onClicked: { selector.close(); sddm.powerOff(); }
    }

    Keys.onPressed: function (event) {
        if (event.key === Qt.Key_CapsLock) {
            root.capsLockOn = !root.capsLockOn;
            event.accepted = true;
        }
    }
}
