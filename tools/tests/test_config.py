"""Where the compiler, the game and the workspace are taken from, and what is refused (tools/config.py)."""
import _winapi
import contextlib
import hashlib
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import config
import original_paths


class Case(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='config-')).resolve()
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def patch(self, target, name, value):
        patcher = mock.patch.object(target, name, value)
        patcher.start()
        self.addCleanup(patcher.stop)


class Lookup(Case):
    """The order of the places: environment, aow.local.ini, registry, default."""

    def setUp(self):
        super().setUp()
        self.patch(config, 'registered', lambda name: r'R:\registry' if name in ('delphi', 'game') else None)

    def write(self, directory, text, encoding='utf-8'):
        directory.mkdir(parents=True, exist_ok=True)
        (directory / config.LOCAL).write_text(text, encoding=encoding)

    def look(self, name, **environ):
        return config.lookup(name, environ, self.tmp)

    def test_order(self):
        self.assertEqual(self.look('game'), (Path(r'R:\registry'), 'registry'))
        self.assertEqual(self.look('work'), (Path(config.DEFAULTS['work']), 'default'))
        self.assertEqual(self.look('cdb'), (None, 'not set'))
        self.write(self.tmp, '[paths]\ngame = F:\\100% games\nwork="F:\\with quotes"\ncdb =\n', 'utf-8-sig')
        self.assertEqual(self.look('game'), (Path(r'F:\100% games'), str(self.tmp / config.LOCAL)))
        self.assertEqual(self.look('work')[0], Path(r'F:\with quotes'))
        self.assertEqual(self.look('cdb'), (None, 'not set'))
        self.assertEqual(self.look('delphi')[1], 'registry')
        self.assertEqual(self.look('game', AOW_GAME=r'E:\game'), (Path(r'E:\game'), 'environment variable AOW_GAME'))
        self.assertEqual(self.look('game', AOW_GAME='  ')[0], Path(r'F:\100% games'))

    def test_a_relative_path_is_relative_to_the_checkout(self):
        self.write(self.tmp, '[paths]\nwork = ../work\n')
        self.assertEqual(self.look('work')[0], self.tmp / '../work')
        self.assertEqual(self.look('game', AOW_GAME='game')[0], self.tmp / 'game')

    def test_a_worktree_uses_the_file_of_the_main_checkout(self):
        main, tree = self.tmp / 'main', self.tmp / 'tree'
        self.write(main, '[paths]\ngame = E:\\main\n')
        tree.mkdir()
        self.assertEqual(config.lookup('game', {}, tree)[1], 'registry')
        (tree / '.git').write_text('gitdir: %s\n' % (main / '.git' / 'worktrees' / 'tree').as_posix())
        self.assertEqual(config.lookup('game', {}, tree), (Path(r'E:\main'), str(main / config.LOCAL)))
        self.write(tree, '[paths]\nwork = E:\\own\n')
        self.assertEqual(config.lookup('game', {}, tree)[1], 'registry')
        (tree / config.LOCAL).unlink()
        (tree / '.git').write_text('gitdir: %s\n' % (main / '.git' / 'modules' / 'tree').as_posix())
        self.assertEqual(config.lookup('game', {}, tree)[1], 'registry')

    def test_a_bad_file_is_named(self):
        for text, message in (('game = E:\\game\n', 'cannot be read'), ('[path]\ngame = x\n', 'cannot be read'),
                              ('[paths]\ngames = x\n', 'unknown setting games')):
            with self.subTest(text=text):
                self.write(self.tmp, text)
                with self.assertRaisesRegex(config.ConfigError, message):
                    self.look('game')

    def test_the_example_has_every_setting(self):
        text = (config.ROOT / (config.LOCAL + '.example')).read_text(encoding='utf-8')
        self.write(self.tmp, ''.join(
            line[1:] if line.startswith(tuple(';%s = ' % n for n in config.VARIABLES)) else line
            for line in text.splitlines(True)))
        self.assertEqual(set(config.local_settings(self.tmp)[0]), set(config.VARIABLES))

    def test_the_tools_import_without_any_setting(self):
        code = ('import winreg, pathlib\n'
                'def missing(*a): raise OSError\n'
                'winreg.OpenKey = missing\n'
                'is_file = pathlib.Path.is_file\n'
                'pathlib.Path.is_file = lambda p: p.name != "aow.local.ini" and is_file(p)\n'
                'import config, modules, buildgame, storecheck, checkall, linkclock\n'
                'print(config.lookup("delphi"))')
        environ = {k: v for k, v in os.environ.items() if k not in config.VARIABLES.values()}
        done = subprocess.run([sys.executable, '-B', '-c', code], cwd=config.ROOT / 'tools', env=environ,
                              capture_output=True, text=True)
        self.assertEqual((done.returncode, done.stdout.strip()), (0, "(None, 'not set')"), done.stderr)


