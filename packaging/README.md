# Orbits packages

Choose the package for your distribution. From the directory containing the package, run the corresponding command.

| Distribution | Install Orbits 1.0.0 RC2 |
| --- | --- |
| Arch Linux | `sudo pacman -U ./orbits-1.0.0rc2-1-any.pkg.tar.zst` |
| Debian 13 (trixie) | `sudo apt install ./orbits_1.0.0~rc2-1_all.deb` |
| Fedora 44 | `sudo dnf install ./orbits-1.0.0~rc2-1.fc44.noarch.rpm` |

GitHub shows the `~` in the Debian and Fedora file names as a dot, so a package downloaded from the release page is called `orbits_1.0.0.rc2-1_all.deb` or `orbits-1.0.0.rc2-1.fc44.noarch.rpm`.

After installing, launch Orbits from your app grid or run `orbits`. On removal, the package restores the login screen and clears Orbits-managed greeter settings. System-wide fonts and themes installed through Orbits are kept.

## Build from a checkout

Run each build on its target distribution. The script runs the Meson test suite and writes packages to `dist/<distribution>/`. Pass a second argument to choose a different output directory.

### Arch Linux

```sh
sudo pacman -S --needed base-devel meson ninja gettext python pyside6 qt6-declarative qt6-svg python-gobject gtk4 libadwaita glib2 gdk-pixbuf2 pango hicolor-icon-theme bubblewrap python-pillow python-fonttools fontconfig polkit dconf gsettings-desktop-schemas
sh packaging/build-native.sh arch
```

For a development build directly from the checkout, run `makepkg -si` in `packaging/arch/` as a regular user.

### Debian 13

```sh
sudo apt install build-essential dpkg-dev xz-utils
sudo apt-get build-dep ./packaging
sh packaging/build-native.sh debian
```

The output includes the binary package and Debian source package files.

### Fedora 44

```sh
sudo dnf install rpm-build redhat-rpm-config dnf5-plugins
sudo dnf builddep packaging/fedora/orbits.spec
sh packaging/build-native.sh fedora
```

The output includes both the binary RPM and source RPM.

## Releases and AUR

`python3 packaging/build-release.py` creates the upstream archive, its SHA-256 checksum, and a checksum-pinned AUR recipe in `dist/aur/`. To update the AUR recipe, generate it from the tagged release tree and use the corresponding GitHub release archive.

The native-package workflow builds all three distributions on pull requests and also supports manual runs. A push of a matching `v<version>` tag builds the packages and attaches them and the upstream archive to the GitHub release.
