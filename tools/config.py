"""Where the things outside this repository are on this machine.

    python tools/config.py                show every setting and check it
    python tools/config.py NAME           print one setting, for scripts

A setting is taken from the first of these places that has it:

1. the environment variable;
2. aow.local.ini in the checkout (aow.local.ini.example shows it). A git worktree
   without the file uses the one of the main checkout;
3. for the compiler and the game, the registry entry of their installers;
4. a default, if there is one.

| Setting         | Variable            | What it is                                                     |
| --------------- | ------------------- | -------------------------------------------------------------- |
| delphi          | AOW_DELPHI          | Delphi 3.02, the directory that holds BIN and LIB              |
| game            | AOW_GAME            | the installed game, version 1.36; it is only read              |
| work            | AOW_WORK            | where builds compile, and their lock; default D:\\AoWBuild      |
| cdb             | AOW_CDB             | the 32-bit cdb.exe that tools/playtest.py drives               |
| ghidra          | AOW_GHIDRA          | the Ghidra directory, for tools/ghidra/ghidra.ps1              |
| ghidra_projects | AOW_GHIDRA_PROJECTS | the directory of the Ghidra project                            |

A module that imports this one gets paths, never an error for a missing setting: many checks
need neither the game nor the compiler. The path of a missing setting does not exist and its
name says what to set. A tool that is about to build or compare calls require_delphi() or
require_game(), which compare the files with data/original-files.json.
"""
import configparser
import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILES = ROOT / 'data' / 'original-files.json'
LOCAL = 'aow.local.ini'
VARIABLES = {'delphi': 'AOW_DELPHI', 'game': 'AOW_GAME', 'work': 'AOW_WORK', 'cdb': 'AOW_CDB',
             'ghidra': 'AOW_GHIDRA', 'ghidra_projects': 'AOW_GHIDRA_PROJECTS'}
DEFAULTS = {'work': r'D:\AoWBuild'}
# 32-bit view of HKEY_LOCAL_MACHINE: the Delphi 3 setup, and the GOG installer of the game.
REGISTRY = {'delphi': (r'SOFTWARE\Borland\Delphi\3.0', 'RootDir'), 'game': (r'SOFTWARE\GOG.com\Games\1207658883', 'path')}
# The compiler gets paths below the workspace that are up to 90 characters longer, and cuts off at 255.
LONGEST = 100


class ConfigError(RuntimeError):
    """A setting is missing or names the wrong thing."""


def checkouts(root=ROOT):
    """The checkout and, for a git worktree, the main checkout."""
    yield root
    try:
        text = (root / '.git').read_text(encoding='utf-8')      # a file in a worktree, a directory elsewhere
    except (OSError, ValueError):
        return
    if text.startswith('gitdir:'):
        directory = Path(root, text[len('gitdir:'):].strip())
        if directory.parent.name == 'worktrees' and directory.parents[1].name == '.git':
            yield directory.parents[2]


def local_settings(root=ROOT):
    """(the settings of the first aow.local.ini, its path), or ({}, None)."""
    for checkout in checkouts(root):
        path = checkout / LOCAL
        if not path.is_file():
            continue
        parser = configparser.ConfigParser(interpolation=None)
        try:
            parser.read_string(path.read_text(encoding='utf-8-sig'))
            found = dict(parser['paths'])
        except (configparser.Error, KeyError, ValueError) as error:
            raise ConfigError('%s cannot be read (%s); see %s.example' % (path, error, LOCAL)) from error
        unknown = sorted(set(found) - set(VARIABLES))
        if unknown:
            raise ConfigError('%s: unknown setting %s; known are %s' % (path, ', '.join(unknown), ', '.join(VARIABLES)))
        return {name: value.strip().strip('"') for name, value in found.items()}, path
    return {}, None


def registered(name):
    """The directory that the installer wrote to the registry, or None."""
    if name not in REGISTRY:
        return None
    try:
        import winreg
        key, value = REGISTRY[name]
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key, 0, winreg.KEY_READ | winreg.KEY_WOW64_32KEY) as handle:
            return str(winreg.QueryValueEx(handle, value)[0]) or None
    except (ImportError, OSError):
        return None


def lookup(name, environ=None, root=ROOT):
    """(the path of a setting or None, where it comes from)."""
    environ = os.environ if environ is None else environ
    value = environ.get(VARIABLES[name], '').strip().strip('"')
    if value:
        return root / value, 'environment variable ' + VARIABLES[name]
    settings, path = local_settings(root)
    if settings.get(name):
        return path.parent / settings[name], str(path)
    value = registered(name)
    if value:
        return Path(value), 'registry'
    if name in DEFAULTS:
        return Path(DEFAULTS[name]), 'default'
    return None, 'not set'


