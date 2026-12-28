<h1 align="center"><img src="docs/images/banner.svg" alt="Orbits — Desktop customization for Linux" width="100%"></h1>

<p align="center">
  Wallpapers, fonts, themes, colors and login screens for KDE Plasma, GNOME and more, in one Qt 6 app.<br>
  Find something you like, preview it, and save the whole setup as a reusable <b>Look</b>.
</p>

<p align="center">
  <a href="https://github.com/niruxx/Orbits/releases"><b>Download</b></a> ·
  <a href="#features">Features</a> ·
  <a href="#screenshots">Screenshots</a> ·
  <a href="#get-started">Get started</a> ·
  <a href="#faq">FAQ</a> ·
  <a href="docs/reference.md">Reference</a>
</p>

<p align="center">
  <picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="docs/images/looks.webp">
    <img src="docs/images/tour.webp" alt="A short tour of Orbits: the welcome screen, KDE Store wallpapers, color palettes, the library, saved Looks and the login screen editor" width="92%">
  </picture>
</p>

<p align="center"><img src="docs/images/divider.svg" alt="" width="100%"></p>

## Features

<table>
  <tr>
    <td width="112" align="center"><img src="docs/images/feature-wallpapers.svg" alt="" width="80" height="80"></td>
    <td><b>Wallpapers</b><br>Discover images from the KDE Store, Wallhaven, Bing Daily, NASA APOD, Openverse, and authenticated Reddit communities. Import your own, organize collections, schedule rotation, or compose a background across monitors.</td>
  </tr>
  <tr>
    <td width="112" align="center"><img src="docs/images/feature-fonts.svg" alt="" width="80" height="80"></td>
    <td><b>Fonts</b><br>Browse Google Fonts and Nerd Fonts, import local families, compare samples, inspect glyphs and variable axes, and set interface, document, or monospace fonts.</td>
  </tr>
  <tr>
    <td width="112" align="center"><img src="docs/images/feature-themes.svg" alt="" width="80" height="80"></td>
    <td><b>Themes and app colors</b><br>Manage GTK, Plasma, GNOME Shell, icon, cursor, and sound themes. Preview one palette for GTK, Plasma, and Qt apps, generate colors from an image, or export color files for supported apps.</td>
  </tr>
  <tr>
    <td width="112" align="center"><img src="docs/images/feature-looks.svg" alt="" width="80" height="80"></td>
    <td><b>Looks</b><br>Save wallpaper, themes, fonts, and colors together. Switch between setups, schedule them, or share a <code>.orbits</code> file. Orbits saves a snapshot before applying a Look.</td>
  </tr>
  <tr>
    <td width="112" align="center"><img src="docs/images/feature-login.svg" alt="" width="80" height="80"></td>
    <td><b>Login and boot</b><br>Preview and customize GDM, SDDM, or Plasma Login Manager, manage Plymouth boot splashes, and apply themes to supported GRUB or rEFInd installations.</td>
  </tr>
</table>

<p align="center"><img src="docs/images/divider.svg" alt="" width="100%"></p>

## Screenshots

<table>
  <tr>
    <td width="50%" valign="top"><a href="docs/images/kde-store.webp"><img src="docs/images/kde-store.webp" alt="Orbits showing the KDE Store page with a grid of community wallpapers" width="100%"></a><br><b>KDE Store</b><br>Community wallpapers, ready to install</td>
    <td width="50%" valign="top"><a href="docs/images/library.webp"><img src="docs/images/library.webp" alt="Orbits showing the Library page with twelve installed wallpapers" width="100%"></a><br><b>Library</b><br>Everything you have installed or imported</td>
  </tr>
  <tr>
    <td width="50%" valign="top"><a href="docs/images/looks.webp"><img src="docs/images/looks.webp" alt="Orbits showing six saved Looks, each with a wallpaper and its color palette" width="100%"></a><br><b>Looks</b><br>Whole-desktop setups you can switch between</td>
    <td width="50%" valign="top"><a href="docs/images/app-colors.webp"><img src="docs/images/app-colors.webp" alt="Orbits showing the Catppuccin palette previewed on common controls" width="100%"></a><br><b>App Colors</b><br>Try a palette before applying it</td>
  </tr>
  <tr>
    <td width="50%" valign="top"><a href="docs/images/nerd-fonts.webp"><img src="docs/images/nerd-fonts.webp" alt="Orbits showing Nerd Fonts families shown in their own typefaces" width="100%"></a><br><b>Nerd Fonts</b><br>Every family previewed in its own typeface</td>
    <td width="50%" valign="top"><a href="docs/images/login-screen.webp"><img src="docs/images/login-screen.webp" alt="Orbits showing the login screen editor with a wallpaper, clock and password prompt" width="100%"></a><br><b>Login Screen</b><br>Design your login screen before you apply it</td>
  </tr>
</table>

<sub>Wallpapers belong to their authors; see the <a href="docs/images/CREDITS.md">image credits</a>.</sub>

