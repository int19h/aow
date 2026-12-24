"""The unit-order simulator against the dcc32 corpus, and the controls of its source reader."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path

import unitsim

CORPUS = Path(__file__).resolve().parents[2] / 'tests' / 'layout'
# Two graphs in which one unit's completion releases a suspended segment whose own completion
# releases another: the order in which they resume is an open question, and the model is known
# to give the other order. The test notices when that changes.
RESUME_ORDER_OPEN = {('corpus', 65): ['D', 'C', 'B', 'A'], ('corpus', 248): ['D', 'C', 'A', 'B']}
# corpus_s01.json: random graphs compiled with dcc32 for that question, mostly chosen
# where a candidate resume rule and the model disagree. The model gives another layout for these.
S01_OPEN = [60, 77, 82, 88, 100, 127, 138, 151, 154, 162, 171, 215, 220, 226, 235, 239, 251, 261, 265, 267]
# corpus_imported.json: the own units of these cases finish in another order than the model gives.
# Cases 328 to 330 share one four-unit graph of own units (330 has no imported unit at all).
IMPORTED_OPEN = [74, 328, 329, 330]


def cases(name):
    for index, case in enumerate(json.loads((CORPUS / (name + '.json')).read_text())):
        yield index, {u: (v[0], v[1]) for u, v in case['spec'].items()}, case


class Corpus(unittest.TestCase):
    def test_sizes(self):
        sizes = {n: len(list(cases(n))) for n in ('corpus', 'corpus_named', 'corpus_pkg')}
        self.assertEqual(sizes, {'corpus': 260, 'corpus_named': 24, 'corpus_pkg': 70})

    def test_table_order(self):
        count = 0
        for name in ('corpus', 'corpus_named'):
            for index, spec, case in cases(name):
                layout, table = unitsim.simulate(spec, case['roots'])
                self.assertEqual(table, case['table'], (name, index))
                count += 1
        self.assertEqual(count, 284)

    def test_layout_order(self):
        count = 0
        for name in ('corpus', 'corpus_named', 'corpus_pkg'):
            for index, spec, case in cases(name):
                layout, table = unitsim.simulate(spec, case['roots'])
                if (name, index) in RESUME_ORDER_OPEN:
                    self.assertEqual(case['layout'], RESUME_ORDER_OPEN[name, index])
                    self.assertNotEqual(layout, case['layout'], 'resume order now modelled: close the probe')
                    continue
                self.assertEqual(layout, case['layout'], (name, index))
                count += 1
        self.assertEqual(count, 352)

    def test_resume_order_probe(self):
        found = list(cases('corpus_s01'))
        self.assertEqual(len(found), 270)
        wrong = []
        for index, spec, case in found:
            layout, table = unitsim.simulate(spec, case['roots'])
            self.assertEqual(table, case['table'], index)
            if layout != case['layout']:
                wrong.append(index)
        self.assertEqual(wrong, S01_OPEN)

    def test_own_units_of_imported_cases(self):
        """Cases with units of required packages: the model, given the own units only (the units of
        a required package are leaves), predicts the own rows of T and L."""
        wrong = []
        sizes = {}
        for name in ('corpus_imported', 'corpus_pkg_named'):
            found = list(cases(name))
            sizes[name] = len(found)
            for index, spec, case in found:
                own = {u: ([v for v in a if v in spec], [v for v in b if v in spec]) for u, (a, b) in spec.items()}
                layout, table = unitsim.simulate(own, case['roots'])
                if 'table' in case:
                    self.assertEqual(table, [u for u in case['table'] if u in spec], (name, index))
                if layout != [u for u in case['layout'] if u in spec]:
                    wrong.append((name, index))
        self.assertEqual(sizes, {'corpus_imported': 335, 'corpus_pkg_named': 54})
        self.assertEqual(wrong, [('corpus_imported', i) for i in IMPORTED_OPEN])

    def test_interface_cycle_is_an_error(self):
        with self.assertRaises(unitsim.CycleError):
            unitsim.simulate({'A': (['B'], []), 'B': (['A'], [])}, ['A'])


def lower(xs):
    return [None if x is None else x.lower() for x in xs]


def toolchain():
    """The stored lists of vcl30.dcp and of the library DCUs of the compiler, or None without the compiler."""
    import modules
    lib = modules.DELPHI / 'LIB'
    if not lib.is_dir():
        return None
    vcl = next((p for p in lib.glob('*') if p.name.lower() == 'vcl30.dcp'), None)
    return (unitsim.stored_lists(vcl) if vcl else {}), {p.stem.lower(): p for p in lib.glob('*') if p.suffix.lower() == '.dcu'}


class Model(unittest.TestCase):
    """The reference model (simulate_v8) and the predictions of T, L and P with external units."""

    def test_v8_on_own_unit_corpora(self):
        wrong = []
        for name in ('corpus', 'corpus_named', 'corpus_pkg', 'corpus_s01', 'corpus_s01probe'):
            for index, spec, case in cases(name):
                layout, table = unitsim.simulate_v8(spec, case['roots'])
                if 'table' in case:
                    self.assertEqual(table, case['table'], (name, index))
                if layout != case['layout']:
                    wrong.append((name, index))
        self.assertEqual(wrong, [])

    def test_lifo_resume_stack(self):
        groups = [
            {'A': ('B', ''), 'B': ('CD', ''), 'C': ('', 'B'), 'D': ('', 'A')},
            {'A': ('B', ''), 'B': ('C', ''), 'C': ('D', 'BA'), 'D': ('', 'B')},
            {'A': ('BC', ''), 'B': ('', 'A'), 'C': ('', 'AD'), 'D': ('', '')},
            {'A': ('B', ''), 'B': ('C', ''), 'C': ('', 'A')},
            {'A': ('B', ''), 'B': ('C', ''), 'C': ('DE', ''), 'D': ('', 'B'), 'E': ('', 'C')},
        ]
        graph = {}
        roots = []
        for i, group in enumerate(groups):
            def name(unit):
                return 'Toy' + str(i) + unit
            roots.append(name('A'))
            for unit, (interface, implementation) in group.items():
                graph[name(unit)] = ([name(u) for u in interface], [name(u) for u in implementation])
        expected = ('Toy0B Toy0A Toy0D Toy0C Toy1B Toy1A Toy1C Toy1D Toy2A Toy2D Toy2C Toy2B '
                    'Toy3B Toy3A Toy3C Toy4C Toy4E Toy4B Toy4D Toy4A').split()
        self.assertEqual(unitsim.simulate_v8(graph, roots)[0], expected)

    def test_packageinfo(self):
        for name in ('corpus_pkg', 'corpus_pkg_named'):
            for index, spec, case in cases(name):
                own = {u.lower(): (lower(a), lower(b)) for u, (a, b) in spec.items()}
                roots = lower(case['roots'])
                local = {u: ([v for v in a if v in own], [v for v in b if v in own]) for u, (a, b) in own.items()}
                table = unitsim.predict_table(local, {}, roots)
                stored = {u: (a[::-1], b[::-1]) for u, (a, b) in own.items()}
                self.assertEqual(unitsim.predict_packageinfo(stored, roots, table, 'TP'), lower(case['pi']),
                                 (name, index))

    def test_imported_units(self):
        """Units of required packages (stored reversed by dcc32 3.02) and of vcl30.dcp and the library."""
        found = toolchain()
        if found is None:
            self.skipTest('needs the compiler')
        vcl, libs = found
        wrong = {'T': [], 'L': [], 'P': []}
        for index, spec, case in cases('corpus_imported'):
            own = {u.lower(): (lower(a), lower(b)) for u, (a, b) in spec.items()}
            ext = {u.lower(): (lower(a[::-1]), lower(b[::-1])) for u, (a, b) in case['qspec'].items()}
            pending = [v for a, b in own.values() for v in a + b if v not in own]
            while pending:
                u = pending.pop()
                if u in ext or u in unitsim.IMPLICIT:
                    continue
                lists = vcl.get(u) or (unitsim.stored_lists(libs[u]).get(u) if u in libs else None)
                if lists is not None:
                    ext[u] = lists
                    pending += lists[0] + lists[1]
            roots = lower(case['roots'])
            table = unitsim.predict_table(own, ext, roots)
            layout = unitsim.predict_layout(own, ext, roots, 'TP')
            stored = {u: (a[::-1], b[::-1]) for u, (a, b) in own.items()}
            for key, got, want in (('T', table, [x.split(':')[-1] for x in case['table']]), ('L', layout, case['layout']),
                                   ('P', unitsim.predict_packageinfo(stored, roots, table, 'TP'), case['pi'])):
                if got != lower(want):
                    wrong[key].append(index)
        self.assertEqual(wrong, {'T': [], 'L': [], 'P': []})


class Loaded(unittest.TestCase):
    """Links with every unit in the compiler's memory (doc/unit-order.md)."""

    def orders(self, spec, roots, external):
        """T, L and P of a program T, all names in lower case."""
        own = {u.lower(): (lower(a), lower(b)) for u, (a, b) in spec.items()}
        stored = {u: (a[::-1], b[::-1]) for u, (a, b) in own.items()}
        roots = lower(roots)
        table = unitsim.predict_table(stored, external, roots, True)
        return (table, unitsim.predict_loaded_layout(own, external, roots, None),
                unitsim.predict_packageinfo(stored, roots, table, 'T', True))

    def test_corpus(self):
        """All rows with the compiler's own unit lists, else the rows of the toys' units."""
        found = toolchain()
        external = found[0] if found else {}
        count = 0
        for index, spec, case in cases('corpus_loaded'):
            got = self.orders(spec, case['roots'], external)
            want = ([x and x.split(':')[-1] for x in case['table']], case['layout'][:-1] + [None], case['pi'])
            own = {u.lower() for u in spec}
            for key, g, w in zip('TLP', got, want):
                w = lower(w)
                if not found and key != 'P':
                    g, w = [u for u in g if u in own], [u for u in w if u in own]
                self.assertEqual(g, w, (key, index))
            count += 1
        self.assertEqual(count, 48)

    def test_differs_from_a_plain_build(self):
        """The corpus tells the two models apart in every order."""
        differs = {'T': 0, 'L': 0}
        for index, spec, case in cases('corpus_loaded'):
            own = {u: ([v for v in a if v in spec], [v for v in b if v in spec]) for u, (a, b) in spec.items()}
            layout, table = unitsim.simulate_v8(own, [r for r in case['roots'] if r in spec])
            differs['T'] += table != [u for u in case['table'] if u in spec]
            differs['L'] += layout != [u for u in case['layout'] if u in spec]
        self.assertGreater(min(differs.values()), 10)

    def test_second_walk_keeps_the_outer_place(self):
        """B asks for A while A's interface part is open: A is walked and placed inside B, then placed again."""
        uses = {'A': (['B'], []), 'B': ([], ['A', 'C']), 'C': ([], [])}
        self.assertEqual(unitsim.simulate_loaded(uses, ['A']), (['C', 'B', 'A'], ['C', 'B', 'A']))

    def test_units_the_project_does_not_name(self):
        """They enter P in the order of T, here C, B; in L the order is B, C."""
        table, layout, info = self.orders({'A': (['B', 'C'], []), 'B': ([], []), 'C': ([], [])}, ['A'], {})
        self.assertEqual([u for u in table if u in ('b', 'c')], ['c', 'b'])
        self.assertEqual([u for u in layout if u in ('b', 'c')], ['b', 'c'])
        self.assertEqual(info, ['t', 'b', 'sysinit', 'c', 'a'])

    def test_aow(self):
        """The uses clauses of AoW give the unit orders of the original AoW.exe (its own units; the units of the
        packages never lead back to them)."""
        import buildgame
        want = json.loads((CORPUS / 'aow_orders.json').read_text())
        packages = unitsim.package_sources(buildgame.SOURCE)
        providers = unitsim.provider_units(list(packages), packages, {'RUNTIME_PACKAGES'})
        folder = buildgame.SOURCE / 'AoW'
        self.assertIn('AoW', buildgame.WARM_LINK_MODULES)
        graph = unitsim.Graph(buildgame.SOURCE, folder / 'AoW.dpr', [folder], {'RUNTIME_PACKAGES'}, providers, loaded=True)
        layout, table = graph.orders()
        self.assertEqual(table, want['T'])
        self.assertEqual(layout, want['L'])
        stored = {u: (a[::-1], b[::-1]) for u, (a, b) in graph.uses.items()}
        self.assertEqual(unitsim.predict_packageinfo(stored, graph.roots, table, 'AoW', True), want['P'])