def how_to_set(name):
    return 'Set %s in the environment, or %s in %s (see "What you need and how to set it up" in README.md).' % (VARIABLES[name], name, LOCAL)


def _path(name):
    found, _ = lookup(name)
    return found if found is not None else ROOT / ('(%s is not set, see README.md)' % VARIABLES[name])


DELPHI = _path('delphi')
DCC32 = DELPHI / 'BIN' / 'DCC32.EXE'
GAME = _path('game')
WORK = _path('work')
CDB = _path('cdb')


def expected(kind):
    """{file: SHA-256} of the files of Delphi ('delphi') or of the game ('game') that a build reads."""
    return json.loads(FILES.read_text(encoding='utf-8'))[kind]['files']


def _compare(name, directory):
    if lookup(name)[0] is None and not directory.is_dir():
        raise ConfigError('%s is not set. %s' % (VARIABLES[name], how_to_set(name)))
    if not directory.is_dir():
        raise ConfigError('%s: there is no such directory. %s' % (directory, how_to_set(name)))
    missing, other = [], []
    for file, sha256 in expected(name).items():
        try:
            if hashlib.sha256((directory / file).read_bytes()).hexdigest() != sha256:
                other.append(file)
        except OSError:
            missing.append(file)
    return missing, other


def compiler_text(path, what, name):
    """Refuse a path that dcc32, a program of the ANSI time, cannot take in its arguments or its configuration file."""
    text = str(path)
    if not text.isascii() or any(c in text for c in ';"') or len(text) > LONGEST:
        raise ConfigError('%s %s: the compiler needs a path of ASCII characters without ; and ", at most %d long. %s' % (
            what, text, LONGEST, how_to_set(name)))


def require_delphi():
    """The Delphi directory, after a check that it is 3.02 Professional and finds its own library."""
    missing, other = _compare('delphi', DELPHI)
    if missing or other:
        raise ConfigError('%s is not Delphi 3.02 Professional: %s. %s' % (DELPHI, '; '.join(
            text + ', '.join(files) for text, files in (('missing ', missing), ('another version of ', other)) if files),
            how_to_set('delphi')))
    compiler_text(DELPHI, 'the Delphi directory', 'delphi')
    configuration, library = DELPHI / 'BIN' / 'DCC32.CFG', DELPHI / 'LIB'
    try:
        lines = configuration.read_text(encoding='latin1').splitlines()
    except OSError:
        lines = []
    for option in ('-U', '-R'):
        first = next((line.strip()[2:].replace('"', '').split(';')[0] for line in lines
                      if line.strip().upper().startswith((option, option.replace('-', '/')))), '')
        if not (os.path.isdir(first) and os.path.samefile(first, library)):
            raise ConfigError('%s must name the library of this Delphi. It needs these lines:\n%s' % (
                configuration, '\n'.join('%s"%s"' % (o, library) for o in ('-U', '-R', '-O'))))
    return DELPHI


def require_game():
    """The directory of the installed game, after a check that its modules are those of the released version 1.36."""
    missing, other = _compare('game', GAME)
    if missing or other:
        raise ConfigError('%s does not hold the released Age of Wonders 1.36: %s. Name an installation without '
                          'changes. %s' % (GAME, '; '.join(text + ', '.join(files) for text, files in (
                              ('missing ', missing), ('changed or of another version ', other)) if files),
                              how_to_set('game')))
    return GAME


def require_work():
    """The directory for the build workspace; it need not exist."""
    compiler_text(WORK, 'the build workspace', 'work')
    return WORK


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv:
        if len(argv) != 1 or argv[0] not in VARIABLES:
            print('usage: config.py [%s]' % ' | '.join(VARIABLES), file=sys.stderr)
            return 2
        found, _ = lookup(argv[0])
        if found is None:
            print('%s is not set. %s' % (VARIABLES[argv[0]], how_to_set(argv[0])), file=sys.stderr)
            return 1
        print(found)
        return 0
    import original_paths
    failed = 0
    for name in VARIABLES:
        found, where = lookup(name)
        print('%-15s %s  (%s)' % (name, found if found is not None else '-', where))
    for what, check in (('Delphi 3.02', require_delphi), ('the game', require_game), ('the workspace', require_work),
                        ('the source paths', original_paths.require_roots)):
        try:
            check()
            print('%s: OK' % what)
        except RuntimeError as error:
            failed = 1
            print('%s: ERROR: %s' % (what, error))
    return failed


if __name__ == '__main__':
    try:
        sys.exit(main())
    except ConfigError as error:
        sys.exit(str(error))
