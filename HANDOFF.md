# Handoff: `qt6-migration`

State as of commit `2abd20d` (2026-12-26). Written for the next Claude session working on this branch.
Delete this file before merging to `main`.

## Start here

```sh
./orbits-run                          # run the app; needs PySide6 and PyGObject on the host
sh tests/run.sh                       # whole suite, isolated from your real settings
QT_QPA_PLATFORM=offscreen sh tests/run.sh -p test_qt.py
```

- Always use `tests/run.sh`. Plain `python3 -m unittest` silently skips the interface tests.
- Inside the VS Code Flatpak, PySide6 is missing. Prefix commands with `flatpak-spawn --host --directory=<repo>`.
- The last full run was 398 tests: 1 failure and 14 skipped. The skip reasons were not reviewed.

## Must fix before merging

### 1. Failing test: the privileged helper is out of sync

`tests/test_remaining_security.py`, `test_embedded_validators_match_application_source`

`validate_theme_file` exists in both `orbits/asset_validation.py` and `orbits/gdm/helper.py`, and the test requires
identical source. The first copy gained this rule and the helper did not:

```python
    if kind == 'plasma-decorations' and re.fullmatch(r'[\w .()+-]+rc', name):
        text_name = True
```

It goes directly after the `plasma-themes` / `plasmarc` rule. The other three shared validators match. The helper runs
with elevated privileges, so review the rule as a security change; do not relax the test.

### 2. Translation file list is stale

In `po/POTFILES`:

- Remove `orbits/qml/pages/GlobalThemesPage.qml`; that file was deleted, so string extraction may fail on it.
- Check whether `orbits/plasma_addons.py` has translatable strings, and add it if so.

Then run `po/update.sh`. `orbits.pot` and `es.po` predate the latest interface text, for example "Minimize".

## Should do

- **Add tests for `orbits/plasma_addons.py`.** No test file refers to it. It covers window decorations, KWin effects and
  scripts, task switchers, splash screens, widgets and wallpaper plugins. Most of these contain code, so the consent step
  before installing deserves a test.
- **Update the docs.** `FEATURE_PARITY.md` line 63 still names `GlobalThemesPage` and says "Installed ones only". Check the
  Global Themes statement in `MIGRATION.md` line 40 too. Neither covers the new add-on kinds or the built-in title bar.
- **Decide on `orbits/qml/pages/TopBar.qml`.** It is an unused draft of a separate title bar, replaced by the current
  design. It looks safe to delete, but the owner has not confirmed that.

## Needs checking by hand

These could not be confirmed with simulated input:

- Dragging the header or sidebar's empty space to move the window.
- Dragging the window edges and corners to resize it.
- How the frameless window looks on the real desktop. It draws a thin border and no shadow of its own.
- GNOME, X11 and tiling desktops. Only KWin on Wayland was tried, in a nested session.

Buttons for maximize and restore, double-click to maximize, and the right-click window menu were confirmed in that session.

## Seen but not investigated

- **GTK Themes** showed placeholder icons for all five installed themes after about 6 seconds, in an isolated off-screen
  run. It may be slow previews, that environment, or a bug. Check it in the real app first.
- **KDE Store** thumbnails for "Starry Nebula 219 4K Wallpaper" and "KDE Plasma Nebula 187 HD" do not fill their cards.
  The source images may contain blank bands.
- **NASA APOD** on Home returned HTTP 429 (too many requests) once, probably from repeated test runs.

## How the new interface parts work

- **Title bar:** there is no separate bar. `Main.qml` makes the window frameless and overlays `WindowButtons`.
  `PageHeader` reserves space for them through `Theme.controlsInset`, and `WindowDrag` fills its empty space. In windows
  under 760 px, a slim row holds the menu and the buttons instead.
- **Button order:** `window_buttons()` in `orbits/qt/app.py` reads the KDE or GNOME setting once per launch.
- **Scrolling pages:** `PageScroll` pins its `PageHeader` automatically. Pages whose header is inside a `ListView` set
  `pin: list` themselves and need `z` on the list header (`HomePage`, `FontsPage`).
- **Header wrapping:** `squeeze` is how far a stretching search field may shrink before the controls wrap.
- **Sidebar collapse:** the page takes its final width at once and then slides. Do not bind its width to the animated
  sidebar width; that rearranges the card grid every frame and brings the stutter back.
- **Hover colors:** fade from `Theme.clear(color)`, not `"transparent"`, which passes through gray.
- **Durations:** use `Theme.fast`, `Theme.normal` and `Theme.slow`; they become 0 when "Reduce motion" is on.
- **New shared components** must be listed in `orbits/qml/Orbits/UI/qmldir`; a test checks this.
