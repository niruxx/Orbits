# Feature parity: GTK 4 → Qt 6

Every feature of the GTK interface, where it lives in the Qt interface, and how far it has been checked.
The GTK interface is still included and opens with `orbits --gtk`.

**Status**

- **Live**: exercised in the running Qt application against the real store, file or tool, using an isolated profile.
- **Tested**: covered by automated tests, or displayed and operated without the final system change.
- **Migrated**: the code is in place and its page loads, but the action itself has not been run from the Qt interface.

No Qt feature is missing. Rows marked *Migrated* or *Tested* need a check on a real system before the GTK interface is removed.

## Wallpapers

| Feature | GTK | Qt | Status | Tests | Limits |
| --- | --- | --- | --- | --- | --- |
| KDE Store, Wallhaven, Bing Daily | `ui/browse.py` | `qt/browse.py`, `BrowsePage` | Live | `test_qt`, `test_ui_models` | |
| NASA APOD, Openverse | `ui/browse.py` | same | Migrated | `test_good_to_haves` | The final live check was refused by the services' rate limits (HTTP 429) |
| Reddit | `ui/browse.py` | same | Migrated | `test_good_to_haves` | Needs your own access token |
| Search, sort, categories, paging | `ui/browse.py` | `Catalogue` | Live | `test_ui_models` | |
| Hide Installed, Fits My Screen | `ui/browse.py` | `Catalogue` | Tested | `test_ui_models` | |
| Grid and list view | grid only | `Catalogue` | Migrated | | New in Qt |
| Details, ratings, changelog, comments | `ui/detail.py` | `ItemDetail` | Live | | |
| Install with progress | `ui/browse.py` | `qt/browse.py` | Live | `test_download_security` | |
| Apply, lock screen, login screen, uninstall | `ui/detail.py` | `ItemDetail`, `LibraryDetail` | Migrated | `test_wallpaper_state`, `test_kde` | |
| Offline catalogue | `ui/browse.py` | `Catalogue` | Tested | `test_qt`, `test_good_to_haves` | |

## Library, updates and downloads

| Feature | GTK | Qt | Status | Tests | Limits |
| --- | --- | --- | --- | --- | --- |
| Library grid, filters, search | `ui/library_page.py` | `LibraryPage` | Live | `test_qt` | |
| Import by dialog or drop | `ui/library_page.py` | `LibraryPage` | Tested | `test_qt` | Dropping files has not been tried |
| Favorites, collections | `ui/library_page.py` | `LibraryDetail` | Tested | `test_qt` | |
| Crop, blur, dim, tint | `ui/wallpaper_tools.py` | `EditorSheet` | Tested | `test_wallpaper_tools` | |
| Rotation, time-of-day slideshow | `ui/wallpaper_tools.py` | `RotationSheet`, `SlideshowSheet` | Migrated | `test_wallpaper_tools` | Dialogs opened; nothing was scheduled or applied |
| Per-monitor wallpaper, duplicates | `ui/wallpaper_tools.py` | `MonitorSheet`, `DuplicatesSheet` | Migrated | `test_wallpaper_tools` | Per-monitor dialog opened; nothing was applied |
| Updates, one or all | `ui/updates_page.py` | `UpdatesPage` | Tested | `test_good_to_haves` | No outdated item was available to update |
| Downloads: pause, resume, cancel, clear | `ui/downloads_page.py` | `DownloadsPage` | Live (progress), Migrated (pause, resume) | `test_good_to_haves` | |

## Fonts

| Feature | GTK | Qt | Status | Tests | Limits |
| --- | --- | --- | --- | --- | --- |
| Google Fonts, Nerd Fonts, live samples | `ui/fonts_browse.py` | `FontBrowsePage` | Live | `test_fonts_looks` | |
| Font details, install | `ui/fonts_browse.py` | `FontBrowsePage` | Live | `test_fonts_looks` | |
| Desktop fonts and rendering | `ui/fonts_page.py` | `FontsPage` | Migrated | `test_kde` | |
| Import, enable, collections, all users | `ui/fonts_page.py` | `FontsPage` | Migrated | `test_font_collections` | |
| Glyph map, axes, features, license | `ui/font_tools.py` | `FontInspector` | Live | `test_final_security` | |
| Compare and pairings | `ui/font_tools.py` | `FontCompare` | Live | | |
| Emoji, hinting, substitutions | `ui/font_tools.py` | `FontRules` | Tested | `test_good_to_haves` | |

## Themes

