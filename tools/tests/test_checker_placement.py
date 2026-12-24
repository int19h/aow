"""One placement per routine for match, addrcheck, casecheck and callcheck (#13).

A, B are units; each has a routine spelt F (unit routine) or T.F (method),
at map offsets 1 and 21. An alias for B must neither hide A nor bind B's
original to A's body, in any map order.
"""
import contextlib
import io
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest import mock

import addrcheck
import callcheck
import match
import ownership
from .support import Image

RANGES = [('0001', 0, 20, 'A'), ('0001', 20, 40, 'B')]
BODY = {'A': bytes.fromhex('b801000000c3'), 'B': bytes.fromhex('b802000000c3')}


def syms_for(value, reverse=False):
    locs = [('0001', 1), ('0001', 21)]
    return {value: locs[::-1] if reverse else locs}


def sigs_for(value):
    return {'A.' + value: (0x401000, 6), 'B.' + value: (0x401010, 6)}


class TwoPartKeyTests(unittest.TestCase):
    """Head.Tail is decided by the map's units and the value, not by homonym classes."""

    def test_a_missing_unit_is_not_replaced_by_a_homonym_class(self):
        # UnitB is not in the map; UnitA happens to declare a class UnitB.
        syms = {'UnitB.Create': [('0001', 1)], 'F': [('0001', 8)]}
        ranges = [('0001', 0, 20, 'UnitA')]
        self.assertEqual((None, 'not_in_unit'), ownership.place_alias(syms, ranges, 'UnitB.F', 'F'))
        # Control: the unit that is in the map places it.
        self.assertEqual((('0001', 8), None), ownership.place_alias(syms, ranges, 'UnitA.F', 'F'))

    def test_a_renamed_class_names_no_unit(self):
        syms = {'TNewClass.Method': [('0001', 4)]}
        ranges = [('0001', 0, 0x40, 'MainUnit')]
        self.assertEqual((('0001', 4), None),
                         ownership.place_alias(syms, ranges, 'TOldClass.Method', 'TNewClass.Method'))
        # A bare value still requires the key's head as a unit.
        syms = dict(syms, Method=[('0001', 8)])
        self.assertEqual((None, 'not_in_unit'), ownership.place_alias(syms, ranges, 'TOldClass.Method', 'Method'))

    def test_a_signature_is_a_class_method_only_by_its_own_symbol(self):
        ranges = [('0001', 0, 20, 'UnitA')]
        syms = {'UnitB.Create': [('0001', 1)], 'F': [('0001', 8)], 'TC.M': [('0001', 12)]}
        self.assertEqual((None, 'not_in_unit'), ownership.place_signature(syms, ranges, 'UnitB.F'))
        self.assertEqual((('0001', 12), None), ownership.place_signature(syms, ranges, 'TC.M'))
        self.assertEqual((('0001', 8), None), ownership.place_signature(syms, ranges, 'UnitA.F'))

    def test_two_named_signatures_at_one_address_are_a_conflict(self):
        syms = {'F': [('0001', 1)]}
        ranges = [('0001', 0, 20, 'A')]
        sigs = {'A.F': (0x401000, 6), 'A.T.G': (0x401000, 6)}
        entries = [('a.json', 'A.T.G', 'F')]
        pairs = match.select_pairs(syms, sigs, [], ['A'], {'A.T.G': 'F'}, ranges)
        found = match.alias_conflicts(entries, sigs, syms, ranges, match.signature_pairs(pairs, entries, syms, ranges))
        self.assertEqual([0x401000], [c['address'] for c in found])
        # Control: an address key for the same routine is one measurement, no conflict.
        sized = {'A.F': (0x401000, 6)}
        entries = [('a.json', '00401000:6', 'F')]
        match.apply_alias_sizes(sized, {'00401000:6': 'F'})
        pairs = match.select_pairs(syms, sized, [], ['A'], {'00401000:6': 'F'}, ranges)
        self.assertEqual(1, len(pairs))
        self.assertEqual([], match.alias_conflicts(entries, sized, syms, ranges,
                                                   match.signature_pairs(pairs, entries, syms, ranges)))
        # Control: the alias spelling of the signature's own routine.
        entries = [('a.json', 'A.F', 'F')]
        pairs = match.select_pairs(syms, {'A.F': (0x401000, 6)}, [], ['A'], {'A.F': 'F'}, ranges)
        self.assertEqual([], match.alias_conflicts(entries, {'A.F': (0x401000, 6)}, syms, ranges,
                                                   match.signature_pairs(pairs, entries, syms, ranges)))


