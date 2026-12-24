"""The package variant that Adcpack links against, and the list of files that must stay identical."""
import copy
import hashlib
import io
import json
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock

import buildgame
import modules
import storecheck

ENTRY = {'file': 'Pack/U.pas', 'hash': '00000001', 'old': 'PA_HashFit_hAAAAAAAA', 'new': 'PA_HashFit_hBBBBBBBB',
         'package': 'Pack', 'reason': 'test', 'symbol': 'U.X'}


class Substitution(unittest.TestCase):
    def test_every_use_is_replaced(self):
        text = b'type PA_HashFit_hAAAAAAAA = ^Byte;\r\nvar X: PA_HashFit_hAAAAAAAA;'
        self.assertEqual(buildgame.variant_source(text, ENTRY), text.replace(b'AAAAAAAA', b'BBBBBBBB'))

    def test_a_stale_entry_is_an_error(self):
        for text in (b'nothing', b'PA_HashFit_hAAAAAAAA PA_HashFit_hBBBBBBBB'):
            with self.assertRaises(RuntimeError):
                buildgame.variant_source(text, ENTRY)
        with self.assertRaises(RuntimeError):
            buildgame.variant_source(b'PA_HashFit_hAAAAAAAA', dict(ENTRY, new=ENTRY['old']))

    def test_the_list_fits_the_source(self):
        data = json.loads(buildgame.LINK_VARIANTS.read_text(encoding='utf-8'))
        self.assertEqual(list(data['modules']), ['Adcpack'])
        for name, entry in data['modules'].items():
            self.assertEqual(set(entry), set(ENTRY))
            self.assertLess(modules.PACKAGES.index(entry['package']), modules.PACKAGES.index(name))
            source = (modules.SOURCE / entry['file']).read_bytes()
            self.assertEqual(len(buildgame.variant_source(source, entry)), len(source))


class Record(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.build = Path(folder.name)
        (self.build / 'src/Pack').mkdir(parents=True)
        (self.build / 'src/Pack/U.pas').write_bytes(b'var X: PA_HashFit_hAAAAAAAA;')
        (self.build / 'variants/Mod').mkdir(parents=True)
        (self.build / 'variants/Mod/Pack.dcp').write_bytes(b'dcp')
        sha = lambda b: hashlib.sha256(b).hexdigest()
        self.manifest = {'build': {
            'Mod': {'search': [{'tree': 'out/dcu/Mod'}, {'tree': 'out/variants/Mod/out'}, {'tree': 'out'}],
                    'link_variant': dict(ENTRY, dcp='variants/Mod/Pack.dcp', dcp_sha256=sha(b'dcp'),
                                         source_sha256=sha(b'var X: PA_HashFit_hBBBBBBBB;'))},
            'Other': {'search': [{'tree': 'out'}]}}}
        patch = mock.patch.object(buildgame, 'link_variant', lambda name: ENTRY if name == 'Mod' else None)
        patch.start()
        self.addCleanup(patch.stop)

    def problems(self, change=None, name='Mod'):
        manifest = copy.deepcopy(self.manifest)
        if change:
            change(manifest['build'])
        return buildgame.validate_link_variant(self.build, name, manifest)

    def test_accepts_the_recorded_variant(self):
        self.assertEqual(self.problems(), [])
        self.assertEqual(self.problems(name='Other'), [])

    def test_rejects_other_records(self):
        def edit(key, value):
            return lambda b: b['Mod']['link_variant'].__setitem__(key, value)
        for change, text in (
                (edit('new', 'PA_HashFit_hCCCCCCCC'), 'differs from data'),
                (edit('source_sha256', '0'), 'not made from the source snapshot'),
                (edit('dcp_sha256', '0'), 'DCP missing or differs'),
                (lambda b: b['Mod'].pop('link_variant'), 'not recorded'),
                (lambda b: b['Mod']['search'].pop(1), 'not first'),
                (lambda b: b['Mod']['search'].reverse(), None),
                (lambda b: b['Mod']['search'].append(b['Mod']['search'].pop(1)), 'not first'),
                (lambda b: b['Other']['search'].insert(0, {'tree': 'out/variants/Mod/out'}), 'leaked')):
            problems = self.problems(change)
            if text:
                self.assertTrue(any(text in p for p in problems), (text, problems))
        (self.build / 'src/Pack/U.pas').write_bytes(b'var X: Pointer;')
        self.assertIn('cannot be checked', self.problems()[0])


class Imports(unittest.TestCase):
    """Only the import that the variant gives on purpose may be missing in its provider."""

    def check(self, module, imported):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / 'Gfxepack.dpl').write_bytes(b'x')
            dependency = SimpleNamespace(dll='GFXEPACK.dpl', imports=[SimpleNamespace(name=imported, ordinal=None)])
            with mock.patch.object(buildgame.peraw, 'file_imports', lambda path: [dependency]), \
                    mock.patch.object(buildgame.peraw, 'data_export_sets', lambda *a: ({'GFXE.DD@8F53B98C'}, set())):
                return buildgame.check_imports(Path(folder) / module, Path(folder))

    def test_the_variant_import(self):
        self.assertEqual([i['found'] for i in self.check('Adcpack.dpl', 'GFXE.DD@AC9CF96C')], [False])
        self.assertEqual([i['found'] for i in self.check('Adcpack.dpl', 'GFXE.DD@8F53B98C')], [True])
        for module, name in (('Dcpack.dpl', 'GFXE.DD@AC9CF96C'), ('Adcpack.dpl', 'GFXE.DD@AC9CF96D')):
            with self.assertRaisesRegex(RuntimeError, 'unresolved import'):
                self.check(module, name)


