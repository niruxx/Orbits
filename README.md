# Orbits

![Orbits — Desktop customization for GNOME](docs/images/banner.svg)

Personalize your GNOME desktop with a GTK4 and libadwaita app. Discover wallpapers and fonts, preview a new color palette or login screen, and save your setup as a reusable **Look**.

[✨ Features](#-features) · [📸 Screenshots](#-screenshots) · [🚀 Get started](#-get-started) · [💬 FAQ](#-faq) · [📚 Reference](docs/reference.md)

## ✨ Features

| | What you can do |
| --- | --- |
| 🌄 **Wallpapers** | Discover images from the KDE Store, Wallhaven, Bing Daily, NASA APOD, Openverse, and authenticated Reddit communities. Import your own images, organize collections, schedule rotation, or compose a background across monitors. |
| 🔤 **Fonts** | Browse Google Fonts and Nerd Fonts, import local families, compare samples, inspect glyphs and variable axes, and set interface, document, or monospace fonts. |
| 🎨 **Themes and app colors** | Manage GTK, GNOME Shell, icon, cursor, and sound themes. Preview libadwaita palettes, generate colors from an image, or export color files for supported apps. |
| 🪐 **Looks** | Save wallpaper, themes, fonts, and colors together. Switch between setups, schedule them, or share a `.orbits` file. Orbits saves a snapshot before applying a Look. |
| 🌙 **Login and boot** | Preview and customize GDM, manage Plymouth boot splashes, and apply themes to supported GRUB or rEFInd installations. |

## 📸 Screenshots

### 🎨 App Colors

Preview a Catppuccin palette on common controls before applying it to your apps.

![Orbits App Colors in dark mode with the Catppuccin palette preview and preset swatches](docs/images/app-colors.png)

### 🌙 Login Screen

Preview the GDM greeter with a custom gradient and see the login and lock-screen editing controls.

![Orbits Login Screen editor showing a purple gradient behind the demo account’s password prompt](docs/images/login-screen.png)

## 🚀 Get started

Orbits targets **GNOME 47+**. Running from source requires **Python 3.11+**, PyGObject, GTK **4.14+**, libadwaita **1.7+**, polkit, `glib-compile-resources`, Fontconfig, Pillow, and FontTools. Asset processing requires bubblewrap with working unprivileged user namespaces. GDM is required for login-screen customization, and scheduled wallpaper or Look changes require systemd user services.

### Arch Linux

From the repository root, install the dependencies and build the package.

```sh
sudo pacman -S bubblewrap python-gobject gtk4 libadwaita polkit glib2 fontconfig python-pillow python-fonttools
cd packaging/arch
makepkg -si
```

### Run from source

With the dependencies installed, run this from the repository root.

```sh
./orbits-run
```

Run `./install.sh` to add Orbits to your app grid for the current user. Use `./install.sh --uninstall` to remove the launcher. See the [packaging guide](packaging/README.md) for Meson, Debian, Fedora, and release build instructions.

## 💬 FAQ

### Does Orbits work outside GNOME?

Selected appearance settings also work on Cinnamon, Budgie, and XFCE. XFCE requires `xfconf`, and its monitor wallpaper settings must first be initialized in Desktop Settings. Open **Main Menu → System Check** to see which features your session supports.

### When will Orbits ask for my password?

Orbits uses polkit for system changes such as applying GDM settings, boot themes, or system-wide fonts and themes. The in-app login preview lets you check your design before pressing **Apply**. Applied GDM changes appear the next time you log out.

### How do I go back to my previous appearance?

Use **Undo** when offered, or restore the snapshot saved before applying a Look. On supported theme pages, **Restore Default Theme** returns to the desktop default. In **Login Screen**, open the page menu and choose **Reset Everything to Defaults** to restore GDM.

### Can I use Orbits offline?

Enable **Preferences → General → Offline Mode** to use installed items and previously cached catalogue results, previews, and completed downloads. Uncached catalogue content needs a connection.

### What travels with a shared Look?

A `.orbits` export can include its screenshot and wallpaper assets, including frames for XML wallpapers. Store-installed themes and fonts can be pulled from their source when needed. Recipients may need to install local fonts separately. Applying login-screen settings still requires authenticated **Apply** in the editor.

### How does Orbits handle downloaded assets?

Orbits validates assets, isolates supported parsers and previews with bubblewrap, and installs supported theme data without running downloaded installers. Optional ClamAV scanning and trusted-publisher verification are available in Preferences. See the [security reference](docs/reference.md#security-and-malware-prevention) for details.

## 📚 More documentation

- [Orbits reference](docs/reference.md) covers shortcuts, feature settings, file locations, security, and tests.
- [Packaging guide](packaging/README.md) covers local builds and release artifacts.
- [Translation guide](po/README.md) explains how to contribute translations.
- [Roadmap](roadmap.md) tracks planned work.

Orbits is licensed under the [GNU General Public License](LICENSE).