<p align="center"><img src="docs/images/divider.svg" alt="" width="100%"></p>

## Get started

Orbits targets **KDE Plasma 6** and **GNOME 47+**, and supports selected appearance settings on **Budgie, Cinnamon, Xfce, niri, and Hyprland**.

### Install a package

Download the file for your distribution from the [v1.0.0rc2 release](https://github.com/niruxx/Orbits/releases/tag/v1.0.0rc2), then run the matching command in your download folder. This is a release candidate for 1.0.0.

| Distribution | Command |
| --- | --- |
| Arch Linux | `sudo pacman -U ./orbits-1.0.0rc2-1-any.pkg.tar.zst` |
| Debian 13 | `sudo apt install ./orbits_1.0.0.rc2-1_all.deb` |
| Fedora 44 | `sudo dnf install ./orbits-1.0.0.rc2-1.fc44.noarch.rpm` |

Open Orbits from your app grid. **System Check** in the sidebar shows what works on your system and can install missing packages.

Asset processing requires bubblewrap with working unprivileged user namespaces. Login-screen customization requires GDM, SDDM, or Plasma Login Manager, and scheduled wallpaper or Look changes require systemd user services.

### Run from source

```sh
git clone https://github.com/niruxx/Orbits.git
cd Orbits
./orbits-run
```

Run `./install.sh` to add Orbits to your app grid for the current user, or `./install.sh --uninstall` to remove the launcher. The [packaging guide](packaging/README.md) covers Meson, Debian, Fedora, and release builds.

<details>
<summary><b>What you need to run from source</b></summary>

Running from source requires **Python 3.11+**, PySide6 with Qt **6.8+**, PyGObject, GTK **4.14+**, libadwaita **1.7+**, the GNOME desktop GSettings schemas, polkit, `glib-compile-resources`, Fontconfig, Pillow, and FontTools.

</details>

<p align="center"><img src="docs/images/divider.svg" alt="" width="100%"></p>

## FAQ

<details>
<summary><b>Does Orbits work outside GNOME?</b></summary>

Yes. KDE Plasma is supported for wallpapers, color schemes, accents, themes, fonts, and the lock and login screens. You can apply desktop wallpapers, GTK themes, icons, cursors, and fonts on Budgie, Cinnamon, and Xfce. Budgie on Wayland supports static desktop wallpapers. Xfce requires `xfconf`, and you need to set a wallpaper in Xfce Desktop Settings before Orbits can apply one. See the [desktop support reference](docs/reference.md#desktop-support-and-translations) for feature limits or open **System Check** in the sidebar.

</details>

<details>
<summary><b>When will Orbits ask for my password?</b></summary>

Orbits uses polkit for system changes such as applying login-screen settings, boot themes, or system-wide fonts and themes. The in-app login preview lets you check your design before pressing **Apply**. Applied login-screen changes appear the next time you log out.

</details>

<details>
<summary><b>How do I go back to my previous appearance?</b></summary>

Use **Undo** when offered, or restore the snapshot saved before applying a Look. On supported theme pages, **Restore Default Theme** returns to the desktop default. In **Login Screen**, open the page menu and choose **Reset to Defaults…**.

</details>

<details>
<summary><b>Can I still use the previous interface?</b></summary>

Yes. Run `orbits --gtk`. Both interfaces share your library and settings, so you can switch at any time.

</details>

<details>
<summary><b>Can I use Orbits offline?</b></summary>

Enable **Settings → Downloads → Offline Mode** to use installed items and previously cached catalogue results, previews, and completed downloads. Uncached catalogue content needs a connection.

</details>

<details>
<summary><b>What travels with a shared Look?</b></summary>

A `.orbits` export can include its screenshot and wallpaper assets, including frames for XML wallpapers. Store-installed themes and fonts can be pulled from their source when needed. Recipients may need to install local fonts separately. Applying login-screen settings still requires authenticated **Apply** in the editor.

</details>

<details>
<summary><b>How does Orbits handle downloaded assets?</b></summary>

Orbits validates assets, isolates supported parsers and previews with bubblewrap, and installs supported theme data without running downloaded installers. Optional ClamAV scanning and trusted-publisher verification are available in **Settings → Protection**. Publisher verification accepts Ed25519 Minisign keys and `.minisig` files only; with Minisign 2, publishers need to create their key with `minisign -G -E`. See the [security reference](docs/reference.md#security-and-malware-prevention) for details.

</details>

<p align="center"><img src="docs/images/divider.svg" alt="" width="100%"></p>

## More documentation

- [Orbits reference](docs/reference.md) covers shortcuts, feature settings, file locations, security, and tests.
- [Development notes](docs/development.md) explain the code layout, interface conventions, and testing.
- [Packaging guide](packaging/README.md) covers local builds and release artifacts.
- [Translation guide](po/README.md) explains how to contribute translations.
- [Roadmap](roadmap.md) lists what still needs a real machine or a decision.

Orbits is licensed under the [GNU General Public License](LICENSE).
