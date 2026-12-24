"""Directories that a tool may fill.

A tool that deletes or overwrites the contents of a directory which the user names calls claim() first. claim()
accepts a directory that is new, empty, or carries the tool's own marker file, and refuses everything else, before
anything is written: a directory that holds other files, and one that is, contains or lies inside the repository,
the sources, the installed game or the compiler.
"""
import os
from pathlib import Path

import modules

MARKER = '.aow-output'


class NotOwned(RuntimeError):
    """The directory is not the tool's to change. Nothing has been written."""


def is_reparse(path):
    """A junction, a symbolic link or any other reparse point."""
    try:
        attributes = os.lstat(path).st_file_attributes
    except (AttributeError, OSError):
        attributes = 0
    return bool(attributes & 0x400) or os.path.isjunction(path) or os.path.islink(path)


def plain_tree(root):
    """Raise if root or anything under it is a reparse point."""
    if is_reparse(root):
        raise RuntimeError('%s is a reparse point' % root)
    for parent, dirs, files in os.walk(root):
        for name in dirs + files:
            if is_reparse(os.path.join(parent, name)):
                raise RuntimeError('%s is a reparse point' % os.path.join(parent, name))


def _identities(path):
    """(the file identity of path or None, those of path and every directory above it that exists)."""
    own, chain = None, set()
    for i, part in enumerate([path, *path.parents]):
        try:
            info = os.stat(part)
        except OSError:
            continue
        if not info.st_ino:
            continue        # a file system without file identities
        chain.add((info.st_dev, info.st_ino))
        if i == 0:
            own = info.st_dev, info.st_ino
    return own, chain


def overlaps(a, b):
    """Equal, ancestor or descendant, whatever the paths look like.

    The spelled and the resolved paths are compared without regard to case (a junction on the way can hide
    either relation), then the identities of the directories themselves, which also see through a share name
    of a local drive.
    """
    paths = [{Path(os.path.abspath(p)), Path(p).resolve()} for p in (a, b)]
    for x in paths[0]:
        for y in paths[1]:
            x_, y_ = Path(str(x).casefold()), Path(str(y).casefold())
            if x_ == y_ or x_ in y_.parents or y_ in x_.parents:
                return True
    (own_a, chain_a), (own_b, chain_b) = (_identities(Path(p).resolve()) for p in (a, b))
    return own_a is not None and own_a in chain_b or own_b is not None and own_b in chain_a


def carries_marker(directory, tool):
    marker = Path(directory) / MARKER
    try:
        return not is_reparse(marker) and marker.read_text(encoding='utf-8').split('\n')[0] == tool
    except (OSError, ValueError):
        return False


def claim(directory, tool, avoid=()):
    """Make directory the tool's output directory, or raise NotOwned before anything is written.

    avoid: further (description, path) pairs that the directory must not overlap.
    """
    directory = Path(os.path.abspath(directory))
    for what, path in [('the repository', modules.ROOT), ('the sources', modules.SOURCE),
                       ('the original install', modules.GAME), ('the compiler', modules.DELPHI), *avoid]:
        if overlaps(directory, path):
            raise NotOwned('%s overlaps %s %s' % (directory, what, path))
    if os.path.lexists(directory):
        if is_reparse(directory) or not directory.is_dir():
            raise NotOwned('%s is not a plain directory' % directory)
        if carries_marker(directory, tool):
            return directory
        if any(directory.iterdir()):
            raise NotOwned('%s is not empty and is not an output directory of %s (it has no %s of that tool); '
                           'name a new directory' % (directory, tool, MARKER))
    directory.mkdir(parents=True, exist_ok=True)
    (directory / MARKER).write_text(tool + '\nThe tool may delete or overwrite anything in this directory.\n', encoding='utf-8')
    return directory