class Checks(Case):
    """What require_delphi, require_game and require_work refuse, and what they say."""

    def setUp(self):
        super().setUp()
        self.delphi, self.game = self.tmp / 'Delphi 3', self.tmp / 'game'
        files = {'delphi': {'BIN/DCC32.EXE': b'compiler', 'LIB/VCL30.DCP': b'library'}, 'game': {'AoW.exe': b'shipped'}}
        for kind, root in (('delphi', self.delphi), ('game', self.game)):
            for name, data in files[kind].items():
                (root / name).parent.mkdir(parents=True, exist_ok=True)
                (root / name).write_bytes(data)
        self.configure(self.delphi / 'LIB')
        self.patch(config, 'expected', lambda kind: {n: hashlib.sha256(d).hexdigest() for n, d in files[kind].items()})
        self.patch(config, 'DELPHI', self.delphi)
        self.patch(config, 'GAME', self.game)

    def configure(self, library, form='-%s"%s"\n'):
        (self.delphi / 'BIN' / 'DCC32.CFG').write_text(''.join(form % (o, library) for o in 'URO'))

    def refused(self, check, *texts):
        with self.assertRaises(config.ConfigError) as raised:
            check()
        for text in texts:
            self.assertIn(text, str(raised.exception))

    def test_the_right_files(self):
        self.assertEqual(config.require_delphi(), self.delphi)
        self.assertEqual(config.require_game(), self.game)
        self.configure(str(self.delphi / 'LIB').upper(), '/%s%s\n')
        self.assertEqual(config.require_delphi(), self.delphi)

    def test_other_or_missing_files(self):
        (self.game / 'AoW.exe').write_bytes(b'patched')
        self.refused(config.require_game, 'changed or of another version AoW.exe', 'AOW_GAME', config.LOCAL)
        (self.game / 'AoW.exe').unlink()
        self.refused(config.require_game, 'missing AoW.exe')
        (self.delphi / 'BIN' / 'DCC32.EXE').write_bytes(b'Delphi 3.0')
        (self.delphi / 'LIB' / 'VCL30.DCP').unlink()
        self.refused(config.require_delphi, 'missing LIB/VCL30.DCP', 'another version of BIN/DCC32.EXE', 'AOW_DELPHI')

    def test_a_directory_that_is_not_there_or_not_set(self):
        shutil.rmtree(self.game)
        with mock.patch.object(config, 'lookup', lambda name: (self.game, 'environment')):
            self.refused(config.require_game, 'there is no such directory', 'AOW_GAME')
        with mock.patch.object(config, 'lookup', lambda name: (None, 'not set')):
            self.refused(config.require_game, 'AOW_GAME is not set')

    def test_the_configuration_names_the_library_of_another_place(self):
        other = self.tmp / 'other' / 'LIB'
        other.mkdir(parents=True)
        for library in (other, self.tmp / 'gone', '%s;%s' % (other, self.delphi / 'LIB')):
            with self.subTest(library=str(library)):
                self.configure(library)
                self.refused(config.require_delphi, 'DCC32.CFG', '-U"%s"' % (self.delphi / 'LIB'))
        (self.delphi / 'BIN' / 'DCC32.CFG').unlink()
        self.refused(config.require_delphi, 'DCC32.CFG')

    def test_paths_that_the_compiler_cannot_take(self):
        for path in ('D:\\\u0416\u0430\u043d\u043d\u0430', 'D:\\a;b', 'D:\\' + 'x' * config.LONGEST):
            with self.subTest(path=path), mock.patch.object(config, 'WORK', Path(path)):
                self.refused(config.require_work, 'AOW_WORK')
        with mock.patch.object(config, 'WORK', Path('D:\\' + 'x' * (config.LONGEST - 3))):
            config.require_work()


