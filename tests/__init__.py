"""Keep tests away from the developer's live session.

Redirected XDG directories are not enough: Plasma, GNOME and portal tools act over D-Bus. Tests that
exercise a specific desktop patch XDG_CURRENT_DESKTOP and mock the tools themselves.
"""
import os

os.environ["XDG_CURRENT_DESKTOP"] = "orbits-tests"
os.environ["DESKTOP_SESSION"] = ""
os.environ["DBUS_SESSION_BUS_ADDRESS"] = "unix:path=/nonexistent/orbits-tests"
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
