// Copyright (C) 2016 The Qt Company Ltd.
// SPDX-License-Identifier: LicenseRef-Qt-Commercial OR GPL-3.0-only
// Adapted from Qt Virtual Keyboard's default style for the Clareira SDDM theme.

import QtQuick
import QtQuick.VirtualKeyboard
import QtQuick.VirtualKeyboard.Styles
import "../../../../../components"

KeyboardStyle {
    id: vkeyboardStyle

    readonly property bool compactSelectionList: [InputEngine.InputMode.Pinyin, InputEngine.InputMode.Cangjie, InputEngine.InputMode.Zhuyin].indexOf(InputContext.inputEngine.inputMode) !== -1
    readonly property string fontFamily: Config.font
    readonly property real keyBackgroundMargin: Math.round(8 * scaleHint)
    readonly property real keyContentMargin: Math.round(40 * scaleHint)
    readonly property string resourcePrefix: "../../../../../icons/"
    readonly property string inputLocale: InputContext.locale

    readonly property color bgColor: Config.paper
    readonly property color keyColor: Config.field
    readonly property color keyActiveColor: Config.key
    readonly property color textColor: Config.ink
    readonly property color borderColor: Config.ink
    readonly property color accentColor: Config.accent
    readonly property color accentTextColor: Config.light

    property real inputLocaleIndicatorOpacity: 1.0
    property Timer inputLocaleIndicatorHighlightTimer: Timer {
        interval: 1000
        onTriggered: inputLocaleIndicatorOpacity = 0.5
    }
    onInputLocaleChanged: {
        inputLocaleIndicatorOpacity = 1.0;
        inputLocaleIndicatorHighlightTimer.restart();
    }

    keyboardDesignWidth: 2560
    keyboardDesignHeight: 800
    keyboardRelativeLeftMargin: 6 / keyboardDesignWidth
    keyboardRelativeRightMargin: 6 / keyboardDesignWidth
    keyboardRelativeTopMargin: 6 / keyboardDesignHeight
    keyboardRelativeBottomMargin: 6 / keyboardDesignHeight

    component KeyBox: Rectangle {
        property var keyControl
        property color fillOverride: "transparent"
        anchors.fill: parent
        anchors.margins: keyBackgroundMargin
        color: fillOverride !== Qt.rgba(0, 0, 0, 0)
               ? fillOverride
               : (keyControl && keyControl.highlighted ? keyActiveColor : keyColor)
        border.width: 4
        border.color: borderColor
        opacity: keyControl && !keyControl.enabled ? 0.5 : (keyControl && keyControl.pressed ? 0.75 : 1.0)

        MouseArea {
            anchors.fill: parent
            visible: !(loginScreen && loginScreen.userNeedsPassword)
            enabled: visible
            hoverEnabled: enabled
        }
    }

    component IconKeyPanel: KeyPanel {
        id: panel
        property string iconSource: ""
        property color iconColor: textColor
        property color boxFill: "transparent"
        default property alias extra: box.data
        KeyBox {
            id: box
            keyControl: panel.control
            fillOverride: panel.boxFill
            PixelIcon {
                anchors.centerIn: parent
                width: 24
                height: 24
                source: panel.iconSource
                color: panel.iconColor
            }
        }
    }

    keyboardBackground: Rectangle {
        color: bgColor
        border.width: 4
        border.color: borderColor
    }

    keyPanel: KeyPanel {
        id: normalKey
        KeyBox {
            keyControl: normalKey.control
            Text {
                textFormat: Text.PlainText
                text: normalKey.control.smallText
                visible: normalKey.control.smallTextVisible && normalKey.control.smallText !== "\u2699"
                color: textColor
                anchors.right: parent.right
                anchors.top: parent.top
                anchors.margins: keyContentMargin / 3
                font.family: fontFamily
                font.pixelSize: 60 * scaleHint
                font.capitalization: normalKey.control.uppercased ? Font.AllUppercase : Font.MixedCase
            }
            PixelIcon {
                visible: normalKey.control.smallTextVisible && normalKey.control.smallText === "\u2699"
                anchors.right: parent.right
                anchors.top: parent.top
                anchors.margins: keyContentMargin / 3
                width: 20
                height: 20
                source: Qt.resolvedUrl(resourcePrefix + "settings.svg")
                color: textColor
            }
            Text {
                textFormat: Text.PlainText
                text: normalKey.control.displayText
                color: textColor
                horizontalAlignment: Text.AlignHCenter
                verticalAlignment: normalKey.control.displayText.length > 1 ? Text.AlignVCenter : Text.AlignBottom
                anchors.fill: parent
                anchors.margins: keyContentMargin
                font.family: fontFamily
                font.weight: Font.Bold
                font.pixelSize: 60 * scaleHint
                font.capitalization: normalKey.control.uppercased ? Font.AllUppercase : Font.MixedCase
            }
        }
    }

    backspaceKeyPanel: IconKeyPanel { iconSource: Qt.resolvedUrl(resourcePrefix + "backspace.svg") }
    languageKeyPanel: IconKeyPanel { iconSource: Qt.resolvedUrl(resourcePrefix + "language.svg") }

    enterKeyPanel: KeyPanel {
        id: enterKey
        KeyBox {
            keyControl: enterKey.control
            PixelIcon {
                anchors.centerIn: parent
                width: 24
                height: 24
                source: Qt.resolvedUrl(resourcePrefix + "enter-key.svg")
                color: textColor
                visible: enterText.text.length === 0
            }
            Text {
                id: enterText
                textFormat: Text.PlainText
                visible: text.length !== 0
                text: enterKey.control.actionId !== EnterKeyAction.None ? enterKey.control.displayText : ""
                clip: true
                fontSizeMode: Text.HorizontalFit
                horizontalAlignment: Text.AlignHCenter
                verticalAlignment: Text.AlignVCenter
                color: textColor
                font.family: fontFamily
                font.pixelSize: 50 * scaleHint
                font.capitalization: Font.AllUppercase
                anchors.fill: parent
                anchors.margins: Math.round(42 * scaleHint)
            }
        }
    }

    hideKeyPanel: IconKeyPanel {
        iconSource: Qt.resolvedUrl(resourcePrefix + "hidekeyboard.svg")
        MouseArea {
            anchors.fill: parent
            onClicked: loginScreen.showKeyboard = false
        }
    }

    shiftKeyPanel: IconKeyPanel {
        iconSource: Qt.resolvedUrl(resourcePrefix + (InputContext.capsLockActive ? "shift-upper.svg" : (InputContext.shiftActive ? "shift-fill.svg" : "shift.svg")))
        iconColor: InputContext.capsLockActive ? accentTextColor : (InputContext.shiftActive ? accentColor : textColor)
        boxFill: InputContext.capsLockActive ? accentColor : "transparent"
    }

    spaceKeyPanel: KeyPanel {
        id: spaceKey
        KeyBox {
            keyControl: spaceKey.control
            Text {
                textFormat: Text.PlainText
                text: Qt.locale(InputContext.locale).nativeLanguageName
                color: textColor
                opacity: inputLocaleIndicatorOpacity
                Behavior on opacity { PropertyAnimation { duration: 250 } }
                anchors.centerIn: parent
                font.family: fontFamily
                font.pixelSize: 60 * scaleHint
            }
        }
    }

    symbolKeyPanel: KeyPanel {
        id: symKey
        KeyBox {
            keyControl: symKey.control
            Text {
                textFormat: Text.PlainText
                text: symKey.control.displayText
                color: textColor
                horizontalAlignment: Text.AlignHCenter
                verticalAlignment: Text.AlignVCenter
                anchors.fill: parent
                anchors.margins: keyContentMargin
                font.family: fontFamily
                font.pixelSize: 60 * scaleHint
                font.capitalization: Font.AllUppercase
            }
        }
    }

    modeKeyPanel: KeyPanel {
        id: modeKey
        KeyBox {
            keyControl: modeKey.control
            Text {
                textFormat: Text.PlainText
                text: modeKey.control.displayText
                color: textColor
                horizontalAlignment: Text.AlignHCenter
                verticalAlignment: Text.AlignVCenter
                anchors.fill: parent
                anchors.margins: keyContentMargin
                font.family: fontFamily
                font.pixelSize: 60 * scaleHint
                font.capitalization: Font.AllUppercase
            }
            Rectangle {
                implicitHeight: parent.height * 0.1
                anchors.left: parent.left
                anchors.right: parent.right
                anchors.bottom: parent.bottom
                anchors.leftMargin: parent.width * 0.4
                anchors.rightMargin: parent.width * 0.4
                anchors.bottomMargin: parent.height * 0.12
                color: textColor
                visible: modeKey.control.mode
            }
        }
    }

    handwritingKeyPanel: IconKeyPanel {
        iconSource: Qt.resolvedUrl(resourcePrefix + ((keyboard && keyboard.handwritingMode) ? "textmode.svg" : "handwriting.svg"))
    }

    characterPreviewMargin: 0
    characterPreviewDelegate: Item {
        id: characterPreview
        property string text
        property string flickLeft
        property string flickTop
        property string flickRight
        property string flickBottom
        Rectangle {
            anchors.fill: parent
            color: accentColor
            Text {
                textFormat: Text.PlainText
                color: accentTextColor
                text: characterPreview.text
                fontSizeMode: Text.VerticalFit
                horizontalAlignment: Text.AlignHCenter
                verticalAlignment: Text.AlignVCenter
                anchors.centerIn: parent
                height: Math.round(parent.height * 2 / 3)
                font.family: fontFamily
                font.pixelSize: 82 * scaleHint
            }
        }
    }

    alternateKeysListItemWidth: 120 * scaleHint
    alternateKeysListItemHeight: 170 * scaleHint
    alternateKeysListDelegate: Item {
        id: altItem
        width: alternateKeysListItemWidth
        height: alternateKeysListItemHeight
        Text {
            textFormat: Text.PlainText
            text: model.text
            color: accentTextColor
            opacity: altItem.ListView.isCurrentItem ? 1.0 : 0.8
            font.family: fontFamily
            font.pixelSize: 60 * scaleHint
            anchors.centerIn: parent
        }
    }
    alternateKeysListHighlight: Rectangle { color: accentColor }
    alternateKeysListBackground: Item {
        Rectangle {
            readonly property real m: 20 * scaleHint
            x: -m; y: -m
            width: parent.width + 2 * m
            height: parent.height + 2 * m
            color: accentColor
            border.width: 2
            border.color: borderColor
        }
    }

    selectionListHeight: 85 * scaleHint
    selectionListDelegate: SelectionListItem {
        id: selItem
        width: Math.round(selLabel.width + selLabel.anchors.leftMargin * 2)
        Text {
            id: selLabel
            textFormat: Text.PlainText
            anchors.left: parent.left
            anchors.leftMargin: Math.round((compactSelectionList ? 50 : 140) * scaleHint)
            anchors.verticalCenter: parent.verticalCenter
            text: display
            color: textColor
            opacity: selItem.ListView.isCurrentItem ? 1.0 : 0.85
            font.family: fontFamily
            font.pixelSize: 44 * scaleHint
        }
        Rectangle {
            width: 4 * scaleHint
            height: 36 * scaleHint
            color: keyActiveColor
            anchors.verticalCenter: parent.verticalCenter
            anchors.right: parent.left
        }
    }
    selectionListBackground: Rectangle { color: "transparent" }

    navigationHighlight: Rectangle {
        color: "transparent"
        border.color: accentColor
        border.width: 5
    }

    traceInputKeyPanelDelegate: TraceInputKeyPanel {
        id: traceKey
        traceMargins: keyBackgroundMargin
        KeyBox {
            keyControl: traceKey.control
            Text {
                textFormat: Text.PlainText
                visible: traceKey.control.patternRecognitionMode === InputEngine.PatternRecognitionMode.Handwriting
                text: "Abc"
                color: textColor
                anchors.left: parent.left
                anchors.top: parent.top
                anchors.margins: keyContentMargin
                font.family: fontFamily
                font.pixelSize: 44 * scaleHint
            }
        }
    }

    traceCanvasDelegate: TraceCanvas {
        onAvailableChanged: {
            if (!available) return;
            var ctx = getContext("2d");
            ctx.lineWidth = parent.canvasType === "fullscreen" ? 10 : 10 * scaleHint;
            ctx.strokeStyle = parent.canvasType === "fullscreen" ? "#000000" : "#FFFFFF";
            ctx.lineCap = "round";
            ctx.fillStyle = ctx.strokeStyle;
        }
        autoDestroyDelay: 800
        onTraceChanged: if (trace === null) opacity = 0
        Behavior on opacity { PropertyAnimation { easing.type: Easing.OutCubic; duration: 150 } }
    }

    popupListDelegate: SelectionListItem {
        id: popItem
        property real cursorAnchor: popLabel.x + popLabel.width
        width: popLabel.width + popLabel.anchors.leftMargin * 2
        height: popLabel.height + popLabel.anchors.topMargin * 2
        Text {
            id: popLabel
            textFormat: Text.PlainText
            anchors.left: parent.left
            anchors.top: parent.top
            anchors.leftMargin: height / 2
            anchors.topMargin: height / 3
            text: display
            color: accentTextColor
            opacity: popItem.ListView.isCurrentItem ? 1.0 : 0.8
            font.family: fontFamily
            font.pixelSize: Math.max(12, Qt.inputMethod.cursorRectangle.height * 0.8)
        }
    }
    popupListBackground: Rectangle { color: accentColor; border.width: 2; border.color: borderColor }

    languagePopupListEnabled: true
    languageListDelegate: SelectionListItem {
        id: langItem
        width: langMetrics.width * 17
        height: langMetrics.height + langLabel.anchors.topMargin * 2
        Text {
            id: langLabel
            textFormat: Text.PlainText
            anchors.left: parent.left
            anchors.top: parent.top
            anchors.leftMargin: langMetrics.height / 2
            anchors.topMargin: langMetrics.height / 3
            text: langElide.elidedText
            color: accentTextColor
            opacity: langItem.ListView.isCurrentItem ? 1.0 : 0.8
            font.family: fontFamily
            font.pixelSize: 44 * scaleHint
        }
        TextMetrics { id: langMetrics; font.family: fontFamily; font.pixelSize: 44 * scaleHint; text: "X" }
        TextMetrics { id: langElide; font.family: fontFamily; font.pixelSize: 44 * scaleHint; elide: Text.ElideRight; elideWidth: langItem.width - langLabel.anchors.leftMargin * 2; text: displayName }
    }
    languageListHighlight: Rectangle { color: accentColor }
    languageListBackground: Rectangle { color: accentColor; border.width: 2; border.color: borderColor }

    selectionHandle: PixelIcon {
        width: 20
        height: 20
        source: Qt.resolvedUrl(resourcePrefix + "selectionhandle.svg")
        color: textColor
    }

    fullScreenInputContainerBackground: Rectangle { color: "#FFF" }
    fullScreenInputBackground: Rectangle { color: "#FFF" }
    fullScreenInputMargins: Math.round(15 * scaleHint)
    fullScreenInputPadding: Math.round(30 * scaleHint)
    fullScreenInputCursor: Rectangle { width: 1; color: "#000"; visible: parent.blinkStatus }
    fullScreenInputFont.pixelSize: 58 * scaleHint

    functionPopupListDelegate: Item {
        readonly property real m: 40 * scaleHint
        readonly property real sz: 144 * scaleHint * 0.8
        width: sz + 2 * m
        height: sz + 2 * m
        PixelIcon {
            anchors.centerIn: parent
            width: parent.sz
            height: parent.sz
            source: {
                switch (keyboardFunction) {
                case QtVirtualKeyboard.KeyboardFunction.HideInputPanel:
                    return Qt.resolvedUrl(resourcePrefix + "hidekeyboard.svg");
                case QtVirtualKeyboard.KeyboardFunction.ChangeLanguage:
                    return Qt.resolvedUrl(resourcePrefix + "language.svg");
                case QtVirtualKeyboard.KeyboardFunction.ToggleHandwritingMode:
                    return Qt.resolvedUrl(resourcePrefix + ((keyboard && keyboard.handwritingMode) ? "textmode.svg" : "handwriting.svg"));
                }
            }
            color: textColor
        }
    }
    functionPopupListBackground: Rectangle { color: accentColor; border.width: 2; border.color: borderColor }
    functionPopupListHighlight: Rectangle { color: accentColor }
}
