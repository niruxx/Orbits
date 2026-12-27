# Orbits Roadmap

This roadmap tracks pending features, verification and technical debt.

## Pending features

- **Unsplash and Pexels:** pending provider permission; their published API guidelines exclude
  wallpaper applications. No keys or integration are exposed until this is resolved.
- **GNOME Console custom terminal colors:** pending an arbitrary-palette API from Console.

## Qt interface

Every GTK feature exists in the Qt interface. [MIGRATION.md](MIGRATION.md#where-the-work-stands) records what has been checked
and how. Still open before the GTK interface is retired:

- **Sway:** dragging and resizing the floating window failed in a headless session that had no pointer device, so the result
  says nothing about Orbits. Repeat it with a real or virtual pointer. Also decide whether Sway's own title bar
  above the frameless window is acceptable.
- **labwc:** the window opens, maximizes and restores; dragging and resizing have not been tried.
- **Look of the frameless window:** it draws a thin border and no shadow. Look at it on GNOME, X11 and tiling desktops.
- **Screen readers:** find controls without an accessible name on every page, then listen with Orca.
- **Fractional scaling:** GNOME at 1.33 reports the right scale; look for blurry or clipped content, and try Plasma.
- **Plasma Login Manager:** apply, reset and preview on a real installation.
- **GDM:** apply and reset work. Check the greeter preview, and decide whether reset should also remove the
  theme backup, `/etc/dconf/profile/gdm` and `/etc/dconf/db/gdm`, which it leaves behind.
- **rEFInd:** `refind.conf` differs from the original after a reset. Compare the two and fix it if anything but the managed
  block changed.
- Browse NASA APOD (its service was down, HTTP 503) and Reddit (needs an access token).
- Install an update for an outdated item.

## Desktop and system verification

- Run the security CI profile.
- Check the GTK interface on a real GNOME desktop: wallpapers, colors, themes, font dialogs and the font collection
  face selector. Local-import family summaries currently use the first face.
- Check Cinnamon, Budgie and XFCE settings, and the screenshot portal.
- Check GDM monitor geometry and package-manager updates on real GNOME installations. Per-monitor backgrounds must be
  reapplied after display layout changes; the user-session lock background remains GNOME-managed.
- Check mixed-DPI spanned layouts and source credentials on GNOME.
- Boot real machines with an Orbits boot splash, GRUB theme and rEFInd theme. The files are written correctly, but
  nothing has been booted. Include rEFInd path repairs after reapplying older themes, and Plymouth's X11 preview.
- Test update-alternatives for the GDM theme on Ubuntu or Debian, and SELinux relabeling on Fedora.
- Check scrolling, keyboard navigation and memory use in the large wallpaper, font-store, installed-theme and Looks grids.

## Remaining limitations and technical debt

- Older installs do not always have recorded cache ownership. Unowned legacy archives require
  Downloads → Clear Finished; shared variant caches remain until the last installed copy is removed.
- User undo is session-local and capped at twenty records; privileged undo retains ten snapshots.
- Cancelled downloads retain partial data; retry Install to resume after cancellation or app restart.
- Font enable/disable and fontconfig preferences are per-user. Already-running applications may
  need restarting.
- Applied desktop theme/font engines remain outside Orbits isolation.

## Distribution and translations

- Fix the rpmlint errors: explicit dependency on `glib2`, dependency on `glib2-devel`, and a description line that is too long.
- Run lintian on the Debian package.
- Publish a release and submit the AUR package.
- Have a Spanish speaker review the catalogue. It is complete, but nobody has proofread it.
