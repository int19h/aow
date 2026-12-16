"""Compile a module from the source paths its original binary records.

dcc32 passes Assert the name of the source file the statement is in. It
forms that name from the directory text it was given and the file name as
it is on disk:

* a unit found in the current directory: the current directory, as the
  process was started with it (Windows upper-cases the drive letter);
* a unit found through -U, or named by an `in` clause: that path text,
  made absolute against the current directory, letter case kept;
* {$I dir\name}: the including file's directory, then the directive's
  directory text;
* in every case the last component, the file name, is the name on disk.

Junctions are not resolved. The game modules record the developers' paths,
for example D:\\AoWDev\\AoWE\\inc\\Unit.PAS. ORIGINAL in modules.py names, for
each source directory, the path text its module was compiled from. A build
that compiles a project in one of those directories takes the lock, points
a junction at that path to the directory of the tree being built, starts
dcc32 there and removes the junction afterwards.

D:\\AoWDev and D:\\GEngine are single places on this machine, so builds from
different worktrees take turns: the lock is an exclusive byte-range lock on
D:\\Build\\locks\\original-paths.lock. Windows releases it when the holding
process exits, so a crashed build does not leave a stale lock.
"""
import contextlib
import msvcrt
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import modules

LOCK = Path(r'D:\Build\locks\original-paths.lock')
# Directories this module owns. Staging deletes their junctions and empty
# directories, and refuses to touch them if anything else is inside.
ROOTS = [Path(r'D:\AoWDev'), Path(r'D:\GEngine')]
WAIT = 0.5


@contextlib.contextmanager
def lock(report=print):
    """Hold the original-paths lock for the duration of the block."""
    LOCK.parent.mkdir(parents=True, exist_ok=True)
    handle = open(LOCK, 'a+b')
    owner = LOCK.with_suffix('.owner')
    try:
        waited = False
        while True:
            try:
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                break
            except OSError:
                if not waited:
                    try:
                        holder = owner.read_text(encoding='utf-8').strip()
                    except OSError:
                        holder = 'unknown'
                    report('waiting for %s (held by %s)' % (LOCK, holder))
                    waited = True
                time.sleep(WAIT)
        owner.write_text('pid %d, %s, since %s\n' % (os.getpid(), os.getcwd(),
                                                     time.strftime('%Y-%m-%d %H:%M:%S')),
                         encoding='utf-8')
        try:
            yield
        finally:
            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
    finally:
        handle.close()


def _is_junction(path):
    return os.path.isjunction(path) or os.path.islink(path)


def _clear(path):
    """Remove the junctions and empty directories under path, never a file.

    The junction targets are trees being built; os.rmdir on a junction
    removes the link only.
    """
    if not os.path.lexists(path):
        return
    if _is_junction(path):
        os.rmdir(path)
        return
    if not path.is_dir():
        raise RuntimeError('%s is not a staging directory: %s is a file' % (ROOTS, path))
    for child in path.iterdir():
        _clear(child)
    os.rmdir(path)


def _junction(link, target):
    link.parent.mkdir(parents=True, exist_ok=True)
    try:
        import _winapi
        _winapi.CreateJunction(str(target), str(link))
    except (ImportError, AttributeError):
        subprocess.run(['cmd', '/c', 'mklink', '/J', str(link), str(target)],
                       check=True, stdout=subprocess.DEVNULL)


def original(source_dir):
    """The ORIGINAL entry for a directory relative to src/delphi3, or None."""
    key = Path(source_dir).as_posix().strip('/')
    key = '' if key == '.' else key
    return modules.ORIGINAL.get(key)


@contextlib.contextmanager
def staged(source_root, directory, report=print):
    """Compile in `directory` (under source_root) from its original path.

    Yields (cwd, translate). cwd is the path text to start dcc32 in.
    translate(path, text) gives the text to pass to dcc32 for a path under
    the tree that the caller would pass as `text` (relative to directory):
    a directory with an original path text gets that text, any other path
    becomes absolute, because a relative one would resolve against the
    original path rather than the tree. A directory without an ORIGINAL
    entry compiles as before: its own cwd and the caller's texts.
    """
    source_root = Path(source_root).resolve()
    directory = Path(directory).resolve()
    entry = original(directory.relative_to(source_root))
    if entry is None:
        yield str(directory), lambda path, text: text
        return
    texts = {directory: entry['path']}
    for sub, text in entry.get('search', {}).items():
        texts[(directory / sub).resolve()] = text

    def translate(path, text=None):
        path = Path(path).resolve()
        return texts.get(path, str(path))

    with lock(report):
        for root in ROOTS:
            _clear(root)
        link = Path(entry['path'])
        try:
            _junction(link, directory)
            yield entry['path'], translate
        finally:
            for root in ROOTS:
                _clear(root)


if __name__ == '__main__':
    # python tools/original_paths.py: show the lock holder and the staging roots.
    owner = LOCK.with_suffix('.owner')
    print('lock', LOCK, 'last holder:', owner.read_text().strip() if owner.exists() else 'none')
    for root in ROOTS:
        print(root, 'present' if os.path.lexists(root) else 'absent')
    sys.exit(0)
