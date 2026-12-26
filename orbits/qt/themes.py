"""Installed and discoverable themes, and bootloader themes."""
import os
from pathlib import Path

from PySide6.QtCore import Property, Signal, Slot

from orbits import boot, net, themes
from orbits.privileged import run_helper
from orbits.qt.browse import Browse
from orbits.qt.core import Controller, RowModel, local_path, tr
from orbits.sources.base import Download, Item
from orbits.theme_sources import source_url

ICON_SAMPLES = [["folder", "inode-directory"], ["user-home", "folder-home"], ["text-x-generic", "text-plain"],
                ["org.gnome.Nautilus", "system-file-manager", "file-manager"],
                ["utilities-terminal", "org.gnome.Console", "terminal"], ["web-browser", "firefox", "org.mozilla.firefox"],
                ["preferences-system", "org.gnome.Settings", "gnome-control-center"]]
CURSOR_SAMPLES = [["left_ptr", "default", "arrow"], ["hand2", "pointer", "hand1"], ["xterm", "text", "ibeam"],
                  ["watch", "wait"], ["fleur", "move", "grabbing"], ["crosshair", "cross"]]
ARCHIVES = ["*.zip", "*.tar", "*.tar.gz", "*.tgz", "*.tar.xz", "*.txz", "*.tar.bz2", "*.tar.zst"]
RESTORABLE = ("gtk", "shell", "icons", "cursors", "plasma-colors", "plasma-themes")
NOTES = {
    "gtk1": "Legacy themes use a separate GTK rc file; restart older apps after applying. Some themes require GTK engines supplied by your distribution.",
    "gtk2": "Legacy themes use a separate GTK rc file; restart older apps after applying. Some themes require GTK engines supplied by your distribution.",
    "terminal": "Imports Konsole, Ptyxis, Kitty, Alacritty, iTerm and terminal.sexy palettes as data. Export for your terminal; downloaded scripts are never executed.",
    "plymouth": "Boot splashes are system-wide. Applying one rebuilds your initramfs, which takes about a minute and asks for your password.",
    "icons": "Themes installed just for you don't show on the login screen; use “Install for All Users” for that.",
    "cursors": "Themes installed just for you don't show on the login screen; use “Install for All Users” for that.",
    "sounds": "Sets the desktop's event-sound theme and enables event sounds. Applications must support sound themes to use it.",
    "plasma-colors": "Color schemes change Plasma, Qt and KDE apps. Orbits imports only their color values.",
    "plasma-themes": "Plasma themes change the panel, widgets and launcher. Packages containing code are refused.",
}


class ThemeBrowse(Browse):
    """Discover tab: installs through a theme manager and applies by name."""

    def __init__(self, app, source, manager, page, kind):
        self.page = page
        super().__init__(app, source, manager, kind)

    def apply_entry(self, entry):
        self.page.apply_entry(entry)

    def _describe(self, entry, item):
        return self.page.describe(entry)