class SelectionTests(unittest.TestCase):
    def test_issue_13_both_routines_stay_in_place(self):
        for value in ('F', 'T.F'):
            for reverse in (False, True):
                syms, sigs = syms_for(value, reverse), sigs_for(value)
                key = 'B.' + value
                for aliases in ({}, {key: value}):
                    with self.subTest(value=value, reverse=reverse, alias=bool(aliases)):
                        pairs = match.select_pairs(syms, sigs, ['T'], ['A', 'B'], aliases, RANGES)
                        self.assertEqual([(value, 'A.' + value, ('0001', 1)), (value, key, ('0001', 21))],
                                         sorted(pairs, key=lambda p: p[1]))
                self.assertEqual(('0001', 21), match.locate_alias(syms, value, key, RANGES))
                self.assertEqual(('0001', 21), ownership.claim_location(syms, RANGES, key, value))
                self.assertEqual(('0001', 1), ownership.claim_location(syms, RANGES, 'A.' + value, value))

    def test_alias_measured_once_with_the_signature_size(self):
        syms, sigs = syms_for('F'), sigs_for('F')
        sigs = dict(sigs)
        aliases = {'00401010:4': 'F<Own'}
        syms['Own'] = [('0001', 30)]
        match.apply_alias_sizes(sigs, aliases)
        pairs = match.select_pairs(syms, sigs, [], ['A', 'B'], aliases, RANGES)
        # The sized alias is B.F at the same occurrence: one measurement, by the signature.
        self.assertEqual([('F', 'A.F', ('0001', 1)), ('F', 'B.F', ('0001', 21))], pairs)
        self.assertEqual(['signature', 'signature'], [p.origin for p in pairs])

    def test_sized_alias_of_a_repeated_name_is_not_the_first_copy(self):
        syms, sigs = syms_for('F'), dict(sigs_for('F'))
        aliases = {'00401010:6': 'F'}
        match.apply_alias_sizes(sigs, aliases)
        pairs = match.select_pairs(syms, sigs, [], [], aliases, RANGES)
        self.assertEqual([('F', '00401010:6', None)], pairs)
        self.assertEqual('ambiguous', pairs[0].reason)
        self.assertIsNone(match.locate_alias(syms, 'F', '00401010:6', RANGES))
        # A group that owns B only places it in B.
        self.assertEqual(('0001', 21), match.locate_alias(syms, 'F', '00401010:6', RANGES, owned=('b',)))

    def test_owner_alias(self):
        syms = dict(syms_for('F'), Own=[('0001', 30)])
        self.assertEqual(('0001', 21), match.locate_alias(syms, 'F<Own', 'FUN_00401010', RANGES))
        # An owner in both units is ambiguous without a unit or ownership.
        syms['Own'] = [('0001', 10), ('0001', 30)]
        self.assertIsNone(match.locate_alias(syms, 'F<Own', 'FUN_00401010', RANGES))
        self.assertEqual(('0001', 21), match.locate_alias(syms, 'F<Own', 'B.F', RANGES))
        self.assertEqual(('0001', 1), match.locate_alias(syms, 'F<Own', 'A.F', RANGES))
        self.assertEqual(('0001', 21), match.locate_alias(syms, 'F<Own', 'FUN_00401010', RANGES, owned=('B',)))
        # No preceding F in the owner's unit: unresolved, not another unit's F.
        syms['Own'] = [('0001', 22)]
        syms['F'] = [('0001', 1), ('0001', 25)]
        self.assertIsNone(match.locate_alias(syms, 'F<Own', 'FUN_00401010', RANGES))

    def test_renamed_class(self):
        syms = {'U.F': [('0001', 1), ('0001', 21)]}
        sigs = sigs_for('T.F')
        for aliases in ({}, {'B.T.F': 'U.F'}):
            pairs = match.select_pairs(syms, sigs, ['T=U'], [], aliases, RANGES)
            self.assertEqual([('U.F', 'A.T.F', ('0001', 1)), ('U.F', 'B.T.F', ('0001', 21))],
                             sorted(pairs, key=lambda p: p[1]))

    def test_missing_unit_is_not_another_units_copy(self):
        syms = syms_for('F')
        sigs = dict(sigs_for('F'), **{'C.F': (0x401020, 6)})
        self.assertIsNone(match.locate_alias(syms, 'F', 'C.F', RANGES))
        pairs = match.select_pairs(syms, sigs, [], ['C'], {}, RANGES)
        self.assertEqual([('F', 'C.F', None)], pairs)
        self.assertEqual('not_in_unit', pairs[0].reason)

    def test_two_keys_at_one_address(self):
        syms = dict(syms_for('F'), Own=[('0001', 30)])
        sigs = {'FUN_00401010': (0x401010, 6)}
        aliases = {'FUN_00401010': 'F<Own', '00401010:6': 'F<Own'}
        match.apply_alias_sizes(sigs, aliases)
        pairs = match.select_pairs(syms, sigs, [], [], aliases, RANGES)
        self.assertEqual([('F<Own', 'FUN_00401010', ('0001', 21))], pairs)
        # The same key at two occurrences is two claims and a conflict.
        entries = [('x.json', 'FUN_00401010', 'F<Own'), ('y.json', '00401010:6', 'F')]
        pairs = match.select_pairs(syms, sigs, [], [], {'00401010:6': 'F'}, RANGES, owned=('A',))
        self.assertEqual([('F', '00401010:6', ('0001', 1))], pairs)
        conflicts = match.alias_conflicts(entries, sigs, syms, RANGES)
        self.assertEqual([0x401010], [c['address'] for c in conflicts])

    def test_one_identity_at_two_bodies_is_a_conflict(self):
        syms, sigs = syms_for('T.F'), sigs_for('T.F')
        named = [('B.T.F', 'T.F', ('0001', 21))]
        sibling = [('P.json', 'B.T.F', 'T.F')]
        self.assertEqual([], match.alias_conflicts([], sigs, syms, RANGES, named, sibling))
        wrong = [('B.T.F', 'T.F', ('0001', 1))]
        self.assertEqual([0x401010], [c['address'] for c in match.alias_conflicts([], sigs, syms, RANGES, wrong, sibling)])

    def test_sibling_claims_and_known_pairs_use_the_placement(self):
        syms, sigs = syms_for('F'), sigs_for('F')
        registry = ownership.build_registry((), sigs, syms, RANGES, (), [('P.json', 'B.F', 'F')])
        self.assertEqual([21], [row.compiled for row in registry.rows])
        inp = NS(text=0x501000, conflicted=(), claims=None, sigs=sigs, syms=syms, ranges=RANGES,
                 sibling_signatures=[('P', 'B.F', 'F', None), ('Q', 'A.F', 'F', None)])
        self.assertEqual({(0x401010, 0x501015), (0x401000, 0x501001)}, ownership.known_pairs(inp))

    def test_a_required_unit_missing_from_the_map(self):
        ranges = [('0001', 0, 20, 'A')]
        syms = {'T.F': [('0001', 1)]}
        self.assertEqual((None, 'not_in_unit'), ownership.place_alias(syms, ranges, 'B.T.F', 'T.F'))
        self.assertEqual([('T.F', 'B.T.F', None)],
                         match.select_pairs(syms, {'B.T.F': (0x401000, 6)}, [], [], {'B.T.F': 'T.F'}, ranges))
        self.assertEqual((('0001', 1), None), ownership.place_alias(syms, ranges, 'A.T.F', 'T.F'))

    def test_one_eligible_owner(self):
        ranges = [('0001', 0, 20, 'A')]
        syms = {'T.F': [('0001', 1)], 'Own': [('0001', 8), ('0001', 10)]}
        # Two owners in A, both after the one T.F: which one is meant is unknown.
        self.assertEqual((None, 'ambiguous_owner'), ownership.place_alias(syms, ranges, '00401000:6', 'T.F<Own'))
        syms['Own'] = [('0001', 8)]
        self.assertEqual((('0001', 1), None), ownership.place_alias(syms, ranges, '00401000:6', 'T.F<Own'))

    def test_distinct_routines_at_one_occurrence_both_stay(self):
        ranges = [('0001', 0, 20, 'A')]
        syms = {'F': [('0001', 1)], 'G': [('0001', 1)]}
        sigs = {'A.F': (0x401000, 6), '00401000:6': (0x401000, 6)}
        pairs = match.select_pairs(syms, sigs, [], ['A'], {'00401000:6': 'G'}, ranges)
        self.assertEqual([('F', 'A.F', ('0001', 1)), ('G', '00401000:6', ('0001', 1))], pairs)
        entries = [('x.json', '00401000:6', 'G')]
        conflicts = match.alias_conflicts(entries, sigs, syms, ranges, match.signature_pairs(pairs, entries, syms, ranges))
        self.assertEqual([0x401000], [c['address'] for c in conflicts])
        # The same routine under two keys is one measurement.
        self.assertEqual([('F', 'A.F', ('0001', 1))],
                         match.select_pairs(syms, sigs, [], ['A'], {'00401000:6': 'F'}, ranges))

    def test_sibling_alias_suppresses_only_its_own_routine(self):
        import modules
        ranges = [('0001', 0, 20, 'A')]
        syms = {'F': [('0001', 1)], 'G': [('0001', 1)]}
        sigs = {'A.F': (0x401000, 6), '00401000:6': (0x401000, 6)}

        def claims(value):
            with mock.patch.object(modules, 'GROUPS', [{'binary': 'x.dpl', 'name': 'S'}]), \
                    mock.patch.object(ownership, '_group_known', lambda name: True), \
                    mock.patch.object(ownership, 'owned_units_of', lambda name: frozenset()), \
                    mock.patch.object(ownership, '_alias_map', lambda name: [('s.json', [('00401000:6', value)])]), \
                    mock.patch.object(ownership, 'group_owns_signature', lambda name, key: key == 'A.F'), \
                    mock.patch.object(ownership, 'signature_map_name', lambda name, key: 'F'):
                return ownership.sibling_signature_claims(syms, sigs, ranges, 'x.dpl', 'Main')
        self.assertEqual([('S', 'A.F', 'F', ('0001', 1))], claims('G'))
        self.assertEqual([], claims('F'))

    def test_one_routine_under_a_class_key_and_a_sized_alias(self):
        # identity_of spells T.F under its own key and under 00401000:6
        # differently; the same map symbol at the same occurrence is still
        # one routine, on this group's side and for a sibling's claims.
        import modules
        syms = {'T.F': [('0001', 0)]}
        sigs = {'T.F': (0x401000, 6)}
        aliases = {'00401000:6': 'T.F'}
        match.apply_alias_sizes(sigs, aliases)
        self.assertEqual([('T.F', 'T.F', ('0001', 0))], match.select_pairs(syms, sigs, ['T'], [], aliases, None))
        # A different routine at that occurrence is still kept.
        other = dict(syms, G=[('0001', 0)])
        self.assertEqual(2, len(match.select_pairs(other, sigs, ['T'], [], {'00401000:6': 'G'}, None)))

        def claims(value):
            with mock.patch.object(modules, 'GROUPS', [{'binary': 'x.dpl', 'name': 'S'}]), \
                    mock.patch.object(ownership, '_group_known', lambda name: True), \
                    mock.patch.object(ownership, 'owned_units_of', lambda name: frozenset()), \
                    mock.patch.object(ownership, '_alias_map', lambda name: [('s.json', [('00401000:6', value)])]), \
                    mock.patch.object(ownership, 'group_owns_signature', lambda name, key: key == 'T.F'), \
                    mock.patch.object(ownership, 'signature_map_name', lambda name, key: 'T.F'):
                return ownership.sibling_signature_claims(other, sigs, None, 'x.dpl', 'Main')
        self.assertEqual([], claims('T.F'))
        self.assertEqual(1, len(claims('G')))


