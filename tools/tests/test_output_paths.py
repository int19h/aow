"""The compiler workspace and the output paths that must stay clear of it. Nothing is compiled."""
import contextlib
import io
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import checkall
import original_paths


class FakeHolder:
    def stop(self):
        pass


class WorkspaceTests(unittest.TestCase):
    """original_paths.workspace: a fresh copy of the sources, and nothing of another build."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='workspace'))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.workspace = self.tmp / 'machine' / 'workspace'
        self.source = self.tmp / 'source'
        self.source.mkdir()
        (self.source / 'a.pas').write_text('unit a;', encoding='latin1')

        @contextlib.contextmanager
        def fake_lock(report=print):
            yield FakeHolder()
        for patch in (mock.patch.object(original_paths, 'lock', fake_lock),
                      mock.patch.object(original_paths, 'WORKSPACE', self.workspace),
                      mock.patch.object(original_paths, 'LOCK', self.tmp / 'machine' / 'paths.lock'),
                      mock.patch.object(original_paths, 'ROOTS', [self.tmp / 'root'])):
            patch.start()
            self.addCleanup(patch.stop)

    def test_stale_products_are_never_seen(self):
        (self.workspace / 'out').mkdir(parents=True)
        (self.workspace / 'out' / 'Unit.dcu').write_bytes(b'stale')
        with self.assertRaisesRegex(RuntimeError, 'compile failed'):
            with original_paths.workspace(self.source) as (_, stage, products):
                self.assertEqual([p.name for p in stage.iterdir()], ['a.pas'])
                self.assertEqual(list(products.iterdir()), [])
                (products / 'half.dcu').write_bytes(b'partial')
                raise RuntimeError('compile failed')
        self.assertFalse(self.workspace.exists())

    def test_unexpected_entry_stops_the_build(self):
        self.workspace.mkdir(parents=True)
        (self.workspace / 'keep.txt').write_text('not ours', encoding='utf-8')
        with self.assertRaisesRegex(RuntimeError, 'unexpected entries: keep.txt'):
            with original_paths.workspace(self.source):
                self.fail('entered')
        self.assertTrue((self.workspace / 'keep.txt').is_file())

    def test_overlapping_paths_are_refused(self):
        for source, avoid in ((self.workspace, ()), (self.tmp, ()), (self.source, (self.workspace / 'out',))):
            with self.subTest(source=str(source), avoid=avoid), self.assertRaisesRegex(RuntimeError, 'overlaps'):
                with original_paths.workspace(source, avoid):
                    self.fail('entered')
        self.assertFalse(self.workspace.exists())


class Reached(Exception):
    """The command line got past the overlap refusal."""


class CommandLineOverlapTests(unittest.TestCase):
    """An overlapping output path is refused before any output, error report included."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='overlap'))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        machine = self.tmp / 'machine'
        self.workspace = machine / 'workspace'
        self.lock = machine / 'paths.lock'
        self.root = self.tmp / 'root'
        for path in (self.workspace / 'src', self.root):
            path.mkdir(parents=True)
        self.lock.write_text('', encoding='utf-8')
        (self.workspace / 'src' / 'active.pas').write_text('held by another build', encoding='utf-8')
        for patch in (mock.patch.object(original_paths, 'WORKSPACE', self.workspace),
                      mock.patch.object(original_paths, 'LOCK', self.lock),
                      mock.patch.object(original_paths, 'ROOTS', [self.root])):
            patch.start()
            self.addCleanup(patch.stop)

    def snapshot(self):
        return sorted((str(p), p.stat().st_size) for p in self.tmp.rglob('*'))

    def overlapping(self):
        return [self.workspace, self.workspace.parent, self.workspace / 'src' / 'deeper',
                self.lock, self.root, self.root / 'Engine', self.tmp]

    def test_checkall(self):
        build = self.tmp.parent / (self.tmp.name + '-build')
        for out in self.overlapping():
            before = self.snapshot()
            with self.subTest(out=out), contextlib.redirect_stderr(io.StringIO()) as err:
                self.assertEqual(2, checkall.main(['--runtime', str(build), '--out', str(out), 'SoundP']))
                self.assertIn('overlaps', err.getvalue())
                self.assertEqual(before, self.snapshot())
        # Positive control: a separate --out gets past the refusal, to the missing build.
        separate = self.tmp.parent / (self.tmp.name + '-out')
        self.addCleanup(shutil.rmtree, separate, True)
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(1, checkall.main(['--runtime', str(build), '--out', str(separate), 'SoundP']))
        self.assertTrue((separate / 'summary.json').is_file())

    def test_buildgame(self):
        import buildgame
        separate = self.tmp.parent / (self.tmp.name + '-build')

        def reached(*args):
            raise Reached()
        with mock.patch.object(buildgame, 'build_game', reached), mock.patch.object(buildgame.config, 'require_game'), \
                mock.patch.object(buildgame, 'install_game', reached):
            for out in self.overlapping():
                for argv in (['build', str(out)], ['install', str(separate), str(out)]):
                    before = self.snapshot()
                    with self.subTest(argv=argv), contextlib.redirect_stderr(io.StringIO()) as err:
                        with self.assertRaises(SystemExit) as stop:
                            buildgame.main(argv)
                        self.assertEqual(2, stop.exception.code)
                        self.assertIn('overlaps', err.getvalue())
                        self.assertEqual(before, self.snapshot())
            for argv in (['build', str(separate)], ['install', str(separate), str(separate) + '-game']):
                with self.assertRaises(Reached):
                    buildgame.main(argv)


if __name__ == '__main__':
    unittest.main()
