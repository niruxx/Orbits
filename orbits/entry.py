"""Choose what to start: the headless Shell provider, the Qt interface, or the previous GTK one."""
import os
import sys


def main():
    if '--search-provider' in sys.argv:
        from orbits.search_provider import main as provider_main
        return provider_main()
    if '--gtk' in sys.argv or os.environ.get('ORBITS_FRONTEND') == 'gtk':
        sys.argv = [a for a in sys.argv if a != '--gtk']
        from orbits.application import main as gtk_main
        return gtk_main()
    try:
        import PySide6.QtQuick  # noqa: F401
    except ImportError as error:
        print(f'Orbits needs PySide6 for its interface ({error}).\n'
              'Install it from your distribution, or start the previous interface with: orbits --gtk', file=sys.stderr)
        return 1
    from orbits.qt.app import main as qt_main
    return qt_main()
