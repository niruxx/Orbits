import QtQuick
import QtQuick.Layouts
import Orbits.Backend
import Orbits.UI

Sheet {
    id: sheet
    readonly property var looks: App.looksPage
    title: App.tr("Community Looks")
    subtitle: App.tr("Open a shared index.json or enter its HTTPS URL. Preview and import Looks here; apply them separately from your saved collection.")
    preferredWidth: 980
    onAboutToShow: { location.text = looks.galleryLocation(); looks.loadGallery(location.text) }
    RowLayout {
        Layout.fillWidth: true
        TextBox { id: location; Layout.fillWidth: true; placeholderText: App.tr("Catalogue URL or local file"); onAccepted: sheet.looks.loadGallery(text) }
        AppButton { text: App.tr("Open File…"); onClicked: Pick.file(App.tr("Open Community Catalogue"), [App.tr("Orbits catalogue") + " (*.json)"], u => { location.text = decodeURIComponent(u.replace("file://", "")); sheet.looks.loadGallery(location.text) }) }
        AppButton { kind: "primary"; text: App.tr("Load"); onClicked: sheet.looks.loadGallery(location.text) }
    }
    Txt { Layout.fillWidth: true; muted: true; text: sheet.looks.galleryStatus; wrapMode: Text.Wrap }
    CardGrid {
        id: grid
        name: sheet.title
        Layout.fillWidth: true
        Layout.preferredHeight: count ? 440 : 0
        itemWidth: 270
        ratio: 1.65
        model: sheet.looks.galleryRows
        onOpened: index => { preview.info = model.get(index); preview.open() }
        delegate: ItemCard { required property int index; required property string key; required property string author; required title; required image; required busy; width: grid.cardWidth; ratio: grid.ratio; subtitle: author; action: App.tr("Import"); progress: 0.5; current: GridView.isCurrentItem && grid.activeFocus; onActivated: grid.opened(index); onTriggered: sheet.looks.importRecord(key) }
    }
    Sheet {
        id: preview
        property var info: ({})
        title: info.title ?? ""
        subtitle: info.author ?? ""
        preferredWidth: 860
        Thumb { Layout.fillWidth: true; Layout.preferredHeight: 420; decode: 1600; fillMode: Image.PreserveAspectFit; source: preview.info.image ?? "" }
        Txt { Layout.fillWidth: true; wrapMode: Text.Wrap; text: preview.info.description ?? "" }
        footer: [Item { Layout.fillWidth: true }, AppButton { kind: "primary"; text: App.tr("Import"); onClicked: { sheet.looks.importRecord(preview.info.key); preview.close() } }]
    }
}
