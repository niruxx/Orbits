#!/usr/bin/env python3
"""Build a deterministic release archive and a checksum-pinned AUR recipe; never publish."""
import argparse
import ast
from email.utils import parsedate_to_datetime
import hashlib
import os
from pathlib import Path
import re
import shlex
import shutil
import tarfile

ROOT = Path(__file__).resolve().parents[1]


def release_time(root):
    """One timestamp for every file: the newest packaging changelog entry. Debian rejects files dated before 2000."""
    if 'SOURCE_DATE_EPOCH' in os.environ:
        return int(os.environ['SOURCE_DATE_EPOCH'])
    entry = re.search(r'^ -- .*>  (.+)$', (root/'packaging/debian/changelog').read_text(), re.MULTILINE)
    return int(parsedate_to_datetime(entry[1]).timestamp())


def build(root=ROOT, output=None):
    root = Path(root)
    output = Path(output or root/'dist')
    output.mkdir(parents=True, exist_ok=True)
    tree = ast.parse((root/'orbits/__init__.py').read_text())
    version = next(node.value.value for node in tree.body if isinstance(node,ast.Assign)
                   and any(isinstance(t,ast.Name) and t.id=='VERSION' for t in node.targets))
    archive = output/f'orbits-{version}.tar.xz'
    timestamp = release_time(root)
    excluded = {'.git', '__pycache__', 'dist', 'build', '_build', '.venv', '.pytest_cache'}
    allowed = {
        'orbits', 'tests', 'data', 'po', 'packaging', 'docs', '.github', 'README.md', 'MIGRATION.md',
        'LICENSE', 'meson.build', 'orbits-run', 'install.sh', 'roadmap.md',
        '.gitignore', '.gitattributes',
    }
    arch_sources = {('packaging', 'arch', 'PKGBUILD'), ('packaging', 'arch', 'orbits.install')}
    with tarfile.open(archive, 'w:xz', format=tarfile.PAX_FORMAT) as bundle:
        for path in sorted(root.rglob('*')):
            relative = path.relative_to(root)
            if relative.parts[0] not in allowed or any(part in excluded for part in relative.parts) or path.is_dir() or path.suffix=='.pyc':
                continue
            if relative.parts[:2] == ('packaging', 'arch') and relative.parts not in arch_sources:
                continue
            if output.resolve() in path.resolve().parents:
                continue
            info = bundle.gettarinfo(str(path), arcname=f'orbits-{version}/{relative}')
            info.uid = info.gid = 0
            info.uname = info.gname = ''
            info.mtime = timestamp
            if path.is_file() and not path.is_symlink():
                with path.open('rb') as stream:
                    bundle.addfile(info, stream)
            else:
                bundle.addfile(info)
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    (output/(archive.name+'.sha256')).write_text(f'{digest}  {archive.name}\n')
    aur = output/'aur'
    aur.mkdir(exist_ok=True)
    recipe = (root/'packaging/aur/PKGBUILD.in').read_text().replace('@VERSION@',version).replace('@SHA256@',digest)
    (aur/'PKGBUILD').write_text(recipe)
    shutil.copyfile(root/'packaging/arch/orbits.install',aur/'orbits.install')
    fields = []
    for key, value in re.findall(r'^([a-z0-9]+)=(\([^)]*\)|[^\n]*)', recipe, re.MULTILINE):
        if key not in {'pkgver','pkgrel','pkgdesc','arch','url','license','depends','makedepends','optdepends','source','sha256sums','install'}:
            continue
        value = value.strip().removeprefix('(').removesuffix(')')
        value = value.replace('$url', 'https://github.com/niruxx/Orbits').replace('$pkgver', version)
        for item in shlex.split(value):
            fields.append(f'\t{key} = {item}')
    (aur/'.SRCINFO').write_text('pkgbase = orbits\n'+'\n'.join(fields)+'\n\npkgname = orbits\n')
    return archive


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, help='directory for the archive and AUR recipe')
    args = parser.parse_args()
    print(build(output=args.output))
