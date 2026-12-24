"""Call identities must be checked even when the surrounding code differs."""
import unittest
from unittest.mock import patch
from types import SimpleNamespace as NS

import addrcheck
import callcheck
import match
import modules
import ownership
from .support import Image, p32


class Names:
    def __init__(self, old, new):
        self.symbols = old, new

    def get(self, side, target):
        return self.symbols[side].get(target, set())

    def destination(self, side, image, target):
        return target

    def supplier(self, side, target):
        return None


class CallCheckTests(unittest.TestCase):
    def audit(self, a, b, old_names=None, new_names=None, relocs=((), ())):
        # Named callees are known starts: signatures on the original, CODE symbols on the compiled side.
        # Both images state their relocations (none by default).
        sigs = {'test': (0x401000, len(a)), 'next': (0x401000 + len(a), 1)}
        sigs.update(('callee%d' % k, (address, 1)) for k, address in enumerate(old_names or {}))
        syms = {'callee%d' % k: [('0001', address - 0x401000)] for k, address in enumerate(new_names or {})}
        inp = NS(old=Image(a, relocs=relocs[0]), new=Image(b, relocs=relocs[1]), sigs=sigs,
                 syms=syms, text=0x401000, functions=[addrcheck.Function('test', 'test', 0x401000, len(a), 0x401000, len(b))],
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

    def test_a_selector_must_be_a_literal_field(self):
        # MOV EBX, imm32; CALL @CallDynaInst: a relocation on the immediate
        # moves the selector with the load address.
        a = b'\xbb' + p32(0x400010) + self.direct(0x402000, 0x401005) + b'\xc3'
        names = {0x402000: {'System.@CallDynaInst'}}
        classes = lambda relocs: [r['classification'] for r in self.audit(a, a, names, names, relocs)['findings']]
        self.assertEqual([], classes(((), ())))
        for relocs in (((), (0x1001,)), ((0x1001,), (0x1001,)), ((), None), (None, None)):
            self.assertIn('unresolved_call', classes(relocs), relocs)

    def test_a_vmt_displacement_must_be_a_literal_field(self):
        # MOV EDX,[EAX]; CALL [EDX+disp32] with a relocation on the displacement.
        a = bytes.fromhex('8b10ff92') + p32(0x400010) + b'\xc3'
        classes = lambda relocs: [r['classification'] for r in self.audit(a, a, relocs=relocs)['findings']]
        self.assertEqual([], classes(((), ())))
        for relocs in (((), (0x1004,)), ((0x1004,), (0x1004,)), ((), None)):
            self.assertIn('unresolved_call', classes(relocs), relocs)
        # The same through a register loaded from the slot.
        b = bytes.fromhex('8b108b92') + p32(0x400010) + bytes.fromhex('ffd2c3')
        self.assertIn('unresolved_call', [r['classification'] for r in
                                          self.audit(b, b, relocs=((), (0x1004,)))['findings']])
        self.assertEqual([], self.audit(b, b)['findings'])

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
        # Both keys name one routine. That is still one address claimed twice.
        same = [('E2.json', 'FUN_00455dfc', 'Sound'), ('E3.json', '00455dfc:61', 'Sound')]
        same_conflicts = match.alias_conflicts(
            same, {'FUN_00455dfc': (0x455dfc, 61)}, {'Sound': [('0001', 0)]}, None)
        self.assertEqual([0x455dfc], [c['address'] for c in same_conflicts])
        # The signature of that same routine is the measurement, not a second claim.
        self.assertEqual([], match.alias_conflicts(
            [('E2.json', 'FUN_00455dfc', 'Sound')], {'FUN_00455dfc': (0x455dfc, 61)},
            {'Sound': [('0001', 0)]}, None, [('FUN_00455dfc', 'Sound', ('0001', 0))]))
        # Reading the same alias entry twice is still one claim.
        repeated = [('E2.json', 'FUN_00455dfc', 'Sound'), ('E2.json', 'FUN_00455dfc', 'Sound')]
        self.assertEqual([], match.alias_conflicts(
            repeated, {'FUN_00455dfc': (0x455dfc, 61)}, {'Sound': [('0001', 0)]}, None))

    def test_call_to_a_conflicting_claimant_is_reported(self):
        a = [callcheck.Call(1, 'direct', 0x455dfc)]
        b = [callcheck.Call(2, 'direct', 0x501010, names=('AoWWinMan.TGeneral.PlayButtonSound',))]
        bindings = callcheck.Bindings(set(), contested={0x455dfc: {0x501000, 0x501010}})
        result = callcheck.compare_calls(a, b, bindings, [(1, 2)])
        self.assertEqual(['alias_conflict_call'], [r['classification'] for r in result])

    def imported(self, codes, imports):
        """The audit of `code; CALL [cell]; RET` on both sides, where the cell is each side's own import."""
        images = []
        for code, (dll, name) in zip(codes, imports):
            image = Image(code, relocs=(0x1000 + code.index(bytes.fromhex('00204000')),))
            image.pe.DIRECTORY_ENTRY_IMPORT = [NS(dll=dll, imports=[NS(name=name, ordinal=None, address=0x402000)])]
            images.append(image)
        size = len(codes[0])
        inp = NS(old=images[0], new=images[1], sigs={'test': (0x401000, size), 'next': (0x401000 + size, 1)}, syms={},
                 text=0x401000, functions=[addrcheck.Function('test', 'test', 0x401000, size, 0x401000, size)],
                 original_path=callcheck.Path('fixture.exe'), map_path=callcheck.Path('fixture.map'), show=None)
        with patch('addrcheck.MapLayout', return_value=NS(address=lambda *a: None, owner=lambda *a: None,
                                                          owner_at=lambda a: None)):
            names = addrcheck.Names(inp)
        findings = addrcheck.findings(addrcheck.collect(inp, names), names)
        return callcheck.audit(inp, names)['findings'], findings

    def test_equal_names_from_another_dll(self):
        call = bytes.fromhex('ff1500204000c3')
        name = b'Unit.Work@12345678'
        for other, count in (((b'A.dpl', name), 0), ((b'a.DPL', name), 0), ((b'B.dpl', name), 1),
                             ((b'A.dpl', b'Unit.Work@87654321'), 1)):
            with self.subTest(other=other):
                calls, addresses = self.imported((call, call), ((b'A.dpl', name), other))
                self.assertEqual(['changed_call_target'] * count, [f['classification'] for f in calls])
                self.assertEqual(['name-conflict'] * count, [f.kind for f in addresses])
                if count:
                    self.assertIn('imports=a.dpl!Unit.Work@12345678/', addresses[0].detail)

    def test_dynamic_selector_through_an_import(self):
        helper = b'vcl30.dpl', b'System.@CallDynaInst@12345678'
        forms = {'cell': 'ff1500204000', 'register': 'a100204000ffd0', 'thunk': None}
        for form, tail in forms.items():
            if tail is None:        # MOV BX, n; CALL thunk; RET; thunk: JMP [cell]
                tail = 'e801000000c3ff2500204000'
            for prefixes, expected in ((('66bbffff', '66bbffff'), []), (('66bbffff', '66bbfeff'), ['changed_call_target']),
                                       (('6689c390', '6689c390'), ['unresolved_call_pair'])):
                with self.subTest(form=form, prefixes=prefixes):
                    codes = [bytes.fromhex(p + tail + ('' if form == 'thunk' else 'c3')) for p in prefixes]
                    calls, _ = self.imported(codes, (helper, helper))
                    self.assertEqual(expected, [f['classification'] for f in calls][:1])

    def test_conflicting_aliases_do_not_pair_calls(self):
        inp = NS(syms={'PlayA': [('0001', 0)], 'PlayB': [('0001', 16)], 'End': [('0001', 32)]},
                 aliases={}, sigs={'FUN_00455dfc': (0x455dfc, 8)}, functions=[], text=0x501000)
        layout = NS(owner=lambda seg, off: 'Unit')
        files = {'E2.json': {'FUN_00455dfc': 'PlayA'}, 'E3.json': {'00455dfc:8': 'PlayB'}}
        with patch('callcheck.addrcheck.MapLayout', return_value=layout), \
                patch('modules.load_aliases', side_effect=files.get):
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
        layout = NS(owner=lambda seg, off: 'WMCampaign' if off == 0 else 'AoWWinMan')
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
                 ranges=[('0001', 0, 16, 'WMCampaign'), ('0001', 16, 64, 'AoWWinMan')],
                 original_path=callcheck.Path('AoW.exe'), units=['TGeneral'])
        layout = NS(owner=lambda seg, off: 'WMCampaign' if off == 0 else 'AoWWinMan')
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
        self.assertFalse(inp.in_scope('WMCampaign.Finalization'))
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

    def test_two_alias_keys_for_one_routine_are_one_measurement(self):
        aliases = {'FUN_00455dfc': 'TGeneral.PlayButtonSound', '00455dfc:61': 'TGeneral.PlayButtonSound'}
        sigs = {'FUN_00455dfc': (0x455dfc, 61)}
        match.apply_alias_sizes(sigs, aliases)
        syms = {'TGeneral.PlayButtonSound': [('0001', 0)]}
        pairs = match.select_pairs(syms, sigs, [], [], aliases, None)
        self.assertEqual(1, len([p for p in pairs if p[0] == 'TGeneral.PlayButtonSound']))
        # The sized alias is that method, so the class scan does not add it again.
        same = {'00455dfc:61': 'TGeneral.PlayButtonSound'}
        same_sigs = {'TGeneral.PlayButtonSound': (0x455dfc, 61)}
        match.apply_alias_sizes(same_sigs, same)
        once = match.select_pairs(syms, same_sigs, ['TGeneral'], [], same, None)
        self.assertEqual(1, len(once))

    def test_sized_alias_keeps_a_different_routine_at_that_address(self):
        sigs = {'TMainForm.FormCreate': (0x455000, 80)}
        aliases = {'00455000:64': 'TMainForm.OtherReset'}
        match.apply_alias_sizes(sigs, aliases)
        syms = {'TMainForm.FormCreate': [('0001', 0)], 'TMainForm.OtherReset': [('0001', 0x40)]}
        pairs = match.select_pairs(syms, sigs, ['TMainForm'], [], aliases, None)
        self.assertCountEqual(['TMainForm.FormCreate', 'TMainForm.OtherReset'], [p[0] for p in pairs])
        entries = [('E.json', '00455000:64', 'TMainForm.OtherReset')]
        named = match.signature_pairs(pairs, entries, syms, None)
        self.assertIn('TMainForm.FormCreate', [original for original, _, _ in named])
        self.assertNotIn('00455000:64', [original for original, _, _ in named])
        conflicts = match.alias_conflicts(entries, sigs, syms, None, named)
        self.assertEqual([0x455000], [c['address'] for c in conflicts])

    def test_sibling_groups_count_one_shared_routine(self):
        sigs = {'AlgnmBox.Register': (0x55700000, 10)}
        syms = {'Register': [('0001', 0x100)], 'AlgnmBox': [('0001', 0x200)]}
        ranges = [('0001', 0, 0x1000, 'AlgnmBox')]
        pair = ('Register<AlgnmBox', 'AlgnmBox.Register', None)
        p4 = [('P4.json', 'AlgnmBox.Register', 'Register<AlgnmBox')]
        p6 = [('P6c.json', 'AlgnmBox.Register', 'Register<AlgnmBox')]
        conflicts = match.alias_conflicts(p4, sigs, syms, ranges, siblings=p6)
        self.assertEqual([0x55700000], [c['address'] for c in conflicts])
        self.assertEqual([], match.unique_measurements([pair], sigs, syms, ranges, p6, 'AoWEPACK.dpl', 'P4'))
        self.assertEqual([pair], match.unique_measurements([pair], sigs, syms, ranges, p4, 'AoWEPACK.dpl', 'P6c'))
        # Both interface slices own AoWE. The earlier part is the one measurement.
        work = ('Work', 'AoWE.Work', ('0001', 0x10))
        work_sigs = {'AoWE.Work': (0x55710000, 8)}
        work_syms = {'Work': [('0001', 0x10)]}
        work_ranges = [('0001', 0, 0x100, 'AoWE')]
        self.assertEqual([work], match.unique_measurements(
            [work], work_sigs, work_syms, work_ranges, [('P4.json', 'AoWE.Work', 'Work')],
            'AoWEPACK.dpl', 'P2'))
        self.assertEqual([], match.unique_measurements(
            [work], work_sigs, work_syms, work_ranges, [('P2.json', 'AoWE.Work', 'Work')],
            'AoWEPACK.dpl', 'P4'))
        # A different routine at the sibling's address stays visible here.
        other = ('Other', 'AoWE.Other', ('0001', 0x20))
        self.assertEqual([other], match.unique_measurements(
            [other], {'AoWE.Other': (0x55710000, 8)}, {'Other': [('0001', 0x20)], 'Work': [('0001', 0x10)]},
            work_ranges, [('P2.json', 'AoWE.Work', 'Work')], 'AoWEPACK.dpl', 'P4'))

    def test_sibling_signature_and_alias_are_one_measurement(self):
        # P6c pairs TAlignmentBox.Create by class signature. P4 aliases the
        # same address. One measurement, and the same routine is not a conflict.
        sigs = {'AlgnmBox.TAlignmentBox.Create': (0x557fec2c, 53)}
        syms = {'TAlignmentBox.Create': [('0001', 0x10)], 'AlgnmBox': [('0001', 0)]}
        ranges = [('0001', 0, 0x1000, 'AlgnmBox')]
        aliases = {'557fec2c:53': 'TAlignmentBox.Create'}
        match.apply_alias_sizes(sigs, aliases)
        signature = ('TAlignmentBox.Create', 'AlgnmBox.TAlignmentBox.Create', ('0001', 0x10))
        sibling_signatures = [('P6c', 'AlgnmBox.TAlignmentBox.Create', 'TAlignmentBox.Create', ('0001', 0x10))]
        pairs = match.select_pairs(syms, sigs, [], [], aliases, ranges)
        self.assertEqual([], match.unique_measurements(
            pairs, sigs, syms, ranges, [], 'AoWEPACK.dpl', 'P4', sibling_signatures))
        self.assertEqual([signature], match.unique_measurements(
            [signature], sigs, syms, ranges, [('P4.json', '557fec2c:53', 'TAlignmentBox.Create')],
            'AoWEPACK.dpl', 'P6c', []))
        self.assertEqual([], match.alias_conflicts(
            [('P4.json', '557fec2c:53', 'TAlignmentBox.Create')], sigs, syms, ranges,
            sibling_signatures=sibling_signatures))
        # A different routine at that address stays, and it is a conflict.
        other_aliases = {'557fec2c:53': 'OtherCreate'}
        match.apply_alias_sizes(sigs, other_aliases)
        other_syms = dict(syms, OtherCreate=[('0001', 0x40)])
        other_pairs = match.select_pairs(other_syms, sigs, ['TAlignmentBox'], [], other_aliases, ranges)
        self.assertIn('OtherCreate', [name for name, _, _ in other_pairs])
        self.assertIn('TAlignmentBox.Create', [name for name, _, _ in other_pairs])
        named = match.signature_pairs(
            other_pairs, [('P4.json', '557fec2c:53', 'OtherCreate')], other_syms, ranges)
        conflicts = match.alias_conflicts(
            [('P4.json', '557fec2c:53', 'OtherCreate')], sigs, other_syms, ranges, named)
        self.assertEqual([0x557fec2c], [c['address'] for c in conflicts])

    def test_alias_key_keeps_a_different_unit_signature(self):
        sigs = {'Engine.CRC32': (0x55500000, 40)}
        aliases = {'Engine.CRC32': 'OtherFunc'}
        syms = {'CRC32': [('0001', 0)], 'OtherFunc': [('0001', 0x40)]}
        ranges = [('0001', 0, 0x1000, 'Engine')]
        pairs = match.select_pairs(syms, sigs, [], ['Engine'], aliases, ranges)
        self.assertCountEqual(['CRC32', 'OtherFunc'], [name for name, _, _ in pairs])
        entries = [('E.json', 'Engine.CRC32', 'OtherFunc')]
        named = match.signature_pairs(pairs, entries, syms, ranges)
        conflicts = match.alias_conflicts(entries, sigs, syms, ranges, named)
        self.assertEqual([0x55500000], [c['address'] for c in conflicts])

    def test_sibling_unit_signature_counts_when_its_unit_is_absent(self):
        # PlugInM.Register is Small's unit signature. On the Grids map the
        # name sits in another unit, so locate_alias is None. It is still a
        # claim: the unlocated measurement has that name identity.
        sigs = {'PlugInM.Register': (0x55510000, 8)}
        syms = {'Register': [('0001', 0x10)]}
        ranges = [('0001', 0, 0x100, 'ImgLComp')]
        claims = match.sibling_signature_claims(syms, sigs, ranges, 'Enginep.dpl', 'Grids')
        self.assertIn(('Small', 'PlugInM.Register', 'Register', None), claims)

    def test_complete_inputs_does_not_remeasure_a_sibling_alias(self):
        sigs = {'AlgnmBox.Register': (0x557ff560, 8)}
        syms = {'Register': [('0001', 0x100)], 'AlgnmBox': [('0001', 0x200)]}
        ranges = [('0001', 0, 0x1000, 'AlgnmBox')]
        shared = [('P6c.json', 'AlgnmBox.Register', 'Register<AlgnmBox')]
        dropped = NS(syms=syms, aliases={'AlgnmBox.Register': 'Register<AlgnmBox'}, sigs=sigs,
                     functions=[], text=0x401000, ranges=ranges,
                     original_path=callcheck.Path('AoWEPACK.dpl'), units=[], scoped=True,
                     group_name='P4', sibling_entries=shared, sibling_signatures=[],
                     in_scope=lambda name: True)
        kept = NS(syms=syms, aliases={'AlgnmBox.Register': 'Register<AlgnmBox'}, sigs=dict(sigs),
                  functions=[], text=0x401000, ranges=ranges,
                  original_path=callcheck.Path('AoWEPACK.dpl'), units=[], scoped=True,
                  group_name='P6c',
                  sibling_entries=[('P4.json', 'AlgnmBox.Register', 'Register<AlgnmBox')],
                  sibling_signatures=[], in_scope=lambda name: True)
        layout = NS(owner=lambda seg, off: 'AlgnmBox')
        with patch('callcheck.addrcheck.MapLayout', return_value=layout):
            callcheck.complete_inputs(dropped)
            callcheck.complete_inputs(kept)
        self.assertEqual([], [f.ova for f in dropped.functions])
        self.assertEqual([0x557ff560], [f.ova for f in kept.functions])

    def test_distinct_bound_homonyms_are_not_a_changed_target(self):
        def call(pc, target):
            return callcheck.Call(pc, 'direct', target, names=('Engine.DefaultRun',))
        original = [call(0, 0x401000), call(2, 0x402000)]
        bindings = callcheck.Bindings({(0x401000, 0x501000), (0x402000, 0x502000)})
        ordered = callcheck.compare_calls(original, [call(0x10, 0x501000), call(0x14, 0x502000)], bindings)
        self.assertEqual([], ordered)
        swapped = callcheck.compare_calls(original, [call(0x14, 0x502000), call(0x10, 0x501000)], bindings)
        self.assertNotIn('changed_call_target', [r['classification'] for r in swapped])
        self.assertIn('call_sequence_difference', [r['classification'] for r in swapped])

    def test_sibling_known_binding_is_symmetric(self):
        # P5 calls CanConstructRoad, which P4 aliases. A matching compiled
        # address stays unsettled; a different one is a changed target.
        original = [callcheck.Call(1, 'direct', 0x55770ff0)]
        bindings = callcheck.Bindings(set(), {(0x55770ff0, 0x4e0674)})
        wrong = callcheck.compare_calls(original, [callcheck.Call(2, 'direct', 0x999)], bindings, [(1, 2)])
        self.assertIn('changed_call_target', [r['classification'] for r in wrong])
        right = callcheck.compare_calls(original, [callcheck.Call(2, 'direct', 0x4e0674)], bindings, [(1, 2)])
        self.assertNotIn('changed_call_target', [r['classification'] for r in right])

    def test_unnamed_bound_calls_of_one_target_are_one_token(self):
        def call(pc, target):
            return callcheck.Call(pc, 'direct', target)
        bindings = callcheck.Bindings({(0x401000, 0x501000), (0x402000, 0x502000)})
        same = callcheck.compare_calls(
            [call(0, 0x401000), call(1, 0x401000), call(2, 0x401000)],
            [call(0x10, 0x501000), call(0x11, 0x501000), call(0x12, 0x501000)], bindings)
        self.assertEqual([], [r['classification'] for r in same])
        hidden = callcheck.compare_calls(
            [call(0, 0x401000), call(1, 0x402000), call(2, 0x401000)],
            [call(0x10, 0x501000), call(0x11, 0x599999), call(0x12, 0x501000)], bindings)
        classes = [r['classification'] for r in hidden]
        self.assertIn('changed_call_target', classes)
        self.assertNotIn('call_sequence_difference', classes)

    def test_copy_binding_matches_the_bound_call(self):
        def call(pc, target):
            return callcheck.Call(pc, 'direct', target, names=('U.StartGame',))
        bindings = callcheck.Bindings(
            {(0x401000, 0x501000), (0x401000, 0x509000)}, copies={(0x401000, 0x509000)})
        original = [call(0, 0x402000), call(1, 0x401000), call(2, 0x401000)]
        compiled = [call(0x10, 0x502000), call(0x11, 0x509000), call(0x12, 0x509000)]
        self.assertEqual([], callcheck.compare_calls(original, compiled, bindings))

    def test_cross_side_equal_addresses_stay_distinct_tokens(self):
        # Gfxepack TDIBSurface.Cls. FillInt's original VA is FillTrippleByte's
        # compiled VA. The two routines must not become one token, and the
        # real call lists must not report a sequence difference or a changed
        # target. An unmoved routine, (va, va), is still one token.
        bindings = callcheck.Bindings({(0x55004868, 0x5500485c), (0x55004874, 0x55004868)})

        def call(pc, target, name):
            return callcheck.Call(pc, 'direct', target, names=(name,))

        original = [
            call(0x55006029, 0x5500bbe0, 'GFXE.TGFXEPalette.GetNearestColor'),
            call(0x55006040, 0x5501628c, 'System.@FillChar'),
            call(0x5500604e, 0x550163e8, 'Graphics.ColorToRGB'),
            call(0x550060eb, 0x55004868, 'GFXE.FillInt'),
            call(0x550060f6, 0x550163e8, 'Graphics.ColorToRGB'),
            call(0x55006139, 0x55004874, 'GFXE.FillTrippleByte'),
            call(0x5500615b, 0x55004868, 'GFXE.FillInt'),
        ]
        compiled = [
            call(0x5500601d, 0x5500bbec, 'GFXE.TGFXEPalette.GetNearestColor'),
            call(0x55006034, 0x5501628c, 'System.@FillChar'),
            call(0x55006042, 0x550163e8, 'Graphics.ColorToRGB'),
            call(0x550060df, 0x5500485c, 'GFXE.FillInt'),
            call(0x550060ea, 0x550163e8, 'Graphics.ColorToRGB'),
            call(0x5500612d, 0x55004868, 'GFXE.FillTrippleByte'),
            call(0x5500614f, 0x5500485c, 'GFXE.FillInt'),
        ]
        classes = [row['classification'] for row in callcheck.compare_calls(original, compiled, bindings)]
        self.assertNotIn('call_sequence_difference', classes)
        self.assertNotIn('changed_call_target', classes)
        self.assertNotEqual(bindings.call_token(call(0, 0x55004868, 'GFXE.FillInt'), 0)[2],
                            bindings.call_token(call(0, 0x55004868, 'GFXE.FillTrippleByte'), 1)[2])
        self.assertEqual(bindings.call_token(call(0, 0x55004868, 'GFXE.FillInt'), 0)[2],
                         bindings.call_token(call(0, 0x5500485c, 'GFXE.FillInt'), 1)[2])
        unmoved = callcheck.Bindings({(0x5501628c, 0x5501628c)})
        self.assertEqual(unmoved.call_token(call(0, 0x5501628c, 'System.@FillChar'), 0)[2],
                         unmoved.call_token(call(0, 0x5501628c, 'System.@FillChar'), 1)[2])

    def test_sibling_paired_routine_is_not_unpaired(self):
        # P4 aliases FUN_55770ff0 to CanConstructRoad. P1 must not report that
        # compiled body as unpaired. P2AbAttack has no sibling claim. A sibling
        # key that does not resolve (ConstructRoad) must not hide another body,
        # including one whose address equals that original VA.
        text = 0x400000
        road, attack, other = 0xe0674, 0x2200, 0x55771068 - text
        sigs = {'FUN_55770ff0': (0x55770ff0, 16), 'FUN_55771068': (0x55771068, 16)}
        syms = {'CanConstructRoad': [('0001', road)], 'P2AbAttack': [('0001', attack)],
                'Other': [('0001', other)]}
        ranges = [('0001', 0, 0x2000000, 'AoWE')]
        siblings = [('P4.json', 'FUN_55770ff0', 'CanConstructRoad'),
                    ('P5.json', 'FUN_55771068', 'ConstructRoad')]
        inp = NS(syms=syms, aliases={}, sigs=dict(sigs), functions=[], text=text, ranges=ranges,
                 original_path=callcheck.Path('AoWEPACK.dpl'), units=['AoWE'], scoped=True,
                 group_name='P1', sibling_entries=siblings, sibling_signatures=[],
                 in_scope=lambda name: False, unit_fold={'aowe'}, class_fold=set(),
                 conflicted=set(), copy_pairs=set(), alias_conflicts=())
        inp.compiled_in_scope = lambda unit, name: ownership.compiled_in_scope(inp, unit, name)
        layout = NS(owner=lambda seg, off: 'AoWE')
        with patch('callcheck.addrcheck.MapLayout', return_value=layout), \
                patch('callcheck.helper_addresses', return_value=({}, {})):
            callcheck.complete_inputs(inp)
            result = callcheck.audit(inp, NS(names=[{}, {}], layout=layout), report_unpaired=True)
        compiled = [row['function'] for row in result['findings']
                    if row['classification'] == 'unpaired_function' and row.get('side') == 'compiled']
        self.assertNotIn('AoWE.CanConstructRoad', compiled)
        self.assertIn('AoWE.P2AbAttack', compiled)
        self.assertIn('AoWE.Other', compiled)
        paired = inp.measure.sibling_compiled(text)
        self.assertIn(text + road, paired)
        self.assertNotIn(text + attack, paired)
        self.assertNotIn(text + other, paired)

    def test_interface_slice_does_not_copy_a_linked_homonym(self):
        owned = callcheck.owned_copy_units(NS(
            original_path=callcheck.Path('AoWEPACK.dpl'), alias_paths=modules.alias_paths('P2'), units=[]))
        self.assertIn('aowe', owned)
        self.assertNotIn('sysutils', owned)
        inp = NS(syms={'Format': [('0001', 0), ('0001', 0x10)], 'P2Caller': [('0001', 0x20)],
                       'End': [('0001', 0x40)]},
                 aliases={'FUN_55710000': 'Format<P2Caller'},
                 sigs={'FUN_55710000': (0x55710000, 8)}, functions=[], text=0x501000,
                 ranges=[('0001', 0, 0x10, 'SysUtils'), ('0001', 0x10, 0x80, 'AoWE')],
                 original_path=callcheck.Path('AoWEPACK.dpl'), units=[],
                 alias_paths=modules.alias_paths('P2'))
        layout = NS(owner=lambda seg, off: 'SysUtils' if off < 0x10 else 'AoWE')
        with patch('callcheck.addrcheck.MapLayout', return_value=layout):
            callcheck.complete_inputs(inp)
        self.assertEqual({0x501010}, {f.nva for f in inp.functions})

    def test_alias_value_claims_only_its_owner_unit(self):
        grids = addrcheck.Inputs.__new__(addrcheck.Inputs)
        grids.scoped = True
        grids.unit_fold = {'imglcomp', 'eresgrid'}
        grids.class_fold = set()
        grids.aliases = {'ImgLComp.Finalization': 'Finalization<ImgLComp',
                         'EResGrid.Finalization': 'Finalization<EResGrid'}
        grids.syms = {}
        grids.ranges = None
        self.assertFalse(grids.compiled_in_scope('SysUtils', 'Finalization'))
        self.assertFalse(grids.compiled_in_scope('Classes', 'Finalization'))
        self.assertTrue(grids.compiled_in_scope('ImgLComp', 'Finalization'))
        engine = addrcheck.Inputs.__new__(addrcheck.Inputs)
        engine.scoped = True
        engine.unit_fold = set()
        engine.class_fold = set()
        engine.aliases = {'Engine.FillWord': 'FillWord<FillLargeInteger'}
        engine.syms = {'FillLargeInteger': [('0001', 0x100)],
                       'FillWord': [('0001', 0x20), ('0001', 0x200)]}
        engine.ranges = [('0001', 0, 0x180, 'Engine'), ('0001', 0x180, 0x400, 'GFXE')]
        self.assertFalse(engine.compiled_in_scope('GFXE', 'FillWord'))
        self.assertTrue(engine.compiled_in_scope('Engine', 'FillWord'))
        bare = addrcheck.Inputs.__new__(addrcheck.Inputs)
        bare.scoped = True
        bare.unit_fold = set()
        bare.class_fold = set()
        bare.aliases = {'GFXE.FillWord': 'FillWord'}
        bare.syms = {}
        bare.ranges = None
        self.assertTrue(bare.compiled_in_scope('GFXE', 'FillWord'))
        self.assertFalse(bare.compiled_in_scope('Engine', 'FillWord'))

    def test_class_owner_uses_the_method_symbol(self):
        scope = addrcheck.Inputs.__new__(addrcheck.Inputs)
        scope.scoped = True
        scope.unit_fold = set()
        scope.class_fold = set()
        scope.aliases = {'FUN_55796b84': 'ShowGlobal<TWorldFXHS.Show'}
        scope.syms = {'TWorldFXHS.Show': [('0001', 0x20)], 'ShowGlobal': [('0001', 0x10)]}
        scope.ranges = [('0001', 0, 0x100, 'AoWE')]
        scope.group_name = 'P2'
        scope.original_path = callcheck.Path('AoWEPACK.dpl')
        self.assertTrue(scope.compiled_in_scope('AoWE', 'ShowGlobal'))
        self.assertFalse(scope.compiled_in_scope('SysUtils', 'ShowGlobal'))
        # The owner can be the class. The map has its methods, not the class name.
        scope.aliases = {'FUN_5551460c': 'ReturnAddr<TByteList'}
        scope.syms = {'TByteList.Error': [('0001', 0x30)], 'ReturnAddr': [('0001', 0x18)]}
        scope.ranges = [('0001', 0, 0x100, 'Engine')]
        self.assertTrue(scope.compiled_in_scope('Engine', 'ReturnAddr'))

    def test_fun_and_sized_alias_claim_the_symbol_unit(self):
        scope = addrcheck.Inputs.__new__(addrcheck.Inputs)
        scope.scoped = True
        scope.unit_fold = set()
        scope.class_fold = set()
        scope.aliases = {'FUN_55744b2c': 'InitializeMovePoints', '5577a060:44': 'CompareSpellNames'}
        scope.syms = {'InitializeMovePoints': [('0001', 0x10)],
                      'CompareSpellNames': [('0001', 0x20)]}
        scope.ranges = [('0001', 0, 0x100, 'AoWE')]
        scope.group_name = None
        scope.original_path = None
        self.assertTrue(scope.compiled_in_scope('AoWE', 'InitializeMovePoints'))
        self.assertTrue(scope.compiled_in_scope('AoWE', 'CompareSpellNames'))
        self.assertFalse(scope.compiled_in_scope('SysUtils', 'InitializeMovePoints'))
        # A shared bare name belongs to the group's unit, not the linked homonym.
        scope.aliases = {'FUN_1': 'Format'}
        scope.syms = {'Format': [('0001', 0), ('0001', 0x20)]}
        scope.ranges = [('0001', 0, 0x10, 'SysUtils'), ('0001', 0x10, 0x40, 'AoWE')]
        scope.group_name = 'P2'
        scope.original_path = callcheck.Path('AoWEPACK.dpl')
        self.assertTrue(scope.compiled_in_scope('AoWE', 'Format'))
        self.assertFalse(scope.compiled_in_scope('SysUtils', 'Format'))

    def test_program_source_units_are_in_scope(self):
        scope = addrcheck.Inputs.__new__(addrcheck.Inputs)
        scope.scoped = True
        scope.unit_fold = {'tgeneral'}
        scope.class_fold = set()
        scope.aliases = {}
        scope.original_path = callcheck.Path('AoW.exe')
        self.assertTrue(scope.compiled_in_scope('WMCampaign', 'OriginalAssert'))
        self.assertTrue(scope.compiled_in_scope('AoWSMTPDlg', 'TmsSMTP.Send'))
        self.assertTrue(scope.compiled_in_scope('AoWSMTPDlg', 'TmsAddressList.AddAddress'))
        self.assertFalse(scope.compiled_in_scope('SysUtils', 'Format'))
        scope.original_path = callcheck.Path('AoWEd.exe')
        scope._program_unit_cache = None
        self.assertTrue(scope.compiled_in_scope('EUnitGFX', 'TEditStringGrid.SetRowCount'))

    def test_unaliased_fun_belongs_to_one_group(self):
        engine = modules.orphan_owners('Enginep.dpl')
        self.assertEqual(57, len(engine))
        self.assertEqual(10, sum(owner == 'Engine' for owner in engine.values()))
        self.assertEqual(47, sum(owner == 'Small' for owner in engine.values()))
        self.assertEqual(0, sum(owner == 'Grids' for owner in engine.values()))
        for name in ('FUN_5550ead4', 'FUN_5550eb2c', 'FUN_5550eb84', 'FUN_5550ebd4', 'FUN_55504c9c'):
            self.assertNotIn(name, engine)
        for name, owner in engine.items():
            hits = [group for group in ('Engine', 'Grids', 'Small') if self._orphan_in_scope('Enginep.dpl', group, name)]
            self.assertEqual([owner], hits)
        pack = modules.orphan_owners('AoWEPACK.dpl')
        self.assertEqual(6, len(pack))
        self.assertTrue(set(pack.values()) == {'P1'})
        self.assertEqual({}, modules.orphan_owners('AoW.exe'))

    def _orphan_in_scope(self, binary, group_name, name):
        inp = addrcheck.Inputs.__new__(addrcheck.Inputs)
        inp.scoped = True
        inp.whole_module = False
        inp.aliases = {}
        inp.unit_fold = set()
        inp.class_fold = set()
        inp.group_name = group_name
        inp.original_path = callcheck.Path(binary)
        return inp.in_scope(name)


if __name__ == '__main__':
    unittest.main()
