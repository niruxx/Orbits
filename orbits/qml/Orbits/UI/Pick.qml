pragma Singleton
import QtQuick
import QtQuick.Dialogs
import Orbits.Backend

// The desktop's own file, folder, color and font dialogs.
QtObject {
    id: pick
    property Window window: null
    property var done: null
    readonly property var imageFilter: [App.tr("Images") + " (*.png *.jpg *.jpeg *.webp *.avif *.jxl *.bmp *.tif *.tiff *.heic *.heif)"]
    readonly property var logoFilter: [App.tr("Images") + " (*.png *.svg *.jpg *.jpeg *.webp *.avif *.jxl *.bmp *.tif *.tiff *.heic *.heif)"]

    function files(title, filters, multiple, callback) { done = callback; fileDialog.title = title; fileDialog.nameFilters = filters; fileDialog.fileMode = multiple ? FileDialog.OpenFiles : FileDialog.OpenFile; fileDialog.open() }
    function file(title, filters, callback) { files(title, filters, false, list => callback(list[0])) }
    function image(title, callback) { file(title, imageFilter, callback) }
    function save(title, name, suffix, callback) { done = callback; saveDialog.title = title; saveDialog.defaultSuffix = suffix; saveDialog.selectedFile = saveDialog.currentFolder + "/" + encodeURIComponent(name); saveDialog.open() }
    function folder(title, callback) { done = callback; folderDialog.title = title; folderDialog.open() }
    function color(title, current, callback) { done = callback; colorDialog.title = title; colorDialog.selectedColor = current; colorDialog.open() }
    function font(title, current, monospaced, callback) { done = callback; fontDialog.title = title; fontDialog.selectedFont = App.parseFont(current); fontDialog.options = monospaced ? FontDialog.MonospacedFonts : 0; fontDialog.open() }

    readonly property FileDialog fileDialog: FileDialog { parentWindow: pick.window; onAccepted: pick.done(selectedFiles.map(String)) }
    readonly property FileDialog saveDialog: FileDialog { parentWindow: pick.window; fileMode: FileDialog.SaveFile; onAccepted: pick.done(String(selectedFile)) }
    readonly property FolderDialog folderDialog: FolderDialog { parentWindow: pick.window; onAccepted: pick.done(String(selectedFolder)) }
    readonly property ColorDialog colorDialog: ColorDialog { parentWindow: pick.window; onAccepted: pick.done("#" + Theme.hex(selectedColor)) }
    readonly property FontDialog fontDialog: FontDialog { parentWindow: pick.window; onAccepted: pick.done(selectedFont) }
}