class Fixture:
    """A host map, signatures and images for one #13 variant, run through the CLIs."""

    def __init__(self, value, aliases, reverse=False, mutate=None):
        self.dir = Path(tempfile.mkdtemp(prefix='placement'))
        offsets = [1, 21][::-1] if reverse else [1, 21]
        lines = [' Start         Length     Name                   Class',
                 ' 0001:00000000 00000100H CODE                   CODE', '',
                 'Detailed map of segments', '',
                 ' 0001:00000000 00000014 C=CODE     S=CODE     G=(none)   M=A        ACBP=A9',
                 ' 0001:00000014 00000014 C=CODE     S=CODE     G=(none)   M=B        ACBP=A9', '',
                 '  Address         Publics by Value', '']
        lines += [' 0001:%08X       %s' % (off, value) for off in offsets]
        lines += [' 0001:00000028       End']
        self.map = self.dir / 'host.map'
        self.map.write_text('\n'.join(lines) + '\n', encoding='latin1')
        self.sigs = self.dir / 'sigs.json'
        self.sigs.write_text(json.dumps([{'name': k, 'addr': '%x' % a, 'size': n}
                                         for k, (a, n) in sigs_for(value).items()]), encoding='utf-8')
        self.alias = None
        if aliases:
            self.alias = self.dir / 'aliases.json'
            self.alias.write_text(json.dumps(aliases), encoding='utf-8')
        compiled = bytearray(40)
        for unit, off in (('A', 1), ('B', 21)):
            body = bytearray(BODY[unit])
            if mutate == unit:
                body[1] ^= 0x10
            compiled[off:off + 6] = body
        original = bytearray(0x20)
        original[0:6], original[0x10:0x16] = BODY['A'], BODY['B']
        self.images = {'host.exe': Image(bytes(compiled)), 'fixture.dpl': Image(bytes(original))}
        for image in self.images.values():
            image.relocations = ()

    def argv(self, value):
        argv = ['--quiet']
        if self.alias:
            argv += ['--alias', str(self.alias)]
        if value == 'F':
            argv += ['--units', 'A,B']
        argv += [str(self.dir / 'host.exe'), str(self.map), str(self.dir / 'fixture.dpl'), str(self.sigs)]
        return argv + (['T'] if value == 'T.F' else [])

    @contextlib.contextmanager
    def images_patched(self):
        with mock.patch.object(match, 'Image', lambda path: self.images[Path(path).name]):
            yield

    def match_output(self, value):
        out = io.StringIO()
        with self.images_patched(), mock.patch.object(sys, 'argv', ['match.py'] + self.argv(value)), \
                contextlib.redirect_stdout(out):
            match.main()
        return out.getvalue()

    def inputs(self, value):
        with self.images_patched():
            return addrcheck.Inputs(self.argv(value))

    def close(self):
        shutil.rmtree(self.dir, True)


