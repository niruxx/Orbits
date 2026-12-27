import QtQuick
import QtQuick.Layouts
import Orbits.Backend

Sheet {
    id: sheet
    signal picked(string path)
    property var images: []
    title: App.tr("Choose from Library")
    preferredWidth: 820
    onAboutToShow: images = App.libraryPage.images()
    EmptyState { Layout.fillWidth: true; visible: !sheet.images.length; icon: "library"; title: App.tr("Your library is empty"); text: App.tr("Install or import some wallpapers first.") }
    CardGrid {
        id: grid
        name: App.tr("Library")
        visible: sheet.images.length > 0
        Layout.fillWidth: true
        Layout.preferredHeight: 460
        itemWidth: 180
        extra: 32
        model: sheet.images
        onOpened: index => { sheet.picked(sheet.images[index].value); sheet.close() }
        delegate: ItemCard {
            required property var modelData
            required property int index
            width: grid.cardWidth
            image: modelData.image
            title: modelData.label
            current: GridView.isCurrentItem && grid.activeFocus
            onActivated: { sheet.picked(modelData.value); sheet.close() }
        }
    }
}
