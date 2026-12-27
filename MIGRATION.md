# Moving from GTK 4 to Qt 6

Orbits now opens a Qt 6 interface written in QML. The backend is the same Python code, so your wallpapers, fonts, themes,
Looks, collections and settings are used where they are. No data is converted.

## For users

- **Going back:** run `orbits --gtk`, or set `ORBITS_FRONTEND=gtk`. Both interfaces use the same data, and you can switch at any time.
- **New dependency:** PySide6 with Qt Quick and Qt SVG. Packages install it for you. Running from source without it prints what is missing.
- **Start page:** unchanged. Choose Home under **Settings → General → Start page** if you want it.
- **Preferences** are now a page called **Settings**.
- **New settings** are added with defaults and ignored by the GTK interface: `accent_mode`, `accent_custom`, `surface_mode`,
  `reduce_motion`, `sidebar_collapsed`.
- **New files** in `~/.config/orbits/`: `platform-colors.json` (your previous Plasma or qt6ct colors), `login-sddm.json` and
  `login-plasmalogin.json` (your choices in the login editor).

## For developers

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

### Interface conventions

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

### Tests

```sh
tests/run.sh                          # everything, in an isolated profile
```

Inside a Flatpak editor, PySide6 is missing: prefix the command with `flatpak-spawn --host --directory=<repo>`.
`tests/test_qt.py` opens every page without a network and fails on any QML warning. It is skipped when PySide6 is missing.

### Removing the GTK interface

[The roadmap](roadmap.md#qt-interface) lists what still needs a check. Remove `orbits/ui/`,
`orbits/application.py`, `net.cached_texture` and the GTK 4 and libadwaita dependencies once those checks are done.
`orbits/looks.py` still uses Pango to describe fonts.

## Where the work stands

Written on 27 December 2026 for whoever continues on the `qt6-migration` branch. Open items are in
[the roadmap](roadmap.md); this section covers what is already done, so it is not repeated.

### Checked and working

Most of these ran in throwaway containers with a real systemd, logind and polkit, and a headless desktop driven by a
synthetic pointer. They were not run on physical machines.

| Area | Result |
| --- | --- |
| GNOME Shell 51.2 | Header and sidebar dragging, resizing, double-click to maximize, button layout, file drops on Library and My Fonts, wallpaper with undo, time-of-day slideshow, per-monitor wallpaper, Shell theme, search provider |
| Sway, with a virtual pointer | Dragging and resizing a floating window at scale 1, 1.25 and 1.5; tiled window |
| labwc, with a virtual pointer | Dragging, resizing, maximizing, restoring |
| X11 with Openbox | Dragging, resizing, maximizing, minimizing, file drop |
| Plasma, nested Wayland session | Wallpapers, lock screen, rotation, themes, all Plasma add-ons, Looks, fonts, downloads |
| systemd timers | A scheduled Look and a wallpaper rotation both fired |
| For all users | Icon theme and font, install and remove |
| Login screens | GDM and SDDM, apply and reset. Plasma Login Manager, apply, reset and preview. GDM preview: the picture arrives, but without GDM running there is no login dialog |
| Updates | An outdated wallpaper, font and color scheme from the live stores |
| Security profile | Live sandboxes, signatures, root staging and malware detection, on Arch |
| Boot splash | Set with mkinitcpio, dracut and Debian's `update-initramfs`; the theme is in the new image |
| GRUB and rEFInd | Install, apply, default, remove. `grub.cfg` passes `grub-script-check`, but `grub-probe` was a stub and the boot files were made up |
| Packages | Arch, Debian trixie and Fedora 44: built, installed, `orbits --help` runs |
| GDM theme, minisign, root permission and HEIF tests | Pass where their tools are installed; skipped elsewhere |

### Fixed along the way

- A failed initramfs rebuild now puts the previous boot splash back.
- systemd units accept installation paths with spaces and `%`.
- Removing an active GTK, icon or cursor theme on Plasma returns to Plasma's own default. Cursor themes are linked into `~/.icons`.
- Openverse requests stay within its page limit, and an HTTP 5xx error says the service is unavailable.
- The unused `TopBar.qml` is gone.
- Resetting rEFInd and Plasma Login Manager returns the original file byte for byte.
- Resetting GDM also removes the theme backup, and the dconf profile and database if Orbits created them.
  Installs from before this change have no record of that, so their profile stays.
- The Plasma Login Manager preview uses the chosen settings. Greeter previews no longer expose the real folder around a file they replace.
- The GDM preview reaches the session's PipeWire, and says so when `mutter-devkit` is missing.
- Sway gets only a close button and square corners, like niri and Hyprland. The title bar above a tiled window is Sway's own;
  `default_border pixel` in its configuration removes it.

### Traps when testing

- GNOME maximizes large new windows by itself. Wait until the window is floating before testing a drag or resize.
- `Main.overview.hide()` is ignored while the start-up animation runs. Leave the overview before sending pointer input.
- A new synthetic pointer reaches the window late; move it and wait a second before the first press.
- Qt reads dropped files through the document portal, which needs `/dev/fuse`. Without it the drop arrives with no files.
- A container needs `/run/lock` for the privileged helper.
- The packaged `sway` and `labwc` carry a file capability and do not start in a container; run a copy of the program.
- GNOME Shell needs logind, so preview GDM in a container that runs systemd.
- Rotation timers can fire up to a minute late, systemd's default accuracy. Wait at least 140 seconds.