class ThemePage(Controller):
    changed = Signal()
    exportRequested = Signal(str)

    def __init__(self, app, kind_id):
        super().__init__(app)
        self.kind = themes.KINDS[kind_id]
        self.manager = themes.get_manager(kind_id)
        self.model = RowModel(("name", "title", "subtitle", "image", "samples", "swatches", "current", "actions"), self)
        self.discover = ThemeBrowse(app, themes.ThemeStoreSource(self.kind), self.manager, self, "terminal" if kind_id == "terminal" else "theme")
        self.items, self._busy, self._built, self._highlight = {}, "", False, ""
        self.manager.connect("changed", lambda *_: self.reload())
        if kind_id in ("gtk", "icons", "cursors"):
            self._interface = themes._iface()
            key = {"gtk": "gtk-theme", "icons": "icon-theme", "cursors": "cursor-theme"}[kind_id]
            self._interface.connect(f"changed::{key}", lambda *_: self.reload())

    kindId = Property(str, lambda self: self.kind.id, constant=True)
    title = Property(str, lambda self: tr(self.kind.title), constant=True)
    subtitle = Property(str, lambda self: tr(self.kind.tagline), constant=True)
    note = Property(str, lambda self: tr(NOTES.get(self.kind.id, "")) if self.kind.id in NOTES else "", constant=True)
    canRestore = Property(bool, lambda self: self.kind.id in RESTORABLE, constant=True)
    busy = Property(str, lambda self: self._busy, notify=changed)
    highlight = Property(str, lambda self: self._highlight, notify=changed)
    count = Property(int, lambda self: len(self.items), notify=changed)

    @Property("QStringList", constant=True)
    def filePatterns(self):
        extra = {"terminal": ["*.palette", "*.colorscheme", "*.itermcolors", "*.json", "*.toml", "*.conf"], "plasma-colors": ["*.colors"]}
        return extra.get(self.kind.id, []) + ARCHIVES

    @Property("QObject*", constant=True)
    def rows(self):
        return self.model

    @Property("QObject*", constant=True)
    def browse(self):
        return self.discover

    @Property(str, notify=changed)
    def summary(self):
        if self.kind.id == "terminal":
            return tr("{n} installed · export a palette for your terminal").format(n=len(self.items))
        current = self._current()
        shown = self.items[current].display if current in self.items else current
        return tr("{n} installed · current: {name}").format(n=len(self.items), name=shown or tr("Desktop default"))

    @Property("QVariantList", notify=changed)
    def notices(self):
        """Environment problems and states the user can act on."""
        from orbits.desktop import detect
        kid, out = self.kind.id, []
        if kid == "gtk":
            name, broken = themes.libadwaita_state()
            if broken:
                out.append({"text": tr('~/.config/gtk-4.0 points to “{value0}”, which no longer exists').format(value0=name),
                            "action": tr("Clean Up"), "id": "clean-links", "warning": True})
        elif kid == "shell":
            ok, enabled, message = themes.shell_status()
            out.append({"text": message or (tr("User Themes extension is enabled") if enabled else
                                            tr("The User Themes extension will be enabled when you apply a theme")), "action": "", "id": "", "warning": bool(message)})
        elif kid == "plymouth":
            out += [{"text": p, "action": "", "id": "", "warning": True} for p in themes.plymouth_status()]
        elif kid in themes.PLASMA_KINDS and detect() != "kde":
            out.append({"text": tr("You can browse and install these, but applying them needs a KDE Plasma session."), "action": "", "id": "", "warning": True})
        return out

    @Property("QVariantMap", notify=changed)
    def libadwaita(self):
        if self.kind.id != "gtk":
            return {"supported": False, "active": False, "name": ""}
        name, broken = themes.libadwaita_state()
        return {"supported": True, "active": bool(name) and not broken, "name": name or ""}

    # ---- installed list
    @Slot()
    def shown(self):
        if not self._built:
            self._built = True
            self.reload()

    @Slot()
    def rescan(self):
        self.manager.refresh()

    def _current(self):
        try:
            return themes.current(self.kind.id)
        except (RuntimeError, OSError):
            return None

    def _actions(self, t):
        out = []
        if t.path and t.kind == "plymouth":
            out.append({"id": "preview", "label": tr("Preview Boot Splash…")})
        if t.path and t.kind == "gtk":
            out.append({"id": "health", "label": tr("Theme Health Check…")})
        if t.path and t.scope == "user" and self.kind.user_dir is not None and self.kind.system_base:
            out.append({"id": "install-system", "label": tr("Install for All Users…")})
        if t.path and t.scope == "system" and t.managed:
            out.append({"id": "remove-system", "label": tr("Remove for All Users…"), "danger": True})
        if source_url(t.meta):
            out.append({"id": "source", "label": tr("Open Source")})
        if t.path:
            out.append({"id": "files", "label": tr("Show Files")})
        if t.path and t.scope == "user":
            out.append({"id": "uninstall", "label": tr("Uninstall"), "danger": True})
        return out

    def _preview(self, t):
        """(image source, sample sources, swatches) — only what the theme itself provides."""
        if not t.path:
            return "", [], []
        if t.kind == "terminal":
            from orbits.terminal_schemes import read_scheme
            try:
                return "", [], read_scheme(t.path / "terminal.json")["colors"][:8]
            except (ValueError, OSError, KeyError):
                return "", [], []
        if t.kind == "plasma-colors":
            from orbits.kde import scheme_swatches
            return "", [], scheme_swatches(t.path)
        if t.kind == "cursors":
            files = [themes.cursor_file(t.path, names) for names in CURSOR_SAMPLES]
            return "", ["cursor:" + str(f) for f in files if f], []
        if t.kind == "icons":
            return "", ["icon:%d:%s" % (i, t.path) for i in range(5)], []
        image = themes.preview_image(t)
        if image:
            return "local:" + str(image), [], []
        if str(t.meta.get("preview", "")).startswith("https://"):
            return t.meta["preview"], [], []
        if t.kind == "plasma-themes" and (t.path / "colors").is_file():
            from orbits.kde import scheme_swatches
            return "", [], scheme_swatches(t.path / "colors")
        return "", [], [c for c in themes.gtk_colors(t.path) if c.startswith("#")] if t.kind == "gtk" else []

    def reload(self):
        if not self._built:
            return
        kid = self.kind.id
        items = themes.installed(kid)
        if kid == "shell":
            items.insert(0, themes.InstalledTheme("shell", "", None, "system", False, tr("Desktop default"), {}))
        if kid == "gtk" and not any(t.name == "Adwaita" for t in items):
            items.insert(0, themes.InstalledTheme("gtk", "Adwaita", None, "system", False, tr("Adwaita (built in)"), {}))
        current = self._current()
        items.sort(key=lambda t: (t.name != current, t.scope != "user", t.display.lower()))
        self.items = {t.name: t for t in items}
        scopes = {"user": tr("Just you"), "system": tr("All users")}
        rows = []
        for t in items:
            image, samples, swatches = self._preview(t)
            subtitle = scopes.get(t.scope, t.scope) + (" · " + tr("from Orbits") if t.managed else "")
            rows.append({"key": "theme:" + t.name, "name": t.name, "title": t.display, "subtitle": subtitle, "image": image,
                         "samples": samples, "swatches": swatches, "current": t.name == current, "actions": self._actions(t)})
        self.model.set_rows(rows)
        self.changed.emit()

    def reveal(self, record):
        """Show a global-search result in the installed list."""
        self.shown()
        for t in self.items.values():
            if t.meta.get("key") == record["key"] or t.name in record.get("detail", "").split(" · "):
                self._highlight = t.name
                self.changed.emit()
                return

    # ---- applying
    @Slot(str)
    def apply(self, name):
        theme = self.items.get(name) or next((t for t in themes.installed(self.kind.id) if t.name == name), None)
        if theme is not None:
            self.apply_theme(theme)

    def apply_entry(self, entry):
        names = entry.get("names") or []
        theme = next((t for t in themes.installed(self.kind.id) if names and t.name == names[0]), None)
        if theme is None:
            self.app.toast(tr("Installed theme not found — try Rescan"))
            return
        if len(names) > 1:
            self.app.toast(tr('Selected “{value0}” — {value1} more variants are in the Installed tab').format(value0=names[0], value1=len(names) - 1))
        self.apply_theme(theme)

    def apply_theme(self, theme):
        kid = self.kind.id
        if kid == "terminal":
            self.exportRequested.emit(theme.name)
            return
        if kid == "plymouth":
            self._confirm_plymouth(theme)
            return
        if not self.guard(themes.apply, kid, theme.name)[0]:
            return
        if kid == "gtk":
            name, broken = themes.libadwaita_state()
            if name and not broken:
                if theme.path and (theme.path / "gtk-4.0/gtk.css").exists():
                    self._link_libadwaita(theme)
                else:
                    self.guard(themes.remove_libadwaita)
                    self.app.toast(tr('“{value0}” has no GTK4 version — libadwaita apps use their default look').format(value0=theme.display))
        self.reload()
        self.app.toast(tr('{value0} set to “{value1}”').format(value0=tr(self.kind.noun).capitalize(), value1=theme.display))

    def describe(self, entry):
        names = entry.get("names", [])
        if len(names) > 1:
            return tr("Installed {n} themes from “{title}”").format(n=len(names), title=entry["title"])
        return tr("Installed “{name}”").format(name=names[0] if names else entry["title"])

    @Slot()
    def restoreDefault(self):
        if self.guard(themes.restore_default, self.kind.id)[0]:
            self.reload()
            self.app.toast(tr("Default theme restored. Restart open applications to see all changes.") if self.kind.id == "gtk"
                           else tr("Default theme restored"))

    @Slot(bool)
    def setLibadwaita(self, enabled):
        if not enabled:
            if themes.libadwaita_state()[0] and self.guard(themes.remove_libadwaita)[0]:
                self.app.toast(tr("Libadwaita apps restored to their default look"))
            self.changed.emit()
            return
        current = themes.current("gtk")
        theme = self.items.get(current)
        if theme is None or not theme.path or not (theme.path / "gtk-4.0/gtk.css").exists():
            self.app.toast(tr('The current theme ({value0}) has no GTK4 stylesheet').format(value0=current))
            self.changed.emit()
            return
        self._link_libadwaita(theme)

    @Slot(str)
    def notice(self, identifier):
        if identifier == "clean-links" and self.guard(themes.remove_libadwaita)[0]:
            self.reload()
            self.app.toast(tr("Removed broken links from ~/.config/gtk-4.0"))

    # ---- health
    def _health(self, theme, callback):
        def versions():
            import subprocess
            found = []
            for package in ("libadwaita-1", "gtk4"):
                try:
                    found.append(subprocess.run(["pkg-config", "--modversion", package], capture_output=True, text=True, timeout=5).stdout.strip() or None)
                except (OSError, subprocess.TimeoutExpired):
                    found.append(None)
            return found

        def work():
            from orbits.theme_health import check
            adwaita, gtk = versions()
            return check(theme.path, adwaita, gtk)

        def done(issues, error):
            if error:
                self.app.toast(str(error), 6)
            else:
                callback(issues)
        net.run_async(work, done)

    @staticmethod
    def _issue_text(issues):
        return "\n\n".join((i["file"] + (f":{i['line']}" if i["line"] else "") + ": " if i["file"] else "") + i["message"] for i in issues)

    def _link_libadwaita(self, theme):
        def link(answer="apply"):
            if answer == "apply" and self.guard(themes.apply_libadwaita, theme.path)[0]:
                self.app.toast(tr("Libadwaita apps will use the theme after they restart"))
            self.reload()

        def checked(issues):
            if issues:
                self.app.ask(tr('Theme Health: {value0}').format(value0=theme.display), self._issue_text(issues),
                             [("apply", tr("Use Anyway"), "primary")], link)
            else:
                link()
        self._health(theme, checked)

    # ---- item actions
    @Slot(str, str)
    def action(self, name, identifier):
        theme = self.items.get(name)
        if theme is None:
            return
        if identifier == "health":
            self._health(theme, lambda issues: self.app.ask(
                tr('Theme Health: {value0}').format(value0=theme.display), self._issue_text(issues) or
                tr("No known problems found by static checks. This is not a guarantee that every widget will render correctly."), [], None))
        elif identifier == "preview":
            self.preview_plymouth(theme)
        elif identifier == "source":
            self.app.openUrl(source_url(theme.meta))
        elif identifier == "files":
            self.app.show_in_files(str(theme.path))
        elif identifier == "install-system":
            self._install_system(theme)
        elif identifier == "remove-system":
            self.app.ask(tr('Remove “{value0}” for All Users?').format(value0=theme.display),
                         tr("Permanently removes the theme files and owned cache data. Requires your password."),
                         [("ok", tr("Remove"), "danger")], lambda _a: self._remove_system(theme))
        elif identifier == "uninstall":
            self.app.ask(tr('Uninstall “{value0}”?').format(value0=theme.display),
                         tr('Permanently deletes {value0} and cache data no other installed theme uses. This cannot be undone.').format(value0=theme.path),
                         [("ok", tr("Uninstall"), "danger")], lambda _a: self._uninstall(theme))

    def _uninstall(self, theme):
        if self.guard(self.manager.uninstall_user, theme.name)[0]:
            self.app.toast(tr('Uninstalled “{value0}”').format(value0=theme.display))

    def _set_busy(self, text=""):
        self._busy = text
        self.changed.emit()

    def _install_system(self, theme):
        self._set_busy(tr("Installing “{name}” for all users…").format(name=theme.display))

        def done(ok, message):
            self._set_busy()
            self.app.toast(tr("“{name}” is now available to all users").format(name=theme.display) if ok else message, 5)
            self.manager.refresh()
        run_helper(["theme-install", self.kind.system_base, str(theme.path), theme.name], done)

    def _remove_system(self, theme):
        kid = self.kind.id

        def forget():
            if any(t.name == theme.name for t in themes.installed(kid)):
                return
            if themes.current(kid) == theme.name and kid != "plymouth":
                getattr(themes.apply, "__wrapped__", themes.apply)(kid, self.kind.default)
            if kid == "gtk" and themes.libadwaita_state()[0] == theme.name:
                getattr(themes.remove_libadwaita, "__wrapped__", themes.remove_libadwaita)()
            self.manager.forget(theme.name)

        def done(ok, message):
            if ok and not self.guard(forget)[0]:
                return
            self.app.toast(tr("Removed “{name}” for all users").format(name=theme.display) if ok else message, 5)
            self.manager.refresh()
        run_helper(["theme-remove", self.kind.system_base, theme.name], done)

    # ---- plymouth
    def preview_plymouth(self, theme):
        display = os.environ.get("DISPLAY", "")
        authority = os.environ.get("XAUTHORITY") or str(Path.home() / ".Xauthority")
        if not display or not Path(authority).is_file():
            self.app.toast(tr("Plymouth preview needs X11/XWayland and a readable Xauthority file"), 7)
            return
        self._set_busy(tr("Previewing the boot splash for 10 seconds…"))

        def done(ok, message):
            self._set_busy()
            self.app.toast(tr("Preview finished; boot settings were not changed") if ok else message, 7)
        run_helper(["plymouth-preview", theme.name, display, authority], done)

    def _confirm_plymouth(self, theme):
        def answer(result):
            if result == "preview":
                self.preview_plymouth(theme)
                return
            self._set_busy(tr("Setting boot splash to “{name}” and rebuilding initramfs…").format(name=theme.display))

            def done(ok, message):
                self._set_busy()
                self.app.toast(tr("Boot splash set to “{name}” — you'll see it next boot").format(name=theme.display) if ok else message, 6)
                self.reload()
            run_helper(["plymouth-set", theme.name], done)
        self.app.ask(tr('Use “{value0}” at Boot?').format(value0=theme.display),
                     tr("Orbits will set the Plymouth theme and rebuild your initramfs. This takes about a minute and requires your password."),
                     [("preview", tr("Preview First"), "normal"), ("apply", tr("Set Boot Splash"), "primary")], answer)

    # ---- files
    @Slot(str)
    def installFile(self, url):
        path = Path(local_path(url))

        def done(entry, error):
            self.app.toast(str(error) if error else self.describe(entry), 6)
        self.guard(self.manager.install, Item(source="local", id=path.name, title=path.name), Download(path.name, path.as_uri()), done)

    @Slot(str, str)
    def exportTerminal(self, name, folder):
        from orbits.terminal_schemes import export_scheme, read_scheme
        theme = self.items.get(name) or next((t for t in themes.installed("terminal") if t.name == name), None)
        if theme and self.guard(lambda: export_scheme(read_scheme(theme.path / "terminal.json"), local_path(folder)))[0]:
            self.app.toast(tr("Exported Kitty, Alacritty and Ptyxis color files — import one in your terminal"), 7)


