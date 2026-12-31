import QtQuick
import QtQuick.Layouts

Item {
    id: loginScreen
    signal close
    signal toggleLayoutPopup

    state: "normal"
    onStateChanged: {
        if (state === "normal")
            resetFocus();
    }

    readonly property alias password: password
    readonly property alias loginButton: loginButton
    readonly property alias loginContainer: loginContainer

    property bool showKeyboard: !Config.vkbStartHidden
    property bool foundUsers: userModel.count > 0

    property int sessionIndex: (sessionModel && sessionModel.lastIndex >= 0) ? sessionModel.lastIndex : 0
    property int userIndex: 0
    property string userName: ""
    property string userRealName: ""
    property string userIcon: ""
    property bool userNeedsPassword: true

    // What the system said during this attempt (expired password, locked account, fingerprint...)
    property string systemMessages: ""

    function login() {
        var user = foundUsers ? userName : userInput.text;
        if (user && user !== "") {
            systemMessages = "";
            loginMessage.clear();
            state = "authenticating";
            sddm.login(user, password.text, sessionIndex);
        } else {
            loginMessage.warn(textConstants.promptUser || "Enter your user!", "error");
        }
    }

    Connections {
        target: sddm
        function onLoginSucceeded() {
            password.text = "";
            loginContainer.scale = 0.0;
        }
        function onLoginFailed() {
            var failed = textConstants.loginFailed || "Login failed";
            state = "normal";
            loginMessage.warn(systemMessages === "" ? failed : failed + "\n" + systemMessages, "error");
            systemMessages = "";
            password.text = "";
        }
        function onInformationMessage(message) {
            var text = message.trim();
            if (text === "" || systemMessages.split("\n").indexOf(text) !== -1)
                return;
            systemMessages = systemMessages === "" ? text : systemMessages + "\n" + text;
            loginMessage.warn(systemMessages, loginScreen.state === "authenticating" ? "warning" : "error");
        }
    }

    function updateCapsLock() {
        if (root.capsLockOn && loginScreen.state !== "authenticating")
            loginMessage.warn(textConstants.capslockWarning || "Caps Lock is on", "warning");
        else
            loginMessage.clear();
    }

    function resetFocus() {
        if (!foundUsers)
            userInput.input.forceActiveFocus();
        else if (userNeedsPassword)
            password.input.forceActiveFocus();
        else
            loginButton.forceActiveFocus();
    }

    // Login card, anchored to the right
    Item {
        id: loginContainer
        width: Config.cardWidth * Config.scale
        height: loginLayout.height + 2 * padding
        readonly property int padding: 32
        anchors.right: parent.right
        anchors.rightMargin: Config.margin
        y: Math.round((parent.height - height) / 2)
        scale: 0.5

        Behavior on scale {
            enabled: Config.animations
            NumberAnimation { duration: 200 }
        }

        PixelFrame {
            anchors.fill: parent
            fill: Config.paper
        }
        Rectangle {
            anchors.fill: parent
            anchors.margins: 12
            color: "transparent"
            border.width: 4
            border.color: Qt.darker(Config.paper, 1.12)
        }

        Column {
            id: loginLayout
            x: loginContainer.padding
            y: loginContainer.padding
            width: parent.width - 2 * loginContainer.padding
            spacing: 16

            UserSelector {
                id: userSelector
                listUsers: loginScreen.state === "selectingUser"
                enabled: loginScreen.state !== "authenticating"
                visible: loginScreen.foundUsers
                activeFocusOnTab: userModel.count > 1
                width: parent.width
                height: 136 * Config.scale
                clip: true
                onOpenUserList: loginScreen.state = "selectingUser"
                onCloseUserList: {
                    loginScreen.state = "normal";
                    loginScreen.resetFocus();
                }
                onUserChanged: (index, name, realName, icon, needsPassword) => {
                    if (loginScreen.foundUsers) {
                        if (loginScreen.userName !== name)
                            password.text = "";
                        loginScreen.userIndex = index;
                        loginScreen.userName = name;
                        loginScreen.userRealName = realName;
                        loginScreen.userIcon = icon;
                        loginScreen.userNeedsPassword = needsPassword;
                    }
                }
            }

            Text {
                renderType: Text.NativeRendering
                textFormat: Text.PlainText
                antialiasing: false
                width: parent.width
                horizontalAlignment: Text.AlignHCenter
                elide: Text.ElideRight
                font.family: Config.font
                font.pixelSize: 40 * Config.scale
                color: Config.ink
                text: loginScreen.userRealName || loginScreen.userName || ""
                visible: loginScreen.foundUsers
            }

            Text {
                renderType: Text.NativeRendering
                textFormat: Text.PlainText
                antialiasing: false
                width: parent.width
                visible: !loginScreen.foundUsers
                text: "SDDM could not find any user. Type your username below:"
                wrapMode: Text.Wrap
                horizontalAlignment: Text.AlignHCenter
                color: Config.error
                font.pixelSize: 20 * Config.scale
                font.family: Config.font
            }

            Input {
                id: userInput
                width: parent.width
                visible: !loginScreen.foundUsers
                icon: Config.getIcon("user-default")
                placeholder: (textConstants && textConstants.userName) ? textConstants.userName : "Username"
                enabled: loginScreen.state !== "authenticating"
                onAccepted: loginScreen.login()
            }

            // Password + button; the spinner takes the same space while authenticating
            Item {
                width: parent.width
                height: 56 * Config.scale

                RowLayout {
                    anchors.fill: parent
                    spacing: 8
                    visible: loginScreen.state !== "authenticating"

                    Input {
                        id: password
                        Layout.fillWidth: true
                        enabled: loginScreen.state === "normal"
                        visible: loginScreen.userNeedsPassword || !loginScreen.foundUsers
                        icon: Config.getIcon("password.svg")
                        placeholder: (textConstants && textConstants.password) ? textConstants.password : "Password"
                        isPassword: true
                        onAccepted: loginScreen.login()
                    }

                    IconButton {
                        id: loginButton
                        Layout.alignment: Qt.AlignHCenter
                        Layout.fillWidth: !password.visible
                        Layout.preferredWidth: password.visible ? password.height : -1
                        height: password.height
                        enabled: loginScreen.state !== "selectingUser" && loginScreen.state !== "authenticating"
                        activeFocusOnTab: true
                        framed: true
                        icon: Config.getIcon("arrow-right.svg")
                        label: textConstants.login || "Login"
                        showLabel: !loginScreen.userNeedsPassword
                        tooltipText: loginScreen.userNeedsPassword ? (textConstants.login || "Login") : ""
                        iconSize: 24
                        fontSize: 20
                        contentColor: Config.light
                        activeContentColor: "#FFFFFF"
                        backgroundColor: Config.accent
                        activeBackgroundColor: Config.accentDark
                        onClicked: loginScreen.login()
                    }
                }

                Spinner {
                    anchors.centerIn: parent
                    visible: loginScreen.state === "authenticating"
                }
            }

            Text {
                renderType: Text.NativeRendering
                textFormat: Text.PlainText
                antialiasing: false
                id: loginMessage
                property bool capslockWarning: false
                width: parent.width
                height: Math.max(28, implicitHeight)
                wrapMode: Text.Wrap
                maximumLineCount: 5
                horizontalAlignment: Text.AlignHCenter
                verticalAlignment: Text.AlignVCenter
                elide: Text.ElideRight
                font.pixelSize: 20 * Config.scale
                font.family: Config.font
                color: Config.ink
                opacity: text !== "" && (loginScreen.state !== "authenticating" || loginScreen.systemMessages !== "") && (!capslockWarning || loginScreen.userNeedsPassword) ? 1.0 : 0.0

                Component.onCompleted: {
                    if (root.capsLockOn)
                        warn(textConstants.capslockWarning || "Caps Lock is on", "warning");
                }

                function warn(message, type) {
                    clear();
                    text = message;
                    color = type === "error" ? Config.error : (type === "warning" ? Config.warning : Config.ink);
                    capslockWarning = message === (textConstants.capslockWarning || "Caps Lock is on");
                }

                function clear() {
                    text = "";
                    capslockWarning = false;
                }
            }
        }
    }

    MenuArea {}
    CVKeyboard {}

    Keys.onPressed: function (event) {
        if (event.key === Qt.Key_Escape) {
            if (loginScreen.state === "authenticating") {
                event.accepted = false;
                return;
            }
            if (Config.lockScreenDisplay)
                loginScreen.close();
            password.text = "";
            event.accepted = true;
        } else if (event.key === Qt.Key_CapsLock) {
            root.capsLockOn = !root.capsLockOn;
            event.accepted = true;
        }
    }

    MouseArea {
        z: -1
        anchors.fill: parent
        onClicked: {
            if (loginScreen.state === "selectingUser")
                loginScreen.state = "normal";
        }
        onWheel: event => {
            if (loginScreen.state === "selectingUser")
                event.angleDelta.y < 0 ? userSelector.nextUser() : userSelector.prevUser();
        }
    }
}