class Reader(unittest.TestCase):
    """The parser controls: each gives the documented result."""

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix='unitsim-'))
        self.addCleanup(shutil.rmtree, self.dir, True)

    def unit(self, name, intf='', impl='', directory=None, extra=''):
        directory = directory or self.dir
        directory.mkdir(parents=True, exist_ok=True)
        (directory / (name + '.pas')).write_text(
            'unit %s;\ninterface\n%s\nimplementation\n%s\n%s\nend.\n' % (name, intf, impl, extra))

    def graph(self, roots, defines=(), search=(), providers=()):
        (self.dir / 'P.dpk').write_text('package P;\nrequires vcl30;\ncontains %s;\nend.\n' % roots)
        return unitsim.Graph(self.dir, self.dir / 'P.dpk', search, defines, providers)

    def test_conditional_clause(self):
        self.unit('A', impl='{$IFDEF RUNTIME_PACKAGES}\nuses B;\n{$ELSE}\nuses C;\n{$ENDIF}')
        self.unit('B')
        self.unit('C')
        self.assertEqual(self.graph('A', {'RUNTIME_PACKAGES'}).uses['a'], ([], ['b']))
        self.assertEqual(self.graph('A').uses['a'], ([], ['c']))

    def test_clause_from_include(self):
        (self.dir / 'clause.inc').write_text('uses B, C;\n')
        self.unit('A', intf='{$I clause.inc}')
        self.unit('B')
        self.unit('C')
        self.assertEqual(self.graph('A').uses['a'], (['b', 'c'], []))

    def test_name_in_comment(self):
        self.unit('A', intf='uses { C, } B (* , D *) // , E\n;')
        self.unit('B')
        self.assertEqual(self.graph('A').uses['a'], (['b'], []))

    def test_quoted_path(self):
        self.unit('B', directory=self.dir / 'elsewhere')
        self.unit('A', intf="uses B in 'elsewhere\\B.pas';")
        graph = self.graph('A')
        self.assertEqual(graph.files['b'], self.dir / 'elsewhere' / 'B.pas')
        self.assertEqual(graph.uses['a'], (['b'], []))

    def test_unit_in_two_files(self):
        self.unit('A', intf='uses B;')
        self.unit('B', directory=self.dir / 'one')
        self.unit('B', directory=self.dir / 'two')
        graph = self.graph('A', search=[self.dir / 'one', self.dir / 'two'])
        self.assertEqual(sorted(Path(p).parent.name for p in graph.ambiguous['b']), ['one', 'two'])
        self.assertEqual(graph.files['b'].parent.name, 'one')

    def test_leaves(self):
        self.unit('A', intf='uses SysUtils, B, Windows;')
        self.unit('B')
        graph = self.graph('A', providers={'sysutils'})
        self.assertEqual(graph.leaves, {'sysutils': 'imported', 'windows': 'no-source'})
        self.assertEqual(graph.orders(), (['b', 'a'], ['b', 'a']))

    def test_compare_projects_to_source_rows(self):
        self.unit('A', intf='uses B;')
        self.unit('B')
        graph = self.graph('A')
        result = unitsim.compare(graph, ['SysInit', 'imported:System', 'B', None, 'A'], ['SysInit', 'A', 'B'])
        self.assertTrue(result['T']['equal'])
        self.assertEqual((result['T']['source_rows'], result['T']['not_modelled']), (2, 3))
        self.assertFalse(result['L']['equal'])
        self.assertEqual(result['L']['first_difference'], 0)