def parse(text):
    mnemonic, register, value = text.split()
    return mnemonic, register, int(value, 0)


class CommandLineTests(unittest.TestCase):
    def run_variant(self, value, aliases, reverse, mutate):
        fixture = Fixture(value, aliases, reverse, mutate)
        self.addCleanup(fixture.close)
        text = fixture.match_output(value)
        inp = fixture.inputs(value)
        functions = sorted((f.original_name, hex(f.ova), hex(f.nva)) for f in inp.functions)
        with fixture.images_patched(), mock.patch('callcheck.owned_copy_units', return_value=None):
            callcheck.complete_inputs(inp, [str(fixture.alias)] if fixture.alias else [])
        calls = sorted((hex(f.ova), hex(f.nva)) for f in inp.functions)
        return text, functions, calls

    def test_each_body_is_compared_with_its_own_original(self):
        for value in ('F', 'T.F'):
            for aliases in ({}, {'B.' + value: value}):
                for reverse in (False, True):
                    for mutate in (None, 'A', 'B'):
                        with self.subTest(value=value, alias=bool(aliases), reverse=reverse, mutate=mutate):
                            text, functions, calls = self.run_variant(value, aliases, reverse, mutate)
                            matched = 1 if mutate else 2
                            self.assertIn('%d of 2 functions match' % matched, text)
                            self.assertEqual([('A.' + value, '0x401000', '0x401001'),
                                              ('B.' + value, '0x401010', '0x401015')], functions)
                            self.assertEqual([('0x401000', '0x401001'), ('0x401010', '0x401015')], calls)
                            differing = [line.split()[0] for line in text.splitlines() if ' differs' in line]
                            self.assertEqual([value] if mutate else [], differing)
                            if mutate:
                                # Exactly the mutated body, against its own original.
                                context = text.split(' differs', 1)[1].splitlines()[1]
                                old, new = context.split('old:')[1].split('new:')
                                value_old = BODY[mutate][1]
                                self.assertEqual(('mov', 'eax,', value_old), parse(old))
                                self.assertEqual(('mov', 'eax,', value_old ^ 0x10), parse(new))


if __name__ == '__main__':
    unittest.main()
