pragma Singleton
import QtQuick

QtObject {
    // Font bundled with the theme: does not depend on system fonts
    property FontLoader pixelFont: FontLoader {
        source: Qt.resolvedUrl("../fonts/GladePix.ttf")
    }

    // [Palette]
    property color ink: config.stringValue("Palette/ink") || "#243A47"
    property color paper: config.stringValue("Palette/paper") || "#F3EBCF"
    property color field: config.stringValue("Palette/field") || "#FAF6E8"
    property color light: config.stringValue("Palette/light") || "#FFF9E3"
    property color accent: config.stringValue("Palette/accent") || "#4F7F42"
    property color accentDark: config.stringValue("Palette/accent-dark") || "#3B6232"
    property color hover: config.stringValue("Palette/hover") || "#CFDF9F"
    property color key: config.stringValue("Palette/key") || "#BFD290"
    property color focus: config.stringValue("Palette/focus") || "#358CA9"
    property color warning: config.stringValue("Palette/warning") || "#8A5A12"
    property color error: config.stringValue("Palette/error") || "#B23A58"

    // [General]
    property real scale: config.realValue("scale") || 1.0
    property bool animations: config["enable-animations"] !== "false"
    property string font: config.stringValue("font-family") || "Glade Pix"
    property int cardWidth: config.intValue("card-width") || 420
    property int margin: config.intValue("margin") || 140

    // [LockScreen]
    property bool lockScreenDisplay: config["LockScreen/display"] !== "false"
    property string clockFormat: config.stringValue("LockScreen/clock-format") || "hh:mm"
    property string dateFormat: config.stringValue("LockScreen/date-format") || "dddd, MMMM dd, yyyy"
    property string dateLocale: config.stringValue("LockScreen/date-locale") || ""
    property string lockMessage: config.stringValue("LockScreen/message") || "Press any key"

    // [LoginScreen]
    property string spinnerText: config.stringValue("LoginScreen/spinner-text") || "Logging in"
    property bool vkbStartHidden: config["LoginScreen/virtual-keyboard-start-hidden"] !== "false"
    property bool tooltips: config["LoginScreen/tooltips"] !== "false"

    function getIcon(name) {
        return `../icons/${name}${name.indexOf(".") === -1 ? ".svg" : ""}`;
    }
}