class GlobalThemes(Controller):
    """Installed Plasma Global Themes. They contain code, so Orbits applies but never downloads them."""
    changed = Signal()

    def __init__(self, app):
        super().__init__(app)
        self.model = RowModel(("title", "image", "current"), self)

    @Property("QObject*", constant=True)
    def rows(self):
        return self.model

    @Property(bool, constant=True)
    def supported(self):
        from orbits.desktop import detect
        return detect() == "kde"

    @Slot()
    def shown(self):
        from orbits import kde
        if self.supported:
            current = kde.current_global_theme()
            self.model.set_rows([{"key": t["id"], "title": t["title"], "image": "local:" + t["preview"] if t["preview"] else "",
                                  "current": t["id"] == current} for t in kde.global_themes()])
        self.changed.emit()

    @Slot(str)
    def apply(self, name):
        from orbits import kde
        if self.guard(kde.apply_global_theme, name)[0]:
            self.shown()
            self.app.toast(tr("Global Theme applied"))


UNSUPPORTED = {"systemd-boot": "systemd-boot shows a plain text menu and has no theme support.",
               "limine": "Limine theming (wallpaper and colors in limine.conf) isn't supported yet."}


class BootLoader(Controller):
    """Installed and Discover lists for one bootloader."""
    changed = Signal()

    def __init__(self, app, loader):
        super().__init__(app)
        self.loader, self._busy = loader, ""
        self.manager = boot.get_manager(loader.id)
        self.model = RowModel(("title", "subtitle", "image", "current", "managed", "url"), self)
        self.discover = ThemeBrowse(app, boot.SOURCES[loader.id], self.manager, self, "boot-theme")
        self.manager.connect("changed", lambda *_: self.reload())
        self.reload()

    loaderId = Property(str, lambda self: self.loader.id, constant=True)
    name = Property(str, lambda self: self.loader.name, constant=True)
    busy = Property(str, lambda self: self._busy, notify=changed)
    scanned = Property(bool, lambda self: self.manager.system is not None, notify=changed)

    @Property("QObject*", constant=True)
    def rows(self):
        return self.model

    @Property("QObject*", constant=True)
    def browse(self):
        return self.discover

    @Property("QStringList", constant=True)
    def filePatterns(self):
        return ARCHIVES

    @Property(str, constant=True)
    def note(self):
        return tr("Applying a theme edits GRUB_THEME in /etc/default/grub (backed up first) and regenerates grub.cfg.") if self.loader.id == "grub" else \
            tr("Themes are copied to EFI/refind/themes on your EFI partition and enabled with an Orbits-managed include at the end of refind.conf (backed up first).")

    @Property(str, notify=changed)
    def summary(self):
        system = self.manager.system
        if system is None:
            return tr("Your boot files are only readable by administrators. Scan to list every theme; themes installed with Orbits are listed below either way.")
        return tr('{value0} installed in {value1} · current: {value2}').format(
            value0=self.model.count, value1=system.get("themes_dir", ""), value2=system.get("current") or tr("default"))

    def reload(self):
        system = self.manager.system or {}
        current, names = system.get("current", ""), {}
        for entry in self.manager.items.values():
            for name in entry["names"]:
                names[name] = {"managed": True, "entry": entry, "metadata": {}}
        for t in system.get("themes", []):
            names.setdefault(t["name"], {"managed": t["managed"], "entry": {}, "metadata": {}})["metadata"] = t.get("metadata", {})
        self.model.set_rows([{
            "key": name, "title": name, "current": name == current, "managed": info["managed"], "image": info["entry"].get("preview") or "",
            "subtitle": tr("Installed with Orbits") if info["managed"] else tr("Installed outside Orbits"),
            "url": source_url(info["entry"]) or source_url(info["metadata"])}
            for name, info in sorted(names.items(), key=lambda kv: (kv[0] != current, kv[0].lower()))])
        self.changed.emit()

    def _set_busy(self, text=""):
        self._busy = text
        self.changed.emit()

    def report(self, message):
        message = str(message or tr("Boot theme operation failed"))
        if any(token in message.lower() for token in ("read-only", "read only", "erofs")):
            self.app.ask(tr("Boot Partition Is Read-Only"),
                         tr("The filesystem containing /boot or your EFI system partition is mounted read-only. "
                            "Orbits could not complete the boot theme change. "
                            "Check that the correct partition is mounted writable, then try again.")
                         + "\n\n" + tr("Reason: {reason}").format(reason=message), [], None)
        else:
            self.app.toast(message, 6)

    def describe(self, entry):
        return tr("Installed “{names}” for {loader}").format(names=", ".join(entry["names"]), loader=self.loader.name)

    def apply_entry(self, entry):
        self.apply(entry["names"][0])

    def _finish(self, success):
        def done(ok, message):
            self._set_busy()
            if ok:
                self.app.toast(success, 6)
                self.manager.scan(lambda *_: None)
            else:
                self.report(message)
        return done

    @Slot()
    def scan(self):
        self._set_busy(tr("Reading boot files…"))
        self.manager.scan(lambda ok, message: (self._set_busy(), ok or self.report(message)))

    @Slot(str)
    def apply(self, name):
        self._set_busy(tr("Setting {loader} theme to “{name}”…").format(loader=self.loader.name, name=name))
        run_helper(["boot-theme-apply", self.loader.id, name],
                   self._finish(tr("{loader} will use “{name}” next boot").format(loader=self.loader.name, name=name)))

    @Slot()
    def restoreDefault(self):
        refind = self.loader.id == "refind"

        def go(_answer):
            self._set_busy(tr("Restoring default…"))
            run_helper(["boot-theme-default" if refind else "boot-theme-reset", self.loader.id], self._finish(tr("Default look restored")))
        self.app.ask(tr("Restore {value0}'s Default Look?").format(value0=self.loader.name),
                     tr("Restores rEFInd’s built-in appearance by disabling custom theme includes and appearance overrides. Boot entries and installed themes are kept.")
                     if refind else tr("Removes the theme Orbits set. Installed themes stay available."), [("ok", tr("Use Default"), "danger")], go)

    @Slot(str)
    def remove(self, name):
        def go(_answer):
            def removed(ok, message):
                if not ok:
                    self.report(message)
                elif self.guard(self.manager.forget, name)[0]:
                    self.app.toast(tr("Removed “{name}”").format(name=name))
                    self.manager.scan(lambda *_: None)
            run_helper(["boot-theme-remove", self.loader.id, name], removed)
        self.app.ask(tr('Remove “{value0}”?').format(value0=name),
                     tr("Permanently removes this theme and its unshared cache data. If active, the default is restored. This cannot be undone."),
                     [("ok", tr("Remove"), "danger")], go)

    @Slot(str)
    def installFile(self, url):
        path = Path(local_path(url))
        self._set_busy(tr("Installing {name}…").format(name=path.name))

        def done(entry, error):
            self._set_busy()
            if error:
                self.report(error)
            else:
                self.app.toast(self.describe(entry), 6)
        self.guard(self.manager.install, Item(source=f"local-{self.loader.id}", id=str(path), title=path.name), Download(path.name, path.as_uri()), done)


