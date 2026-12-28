# Developing Orbits

Orbits opens a Qt 6 interface written in QML. The GTK 4 interface it replaced shares the same Python code, data and settings.

| Layer | Location |
| --- | --- |
| Pages | `orbits/qml/Main.qml`, `orbits/qml/pages/` |
| Components and design tokens | `orbits/qml/Orbits/UI/`, tokens in `Theme.qml` |
| Controllers (what QML can see) | `orbits/qt/` |
| Services and providers | `orbits/*.py`, `orbits/sources/` |
| Desktop adapters | `orbits/desktop.py`, `orbits/kde.py`, `orbits/platform_colors.py` |
| Login screens | `orbits/login/`, one module for each manager |
| Privileged helper | `orbits/gdm/helper.py`, through polkit |
| Previous interface | `orbits/ui/`, `orbits/application.py` |

**Why PySide6.** The security-relevant parts of Orbits (archive checks, isolated decoders, the privileged helper) are tested
Python. PySide6 keeps them unchanged and is in the official Arch, Debian and Fedora repositories.

**Main loop.** Services report back through GLib. Qt normally runs GLib's main context itself; `share_main_loop()` covers Qt
builds without GLib. Post results with `priority=GLib.PRIORITY_DEFAULT`: at idle priority, a running animation holds them back.

**Models.** `RowModel` holds plain dictionaries and updates rows in place, which keeps scroll position and focus. Do not name a role after an
existing QML property such as `state`, `font` or `enabled`, and do not start a property name with `on`.

**Untrusted content.** QML never opens a downloaded file. The `Preview` type passes images and fonts through the isolated workers and
returns a clean PNG. Saved API keys reach QML only as "saved" or "not saved". SDDM themes contain code, so Orbits
lists the installed ones and never downloads them.

**Plasma add-ons.** `orbits/plasma_addons.py` covers Global Themes, window decorations, KWin effects and scripts, task switchers,
splash screens, widgets and wallpaper plugins. All but window decorations contain code: `ThemeManager.install` refuses them
without `consent=True`, which the interface passes only after the user agrees. Compiled programs and links are rejected.

**Forms.** Login, lock screen and settings pages are described as data (`row`, `section`) by their backend and drawn by `FormView`.
A new option needs no QML.

## Interface conventions

- **Title bar:** there is no separate bar. `Main.qml` makes the window frameless and overlays `WindowButtons`. `PageHeader`
  reserves space for them through `Theme.controlsInset`, and `WindowDrag` fills its empty space. In windows under 760 px,
  a slim row holds the menu and the buttons instead.
- **Button order:** `window_buttons()` in `orbits/qt/app.py` reads the KDE or GNOME setting once per launch.
- **Scrolling pages:** `PageScroll` pins its `PageHeader` automatically. Pages whose header is inside a `ListView` set
  `pin: list` themselves and need `z` on the list header (`HomePage`, `FontsPage`).
- **Header wrapping:** `squeeze` is how far a stretching search field may shrink before the controls wrap.
- **Sidebar collapse:** the page takes its final width at once and then slides. Do not bind its width to the animated
  sidebar width; that rearranges the card grid every frame and makes it stutter.
- **Hover colors:** fade from `Theme.clear(color)`, not `"transparent"`, which passes through gray.
- **Durations:** use `Theme.fast`, `Theme.normal` and `Theme.slow`; they become 0 when "Reduce motion" is on.
- **New shared components** must be listed in `orbits/qml/Orbits/UI/qmldir`; a test checks this.

## Tests

```sh
tests/run.sh                          # everything, in an isolated profile
```

Inside a Flatpak editor, PySide6 is missing: prefix the command with `flatpak-spawn --host --directory=<repo>`.
`tests/test_qt.py` opens every page without a network and fails on any QML warning. It is skipped when PySide6 is missing.

## Removing the GTK interface

The previous interface stays available through `orbits --gtk`. Once the open checks in [the roadmap](../roadmap.md) are done, remove
`orbits/ui/`, `orbits/application.py`, `net.cached_texture` and the GTK 4 and libadwaita dependencies.
`orbits/looks.py` still uses Pango to describe fonts.

## Traps when testing

- GNOME maximizes large new windows by itself. Wait until the window is floating before testing a drag or resize.
- `Main.overview.hide()` is ignored while the start-up animation runs. Leave the overview before sending pointer input.
- A new synthetic pointer reaches the window late; move it and wait a second before the first press.
- Qt reads dropped files through the document portal, which needs `/dev/fuse`. Without it the drop arrives with no files.
- A container needs `/run/lock` for the privileged helper.
- The packaged `sway` and `labwc` carry a file capability and do not start in a container; run a copy of the program.
- GNOME Shell needs logind, so preview GDM in a container that runs systemd.
- Rotation timers can fire up to a minute late, systemd's default accuracy. Wait at least 140 seconds.
- Qt's software renderer ignores the clip of a `Shape` that is completely outside it. `Corners.qml` hides those itself.
- `kwin_wayland --virtual --scale` enlarges the output without scaling it. Set the scale with `kscreen-doctor output.1.scale.1.25`.
- GRUB started from an emulated CD needs several seconds to load a background image.
