#!/bin/sh
# Run on the target distribution with the recipe's build dependencies installed.
set -eu

target=${1:-}
case "$target" in
    arch|debian|fedora) ;;
    *) printf 'Usage: %s {arch|debian|fedora} [output-directory]\n' "$0" >&2; exit 2 ;;
esac

root=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
output=${2:-"$root/dist/$target"}
mkdir -p -- "$output"
output=$(CDPATH='' cd -- "$output" && pwd)
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
trap 'exit 1' HUP INT TERM

archive=$(python3 "$root/packaging/build-release.py" --output "$work")
source=${archive%.tar.xz}
version=${source##*/orbits-}
tar -xf "$archive" -C "$work"

case "$target" in
    arch)
        # Build the checksum-pinned release recipe against the local archive.
        # Leave the generated AUR recipe untouched for publication.
        cd "$work/aur"
        cp -- "$archive" .
        sed -i 's|^source=.*|source=("orbits-$pkgver.tar.xz")|' PKGBUILD
        PKGDEST="$work" makepkg --cleanbuild --force
        cp -- "$work"/*.pkg.tar.* "$output/"
        ;;
    debian)
        # Debian sorts 1.0.0~rc1 before 1.0.0.
        upstream=$(printf '%s' "$version" | sed 's/rc/~rc/')
        cp -a "$source/packaging/debian" "$source/debian"
        cp -- "$archive" "$work/orbits_${upstream}.orig.tar.xz"
        cd "$source"
        dpkg-buildpackage -us -uc
        cp -- "$work"/*.deb "$work"/*.buildinfo "$work"/*.changes \
            "$work"/*.dsc "$work"/*.debian.tar.* "$work"/*.orig.tar.* "$output/"
        ;;
    fedora)
        mkdir -p "$work/rpm/SOURCES"
        cp -- "$archive" "$work/rpm/SOURCES/"
        rpmbuild -ba --define "_topdir $work/rpm" "$source/packaging/fedora/orbits.spec"
        cp -- "$work"/rpm/RPMS/noarch/*.rpm "$work"/rpm/SRPMS/*.src.rpm "$output/"
        ;;
esac
