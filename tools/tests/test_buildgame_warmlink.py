"""The link of a module with every unit in the compiler's memory (buildgame.WARM_LINK_MODULES)."""
import contextlib
import ctypes
import hashlib
import io
import json
import os
import shutil
import struct
import subprocess
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

import buildgame
import linkclock
import original_paths
import unitsim

CLOCK = (1999, 7, 5, 16, 8, 1, 51, 0)
COMPILER = linkclock.DCC32.is_file()
DPR = 'program Toy;\r\n{$I Start.inc}\r\nuses Forms, A;\r\nbegin\r\nend.\r\n'
UNITS = {'A': ('B, Dialogs, C', 'Registry'), 'B': ('Printers', 'C'), 'C': ('IniFiles', 'A')}


def digests(folder):
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in Path(folder).glob('*.dcu')}


class LinkSteps(unittest.TestCase):
    """_link_warm with a stand-in for the compiler: what it accepts and what it refuses."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='warm-link-'))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.tree = buildgame.Tree(self.tmp / 'src', self.tmp / 'out')
        self.dcu = self.tree.dcu / 'Toy'
        self.dcu.mkdir(parents=True)
        self.project = self.tmp / 'Toy.dpr'
        self.project.write_bytes(DPR.encode())
        (self.tmp / 'Start.inc').write_bytes(b'// one\r\n// two\r\n')
        self.products = [self.tree.out / 'Toy.exe', self.tree.out / 'Toy.map']
        self.commands = []

    def output(self, lines):
        return 0, b'\r\n%d lines, 0.10 seconds, 1 bytes code, 1 bytes data.\r\n' % lines

    def link(self, units=('A', 'B'), product=True, touched=(), lines=18):
        def compile_units(command, cwd):
            self.commands.append(command)
            for unit in units:
                (self.dcu / (unit + '.dcu')).write_bytes(unit.encode())
            for path in self.products if product else ():
                path.write_bytes(b'cold')
            return self.output(99)

        def link(command, cwd):
            self.assertFalse(any(p.exists() for p in self.products))
            self.commands.append(command)
            for unit in touched:
                (self.dcu / (unit + '.dcu')).write_bytes(b'again')
            for path in self.products:
                path.write_bytes(b'warm')
            return self.output(lines)
        return buildgame._link_warm('Toy', self.project, ['dcc32', '-B', '-Q'], str(self.tmp), self.tree,
                                    self.products, compile_units, link)

    def test_two_commands(self):
        units, link = self.link()
        self.assertEqual(self.commands, [['dcc32', '-B', '-Q', 'Toy.dpr'], ['dcc32', '-M', '-Q', 'Toy.dpr', 'Toy.dpr']])
        self.assertEqual((units, link), (['dcc32', '-B', '-Q'], ['dcc32', '-M', '-Q', 'Toy.dpr']))
        self.assertEqual(self.products[0].read_bytes(), b'warm')

    def test_unit_written_again(self):
        with self.assertRaisesRegex(RuntimeError, 'compiled units again: B.dcu'):
            self.link(touched=('B',))

    def test_unit_first_seen_by_the_link(self):
        with self.assertRaisesRegex(RuntimeError, 'compiled units again: C.dcu'):
            self.link(touched=('C',))

    def test_no_units(self):
        with self.assertRaisesRegex(RuntimeError, 'left no DCU'):
            self.link(units=())

    def test_no_product(self):
        with self.assertRaisesRegex(RuntimeError, 'left no .*Toy.exe'):
            self.link(product=False)

    def test_one_pass_only(self):
        """The project has 5 lines, its include file 2, and dcc32 counts 2 more: 9 for one pass."""
        with self.assertRaisesRegex(RuntimeError, 'compiled 9 lines, expected 18'):
            self.link(lines=9)


class Modules(unittest.TestCase):
    def test_no_module_has_two_recipes(self):
        self.assertFalse(set(buildgame.WARM_LINK_MODULES) & set(buildgame.TWO_STAGE_SEEDS))
        self.assertLessEqual(set(buildgame.WARM_LINK_MODULES), set(buildgame.PROGRAMS))


@unittest.skipUnless(COMPILER, 'needs the compiler')
class StampCaller(unittest.TestCase):
    def test_the_call_for_a_file_by_handle(self):
        self.assertEqual(linkclock.stamp_caller(), (0x4013a8, 0x462170))

    def test_stub_tests_its_caller(self):
        plain, code = linkclock.dos_stub(CLOCK), linkclock.dos_stub(CLOCK, (0x4013a8, 0x462170))
        head = code[:-len(plain)]
        self.assertEqual(code[-len(plain):], plain)
        self.assertEqual(head[:9], b'\x81\x3c\x24' + struct.pack('<I', 0x4013a8) + b'\x74\x06')
        self.assertEqual(head[9:], b'\xff\x25' + struct.pack('<I', 0x462170))   # the six bytes that je skips

    def test_another_number_of_calls_is_refused(self):
        folder = Path(tempfile.mkdtemp(prefix='warm-link-'))
        self.addCleanup(shutil.rmtree, folder, True)
        data = bytearray(linkclock.DCC32.read_bytes())
        at = data.find(struct.pack('<i', linkclock.thunk(function=b'FileTimeToDosDateTime')[0] - 0x4013a8))
        self.assertEqual(data[at - 1], 0xe8)
        data[at - 1] = 0x90
        (folder / 'other.exe').write_bytes(data)
        with self.assertRaisesRegex(RuntimeError, '2 calls of FileTimeToDosDateTime'):
            linkclock.stamp_caller(folder / 'other.exe')


class Recorded(unittest.TestCase):
    """What a manifest must record for AoW: the recipe, both commands and both logs."""

    def setUp(self):
        self.build = Path(tempfile.mkdtemp(prefix='warm-recipe-'))
        self.addCleanup(shutil.rmtree, self.build, True)
        source = self.build / 'src' / 'AoW'
        source.mkdir(parents=True)
        (self.build / 'logs').mkdir()
        (source / 'AoW.dpr').write_bytes(b'program AoW;\r\n{$I Start.inc}\r\nend.\r\n')
        (source / 'Start.inc').write_bytes(b'{ nothing }\r\n')
        units = ['dcc32', '-GD', '-B', '-Q', '-Uout', 'AoW.dpr']
        self.info = {'project': 'AoW/AoW.dpr', 'compile_recipe': 'warm_link_v1', 'unit_arguments': units,
                     'arguments': ['dcc32', '-GD', '-M', '-Q', '-Uout', 'AoW.dpr', 'AoW.dpr'],
                     'log_sha256': self.log('AoW.log', 2 * (4 + 2)), 'unit_log_sha256': self.log('AoW-units.log', 5000)}

    def log(self, name, lines):
        path = self.build / 'logs' / name
        path.write_text('%d lines, 0.03 seconds, 9444 bytes code\n' % lines)
        return buildgame.digest(path)

    def problems(self, name='AoW', **changes):
        info = {k: v for k, v in dict(self.info, **changes).items() if v is not None}
        files = {p.relative_to(self.build / 'src').as_posix(): buildgame.digest(p)
                 for p in (self.build / 'src').rglob('*') if p.is_file()}
        return buildgame.validate_recipe(self.build, name, {'tools': {}, 'build': {name: info}, 'snapshot': {'files': files}})

    def test_the_recorded_link(self):
        self.assertEqual(self.problems(), [])

    def test_a_cold_link_is_refused(self):
        cold = dict(arguments=self.info['unit_arguments'], unit_arguments=None, unit_log_sha256=None)
        for recipe in ('single_stage_v1', 'historical_single_stage', None):
            with self.subTest(recipe=recipe):
                self.assertRegex(self.problems(compile_recipe=recipe, **cold)[0], "expected 'warm_link_v1'")
        self.assertIn('not a compile of the units and a link', self.problems(**cold)[0])

    def test_missing_or_other_evidence(self):
        for changes, text in (({'unit_log_sha256': None}, 'AoW-units.log missing'), ({'log_sha256': '0' * 64}, 'AoW.log missing'),
                              ({'unit_arguments': None}, 'not a compile'),
                              ({'arguments': self.info['arguments'][:-1]}, 'not a compile'),
                              ({'arguments': self.info['unit_arguments'] + ['AoW.dpr']}, 'not a compile')):
            with self.subTest(text=text):
                found = self.problems(**changes)
                self.assertTrue(any(text in p for p in found), found)

    def test_line_counts(self):
        for link, units, text in ((13, 5000, 'the link compiled 13 lines, expected 12'), (12, 12, 'too few for the units')):
            with self.subTest(text=text):
                found = self.problems(log_sha256=self.log('AoW.log', link), unit_log_sha256=self.log('AoW-units.log', units))
                self.assertEqual(len(found), 1)
                self.assertIn(text, found[0])

    def test_only_the_modules_of_the_list(self):
        self.assertRegex(self.problems(name='AoWEd')[0], "is 'warm_link_v1', expected 'single_stage_v1'")
        self.assertRegex(self.problems(name='AoWEd', compile_recipe='single_stage_v1')[0], 'a second compile is recorded')


@unittest.skipUnless(COMPILER, 'needs the compiler')
class Compile(unittest.TestCase):
    """compile_module on a toy program."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='warm-link-')).resolve()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        # A holder starts processes with a duplicate of its handle; the toy needs no lock, so any handle does.
        kernel = ctypes.WinDLL('kernel32')
        kernel.CreateEventW.restype = ctypes.c_void_p
        self.holder = original_paths.Holder(kernel.CreateEventW(None, False, False, None))
        self.addCleanup(self.holder.close)
        self.src = self.tmp / 'work' / 'delphi3'
        self.write(self.src / 'Toy')
        game = self.tmp / 'game'
        self.write(game)
        subprocess.run([str(linkclock.DCC32), '-B', '-Q', '-LUvcl30', 'Toy.dpr'], cwd=game, check=True,
                       capture_output=True)
        for name, value in (('GAME', game), ('PROGRAMS', ['Toy']), ('PACKAGES', []), ('WARM_LINK_MODULES', {'Toy'})):
            patch = mock.patch.object(buildgame, name, value)
            patch.start()
            self.addCleanup(patch.stop)

    def write(self, folder):
        folder.mkdir(parents=True)
        (folder / 'Toy.dpr').write_bytes(DPR.encode())
        (folder / 'Start.inc').write_bytes(b'{ nothing }\r\n')
        for unit, (intf, impl) in UNITS.items():
            (folder / (unit + '.pas')).write_bytes((
                'unit %s;\r\ninterface\r\nuses %s;\r\nprocedure P%s;\r\nimplementation\r\nuses %s;\r\n'
                'procedure P%s;\r\nbegin\r\nend;\r\nend.\r\n' % (unit, intf, unit, impl, unit)).encode())

    def compile(self, out, clock=CLOCK, stable=False):
        tree = buildgame.Tree(self.src, self.tmp / out)
        make = buildgame._compile_module_stable if stable else buildgame.compile_module
        with contextlib.redirect_stdout(io.StringIO()):
            info = make('Toy', tree, False, self.holder, clock, 'ide')
        table, layout = unitsim.observed_orders(tree.out / 'Toy.exe', tree.out / 'Toy.map')
        return tree, info, table, layout

    def test_orders_and_manifest(self):
        tree, info, table, layout = self.compile('warm')
        self.assertEqual(info['compile_recipe'], 'warm_link_v1')
        self.assertEqual(info['arguments'][-2:], ['Toy.dpr', 'Toy.dpr'])
        self.assertIn('-M', info['arguments'])
        self.assertIn('-B', info['unit_arguments'])
        self.assertEqual(info['unit_arguments'][-1], 'Toy.dpr')
        self.assertEqual(info['unit_log_sha256'], buildgame.digest(tree.logs / 'Toy-units.log'))
        json.dumps(info)
        with mock.patch.object(buildgame, 'WARM_LINK_MODULES', frozenset()):
            cold_tree, cold_info, cold_table, cold_layout = self.compile('cold')
        self.assertEqual(cold_info['compile_recipe'], 'single_stage_v1')
        self.assertNotIn('unit_arguments', cold_info)
        self.assertEqual(cold_info['arguments'], [a.replace('..\\warm', '..\\cold') for a in info['unit_arguments']])
        self.assertNotEqual(cold_layout, layout)
        self.assertNotEqual(cold_table, table)
        # in memory every unit stands after the units it uses; read for the first time, before them
        self.assertLess(cold_layout.index('Forms'), cold_layout.index('Windows'))
        self.assertGreater(layout.index('Forms'), layout.index('Windows'))
        # the units are compiled as in a plain build
        self.assertEqual(digests(tree.dcu / 'Toy'), digests(cold_tree.dcu / 'Toy'))

    def test_the_date_of_the_sources_does_not_matter(self):
        seen = set()
        for out, moment in (('past', time.time() - 1e8), ('now', time.time()), ('future', time.time() + 1e5)):
            for path in (self.src / 'Toy').iterdir():
                os.utime(path, (moment, moment))
            tree, *_ = self.compile(out)
            seen.add((buildgame.digest(tree.out / 'Toy.exe'), json.dumps(digests(tree.dcu / 'Toy'), sort_keys=True)))
        self.assertEqual(len(seen), 1)

    def test_without_a_pinned_clock(self):
        *_, table, layout = self.compile('real', clock=None)
        *_, pinned_table, pinned_layout = self.compile('pinned')
        self.assertEqual((table, layout), (pinned_table, pinned_layout))

    def test_sources_newer_than_their_units_are_refused(self):
        for path in (self.src / 'Toy').iterdir():
            os.utime(path, (time.time() + 1e5,) * 2)
        with mock.patch.object(buildgame, '_date_sources'):
            with self.assertRaisesRegex(RuntimeError, 'compiled units again: A.dcu, B.dcu, C.dcu'):
                self.compile('new')

    def test_repeated_for_an_unstable_routine(self):
        site = dict(buildgame.UNSTABLE_SITES[0], module='Toy', routine='R')
        verdicts = iter(['bad', 'good'])
        records = lambda *_: [{'routine': 'R', 'verdict': next(verdicts), 'bytes_seen': ''}]
        with mock.patch.object(buildgame, 'UNSTABLE_SITES', (site,)), \
                mock.patch.object(buildgame, '_stability_site_records', records):
            tree, info, table, layout = self.compile('again', stable=True)
        self.assertEqual(len(info['stability_attempts']), 2)
        self.assertEqual(len({a['product_sha256'] for a in info['stability_attempts']}), 1)
        self.assertEqual((table, layout), self.compile('once')[2:])


if __name__ == '__main__':
    unittest.main()
