"""No tool fills or overwrites a directory that is not its own. Everything here is in a temporary directory."""
import contextlib
import io
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import _winapi

import buildgame
import checkall
import modules
import original_paths
import owned
import playtest

TOOL = 'checkall.py'


class Case(unittest.TestCase):
    """A miniature checkout, install and compiler that stand in for the real ones."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='owned-')).resolve()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.repo, self.game = self.tmp / 'Repo', self.tmp / 'Game'
        self.source = self.repo / 'src' / 'delphi3'
        self.source.mkdir(parents=True)
        (self.source / 'a.pas').write_text('local change')
        self.game.mkdir()
        (self.game / 'AoW.exe').write_bytes(b'shipped')
        owners = [mock.patch.object(modules, 'ROOT', self.repo), mock.patch.object(modules, 'SOURCE', self.source),
                  mock.patch.object(modules, 'GAME', self.game), mock.patch.object(modules, 'DELPHI', self.tmp / 'Delphi'),
                  mock.patch.object(buildgame, 'GAME', self.game), mock.patch.object(buildgame, 'REPO', self.repo),
                  mock.patch.object(original_paths, 'WORKSPACE', self.tmp / 'locks' / 'workspace'),
                  mock.patch.object(original_paths, 'LOCK', self.tmp / 'locks' / 'lock'),
                  mock.patch.object(original_paths, 'ROOTS', [self.tmp / 'AoWDev'])]
        for owner in owners:
            owner.start()
            self.addCleanup(owner.stop)
        self.before = self.files()

    def files(self):
        return {str(p.relative_to(self.tmp)): p.read_bytes() for root in (self.repo, self.game)
                for p in root.rglob('*') if p.is_file()}

    def junction(self, name, target):
        link = self.tmp / name
        _winapi.CreateJunction(str(target), str(link))
        self.addCleanup(lambda: os.path.lexists(link) and os.rmdir(link))
        return link

    def refused(self, path):
        with self.subTest(path=str(path)), self.assertRaises(owned.NotOwned):
            owned.claim(path, TOOL, original_paths.protected())


class Claim(Case):
    def test_overlap_in_every_spelling(self):
        link = self.junction('link', self.repo)
        for path in (self.repo, self.source, self.source / 'new', self.tmp, self.repo / 'src' / '..' / 'out',
                     Path(str(self.repo).upper()), Path(str(self.source).lower()) / 'NEW', link, link / 'src',
                     link / 'new' / 'deeper', self.game, self.game / 'x', self.tmp / 'locks', self.tmp / 'AoWDev' / 'x'):
            self.refused(path)
        self.assertEqual(self.files(), self.before)

    def test_share_name_of_a_local_drive(self):
        drive, rest = os.path.splitdrive(str(self.source))
        share = Path('\\\\localhost\\%s$%s' % (drive[0], rest))
        try:
            share.stat()
        except OSError:
            self.skipTest('no administrative share')
        self.refused(share)
        self.refused(share / 'new')

    def test_only_new_empty_or_marked_directories(self):
        other = self.tmp / 'other'
        other.mkdir()
        self.assertEqual(owned.claim(other, TOOL), other)
        (other / 'result.txt').write_text('x')
        self.assertEqual(owned.claim(other, TOOL), other)          # its own marker
        with self.assertRaises(owned.NotOwned):
            owned.claim(other, 'another tool')
        foreign = self.tmp / 'foreign'
        (foreign / 'src').mkdir(parents=True)
        (foreign / 'src' / 'mine.txt').write_text('x')
        self.refused(foreign)
        self.refused(foreign / 'src' / 'mine.txt')
        self.refused(self.junction('to-other', other))
        self.assertFalse((foreign / owned.MARKER).exists())

    def test_a_marker_does_not_open_the_checkout(self):
        (self.repo / owned.MARKER).write_text(TOOL + '\n')
        self.refused(self.repo)


class Tools(Case):
    def test_checkall_keeps_the_source(self):
        for out in (self.repo, self.source, self.tmp, self.junction('link', self.repo)):
            with self.subTest(out=str(out)), contextlib.redirect_stderr(io.StringIO()) as error:
                self.assertEqual(checkall.main(['--runtime', str(self.tmp / 'build'), '--out', str(out)]), 2)
                self.assertIn('overlaps', error.getvalue())
        self.assertEqual(self.files(), self.before)

    def build(self):
        build = self.tmp / 'build'
        build.mkdir()
        entries = {}
        for name in buildgame.PACKAGES + buildgame.PROGRAMS:
            file = buildgame.module_file(name)
            (build / file).write_bytes(b'rebuilt')
            entries[file] = buildgame.digest(build / file)
        (build / 'build.json').write_text(json.dumps({'complete': True, 'modules': entries}))
        return build

    def test_install_fills_only_its_own_copy(self):
        build, mine = self.build(), self.tmp / 'mine'
        mine.mkdir()
        (mine / 'AoW.exe').write_bytes(b'my modified game')
        for target in (mine, build, self.tmp, self.game, self.repo / 'copy', build / 'build.json'):
            with self.subTest(target=str(target)), self.assertRaises((owned.NotOwned, ValueError)):
                buildgame.install_game(build, target)
        self.assertEqual((mine / 'AoW.exe').read_bytes(), b'my modified game')
        with contextlib.redirect_stdout(io.StringIO()):
            for _ in range(2):
                buildgame.install_game(build, build / 'rebuilt')
        self.assertEqual((build / 'rebuilt' / 'AoW.exe').read_bytes(), b'rebuilt')

    def test_playtest_fills_only_its_own_copies(self):
        build = self.build()
        (build / 'original').mkdir()
        (build / 'original' / 'save.asg').write_bytes(b'mine')
        with self.assertRaises(owned.NotOwned):
            playtest.prepare(build)
        self.assertEqual([p.name for p in (build / 'original').iterdir()], ['save.asg'])


if __name__ == '__main__':
    unittest.main()
