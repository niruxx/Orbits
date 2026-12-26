#!/bin/sh
# Refresh po/orbits.pot from the Python and QML sources, then merge it into every catalogue.
set -eu
cd "$(dirname "$0")/.."
keywords="--keyword=_ --keyword=tr --keyword=ngettext:1,2"
grep '\.py$' po/POTFILES > po/POTFILES.py
{ grep '\.py$' po/POTFILES.py; find orbits/qt orbits/login orbits/kde.py orbits/platform_colors.py -name '*.py'; } | sort -u > po/POTFILES.tmp
rm po/POTFILES.py
find orbits/qml -name '*.qml' | sort > po/POTFILES.qml
# shellcheck disable=SC2086
xgettext --language=Python --from-code=UTF-8 $keywords --files-from=po/POTFILES.tmp --output=po/orbits.pot
# shellcheck disable=SC2086
xgettext --language=JavaScript --from-code=UTF-8 $keywords --join-existing --files-from=po/POTFILES.qml --output=po/orbits.pot
cat po/POTFILES.tmp po/POTFILES.qml > po/POTFILES
rm po/POTFILES.tmp po/POTFILES.qml
for language in $(cat po/LINGUAS); do
    msgmerge --quiet --no-fuzzy-matching --update --backup=none "po/$language.po" po/orbits.pot
    msgfmt --check --statistics --output-file=/dev/null "po/$language.po"
done
