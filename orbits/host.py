"""The running frontend, as seen by services that need to report something to the user.

Services never import a toolkit. A frontend registers an object offering `notify_error(text)` and
`notify_scan_rejection(error)`; without one, the GTK application (a GApplication) is used.
"""
_host = None


def register(host):
    global _host
    _host = host


def current():
    if _host is not None:
        return _host
    from gi.repository import Gio
    return Gio.Application.get_default()
