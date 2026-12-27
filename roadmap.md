# Orbits Roadmap

This roadmap tracks pending features, verification and technical debt.

## Pending features

- **Unsplash and Pexels:** pending provider permission; their published API guidelines exclude
  wallpaper applications. No keys or integration are exposed until this is resolved.
- **GNOME Console custom terminal colors:** pending an arbitrary-palette API from Console.

## Qt interface

Every GTK feature exists in the Qt interface. [MIGRATION.md](MIGRATION.md#where-the-work-stands) records what has been checked
and how. Still open before the GTK interface is retired:

- **Screen readers:** every control on every page and sheet has a name, and a test keeps it that way. Listen to the result with Orca.
- **Fractional scaling:** sharp on Sway at 1.25 and 1.5. Look at GNOME and Plasma.
- **GDM greeter preview:** the picture arrives and the top bar is drawn. The login dialog needs a running GDM, so check it on a
  real GNOME installation.
- **Plasma Login Manager:** apply, reset and preview work in a container. Log out once on a real installation to see the result.
- Browse NASA APOD (its service still answers HTTP 503) and Reddit (needs an access token).

## Desktop and system verification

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
- Publisher verification accepts Ed25519 Minisign keys and `.minisig` files. Minisign 2 creates another kind of key and
  `.minisig2` files unless it is run with `-E`.

## Distribution and translations

- Publish a release and submit the AUR package.
- Have a Spanish speaker review the catalogue. It is complete, but nobody has proofread it.