class BootPage(Controller):
    changed = Signal()

    def __init__(self, app):
        super().__init__(app)
        self._state, self.loaders, self.pages, self._selected = "idle", [], {}, ""

    state = Property(str, lambda self: self._state, notify=changed)

    @Property("QVariantList", notify=changed)
    def detected(self):
        return [{"id": lo.id, "name": lo.name, "supported": lo.supported, "booted": lo.booted,
                 "detail": lo.detail + ("" if lo.supported else " · " + tr(UNSUPPORTED.get(lo.id, "no theme support")))} for lo in self.loaders]

    @Property("QObject*", notify=changed)
    def current(self):
        return self.pages.get(self._selected)

    @Slot()
    def shown(self):
        if self._state != "idle":
            return
        self._state = "loading"
        self.changed.emit()

        def done(loaders, error):
            if error:
                self.app.toast(tr('Bootloader detection failed: {value0}').format(value0=error), 6)
            self.loaders = loaders or []
            self.pages = {lo.id: BootLoader(self.app, lo) for lo in self.loaders if lo.supported}
            self._selected = next(iter(self.pages), "")
            self._state = "ready" if self.pages else "none"
            self.changed.emit()
        net.run_async(boot.detect, done)

    @Slot(str)
    def select(self, loader):
        if loader in self.pages:
            self._selected = loader
            self.changed.emit()
