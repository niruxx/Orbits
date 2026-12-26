import QtQuick
import QtQuick.Layouts
import Orbits.Backend
import Orbits.UI

FocusScope {
    id: page
    property string pageId
    readonly property var lock: App.lockPage
    function shown() { lock.shown() }
    property date now: new Date()
    Timer { interval: 10000; repeat: true; running: page.visible; onTriggered: page.now = new Date() }
    ColumnLayout {
        anchors.fill: parent
        spacing: 0
        PageScroll {
            Layout.fillWidth: true
            Layout.fillHeight: true
            maximum: 860
            spacing: 22
            PageHeader { Layout.fillWidth: true; Layout.topMargin: Theme.pageTop; title: App.tr("Lock Screen"); subtitle: App.tr("Shown when your session is locked; separate from the login screen") }
            EmptyState { Layout.fillWidth: true; Layout.topMargin: 60; visible: !page.lock.supported; icon: "lock"; title: App.tr("Not Available on This Desktop"); text: page.lock.explanation }
            Item {
                Layout.alignment: Qt.AlignHCenter
                Layout.preferredWidth: Math.min(640, parent.width)
                Layout.preferredHeight: width * 9 / 16
                visible: page.lock.supported
                Thumb { anchors.fill: parent; source: page.lock.image; decode: 1600; fallback: "" }
                Rectangle { anchors.fill: parent; radius: Theme.radiusLarge; color: "#30000000" }
                Column { visible: page.lock.values.always_show_clock !== false; anchors.horizontalCenter: parent.horizontalCenter; y: parent.height * 0.2
                    Txt { anchors.horizontalCenter: parent.horizontalCenter; color: "#ffffff"; text: Qt.formatTime(page.now, Qt.locale().timeFormat(Locale.ShortFormat)); font { pixelSize: 52; weight: Font.Light } }
                    Txt { anchors.horizontalCenter: parent.horizontalCenter; color: "#ffffff"; text: Qt.formatDate(page.now, "dddd, MMMM d"); font.pixelSize: 16 } }
            }
            FormView { Layout.fillWidth: true; visible: page.lock.supported; form: page.lock; sections: page.lock.supported ? page.lock.tabs[0].sections : [] }
            Txt { Layout.fillWidth: true; visible: page.lock.supported; horizontalAlignment: Text.AlignHCenter; muted: true; font.pixelSize: 13; wrapMode: Text.Wrap; text: App.tr("The clock style of GNOME's lock screen belongs to the GDM theme; change it under Login Screen → Clock."); Component.onCompleted: visible = App.loginPage.manager === "gdm" && page.lock.supported }
        }
        ApplyBar { Layout.fillWidth: true; visible: page.lock.supported; dirty: page.lock.dirty; status: page.lock.dirty ? App.tr("Unsaved changes") : App.tr("Changes apply to your user only"); onApplied: page.lock.apply(); onReverted: page.lock.revert() }
    }
}
