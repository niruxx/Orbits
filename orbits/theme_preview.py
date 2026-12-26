"""Bounded, data-only discovery of raster icon samples; never load an icon theme."""
import os
from pathlib import Path
import stat


def icon_samples(directory, names):
    """Find PNG samples without following links or reading theme configuration/SVG."""
    root = Path(directory)
    if root.is_symlink() or not root.is_dir():
        raise ValueError('Icon preview root must be a regular directory')
    wanted = {name for group in names for name in group}
    found = {}
    pending = [(root, 0)]
    visited = 0
    while pending:
        parent, depth = pending.pop()
        with os.scandir(parent) as entries:
            for entry in entries:
                visited += 1
                if visited > 10000:
                    raise ValueError('Icon preview discovery exceeds its entry limit')
                info = entry.stat(follow_symlinks=False)
                if stat.S_ISDIR(info.st_mode):
                    if depth >= 20:
                        raise ValueError('Icon preview discovery exceeds its depth limit')
                    pending.append((Path(entry.path), depth+1))
                elif stat.S_ISREG(info.st_mode):
                    path = Path(entry.path)
                    if path.suffix.lower() == '.png' and path.stem in wanted and info.st_size <= 32 * 1024**2:
                        found.setdefault(path.stem, path)
    return [next((found[name] for name in group if name in found), None) for group in names]


def system_icon_samples(directory, names):
    """Samples, scalable ones included, of a theme that the distribution installed; user themes only offer raster previews."""
    root = Path(directory).resolve()
    if not root.is_relative_to('/usr/share/icons'):
        return []
    folders = [Path(p) for p, _dirs, _files in os.walk(root)]

    def rank(folder):
        size = next((int(n) for part in folder.parts for n in [part.split('x')[0].split('@')[0]] if n.isdigit()), 48)
        return (abs(size - 48), len(folder.parts), str(folder))
    folders.sort(key=rank)
    out = []
    for group in names:
        path = next((f/(name+suffix) for suffix in ('.svg', '.png') for name in group for f in folders
                     if (f/(name+suffix)).is_file()), None)
        if path and path.resolve().is_relative_to(root) and path.stat().st_size <= 512 * 1024:
            out.append(path)
    return out
