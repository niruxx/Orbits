"""App Colors: design a palette, preview it, then apply it to GTK, Plasma and Qt apps independently."""
import copy
from pathlib import Path

from PySide6.QtCore import Property, Signal, Slot

from orbits import colors, net, palettes, platform_colors
from orbits.qt.core import Controller, local_path, tr


class ColorsPage(Controller):
    changed = Signal()

    def __init__(self, app):
        super().__init__(app)
        self.state = colors.load_state()
        self._variant = "dark" if colors.prefers_dark() else "light"
        self.available = {**colors.PRESETS, **colors.gallery()}
        self._applied = copy.deepcopy(self.state) if self._any_applied() else None
        self._busy = False
        from gi.repository import Gio
        self._settings = Gio.Settings.new("org.gnome.desktop.interface")
        self._settings.connect("changed::color-scheme", lambda *_: colors.refresh_gtk3_for_scheme())

    variant = Property(str, lambda self: self._variant, notify=changed)
    preset = Property(str, lambda self: self.state.get("preset") or "", notify=changed)
    customized = Property(bool, lambda self: bool(self.state["palette"].get(self._variant)), notify=changed)
    busy = Property(bool, lambda self: self._busy, notify=changed)

    @Property("QVariantMap", notify=changed)
    def palette(self):
        """Colors the preview shows: the draft, or libadwaita's own for a style left alone."""
        return dict(self.state["palette"].get(self._variant) or colors.PRESETS["Adwaita"][self._variant])

    @Property("QVariantList", constant=True)
    def roles(self):
        return [{"id": role, "label": tr(colors.ROLES[role][0])} for role in colors.ROLE_ORDER]

    @Property("QVariantList", notify=changed)
    def presets(self):
        out = []
        for name, palette in self.available.items():
            v = palette.get("dark") or palette.get("light")
            out.append({"name": name, "dots": [v[r] for r in ("window_bg", "view_bg", "accent", "window_fg")]})
        return out

    # ---- targets
    def _targets(self):
        saved = self.state.get("targets") or {}
        return {"gtk": saved.get("gtk", True), "plasma": saved.get("plasma", False), "qt": saved.get("qt", False)}

    @Property("QVariantList", notify=changed)
    def targets(self):
        on = self._targets()
        rows = [{"id": "gtk", "label": tr("Libadwaita and GTK4 apps"), "detail": tr("~/.config/gtk-4.0/gtk.css · restart apps to see changes"),
                 "checked": on["gtk"], "applied": colors.is_applied()},
                {"id": "gtk3", "label": tr("GTK3 apps (adw-gtk3)"), "detail": tr("Requires the adw-gtk3 theme; uses the palette of your current style"),
                 "checked": bool(self.state.get("gtk3")), "applied": False, "parent": "gtk"},
                {"id": "flatpak", "label": tr("Flatpak apps"), "detail": tr("Grants Flatpaks read-only access to your GTK config folders"),
                 "checked": bool(self.state.get("flatpak")), "applied": False, "parent": "gtk"}]
        if self._settings.props.settings_schema.has_key("accent-color"):
            rows.append({"id": "gnome_accent", "label": tr("Match GNOME accent"), "detail": tr("Choose the closest system accent when applying colors"),
                         "checked": bool(self.state.get("gnome_accent")), "applied": False, "parent": "gtk"})
        if platform_colors.plasma_supported():
            rows.append({"id": "plasma", "label": tr("Plasma and Qt apps"), "checked": on["plasma"], "applied": platform_colors.plasma_applied(),
                         "detail": tr("Creates a Plasma color scheme with this accent; your previous scheme is remembered")})
        elif platform_colors.qt_supported():
            rows.append({"id": "qt", "label": tr("Qt apps (qt6ct)"), "checked": on["qt"], "applied": platform_colors.qt_applied(),
                         "detail": tr("Writes a qt6ct palette; Qt apps must use the qt6ct platform theme")})
        return rows

    @Slot(str, bool)
    def setTarget(self, name, value):
        if name in ("gtk", "plasma", "qt"):
            self.state["targets"] = {**self._targets(), name: value}
        elif name in ("gtk3", "flatpak", "gnome_accent"):
            self.state[name] = value
        self.changed.emit()

    @staticmethod
    def _any_applied():
        return colors.is_applied() or platform_colors.plasma_applied() or platform_colors.qt_applied()

    applied = Property(bool, lambda self: self._any_applied(), notify=changed)

    @Property(bool, notify=changed)
    def dirty(self):
        if self._applied is None:
            return True
        keys = ("palette", "gtk3", "flatpak", "targets", "gnome_accent")
        return any(self.state.get(k) != self._applied.get(k) for k in keys)

    @Property(str, notify=changed)
    def status(self):
        kind, _target = colors.gtk4_conflict()
        if self._targets()["gtk"] and kind == "link":
            return tr("Applying replaces the GTK4 theme currently linked into ~/.config/gtk-4.0")
        if self._targets()["gtk"] and kind == "file":
            return tr("Your own gtk.css will be backed up to ~/.config/gtk-4.0/orbits-backup")
        if not self._any_applied():
            return tr("Previewing only — nothing is applied yet")
        return tr("Previewing changes that are not applied yet") if self.dirty else tr("Applied · restart GTK apps to see changes")

    # ---- editing
    @Slot(str)
    def setVariant(self, value):
        self._variant = value
        self.changed.emit()

    @Slot(str)
    def choosePreset(self, name):
        if name in self.available:
            self.state["preset"], self.state["palette"] = name, copy.deepcopy(self.available[name])
            self.changed.emit()

    @Slot(bool)
    def setCustomized(self, value):
        palette = self.state["palette"]
        if value and not palette.get(self._variant):
            other = palette.get("dark" if self._variant == "light" else "light")
            base = colors.PRESETS["Adwaita"][self._variant]
            palette[self._variant] = dict(base, accent=(other or base)["accent"])
        elif not value:
            palette[self._variant] = None
        self.state["preset"] = "Custom"
        self.changed.emit()

    @Slot(str, str)
    def setColor(self, role, value):
        palette = self.state["palette"].get(self._variant)
        if palette is not None and role in palette and palettes.HEX.fullmatch(value):
            palette[role] = value.lower()
            self.state["preset"] = "Custom"
            self.changed.emit()

    def _active_variant(self):
        dark = "dark" if self.app.systemDark else "light"
        return self.state["palette"].get(dark) or self.state["palette"].get(self._variant)

    @Slot()
    def apply(self):
        on, notes = self._targets(), []
        if not any(on.values()):
            self.app.toast(tr("Choose where to apply the colors"))
            return
        variant = self._active_variant()
        if on["gtk"]:
            ok, result = self.guard(colors.apply, self.state)
            if not ok:
                return
            notes += result
        else:
            colors.save_state(self.state)
        for name, supported, function in (("plasma", platform_colors.plasma_supported, platform_colors.apply_plasma),
                                          ("qt", platform_colors.qt_supported, platform_colors.apply_qt)):
            if on[name] and supported():
                if not variant:
                    self.app.toast(tr("Customize this style first"))
                    return
                if not self.guard(function, palettes.validate({"dark": variant, "light": None})["dark"])[0]:
                    return
        self._applied = copy.deepcopy(self.state)
        self.app.toast(" · ".join(notes + [tr("Colors applied — restart GTK apps to see them") if on["gtk"] else tr("Colors applied")]), 5)
        self.changed.emit()

    @Slot()
    def remove(self):
        for active, function in ((colors.is_applied, colors.remove), (platform_colors.plasma_applied, platform_colors.remove_plasma),
                                 (platform_colors.qt_applied, platform_colors.remove_qt)):
            if active() and not self.guard(function)[0]:
                return
        self._applied = None
        self.app.toast(tr("App colors removed"))
        self.changed.emit()

    @Slot()
    def revertDraft(self):
        """Drop unapplied edits."""
        self.state = copy.deepcopy(self._applied) if self._applied else colors.load_state()
        self.changed.emit()

    def reload(self):
        self.state = colors.load_state()
        self._applied = copy.deepcopy(self.state) if self._any_applied() else None
        self.changed.emit()

    # ---- generation
    def from_wallpaper(self, path):
        self._busy = True
        self.changed.emit()

        def done(palette, error):
            self._busy = False
            if error:
                self.app.toast(str(error), 6)
            else:
                self.state.update(palette=palette, preset="Wallpaper", gnome_accent=True)
            self.changed.emit()
        net.run_async(lambda: palettes.from_wallpaper(path), done)

    @Slot()
    def fromCurrentWallpaper(self):
        from gi.repository import Gio
        from orbits.library import get_library
        library = get_library()
        ok, uri = self.guard(library.current_uri, dark=self.app.systemDark)
        path = Gio.File.new_for_uri(uri).get_path() if ok and uri else None
        if path and Path(path).suffix == ".xml":
            path = next((r.get("preview") for e in library.items.values() for r in e["files"] if r["light"] == path), None)
        if path:
            self.from_wallpaper(path)
        elif ok:
            self.app.toast(tr("Choose an image to generate a palette"))

    @Slot(str)
    def fromImage(self, url):
        self.from_wallpaper(local_path(url))

    # ---- gallery and exports
    @Slot(str)
    def importPalette(self, url):
        def load():
            name, palette = palettes.import_palette(local_path(url), colors.PRESETS["Adwaita"])
            colors.save_palette(name, palette)
            return name, palette
        ok, result = self.guard(load)
        if ok:
            self.available[result[0]] = result[1]
            self.choosePreset(result[0])
            self.app.toast(tr('Imported palette “{value0}”').format(value0=result[0]))

    @Slot(str)
    def savePalette(self, name):
        name = name.strip() or "Custom"
        if self.guard(colors.save_palette, name, self.state["palette"])[0]:
            self.available[name] = copy.deepcopy(self.state["palette"])
            self.state["preset"] = name
            self.app.toast(tr("Palette saved to gallery"))
            self.changed.emit()

    @Property("QVariantList", notify=changed)
    def exports(self):
        return [{"id": k, "label": label, "checked": k in self.state.get("export_targets", [])} for k, label in palettes.EXPORT_TARGETS.items()]

    @Slot("QVariantList", str)
    def exportTo(self, targets, folder):
        ok, files = self.guard(palettes.export_selected, self.state["palette"], self._variant, list(targets), local_path(folder))
        if ok:
            self.state["export_targets"] = list(targets)
            self.app.toast(tr('Exported {value0} color files').format(value0=len(files)), 6)

    @Slot()
    def matchLogin(self):
        variant = self.state["palette"].get(self._variant)
        if not variant:
            self.app.toast(tr("Customize this style first"))
            return
        self.app.login.match_colors(variant)
        self.app.navigate("gdm")
        self.app.toast(tr("Palette loaded in the login editor — press Apply to save"))
