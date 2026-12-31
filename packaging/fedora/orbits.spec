# Upstream writes pre-releases as 1.0.0rc1; the tilde sorts them before the final version.
%global upstream 2026.12
Name:           orbits
Version:        2026.12
Release:        1%{?dist}
Summary:        Desktop appearance and login screen manager
License:        GPL-3.0-or-later
URL:            https://github.com/niruxx/Orbits
Source0:        %{url}/releases/download/v%{upstream}/orbits-%{upstream}.tar.xz
BuildArch:      noarch
BuildRequires:  meson ninja-build gettext python3-devel python3-gobject python3-pillow python3-fonttools
BuildRequires:  python3-pyside6 qt6-qtdeclarative qt6-qtsvg
BuildRequires:  gtk4 libadwaita glib2-devel gobject-introspection fontconfig gsettings-desktop-schemas
Requires:       python3 >= 3.11, python3-gobject, python3-pillow, python3-fonttools
Requires:       python3-pyside6, qt6-qtdeclarative, qt6-qtsvg
Requires:       gtk4 >= 4.14, libadwaita >= 1.7
Requires:       bubblewrap gobject-introspection polkit dconf fontconfig gsettings-desktop-schemas hicolor-icon-theme
# Builds the GDM theme; Fedora ships it in a -devel package.
Requires:       /usr/bin/glib-compile-resources
Suggests:       gdm mutter-devkit sddm qt6ct gnome-shell gnome-shell-extension-user-theme xfconf clamav minisign plymouth
Recommends:     xdg-desktop-portal

%description
Discover wallpapers, fonts and themes, save desktop Looks and customize the
login screen.

%prep
%autosetup -n orbits-%{upstream}

%build
%meson
%meson_build

%install
%meson_install
%py_byte_compile %{python3} %{buildroot}/usr/lib/orbits
%find_lang %{name}

%check
%meson_test

%preun
if [ "$1" -eq 0 ]; then
  /usr/bin/python3 -I /usr/lib/orbits/orbits/gdm/helper.py uninstall || exit 1
fi

%files -f %{name}.lang
%dir %{_pkgdocdir}
%license %{_pkgdocdir}/LICENSE
%doc %{_pkgdocdir}/README.md
%{_bindir}/orbits
%{_mandir}/man1/orbits.1*
/usr/lib/orbits/
%{_datadir}/applications/io.github.niruxx.Orbits.desktop
%{_datadir}/dbus-1/services/io.github.niruxx.Orbits.SearchProvider.service
%{_datadir}/gnome-shell/search-providers/io.github.niruxx.Orbits.search-provider.ini
%{_datadir}/polkit-1/actions/io.github.niruxx.Orbits.policy
%{_datadir}/metainfo/io.github.niruxx.Orbits.metainfo.xml
%{_datadir}/icons/hicolor/scalable/apps/io.github.niruxx.Orbits.svg
%dir %{_datadir}/gnome-shell
%dir %{_datadir}/gnome-shell/search-providers

%changelog
* Thu Dec 31 2026 Orbits maintainers <noreply@github.com> - 2026.12-1
- Publish the stable December release using calendar versioning.

* Mon Dec 28 2026 Orbits maintainers <noreply@github.com> - 1.0.0~rc2-1
- Install system fonts and themes when the user's files are group-writable.

* Sun Dec 27 2026 Orbits maintainers <noreply@github.com> - 1.0.0~rc1-1
- Package the first release candidate of Orbits 1.0.0.

* Thu Nov 26 2026 Orbits maintainers <noreply@github.com> - 0.3.0-1
- Package the Orbits 0.3.0 release.