| Feature | GTK | Qt | Status | Tests | Limits |
| --- | --- | --- | --- | --- | --- |
| GTK 1–4, Shell, sound, terminal, icon, cursor, boot splash: installed | `ui/themes_page.py` | `ThemesPage` | Live (lists and previews) | `test_theme_features` | |
| Same: store catalogue | `ui/themes_page.py` | `Catalogue` | Live | `test_theme_features` | |
| Same: install, apply, remove, all users, restore default | `ui/theme_actions.py` | `qt/themes.py` | Migrated | `test_theme_defaults`, `test_theme_cleanup` | |
| Libadwaita theming | `ui/themes_page.py` | `ThemesPage` | Migrated | `test_theme_features` | |
| Plasma color schemes and Plasma themes | none | `ThemesPage` | Live (lists, catalogue), Tested (rest) | `test_kde` | Packages that contain code are refused |
| Plasma Global Themes | none | `GlobalThemesPage` | Live (list), Tested (apply) | `test_kde` | Installed ones only; they contain code |
| GRUB and rEFInd themes | `ui/boot_page.py` | `BootPage` | Live (detection), Migrated (rest) | `test_boot_imports`, `test_boot_errors` | |

## Looks and colors

| Feature | GTK | Qt | Status | Tests | Limits |
| --- | --- | --- | --- | --- | --- |
| Save a Look | `ui/looks_page.py` | `LooksPage` | Live | `test_fonts_looks` | |
| Apply a Look, choose parts | `ui/looks_page.py` | `ApplyLookSheet` | Tested | `test_fonts_looks` | `--apply-look` was run without a desktop session |
| Rename, history, export, share | `ui/looks_page.py` | `LooksPage` | Migrated | `test_fonts_looks` | |
| Schedule, community catalogue | `ui/look_tools.py` | `LookSchedule`, `LookGallery` | Migrated | `test_good_to_haves` | Dialogs opened; nothing was scheduled |
| Presets, custom colors, light and dark, preview | `ui/colors_page.py` | `ColorsPage` | Live | `test_features` | |
| Colors from a wallpaper or image, import, export | `ui/colors_page.py` | `ColorsPage` | Migrated | `test_good_to_haves` | |
| GTK, libadwaita, Flatpak targets | `ui/colors_page.py` | `ColorsPage` | Migrated | `test_features` | |
| Plasma and Qt (`qt6ct`) targets | none | `ColorsPage` | Tested | `test_platform_colors` | |

## Login, lock screen and system

| Feature | GTK | Qt | Status | Tests | Limits |
| --- | --- | --- | --- | --- | --- |
| GDM editor | `ui/gdm_page.py`, `ui/gdm_controls.py` | `LoginPage` | Migrated | `test_gdm_features`, `test_helper` | GDM was not installed on the test system |
| SDDM editor | none | `LoginPage` | Tested | `test_login` | Settings depend on what the selected theme declares |
| Plasma Login Manager editor | none | `LoginPage` | Tested | `test_login` | No banner or logo; the greeter has no such setting |
| Real greeter preview | `gdm/preview.py` | same button | Live (SDDM, Plasma: starts and stops) | | GDM's needs GNOME Shell |
| Apply and reset login settings | `gdm/helper.py` | same helper | Tested | `test_login`, `test_helper` | Not run with administrator rights |
| Lock screen | wallpaper only | `LockPage` | Tested | `test_kde` | Plasma and GNOME |
| System Check | `ui/system_check.py` | `SystemCheckPage` | Live | | |
| Settings, publishers, storage | `ui/preferences.py` | `SettingsPage` | Tested | `test_preferences`, `test_qt` | |

## Application

| Feature | GTK | Qt | Status | Tests |
| --- | --- | --- | --- | --- |
| Global search, Quick Switcher | `ui/global_search.py`, `ui/window.py` | `SearchSheet`, `SwitcherSheet` | Live | `test_qt` |
| Welcome tour, about | `ui/welcome.py` | `Welcome`, `AboutSheet` | Migrated | |
| Undo | `application.py` | `qt/app.py` | Migrated | `test_wallpaper_state` |
| Command line, single instance | `application.py` | `qt/app.py` | Live | `test_qt` |
| GNOME Shell search provider | `search_provider.py` | unchanged | Migrated | |
| Malware scan and rejection reports | `application.py` | `Questions`, rejection sheet | Migrated | `test_malware_rejection`, `test_clamav` |
| Home | none | `HomePage` | Live | `test_qt` |
| Light and dark, accent, narrow windows | libadwaita | `Theme.qml` | Live | `test_qt` |