class Roots(Case):
    """original_paths.require_roots: the drive, and what it may find in the two directories."""

    def setUp(self):
        super().setUp()
        self.root = self.tmp / 'AoWDev'
        self.patch(original_paths, 'ROOTS', [self.root])

    def test_nothing_or_the_remains_of_a_build(self):
        original_paths.require_roots()
        (self.root / 'AoWE').mkdir(parents=True)
        _winapi.CreateJunction(str(self.tmp), str(self.root / 'AoWTC'))      # it leads back here: not followed
        self.addCleanup(os.rmdir, self.root / 'AoWTC')
        original_paths.require_roots()
        self.assertTrue((self.root / 'AoWE').is_dir())

    def test_somebody_elses_files(self):
        (self.root / 'sub').mkdir(parents=True)
        (self.root / 'sub' / 'mine.txt').write_text('keep')
        with self.assertRaisesRegex(RuntimeError, 'there is a file: .*mine.txt'):
            original_paths.require_roots()
        shutil.rmtree(self.root)
        self.root.write_text('keep')
        with self.assertRaisesRegex(RuntimeError, 'there is a file: .*AoWDev'):
            original_paths.require_roots()

    def test_no_drive(self):
        free = next((c for c in 'QRSTUVWXYZ' if not os.path.exists(c + ':\\')), None)
        if free is None:
            self.skipTest('no free drive letter')
        with mock.patch.object(original_paths, 'ROOTS', [Path(free + ':\\AoWDev')]):
            with self.assertRaisesRegex(RuntimeError, 'drive %s: is missing or not ready.*subst %s:' % (free, free)):
                original_paths.require_roots()


class TwoWorkspaces(Case):
    """Builds in different workspaces still take turns, because D:\\AoWDev and D:\\GEngine exist once."""

    CODE = ('import sys\nfrom pathlib import Path\nimport original_paths as op\nop.LOCK = Path(sys.argv[1]) / "a.lock"\n'
            'op.ROOTS_LOCK = sys.argv[2]\n'
            'with op.lock(lambda text: print(text, flush=True)):\n    print("in", flush=True)\n    sys.stdin.read()\n')

    def test_they_take_turns(self):
        name = 'Local\\aow-test-%d' % os.getpid()
        started = []
        try:
            for work in ('one', 'two'):
                started.append(subprocess.Popen(
                    [sys.executable, '-B', '-c', self.CODE, str(self.tmp / work), name], cwd=config.ROOT / 'tools',
                    stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True))
                if work == 'one':
                    self.assertEqual(started[0].stdout.readline(), 'in\n')
            first, second = started
            self.assertIn('a build in another workspace', second.stdout.readline())
            first.kill()        # a build that dies leaves nothing behind
            self.assertEqual(second.stdout.readline(), 'in\n')
            second.stdin.close()
            self.assertEqual(second.wait(20), 0)
        finally:
            for process in started:
                process.kill()
                process.wait()
                process.stdout.close()
                with contextlib.suppress(OSError):
                    process.stdin.close()


class CommandLine(Case):
    def test_one_setting(self):
        with mock.patch.object(config, 'lookup', lambda name: (Path(r'E:\game'), 'x')), \
                contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(config.main(['game']), 0)
        self.assertEqual(out.getvalue(), 'E:\\game\n')
        with mock.patch.object(config, 'lookup', lambda name: (None, 'not set')), \
                contextlib.redirect_stderr(io.StringIO()) as err:
            self.assertEqual(config.main(['ghidra']), 1)
            self.assertEqual(config.main(['nonsense']), 2)
        self.assertIn('AOW_GHIDRA is not set', err.getvalue())


if __name__ == '__main__':
    unittest.main()