class Status(unittest.TestCase):
    """storecheck.py status, on three small stand-ins for the modules."""
    NAMES = ['PackA', 'PackB', 'PackC']

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        for side in ('original', 'build'):
            (self.root / side).mkdir()
            for name in self.NAMES:
                (self.root / side / (name + '.dpl')).write_bytes(b'0123456789')
        self.list = self.root / 'list.json'
        self.write_list(PackC=2)
        self.file('PackC', b'01234567xx')
        patch = mock.patch.object(storecheck, 'ALL', self.NAMES)
        patch.start()
        self.addCleanup(patch.stop)

    def write_list(self, **counts):
        self.list.write_text(json.dumps({'modules': {
            name + '.dpl': {'status': 'open', 'differing_bytes': counts[name]} if name in counts
            else {'status': 'identical'} for name in self.NAMES}}))

    def file(self, name, data):
        (self.root / 'build' / (name + '.dpl')).write_bytes(data)

    def run_status(self, *extra):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = storecheck.main(['status', str(self.root / 'build'), '--list', str(self.list),
                                    '--original', str(self.root / 'original'), *extra])
        return code, out.getvalue() + err.getvalue()

    def test_the_listed_state_passes(self):
        code, text = self.run_status()
        self.assertEqual(code, 0, text)
        self.assertIn('2 of 3 files identical, 2 bytes differ', text)

    def test_one_byte_in_an_identical_file_fails(self):
        for data in (b'0123456780', b'012345678', b'01234567890'):
            self.file('PackA', data)
            code, text = self.run_status('--update')
            self.assertEqual(code, 1, text)
            self.assertIn('REGRESSION in PackA.dpl', text)
            self.assertIn('"identical"', self.list.read_text())
        self.assertEqual(self.run_status('PackB')[0], 0)

    def test_an_open_file_may_not_get_worse(self):
        self.file('PackC', b'0123456xxx')
        self.assertEqual(self.run_status()[0], 1)

    def test_an_improvement_passes_and_update_records_it(self):
        self.file('PackC', b'0123456789')
        before = self.list.read_text()
        code, text = self.run_status()
        self.assertEqual((code, self.list.read_text()), (0, before))
        self.assertIn('better', text)
        self.assertEqual(self.run_status('--update')[0], 0)
        self.file('PackC', b'01234567xx')
        self.assertEqual(self.run_status()[0], 1)

    def test_bad_input_is_no_pass(self):
        (self.root / 'build/PackB.dpl').unlink()
        self.assertEqual(self.run_status()[0], 2)
        self.file('PackB', b'0123456789')
        for text in ('{}', '{"modules": {"PackA.dpl": {"status": "identical"}}}',
                     json.dumps({'modules': {n + '.dpl': {'status': 'identical', 'differing_bytes': 1}
                                             for n in self.NAMES}})):
            self.list.write_text(text)
            self.assertEqual(self.run_status()[0], 2)

    def test_the_repository_list(self):
        with mock.patch.object(storecheck, 'ALL', modules.PACKAGES + modules.PROGRAMS):
            allowed = storecheck.load_status()
        self.assertEqual(len(allowed), 18)


if __name__ == '__main__':
    unittest.main()
