import QtQuick

Item {
    id: selector

    signal openUserList
    signal closeUserList
    signal userChanged(userIndex: int, username: string, userRealName: string, userIcon: string, needsPassword: bool)

    property bool listUsers: false

    function prevUser() { userList.decrementCurrentIndex(); }
    function nextUser() { userList.incrementCurrentIndex(); }

    ListView {
        id: userList
        anchors.fill: parent
        orientation: ListView.Horizontal
        spacing: 10
        interactive: false
        boundsBehavior: Flickable.StopAtBounds

        preferredHighlightBegin: (width - 136 * Config.scale) / 2
        preferredHighlightEnd: preferredHighlightBegin
        highlightRangeMode: ListView.StrictlyEnforceRange
        leftMargin: preferredHighlightBegin
        rightMargin: leftMargin
        highlightMoveDuration: 200
        highlightResizeDuration: 200
        highlightMoveVelocity: -1
        highlightFollowsCurrentItem: true

        model: userModel
        currentIndex: userModel.lastIndex
        onCurrentIndexChanged: {
            var username = userModel.data(userModel.index(currentIndex, 0), 257);
            var userRealName = userModel.data(userModel.index(currentIndex, 0), 258);
            var userIcon = userModel.data(userModel.index(currentIndex, 0), 260);
            var needsPasswd = userModel.data(userModel.index(currentIndex, 0), 261);
            sddm.currentUser = username;
            selector.userChanged(currentIndex, username, userRealName, userIcon, needsPasswd);
        }

        delegate: Item {
            width: (index === userList.currentIndex ? 136 : 72) * Config.scale
            height: width
            anchors.verticalCenter: parent.verticalCenter
            visible: selector.listUsers || index === userList.currentIndex
            opacity: visible ? 1.0 : 0.0

            Behavior on width { enabled: Config.animations; NumberAnimation { duration: 200; easing.type: Easing.OutQuad } }
            Behavior on opacity { enabled: Config.animations; NumberAnimation { duration: 200 } }

            Avatar {
                anchors.fill: parent
                source: model.icon
                active: index === userList.currentIndex
                opacity: active ? 1.0 : 0.6
                enabled: userModel.rowCount() > 1
                tooltipText: active && selector.listUsers ? "Close user selection" : (active ? "Select user" : `Select user ${model.name}`)
                showTooltip: selector.focus && !selector.listUsers && active

                Behavior on opacity { enabled: Config.animations; NumberAnimation { duration: 200 } }

                onClicked: {
                    if (!selector.listUsers) {
                        selector.openUserList();
                        selector.focus = true;
                    } else {
                        if (index === userList.currentIndex) {
                            selector.closeUserList();
                            selector.focus = false;
                        }
                        userList.currentIndex = index;
                    }
                }
            }
        }
    }

    Keys.onPressed: function (event) {
        if (event.key === Qt.Key_Return || event.key === Qt.Key_Enter || event.key === Qt.Key_Space) {
            if (selector.listUsers) {
                selector.closeUserList();
                selector.focus = false;
            } else {
                selector.openUserList();
                selector.focus = true;
            }
            event.accepted = true;
        } else if (event.key === Qt.Key_Escape) {
            selector.closeUserList();
            selector.focus = false;
            event.accepted = true;
        } else if (event.key === Qt.Key_Left && userModel.rowCount() > 0) {
            userList.currentIndex = (userList.currentIndex + userModel.rowCount() - 1) % userModel.rowCount();
            selector.focus = true;
            event.accepted = true;
        } else if (event.key === Qt.Key_Right && userModel.rowCount() > 0) {
            userList.currentIndex = (userList.currentIndex + 1) % userModel.rowCount();
            selector.focus = true;
            event.accepted = true;
        } else if (event.key === Qt.Key_CapsLock) {
            root.capsLockOn = !root.capsLockOn;
            event.accepted = true;
        } else {
            event.accepted = false;
        }
    }
}
