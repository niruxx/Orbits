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
returns a clean PNG. Saved API keys reach QML only as "saved" or "not saved". Global Themes and SDDM themes contain code, so
Orbits lists the installed ones and never downloads them.

**Forms.** Login, lock screen and settings pages are described as data (`row`, `section`) by their backend and drawn by `FormView`.
A new option needs no QML.

### Tests

```sh
tests/run.sh                          # everything, in an isolated profile
```

`tests/test_qt.py` opens every page without a network and fails on any QML warning. It is skipped when PySide6 is missing.

### Removing the GTK interface

[FEATURE_PARITY.md](FEATURE_PARITY.md) lists what still needs a check on a real system. Remove `orbits/ui/`,
`orbits/application.py`, `net.cached_texture` and the GTK 4 and libadwaita dependencies once those checks are done.
`orbits/looks.py` still uses Pango to describe fonts.
