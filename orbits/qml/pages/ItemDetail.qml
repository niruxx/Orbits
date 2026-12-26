import QtQuick
import QtQuick.Layouts
import Orbits.Backend
import Orbits.UI

Sheet {
    id: sheet
    readonly property var detail: App.itemDetail
    readonly property var info: detail.info
    readonly property var store: detail.store
    title: info.title ?? ""
    subtitle: info.meta ?? ""
    preferredWidth: 920
    onClosed: detail.close()
    Connections { target: sheet.detail; function onOpened() { sheet.open() } }
    Thumb { Layout.fillWidth: true; Layout.preferredHeight: Math.min(sheet.width * 0.52, 480); decode: 1600; source: sheet.info.image ?? ""; fillMode: Image.PreserveAspectFit }
    Row { visible: (sheet.info.colors ?? []).length > 0; spacing: 6; Repeater { model: sheet.info.colors ?? []; Rectangle { required property string modelData; width: 22; height: 22; radius: 11; color: modelData; border { width: 1; color: Theme.border } } } }
    Txt { Layout.fillWidth: true; visible: text !== ""; text: sheet.info.description ?? ""; wrapMode: Text.Wrap; lineHeight: 1.25; color: Theme.muted }
    Section {
        Layout.fillWidth: true
        visible: (sheet.info.files ?? []).length > 0
        title: App.tr("Files")
        Repeater {
            model: sheet.info.files ?? []
            SettingRow { required property var modelData; required property int index; first: index === 0; label: modelData.name; subtitle: modelData.size; AppButton { text: sheet.info.installed ? App.tr("Reinstall") : App.tr("Install"); enabled: !sheet.info.busy; onClicked: sheet.detail.install(modelData.name) } }
        }
    }
    Section {
        Layout.fillWidth: true
        visible: !!sheet.store.state
        title: App.tr("From the Store")
        SettingRow { first: true; visible: sheet.store.state === "ready"; label: sheet.store.rating ?? ""; subtitle: sheet.store.version ?? "" }
        SettingRow { first: true; visible: sheet.store.state === "loading"; label: App.tr("Loading details…"); Spinner { size: 20 } }
        SettingRow { first: true; visible: sheet.store.state === "error"; label: App.tr("Couldn't load details"); subtitle: sheet.store.error ?? ""; AppButton { text: App.tr("Try Again"); onClicked: sheet.detail.loadStore() } }
        SettingRow { visible: sheet.store.state === "ready"; label: App.tr("Changelog"); subtitle: sheet.store.changelog ?? "" }
    }
    Section {
        Layout.fillWidth: true
        visible: sheet.detail.commentsState !== "none"
        title: App.tr("Comments")
        subtitle: sheet.detail.commentsState === "empty" ? App.tr("No comments yet.") : sheet.detail.commentsState === "error" ? App.tr("Comments couldn't be loaded.") : ""
        titleActions: [
            Spinner { visible: sheet.detail.commentsState === "loading"; size: 20 },
            AppButton { visible: sheet.detail.commentsState === "more" || sheet.detail.commentsState === "error"; text: sheet.detail.commentsState === "more" ? App.tr("Load More") : App.tr("Try Again"); onClicked: sheet.detail.loadComments() }]
        Repeater {
            model: sheet.detail.commentRows
            SettingRow { required property string title; required property string text; required property string date; required property bool reply; required property int index; first: index === 0; Layout.leftMargin: reply ? 24 : 0; label: title + " · " + date; subtitle: text }
        }
    }
    footer: [
        AppButton { visible: !!sheet.info.url; kind: "flat"; symbol: "external"; text: App.tr("Open in Browser"); onClicked: App.openUrl(sheet.info.url) },
        Item { Layout.fillWidth: true },
        ProgressLine { visible: !!sheet.info.busy; implicitWidth: 180; value: sheet.info.progress ?? 0 },
        AppButton { visible: !!sheet.info.installed && !sheet.info.busy; text: App.tr("Uninstall"); symbol: "trash"; onClicked: sheet.detail.uninstall() },
        AppButton { visible: !!sheet.info.installed && sheet.info.kind === "wallpaper"; text: App.tr("Use for Login Screen"); onClicked: { sheet.close(); sheet.detail.useForLogin() } },
        AppButton { visible: !!sheet.info.installed && !!sheet.info.canLock; text: App.tr("Set as Lock Screen"); onClicked: sheet.detail.setLockScreen() },
        AppButton { visible: !sheet.info.installed && !sheet.info.busy; text: App.tr("Install"); symbol: "download"; onClicked: sheet.detail.install("") },
        AppButton { visible: !sheet.info.busy; kind: "primary"; text: sheet.info.installed ? sheet.info.applyLabel ?? "" : App.tr("Install and Apply"); onClicked: sheet.detail.installAndApply() }
    ]
}
