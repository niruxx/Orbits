import QtQuick
import Orbits.Backend
import Orbits.UI

AppButton {
    id: button
    property string family
    property string entryKey
    kind: "primary"
    text: App.tr("Apply")
    onClicked: menu.popup(button, button.width - menu.implicitWidth, button.height + 4)
    PopMenu {
        id: menu
        entries: App.fontsPage.roles.map(r => ({id: r.id, label: App.tr("Use as {name}").replace("{name}", r.title), icon: "font"})).concat([{id: "everything", label: App.tr("Use for Everything"), icon: "check"}, {id: "login", label: App.tr("Use for Login Screen…"), icon: "user"}])
        onPicked: id => id === "login" ? App.fontsPage.useForLogin(button.family, button.entryKey) : App.fontsPage.apply(button.family, id)
    }
}