class PrecompiledSeedOrderControls(unittest.TestCase):
    """Stored-DCU T walk applies only to explicitly recorded, lookup-isolated standalone precompiled seeds."""

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix='unitsim-seed-'))
        self.addCleanup(shutil.rmtree, self.dir, True)

    @staticmethod
    def _synth_dcu(unit_name, intf_stored, impl_stored=()):
        out = bytearray(unitsim.UNIT_MAGIC + b'\x00' * 8)
        src = (unit_name + '.pas').encode('latin1')
        out += bytes([0x70, len(src)]) + src + b'\x00\x00\x00\x00\x00'
        for u in intf_stored:
            ub = u.encode('latin1')
            out += bytes([0x64, len(ub)]) + ub + b'\x00\x00\x00\x00'
        for u in impl_stored:
            ub = u.encode('latin1')
            out += bytes([0x65, len(ub)]) + ub + b'\x00\x00\x00\x00'
        out += b'\xff'
        return bytes(out)

    def _build_fixture(self, precompiled_seeds=None):
        found = toolchain()
        if found is None:
            self.skipTest('needs the compiler')
        import hashlib
        bdir = self.dir / ('b_' + str(len(list(self.dir.iterdir()))))
        (bdir / 'src' / 'Adcpack').mkdir(parents=True)
        (bdir / 'dcu' / 'Adcpack').mkdir(parents=True)
        (bdir / 'src' / 'Gfxepack').mkdir(parents=True)
        (bdir / 'src' / 'Gfxepack' / 'Gfxepack.dpk').write_text('package GFXEPACK;\nrequires vcl30;\ncontains GFXE;\nend.\n')
        (bdir / 'Gfxepack.dcp').write_bytes(self._synth_dcu('GFXE', ['Windows', 'SysInit', 'System']))
        (bdir / 'src' / 'Adcpack' / 'Adcpack.dpk').write_text(
            'package ADCPACK;\n{$DESIGNONLY}\nrequires vcl30, Gfxepack;\ncontains ZoomControl, AdvancedDisplay;\nend.\n')
        (bdir / 'src' / 'Adcpack' / 'ZoomControl.pas').write_text(
            'unit ZoomControl;\ninterface\nuses Windows, Messages, SysUtils, Classes, Graphics, Controls, Forms, Dialogs;\nimplementation\nend.\n')
        (bdir / 'src' / 'Adcpack' / 'AdvancedDisplay.pas').write_text(
            'unit AdvancedDisplay;\ninterface\nuses Windows, Messages, SysUtils, Classes, Graphics, Controls, Forms, Dialogs, GFXE;\nimplementation\nend.\n')
        zc_dcu = self._synth_dcu(
            'ZoomControl',
            ['Dialogs', 'Forms', 'Controls', 'Graphics', 'Classes', 'SysUtils', 'Messages', 'Windows', 'SysInit', 'System'],
        )
        ad_dcu = self._synth_dcu(
            'AdvancedDisplay',
            ['GFXE', 'Dialogs', 'Forms', 'Controls', 'Graphics', 'Classes', 'SysUtils', 'Messages', 'Windows', 'SysInit', 'System'],
        )
        (bdir / 'dcu' / 'Adcpack' / 'ZoomControl.dcu').write_bytes(zc_dcu)
        (bdir / 'dcu' / 'Adcpack' / 'AdvancedDisplay.dcu').write_bytes(ad_dcu)
        zc_sha = hashlib.sha256(zc_dcu).hexdigest()
        info = {
            'project': 'Adcpack/Adcpack.dpk',
            'defines': [],
            'arguments': [
                'dcc32', '-GD', '-B', '-Q',
                '-U..\\..\\..\\out\\dcu\\Adcpack;..\\..\\..\\out', '-O..',
                '-N..\\..\\..\\out\\dcu\\Adcpack', '-LN..\\..\\..\\out\\isolated-dcp\\Adcpack', 'Adcpack.dpk'],
            'search': [{'text': '..\\..\\..\\out\\dcu\\Adcpack', 'tree': 'out/dcu/Adcpack'}],
        }
        info['compile_recipe'] = 'two_stage_seed_v1'
        if precompiled_seeds is not None:
            info['precompiled_seeds'] = precompiled_seeds(zc_sha) if callable(precompiled_seeds) else precompiled_seeds
        tools_meta = {'buildgame.py': '0' * 64}
        manifest = {'schema': 2, 'complete': True, 'tools': tools_meta,
                    'build': {'Adcpack': info}, 'snapshot': {'sha256': 's'}}
        (bdir / 'build.json').write_text(json.dumps(manifest, indent=2))
        return bdir, zc_sha

    def test_precompiled_seed_uses_stored_dcu_order_for_table_only_when_recorded_and_isolated(self):
        with self.subTest(case='stripped_precompiled_seeds'):
            b_stripped, _ = self._build_fixture(precompiled_seeds=None)
            c_stripped = unitsim.Compiled(b_stripped, 'Adcpack')
            self.assertTrue(c_stripped.problems)
            self.assertEqual(c_stripped.table().index('commdlg'), 17)

        # With recorded precompiled_seeds + canonical consumed DCU + verified lookup isolation, T puts commdlg at 5.
        def valid_seed(sha):
            return [{
                'unit': 'ZoomControl',
                'source': 'Adcpack/ZoomControl.pas',
                'cwd': 'C:\\workspace\\out\\seeds\\Adcpack',
                'arguments': ['dcc32', '-GD', '-B', '-Q', 'ZoomControl.pas'],
                'search': [],
                'seed_dcu_path': 'dcu/Adcpack/ZoomControl.dcu',
                'seed_dcu_sha256': sha,
                'consumed_dcu_sha256': sha,
                'lookup_isolation': {
                    'seed_staged_outside_package_dir': True,
                    'source_reachable_in_package_compile': False,
                    'seed_in_other_module_search_paths': False,
                    'dcp_in_other_module_search_paths': False,
                    'reused_without_recompile': True,
                },
            }]
        b_ok, _ = self._build_fixture(precompiled_seeds=valid_seed)
        c_ok = unitsim.Compiled(b_ok, 'Adcpack')
        self.assertEqual(c_ok.problems, [])
        self.assertEqual(c_ok.table().index('commdlg'), 5)
        self.assertEqual(c_ok.layout(), c_stripped.layout())
        self.assertEqual(c_ok.packageinfo(), ['adcpack', 'advanceddisplay', 'sysinit', 'zoomcontrol'])

        with self.subTest(case='redirected_seed_dcu_path'):
            b_redir, zc_sha = self._build_fixture(precompiled_seeds=valid_seed)
            (b_redir / 'copy.dcu').write_bytes((b_redir / 'dcu' / 'Adcpack' / 'ZoomControl.dcu').read_bytes())
            stale_dcu = self._synth_dcu(
                'ZoomControl',
                ['CommDlg', 'Dialogs', 'Forms', 'Controls', 'Graphics', 'Classes', 'SysUtils', 'Messages', 'Windows', 'SysInit', 'System'],
            )
            (b_redir / 'dcu' / 'Adcpack' / 'ZoomControl.dcu').write_bytes(stale_dcu)
            m_redir = json.loads((b_redir / 'build.json').read_text())
            m_redir['build']['Adcpack']['precompiled_seeds'][0]['seed_dcu_path'] = 'copy.dcu'
            (b_redir / 'build.json').write_text(json.dumps(m_redir, indent=2))
            c_redir = unitsim.Compiled(b_redir, 'Adcpack')
            self.assertTrue(c_redir.problems)
            self.assertEqual(c_redir.table().index('commdlg'), 17)

        # 5. Broken isolation or mismatched DCU hash records a problem and refuses stored-DCU order.
        for bad_fn in (
            lambda sha: [dict(valid_seed(sha)[0], consumed_dcu_sha256='0' * 64)],
            lambda sha: [dict(valid_seed(sha)[0], lookup_isolation=dict(
                valid_seed(sha)[0]['lookup_isolation'], source_reachable_in_package_compile=True))],
        ):
            b_bad, _ = self._build_fixture(precompiled_seeds=bad_fn)
            c_bad = unitsim.Compiled(b_bad, 'Adcpack')
            self.assertTrue(c_bad.problems)
            self.assertEqual(c_bad.table().index('commdlg'), 17)


if __name__ == '__main__':
    unittest.main()
