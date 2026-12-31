import QtQuick
import SddmComponents
import "components"

// Theme root. Switches between "lockState" (clock) and "loginState" (card).
Item {
    id: root
    state: Config.lockScreenDisplay ? "lockState" : "loginState"

    TextConstants { id: textConstants }

    property bool capsLockOn: keyboard ? keyboard.capsLock : false
    onCapsLockOnChanged: loginScreen.updateCapsLock()

    states: [
        State {
            name: "lockState"
            PropertyChanges { target: lockScreen; opacity: 1.0 }
            PropertyChanges { target: loginScreen; opacity: 0.0 }
            PropertyChanges { target: loginScreen.loginContainer; scale: 0.5 }
        },
        State {
            name: "loginState"
            PropertyChanges { target: lockScreen; opacity: 0.0 }
            PropertyChanges { target: loginScreen; opacity: 1.0 }
            PropertyChanges { target: loginScreen.loginContainer; scale: 1.0 }
        }
    ]
    transitions: Transition {
        enabled: Config.animations
        PropertyAnimation { duration: 150; properties: "opacity" }
    }

    // Covers all monitors so secondary screens are not left blank
    Image {
        anchors.fill: parent
        source: "backgrounds/background.png"
        fillMode: Image.PreserveAspectCrop
        smooth: false
    }

    Item {
        id: mainFrame
        property rect geometry: screenModel.geometry(screenModel.primary)
        x: geometry.x
        y: geometry.y
        width: geometry.width
        height: geometry.height

        Fireflies { anchors.fill: parent }

        LockScreen {
            id: lockScreen
            z: root.state === "lockState" ? 2 : 1
            anchors.fill: parent
            focus: root.state === "lockState"
            enabled: root.state === "lockState"
            onLoginRequested: {
                root.state = "loginState";
                loginScreen.resetFocus();
            }
        }
        LoginScreen {
            id: loginScreen
            z: root.state === "loginState" ? 2 : 1
            anchors.fill: parent
            enabled: root.state === "loginState"
            opacity: 0.0
            onClose: root.state = "lockState"
        }
    }
}
