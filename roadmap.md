# Orbits Roadmap

What is left needs physical hardware, an account or a person. Known limitations are in the
[reference](docs/reference.md#known-limitations).

## Before the GTK interface is retired

- **GDM:** check the preview's login dialog, monitor geometry and the applied theme on a real GNOME installation.
- **Plasma Login Manager:** log out once after applying a change.
- **Orca:** listen to the Qt interface. In a container it spoke names and roles while tabbing through a few controls.
- **GNOME:** use the GTK interface for wallpapers, colors, themes and font dialogs.

## On real machines

- Cinnamon and Budgie sessions, and the screenshot portal. Their settings apply and undo correctly, but no session was drawn.
- Spanned wallpapers on monitors with different scales.
- Package-manager updates while an Orbits login theme is applied.
- SELinux relabeling on Fedora.
- Boot splash, GRUB and rEFInd themes with real firmware. All three were booted in a virtual machine.
- Plymouth's X11 preview.

## Sources

- Browse NASA APOD (its service answers HTTP 503) and Reddit (needs an access token).

## Release

- Try release candidate 1.0.0 RC2, then publish 1.0.0 and submit the AUR package.
- Have a Spanish speaker proofread the catalogue.
