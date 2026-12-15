"""Call identities must be checked even when the surrounding code differs."""
import json
import unittest
from unittest.mock import patch
from types import SimpleNamespace as NS

import addrcheck
import callcheck
import match
from .support import Image, p32


class Names:
    def __init__(self, old, new):
        self.symbols = old, new

    def get(self, side, target):
        return self.symbols[side].get(target, set())

    def destination(self, side, image, target):
        return target


class CallCheckTests(unittest.TestCase):
    def audit(self, a, b, old_names=None, new_names=None):
        inp = NS(old=Image(a), new=Image(b), sigs={'test': (0x401000, len(a)), 'next': (0x401000 + len(a), 1)},
                 syms={}, text=0x401000, functions=[addrcheck.Function('test', 'test', 0x401000, len(a), 0x401000, len(b))],
                 original_path=callcheck.Path('fixture.exe'))
        return callcheck.audit(inp, Names(old_names or {}, new_names or {}))

    def direct(self, target, pc=0x401000):
        return b'\xe8' + p32(target - pc - 5)

    def test_wrong_direct_call_in_nonmatching_function(self):
        a = b'\x53' + self.direct(0x402000, 0x401001) + b'\x5b\xc3'
        b = b'\x56' + self.direct(0x402100, 0x401001) + b'\x5e\xc3'
        result = self.audit(a, b, {0x402000: {'Video.SetSceneSize'}}, {0x402100: {'Video.ChangeResolution'}})
        self.assertIn('changed_call_target', [r['classification'] for r in result['findings']])

    def test_relocated_named_direct_call(self):
        a, b = self.direct(0x402000) + b'\xc3', self.direct(0x402100) + b'\xc3'
        self.assertEqual([], self.audit(a, b, {0x402000: {'Unit.Work'}}, {0x402100: {'unit.work'}})['findings'])

    def test_changed_vmt_slot(self):
        a, b = bytes.fromhex('8b10ff5220c3'), bytes.fromhex('8b10ff5224c3')
        self.assertIn('changed_call_target', [r['classification'] for r in self.audit(a, b)['findings']])

    def test_register_choice_does_not_change_slot(self):
        a, b = bytes.fromhex('8b10ff5220c3'), bytes.fromhex('8b08ff5120c3')
        self.assertEqual([], self.audit(a, b)['findings'])

    def test_dynamic_index_is_not_hidden_by_same_helper(self):
        a = bytes.fromhex('66bbffff') + self.direct(0x402000, 0x401004) + b'\xc3'
        b = bytes.fromhex('66bbfeff') + self.direct(0x402000, 0x401004) + b'\xc3'
        names = {0x402000: {'System.@CallDynaInst'}}
        result = self.audit(a, b, names, names)
        self.assertIn('changed_call_target', [r['classification'] for r in result['findings']])

    def test_unknown_direct_calls_fail_closed(self):
        a = self.direct(0x402000) + b'\xc3'
        self.assertIn('unresolved_call', [r['classification'] for r in self.audit(a, a)['findings']])

    def test_opaque_register_calls_fail_closed(self):
        result = self.audit(bytes.fromhex('ffd0c3'), bytes.fromhex('ffd1c3'))
        self.assertIn('unresolved_call', [r['classification'] for r in result['findings']])

    def test_reordered_calls_remain_unsettled(self):
        def call(name, pc):
            return callcheck.Call(pc, 'direct', pc, names=(name,))
        a = [call('A', 1), call('B', 2)]
        b = [call('B', 3), call('A', 4)]
        findings = callcheck.compare_calls(a, b, set())
        self.assertTrue(findings)
        self.assertEqual({'call_sequence_difference'}, {r['classification'] for r in findings})

    def test_data_after_return_is_not_a_call(self):
        a = b'\xc3' + self.direct(0x402000, 0x401001)
        self.assertEqual(0, self.audit(a, a)['counts']['calls'])

    def test_unknown_dynamic_selector_is_unsettled(self):
        a = self.direct(0x402000) + b'\xc3'
        names = {0x402000: {'System.@CallDynaInst'}}
        self.assertIn('unresolved_call', [r['classification'] for r in self.audit(a, a, names, names)['findings']])

    def test_changed_target_survives_another_call_order_edit(self):
        a = [callcheck.Call(1, 'direct', 10, names=('A',)), callcheck.Call(2, 'direct', 20, names=('Expected',))]
        b = [callcheck.Call(3, 'direct', 30, names=('Extra',)), callcheck.Call(4, 'direct', 40, names=('Wrong',))]
        result = callcheck.compare_calls(a, b, set(), [(2, 4)])
        self.assertTrue(any(r['classification'] == 'changed_call_target' and r['original']['pc'] == '0x2' for r in result))

    def test_conflicting_names_override_an_address_binding(self):
        a = callcheck.Call(1, 'direct', 10, names=('Expected',))
        b = callcheck.Call(2, 'direct', 20, names=('Wrong',))
        self.assertFalse(callcheck.equivalent(a, b, {(10, 20)}))

    def test_target_bound_elsewhere_is_a_changed_target_without_names(self):
        # TCMapActivateMap: the original calls an unnamed FUN_00457584, ours a
        # routine the aliases bind to 004579A8.
        a = [callcheck.Call(1, 'direct', 0x457584)]
        b = [callcheck.Call(2, 'direct', 0x501000, names=('AoW.TTBWindow.TCCurPUpdate',))]
        result = callcheck.compare_calls(a, b, {(0x4579a8, 0x501000)}, [(1, 2)])
        self.assertIn('changed_call_target', [r['classification'] for r in result])

    def test_original_bound_to_another_routine_is_a_changed_target(self):
        a = [callcheck.Call(1, 'direct', 0x4579a8)]
        b = [callcheck.Call(2, 'direct', 0x502000)]
        result = callcheck.compare_calls(a, b, {(0x4579a8, 0x501000)}, [(1, 2)])
        self.assertIn('changed_call_target', [r['classification'] for r in result])

    def test_binding_overrides_shared_names(self):
        a = callcheck.Call(1, 'direct', 10, names=('Unit.Work',))
        b = callcheck.Call(2, 'direct', 30, names=('Unit.Work',))
        result = callcheck.compare_calls([a], [b], callcheck.Bindings({(10, 20)}, {(11, 30)}), [(1, 2)])
        self.assertIn('changed_call_target', [r['classification'] for r in result])

    def test_one_address_two_alias_routines_is_a_conflict(self):
        entries = [('E2.json', 'FUN_00455dfc', 'TMainForm.PlayInterfaceSound'),
                   ('E3.json', '00455dfc:61', 'TGeneral.PlayButtonSound')]
        syms = {'TMainForm.PlayInterfaceSound': [('0001', 0)], 'TGeneral.PlayButtonSound': [('0001', 16)]}
        conflicts = match.alias_conflicts(entries, {'FUN_00455dfc': (0x455dfc, 61)}, syms, None)
        self.assertEqual([0x455dfc], [c['address'] for c in conflicts])
        same = [('E2.json', 'FUN_00455dfc', 'Sound'), ('E3.json', '00455dfc:61', 'Sound')]
        self.assertEqual([], match.alias_conflicts(same, {}, {'Sound': [('0001', 0)]}, None))

    def test_call_to_a_conflicting_claimant_is_reported(self):
        a = [callcheck.Call(1, 'direct', 0x455dfc)]
        b = [callcheck.Call(2, 'direct', 0x501010, names=('AoWWinMan.TGeneral.PlayButtonSound',))]
        bindings = callcheck.Bindings(set(), contested={0x455dfc: {0x501000, 0x501010}})
        result = callcheck.compare_calls(a, b, bindings, [(1, 2)])
        self.assertEqual(['alias_conflict_call'], [r['classification'] for r in result])

    def test_conflicting_aliases_do_not_pair_calls(self):
        inp = NS(syms={'PlayA': [('0001', 0)], 'PlayB': [('0001', 16)], 'End': [('0001', 32)]},
                 aliases={}, sigs={'FUN_00455dfc': (0x455dfc, 8)}, functions=[], text=0x501000)
        layout = NS(owner=lambda seg, off: 'Unit')
        files = {'E2.json': {'FUN_00455dfc': 'PlayA'}, 'E3.json': {'00455dfc:8': 'PlayB'}}
        with patch('callcheck.addrcheck.MapLayout', return_value=layout), \
                patch('callcheck.Path', side_effect=lambda p: NS(read_text=lambda encoding: json.dumps(files[p]))):
            callcheck.complete_inputs(inp, list(files))
        self.assertEqual({0x455dfc}, inp.conflicted)

    def test_absolute_indexed_table_is_not_a_vmt_slot(self):
        a = callcheck.Call(1, 'indirect_table', 0x402000, (4, True), ('Unit.Dispatch',))
        b = callcheck.Call(2, 'indirect_table', 0x403000, (4, True), ('Unit.Dispatch',))
        self.assertTrue(callcheck.equivalent(a, b, set()))

    def test_all_retains_duplicate_implementations(self):
        inp = NS(syms={'StartGame': [('0001', 0), ('0001', 16)], 'End': [('0001', 32)]},
                 aliases={'FUN_00401000': 'StartGame'}, sigs={'FUN_00401000': (0x401000, 8)},
                 functions=[], text=0x501000)
        layout = NS(owner=lambda seg, off: 'First' if off == 0 else 'Second')
        with patch('callcheck.addrcheck.MapLayout', return_value=layout):
            callcheck.complete_inputs(inp)
        self.assertEqual({0x501000, 0x501010}, {f.nva for f in inp.functions})

    def test_owned_startgame_keeps_the_other_units_copy(self):
        inp = NS(syms={'StartGame': [('0001', 0), ('0001', 16)], 'AoWWinMan': [('0001', 32)],
                       'End': [('0001', 48)]},
                 aliases={'FUN_00454d2c': 'StartGame<AoWWinMan'},
                 sigs={'FUN_00454d2c': (0x454d2c, 8)}, functions=[], text=0x501000)
        layout = NS(owner=lambda seg, off: 'E2GameFlow' if off == 0 else 'AoWWinMan')
        with patch('callcheck.addrcheck.MapLayout', return_value=layout):
            callcheck.complete_inputs(inp)
        self.assertEqual({0x501000, 0x501010}, {f.nva for f in inp.functions})

    def test_finalization_alias_does_not_claim_every_unit(self):
        inp = NS(syms={'Finalization': [('0001', 0), ('0001', 16)], 'City': [('0001', 32)],
                       'End': [('0001', 48)]},
                 aliases={'City.Finalization': 'Finalization<City'},
                 sigs={'City.Finalization': (0x557af224, 8)}, functions=[], text=0x501000)
        layout = NS(owner=lambda seg, off: 'System' if off == 0 else 'City')
        with patch('callcheck.addrcheck.MapLayout', return_value=layout):
            callcheck.complete_inputs(inp)
        self.assertEqual({0x501010}, {f.nva for f in inp.functions})

    def test_unit_qualified_alias_does_not_claim_another_units_homonym(self):
        # AoWE.Format must not be audited as SysUtils.Format.
        inp = NS(syms={'Format': [('0001', 0), ('0001', 16)], 'FmtTurnsStr': [('0001', 24)],
                       'End': [('0001', 48)]},
                 aliases={'AoWE.Format': 'Format<FmtTurnsStr'},
                 sigs={'AoWE.Format': (0x5575a4b0, 8)}, functions=[], text=0x501000,
                 ranges=[('0001', 0, 16, 'SysUtils'), ('0001', 16, 64, 'AoWE')])
        layout = NS(owner=lambda seg, off: 'SysUtils' if off < 16 else 'AoWE')
        with patch('callcheck.addrcheck.MapLayout', return_value=layout):
            callcheck.complete_inputs(inp)
        self.assertEqual({0x501010}, {f.nva for f in inp.functions})

    def test_returnaddr_alias_does_not_claim_a_linked_unit(self):
        inp = NS(syms={'ReturnAddr': [('0001', 0), ('0001', 16), ('0001', 32)],
                       'TXYLList.Error': [('0001', 40)], 'End': [('0001', 64)]},
                 aliases={'FUN_55605570': 'ReturnAddr<TXYLList.Error'},
                 sigs={'FUN_55605570': (0x55605570, 8)}, functions=[], text=0x501000,
                 ranges=[('0001', 0, 16, 'Engine'), ('0001', 16, 32, 'ImageLib'),
                         ('0001', 32, 80, 'HSEngine')],
                 original_path=callcheck.Path('HSEPack.dpl'), units=['HSEngine', 'HSLib'])
        layout = NS(owner=lambda seg, off: {0: 'Engine', 16: 'ImageLib'}.get(off, 'HSEngine'))
        with patch('callcheck.addrcheck.MapLayout', return_value=layout):
            callcheck.complete_inputs(inp)
        self.assertEqual({0x501020}, {f.nva for f in inp.functions})

    def test_program_keeps_startgame_copies_in_its_own_units(self):
        inp = NS(syms={'StartGame': [('0001', 0), ('0001', 16)], 'AoWWinMan': [('0001', 32)],
                       'End': [('0001', 48)]},
                 aliases={'FUN_00454d2c': 'StartGame<AoWWinMan'},
                 sigs={'FUN_00454d2c': (0x454d2c, 8)}, functions=[], text=0x501000,
                 ranges=[('0001', 0, 16, 'E2GameFlow'), ('0001', 16, 64, 'AoWWinMan')],
                 original_path=callcheck.Path('AoW.exe'), units=['TGeneral'])
        layout = NS(owner=lambda seg, off: 'E2GameFlow' if off == 0 else 'AoWWinMan')
        with patch('callcheck.addrcheck.MapLayout', return_value=layout):
            callcheck.complete_inputs(inp)
        self.assertEqual({0x501000, 0x501010}, {f.nva for f in inp.functions})

    def test_whole_module_keeps_unaliased_fun_and_entry(self):
        inp = addrcheck.Inputs.__new__(addrcheck.Inputs)
        inp.scoped = True
        inp.whole_module = True
        inp.aliases = {}
        inp.unit_fold = {'tgeneral'}
        inp.class_fold = {'tgeneral'}
        self.assertTrue(inp.in_scope('FUN_00401000'))
        self.assertTrue(inp.in_scope('entry'))
        self.assertFalse(inp.in_scope('E2GameFlow.Finalization'))
        inp.whole_module = False
        self.assertFalse(inp.in_scope('FUN_55504c9c'))
        self.assertFalse(inp.in_scope('entry'))
        inp.aliases = {'FUN_55504c9c': 'inflate'}
        self.assertTrue(inp.in_scope('FUN_55504c9c'))

    def test_owned_method_does_not_claim_another_units_method(self):
        inp = NS(syms={'TRegistrator.MapLoaded': [('0001', 0), ('0001', 16)], 'City': [('0001', 32)],
                       'End': [('0001', 48)]},
                 aliases={'557af154:42': 'TRegistrator.MapLoaded<City'},
                 sigs={}, functions=[], text=0x501000)
        layout = NS(owner=lambda seg, off: 'IndependentAG' if off == 0 else 'City')
        with patch('callcheck.addrcheck.MapLayout', return_value=layout):
            callcheck.complete_inputs(inp)
        self.assertEqual({0x501010}, {f.nva for f in inp.functions})

    def test_sequence_anchor_overrides_incidental_instruction_alignment(self):
        a = [callcheck.Call(1, 'direct', 10, names=('Init',)), callcheck.Call(2, 'direct', 20, names=('Work',))]
        b = [callcheck.Call(3, 'direct', 30, names=('Init',)), callcheck.Call(4, 'direct', 40, names=('Extra',)),
             callcheck.Call(5, 'direct', 50, names=('Work',))]
        result = callcheck.compare_calls(a, b, set(), [(1, 4)])
        self.assertEqual(['call_sequence_difference'], [r['classification'] for r in result])

    def test_partial_register_write_invalidates_loaded_selector(self):
        a = bytes.fromhex('8b402066b80100ffd0c3')
        result = self.audit(a, a)
        self.assertIn('unresolved_call', [r['classification'] for r in result['findings']])

    def test_register_loaded_absolute_table_uses_symbol_identity(self):
        a = bytes.fromhex('8b0485') + p32(0x402000) + bytes.fromhex('ffd0c3')
        b = bytes.fromhex('8b0485') + p32(0x402100) + bytes.fromhex('ffd0c3')
        names_a, names_b = {0x402000: {'Unit.Table'}}, {0x402100: {'Unit.Table'}}
        findings = self.audit(a, b, names_a, names_b)['findings']
        self.assertNotIn('changed_call_target', [r['classification'] for r in findings])
        self.assertIn('unresolved_call', [r['classification'] for r in findings])

    def test_spilled_callback_offsets_are_not_vmt_slots(self):
        a, b = bytes.fromhex('ff55f8c3'), bytes.fromhex('ff55f4c3')
        result = self.audit(a, b)
        classes = {r['classification'] for r in result['findings']}
        self.assertIn('unresolved_call', classes)
        self.assertNotIn('changed_call_target', classes)

    def test_adjusted_vmt_base_is_not_verified_by_zero_displacement(self):
        a, b = bytes.fromhex('8b0183c020ff10c3'), bytes.fromhex('8b0183c024ff10c3')
        self.assertIn('unresolved_call', [r['classification'] for r in self.audit(a, b)['findings']])

    def test_runtime_indexed_slot_is_unsettled(self):
        a, b = bytes.fromhex('b920000000ff1408c3'), bytes.fromhex('b924000000ff1408c3')
        self.assertIn('unresolved_call', [r['classification'] for r in self.audit(a, b)['findings']])


if __name__ == '__main__':
    unittest.main()
