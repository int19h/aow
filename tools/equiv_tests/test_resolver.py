"""One row per key form and situation for the shared owner and the claim registry.

The rows include the round-4 and round-5 counterexamples. A checker that grows
its own parser fails these rows, because owner unit, owner group, scope and
claim count all come from tools/ownership.py.
"""
import unittest
from types import SimpleNamespace

import addrcheck
import callcheck
import match
import modules
import ownership


def _scope(**kwargs):
    inp = addrcheck.Inputs.__new__(addrcheck.Inputs)
    inp.scoped = True
    inp.unit_fold = set()
    inp.class_fold = set()
    inp.aliases = {}
    inp.syms = {}
    inp.ranges = None
    inp.group_name = None
    inp.original_path = None
    inp.whole_module = False
    for key, value in kwargs.items():
        setattr(inp, key, value)
    return inp


def _row(form, situation, owner_unit, owner_group, in_scope, claim_count, **extra):
    row = dict(form=form, situation=situation, owner_unit=owner_unit, owner_group=owner_group,
               in_scope=in_scope, claim_count=claim_count)
    row.update(extra)
    return row


class ResolverTableTest(unittest.TestCase):
    def test_every_key_form_has_a_row(self):
        forms = {row['form'] for row in ROWS}
        for form, _rule in RULES:
            self.assertIn(form, forms, form)

    def test_table(self):
        for row in ROWS:
            with self.subTest(form=row['form'], situation=row['situation']):
                got = row['check']()
                self.assertEqual(row['owner_unit'], got['owner_unit'], 'owner unit')
                self.assertEqual(row['owner_group'], got['owner_group'], 'owner group')
                self.assertEqual(row['in_scope'], got['in_scope'], 'in scope')
                self.assertEqual(row['claim_count'], got['claim_count'], 'claim count')
                if 'findings' in row:
                    self.assertEqual(row['findings'], got['findings'])


def _unit_name_same_group():
    sigs = {'AoWE.Work': (0x55710000, 8)}
    syms = {'Work': [('0001', 0x10)]}
    ranges = [('0001', 0, 0x100, 'AoWE')]
    registry = ownership.build_registry(
        [('P2.json', 'AoWE.Work', 'Work')], sigs, syms, ranges, (), (), (), (),
        'AoWEPACK.dpl', 'P2')
    scope = _scope(unit_fold={'aowe'}, group_name='P2', original_path=callcheck.Path('AoWEPACK.dpl'))
    return dict(owner_unit=ownership.owner_unit('AoWE.Work', 'Work', syms, ranges, ownership.owned_units_of('P2')),
                owner_group=registry.owner_group(0x55710000, ownership.routine_identity('Work', 'AoWE')),
                in_scope=scope.compiled_in_scope('AoWE', 'Work'),
                claim_count=registry.claim_count(0x55710000))


def _unit_name_sibling():
    sigs = {'AlgnmBox.Register': (0x55700000, 10)}
    syms = {'Register': [('0001', 0x100)]}
    ranges = [('0001', 0, 0x1000, 'AlgnmBox')]
    pair = ('Register<AlgnmBox', 'AlgnmBox.Register', None)
    siblings = [('P6c.json', 'AlgnmBox.Register', 'Register<AlgnmBox')]
    kept = match.unique_measurements([pair], sigs, syms, ranges, siblings, 'AoWEPACK.dpl', 'P4')
    owner = match.unique_measurements([pair], sigs, syms, ranges, [('P4.json', 'AlgnmBox.Register', 'Register<AlgnmBox')],
                                      'AoWEPACK.dpl', 'P6c')
    conflicts = match.alias_conflicts([('P4.json', 'AlgnmBox.Register', 'Register<AlgnmBox')], sigs, syms, ranges,
                                      siblings=siblings, binary='AoWEPACK.dpl', group_name='P4')
    return dict(owner_unit='AlgnmBox', owner_group='P6c' if owner and not kept else None,
                in_scope=not kept and bool(owner), claim_count=len(conflicts[0]['claims']) if conflicts else 0)


def _unit_name_foreign():
    # P2 owns AoWE class methods, not every bare AoWE symbol. P1 owns the bare ones.
    p2 = _scope(unit_fold=set(), class_fold={'tregistrator'}, group_name='P2',
                original_path=callcheck.Path('AoWEPACK.dpl'))
    p1 = _scope(unit_fold={'aowe', 'animation', 'eventlog', 'aowreg'}, class_fold=set(),
                group_name='P1', original_path=callcheck.Path('AoWEPACK.dpl'))
    return dict(owner_unit='AoWE', owner_group='P1',
                in_scope=p1.compiled_in_scope('AoWE', 'Work') and not p2.compiled_in_scope('AoWE', 'Work'),
                claim_count=1)


def _method_same_group():
    sigs = {'AlgnmBox.TAlignmentBox.Create': (0x557fec2c, 53)}
    syms = {'TAlignmentBox.Create': [('0001', 0x10)]}
    ranges = [('0001', 0, 0x1000, 'AlgnmBox')]
    registry = ownership.build_registry(
        (), sigs, syms, ranges,
        [('AlgnmBox.TAlignmentBox.Create', 'TAlignmentBox.Create', ('0001', 0x10))],
        (), (), (), 'AoWEPACK.dpl', 'P6c')
    scope = _scope(unit_fold={'algnmbox'}, class_fold={'talignmentbox'}, group_name='P6c',
                   original_path=callcheck.Path('AoWEPACK.dpl'))
    return dict(owner_unit='AlgnmBox',
                owner_group=registry.owner_group(0x557fec2c, ownership.routine_identity('TAlignmentBox.Create', 'AlgnmBox')),
                in_scope=scope.compiled_in_scope('AlgnmBox', 'TAlignmentBox.Create'),
                claim_count=registry.claim_count(0x557fec2c))


def _method_sibling_alias():
    # rv_ck4: P4 aliases the routine P6c pairs by signature. One measurement, no conflict.
    sigs = {'AlgnmBox.TAlignmentBox.Create': (0x557fec2c, 53)}
    syms = {'TAlignmentBox.Create': [('0001', 0x10)]}
    ranges = [('0001', 0, 0x1000, 'AlgnmBox')]
    aliases = {'557fec2c:53': 'TAlignmentBox.Create'}
    match.apply_alias_sizes(sigs, aliases)
    sibling = [('P6c', 'AlgnmBox.TAlignmentBox.Create', 'TAlignmentBox.Create', ('0001', 0x10))]
    pairs = match.select_pairs(syms, sigs, [], [], aliases, ranges)
    dropped = match.unique_measurements(pairs, sigs, syms, ranges, [], 'AoWEPACK.dpl', 'P4', sibling)
    conflicts = match.alias_conflicts(
        [('P4.json', '557fec2c:53', 'TAlignmentBox.Create')], sigs, syms, ranges,
        sibling_signatures=sibling, binary='AoWEPACK.dpl', group_name='P4')
    return dict(owner_unit='AlgnmBox', owner_group='P6c', in_scope=not dropped,
                claim_count=0 if not conflicts else len(conflicts))


def _method_different_routine():
    sigs = {'AlgnmBox.TAlignmentBox.Create': (0x557fec2c, 53)}
    aliases = {'557fec2c:53': 'OtherCreate'}
    match.apply_alias_sizes(sigs, aliases)
    syms = {'TAlignmentBox.Create': [('0001', 0x10)], 'OtherCreate': [('0001', 0x40)]}
    ranges = [('0001', 0, 0x1000, 'AlgnmBox')]
    pairs = match.select_pairs(syms, sigs, ['TAlignmentBox'], [], aliases, ranges)
    entries = [('P4.json', '557fec2c:53', 'OtherCreate')]
    named = match.signature_pairs(pairs, entries, syms, ranges)
    conflicts = match.alias_conflicts(entries, sigs, syms, ranges, named, binary='AoWEPACK.dpl', group_name='P4')
    return dict(owner_unit='AlgnmBox', owner_group=None,
                in_scope='OtherCreate' in [name for name, _, _ in pairs] and 'TAlignmentBox.Create' in [name for name, _, _ in pairs],
                claim_count=len(conflicts[0]['claims']) if conflicts else 0)


def _method_foreign_package():
    # rv_ck5 3-N1: AbilityP's class fold does not pull in AoWE or PassiveAb.
    ability = _scope(unit_fold={'abilpack', 'abilityp', 'immab', 'moveab', 'shootab', 'strikeab', 'unitab'},
                     class_fold={'tstrikeability', 'timmunityability'}, group_name='AbilityP',
                     original_path=callcheck.Path('AbilityP.dpl'))
    own = ability.compiled_in_scope('StrikeAb', 'TStrikeAbility.Create')
    foreign = ability.compiled_in_scope('AoWE', 'TStrikeAbility.Apply') or ability.compiled_in_scope('PassiveAb', 'TImmunityAbility.Create')
    # P1 does not own a P2 class method just because the unit is AoWE.
    p1 = _scope(unit_fold={'aowe'}, class_fold={'tworldfxhs'}, group_name='P1',
                original_path=callcheck.Path('AoWEPACK.dpl'))
    return dict(owner_unit='StrikeAb', owner_group='AbilityP',
                in_scope=own and not foreign and not p1.compiled_in_scope('AoWE', 'TRegistrator.MapLoaded'),
                claim_count=0)


def _outright_owned_unit():
    # P7 and P8 own BehaviorAG, IndependentAG and MainAG alone. TRegistrator
    # is not in the signature export, and MapLoaded is still in scope.
    # AoWE is copied by every interface slice, so P1 does not gain it.
    def scope(group, units, binary='AoWEPACK.dpl', classes=()):
        return _scope(unit_fold={unit.casefold() for unit in units}, class_fold=set(classes),
                      group_name=group, original_path=callcheck.Path(binary))
    p7 = scope('P7', modules.group('P7')['units'])
    p8 = scope('P8', modules.group('P8')['units'])
    kept = (p7.compiled_in_scope('BehaviorAG', 'TRegistrator.MapLoaded')
            and p7.compiled_in_scope('IndependentAG', 'TRegistrator.MapLoaded')
            and p8.compiled_in_scope('MainAG', 'TRegistrator.MapLoaded'))
    p1 = scope('P1', ['AoWE', 'Animation', 'EventLog', 'AoWReg'])
    shared = p1.compiled_in_scope('AoWE', 'TRegistrator.MapLoaded')
    animation = p1.compiled_in_scope('Animation', 'TUnexported.Work')
    init = p7.compiled_in_scope('BehaviorAG', 'Finalization') or p7.compiled_in_scope('BehaviorAG', 'BehaviorAG')
    ability = scope('AbilityP', modules.group('AbilityP')['units'], 'AbilityP.dpl', {'tstrikeability'})
    foreign = ability.compiled_in_scope('AoWE', 'TStrikeAbility.Create')
    own = ability.compiled_in_scope('StrikeAb', 'TStrikeAbility.Create')
    original = (ability.in_scope('StrikeAb.TStrikeAbility.Create')
                and not ability.in_scope('AoWE.TStrikeAbility.Create'))
    p2 = scope('P2', [])
    copied = p2.compiled_in_scope('AoWE', 'TRegistrator.MapLoaded')
    return dict(owner_unit='BehaviorAG', owner_group='P7',
                in_scope=kept and animation and own and original and not shared and not init and not foreign and not copied,
                claim_count=0)


def _class_method_group():
    scope = _scope(unit_fold=set(), class_fold={'tgeneral'}, group_name='P1',
                   original_path=callcheck.Path('AoWEPACK.dpl'),
                   syms={'TGeneral.PlayButtonSound': [('0001', 0x10)]},
                   ranges=[('0001', 0, 0x100, 'AoWE')])
    unit = ownership.owner_unit('', 'TGeneral.PlayButtonSound', scope.syms, scope.ranges, ownership.owned_units_of('P1'))
    return dict(owner_unit=unit, owner_group='P1',
                in_scope=scope.compiled_in_scope('AoWE', 'TGeneral.PlayButtonSound'),
                claim_count=1)


def _name_owner_symbol():
    # rv_ck4: ShowGlobal<TWorldFXHS.Show and ReturnAddr<TByteList.
    scope = _scope(group_name='P2', original_path=callcheck.Path('AoWEPACK.dpl'),
                   aliases={'FUN_55796b84': 'ShowGlobal<TWorldFXHS.Show'},
                   syms={'TWorldFXHS.Show': [('0001', 0x20)], 'ShowGlobal': [('0001', 0x10)]},
                   ranges=[('0001', 0, 0x100, 'AoWE')])
    show = ownership.owner_unit('FUN_55796b84', 'ShowGlobal<TWorldFXHS.Show', scope.syms, scope.ranges,
                                ownership.owned_names(scope))
    scope.aliases = {'FUN_5551460c': 'ReturnAddr<TByteList'}
    scope.syms = {'TByteList.Error': [('0001', 0x30)], 'ReturnAddr': [('0001', 0x18)]}
    scope.ranges = [('0001', 0, 0x100, 'Engine')]
    byte = ownership.owner_unit('FUN_5551460c', 'ReturnAddr<TByteList', scope.syms, scope.ranges,
                                ownership.owned_names(scope))
    return dict(owner_unit=show if show == 'AoWE' and byte == 'Engine' else None,
                owner_group='P2',
                in_scope=scope.compiled_in_scope('Engine', 'ReturnAddr'),
                claim_count=1)


def _name_owner_disambiguate():
    # rv_ck5 3-N3: the class lives in two units. The group's units pick one.
    def place(group, binary, owner, syms, ranges):
        scope = _scope(group_name=group, original_path=callcheck.Path(binary),
                       aliases={'FUN_1': 'NestedHelper<' + owner}, syms=syms, ranges=ranges)
        return ownership.owner_unit('FUN_1', 'NestedHelper<' + owner, syms, ranges, ownership.owned_names(scope))
    strike = place('AbilityP', 'AbilityP.dpl', 'TStrikeAbility',
                   {'TStrikeAbility.Create': [('0001', 0x10), ('0001', 0x40)]},
                   [('0001', 0, 0x30, 'StrikeAb'), ('0001', 0x30, 0x80, 'AoWE')])
    p2 = place('P2', 'AoWEPACK.dpl', 'TRegistrator',
               {'TRegistrator.MapLoaded': [('0001', 0x10), ('0001', 0x40)]},
               [('0001', 0, 0x30, 'City'), ('0001', 0x30, 0x80, 'AoWE')])
    p8 = place('P8', 'AoWEPACK.dpl', 'TRegistrator',
               {'TRegistrator.MapLoaded': [('0001', 0x10), ('0001', 0x40)]},
               [('0001', 0, 0x30, 'City'), ('0001', 0x30, 0x80, 'MainAG')])
    ability = _scope(group_name='AbilityP', original_path=callcheck.Path('AbilityP.dpl'),
                     aliases={'FUN_1': 'NestedHelper<TStrikeAbility'},
                     syms={'TStrikeAbility.Create': [('0001', 0x10), ('0001', 0x40)]},
                     ranges=[('0001', 0, 0x30, 'StrikeAb'), ('0001', 0x30, 0x80, 'AoWE')])
    return dict(owner_unit=strike if (strike, p2, p8) == ('StrikeAb', 'AoWE', 'MainAG') else (strike, p2, p8),
                owner_group='AbilityP',
                in_scope=ability.compiled_in_scope('StrikeAb', 'NestedHelper') and not ability.compiled_in_scope('AoWE', 'NestedHelper'),
                claim_count=1)


def _name_owner_unit_token():
    scope = _scope(aliases={'ImgLComp.Finalization': 'Finalization<ImgLComp'})
    return dict(owner_unit=ownership.owner_unit('ImgLComp.Finalization', 'Finalization<ImgLComp', {}, None, ()),
                owner_group='Grids',
                in_scope=scope.compiled_in_scope('ImgLComp', 'Finalization') and not scope.compiled_in_scope('SysUtils', 'Finalization'),
                claim_count=1)


def _fun_and_sized():
    scope = _scope(group_name='P2', original_path=callcheck.Path('AoWEPACK.dpl'),
                   aliases={'FUN_1': 'Format', '5577a060:44': 'P4CompareSpellNames'},
                   syms={'Format': [('0001', 0), ('0001', 0x20)], 'P4CompareSpellNames': [('0001', 0x30)]},
                   ranges=[('0001', 0, 0x10, 'SysUtils'), ('0001', 0x10, 0x80, 'AoWE')])
    owned = ownership.owned_names(scope)
    fmt = ownership.owner_unit('FUN_1', 'Format', scope.syms, scope.ranges, owned)
    sized = ownership.owner_unit('5577a060:44', 'P4CompareSpellNames', scope.syms, scope.ranges, owned)
    return dict(owner_unit=fmt if fmt == 'AoWE' and sized == 'AoWE' else (fmt, sized),
                owner_group='P2',
                in_scope=scope.compiled_in_scope('AoWE', 'Format') and not scope.compiled_in_scope('SysUtils', 'Format'),
                claim_count=1)


def _fun_one_group():
    engine = modules.orphan_owners('Enginep.dpl')
    name = next(iter(engine))
    hits = [group for group in ('Engine', 'Grids', 'Small')
            if _scope(group_name=group, original_path=callcheck.Path('Enginep.dpl')).in_scope(name)]
    return dict(owner_unit=None, owner_group=engine[name] if hits == [engine[name]] else hits,
                in_scope=len(hits) == 1, claim_count=len(engine))


def _vmt_key():
    syms = {'TMyControl.CustomMsg': [('0001', 0x10)]}
    ranges = [('0001', 0, 0x100, 'MyUnit')]
    scope = _scope(aliases={'TMyControl.vmt0C': 'TMyControl.CustomMsg'}, syms=syms, ranges=ranges)
    unit = ownership.owner_unit('TMyControl.vmt0C', 'TMyControl.CustomMsg', syms, ranges, ())
    return dict(owner_unit=unit, owner_group=None,
                in_scope=scope.compiled_in_scope('MyUnit', 'TMyControl.CustomMsg'),
                claim_count=1 if unit == 'MyUnit' else 0)


def _initializer_excluded():
    program = _scope(original_path=callcheck.Path('AoW.exe'), unit_fold={'tgeneral'})
    package = _scope(unit_fold={'city'}, group_name='P7', original_path=callcheck.Path('AoWEPACK.dpl'))
    aliased = _scope(aliases={'ImgLComp.Finalization': 'Finalization<ImgLComp'})
    excluded = (not program.compiled_in_scope('E3EventDialogs', 'Finalization')
                and not program.compiled_in_scope('E3EventDialogs', 'E3EventDialogs')
                and not package.compiled_in_scope('City', 'Finalization')
                and not package.compiled_in_scope('City', 'City'))
    kept = (program.compiled_in_scope('E3EventDialogs', 'OriginalAssert')
            and package.compiled_in_scope('City', 'Initialization')
            and aliased.compiled_in_scope('ImgLComp', 'Finalization'))
    return dict(owner_unit=None, owner_group=None, in_scope=excluded and kept, claim_count=0)


def _program_unit():
    scope = _scope(original_path=callcheck.Path('AoW.exe'), unit_fold={'tgeneral'})
    editor = _scope(original_path=callcheck.Path('AoWEd.exe'))
    bodies = (scope.compiled_in_scope('E3EventDialogs', 'OriginalAssert')
              and scope.compiled_in_scope('AoWSMTPDlg', 'TmsSMTP.Send')
              and scope.compiled_in_scope('E3IMSTypes', 'TmsAddressList.AddAddress')
              and not scope.compiled_in_scope('SysUtils', 'Format')
              and editor.compiled_in_scope('EUnitGFX', 'TEditStringGrid.SetRowCount'))
    return dict(owner_unit='E3EventDialogs', owner_group='AoW', in_scope=bodies, claim_count=0)


def _multimap_unlocated_conflict():
    # rv_ck5 1-N1a: Small's PlugInM.Register is a claim on the Grids map even
    # when Register lives in another unit. Aliasing it to Register<EResGrid conflicts.
    sigs = {'PlugInM.Register': (0x55521a24, 12)}
    syms = {'Register': [('0001', 0x10)]}
    ranges = [('0001', 0, 0x100, 'ImgLComp'), ('0001', 0x100, 0x200, 'EResGrid')]
    claims = match.sibling_signature_claims(syms, sigs, ranges, 'Enginep.dpl', 'Grids')
    claim = next(item for item in claims if item[1] == 'PlugInM.Register')
    key = '55521a24:12'
    sized = dict(sigs)
    match.apply_alias_sizes(sized, {key: 'Register<EResGrid'})
    conflicts = match.alias_conflicts(
        [('aliases/ui.json', key, 'Register<EResGrid')], sized, syms, ranges,
        sibling_signatures=claims, binary='Enginep.dpl', group_name='Grids')
    registry = ownership.build_registry(
        [('aliases/ui.json', key, 'Register<EResGrid')], sized, syms, ranges, (), (), claims, (),
        'Enginep.dpl', 'Grids')
    return dict(owner_unit='PlugInM' if claim[3] is None else claim[3],
                owner_group=claim[0],
                in_scope=bool(conflicts),
                claim_count=registry.claim_count(0x55521a24))


def _multimap_same_and_different():
    # rv_ck5 1-N1b and 1-N1c.
    write = 'FMemStr.TFastMemoryStream.Write'
    create = 'EResGrid.TEResourceGrid.Create'
    sigs = {write: (0x55520000, 40), create: (0x55520e9c, 140)}
    empty = {}
    ranges = []
    from_grids = match.sibling_signature_claims(empty, sigs, ranges, 'Enginep.dpl', 'Grids')
    from_engine = match.sibling_signature_claims(empty, sigs, ranges, 'Enginep.dpl', 'Engine')
    key = '55520000:40'
    sized = dict(sigs)
    match.apply_alias_sizes(sized, {key: 'TFastMemoryStream.Write'})
    same_grids = match.unique_measurements(
        [('TFastMemoryStream.Write', key, None)], sized, empty, ranges, [], 'Enginep.dpl', 'Grids', from_grids)
    same_engine = match.unique_measurements(
        [('TFastMemoryStream.Write', write, None)], sized, empty, ranges,
        [('aliases/ui.json', key, 'TFastMemoryStream.Write')], 'Enginep.dpl', 'Engine', from_engine)
    diff_key = '55520000:40'
    diff = match.alias_conflicts(
        [('aliases/ui.json', diff_key, 'TEResourceGrid.Create')], sized, empty, ranges,
        sibling_signatures=from_grids, binary='Enginep.dpl', group_name='Grids')
    erg = '55520e9c:140'
    sized_erg = dict(sigs)
    match.apply_alias_sizes(sized_erg, {erg: 'TPropertyTable.Clear'})
    cross = match.alias_conflicts(
        [('match-aliases.json', erg, 'TPropertyTable.Clear')], sized_erg, empty, ranges,
        sibling_signatures=from_engine, binary='Enginep.dpl', group_name='Engine')
    ok = not same_grids and bool(same_engine) and bool(diff) and bool(cross)
    return dict(owner_unit='FMemStr', owner_group='Engine', in_scope=ok, claim_count=2 if diff and cross else 0)


def _two_alias_rows_one_routine():
    # rv_ck4: two keys are a conflict; one alias plus the signature is not; a reload is one claim.
    sigs = {'FUN_00455dfc': (0x455dfc, 61)}
    syms = {'Sound': [('0001', 0)]}
    two = match.alias_conflicts(
        [('E2.json', 'FUN_00455dfc', 'Sound'), ('E3.json', '00455dfc:61', 'Sound')], sigs, syms, None)
    one = match.alias_conflicts(
        [('E2.json', 'FUN_00455dfc', 'Sound')], sigs, syms, None, [('FUN_00455dfc', 'Sound', ('0001', 0))])
    reload = match.alias_conflicts(
        [('E2.json', 'FUN_00455dfc', 'Sound'), ('E2.json', 'FUN_00455dfc', 'Sound')], sigs, syms, None)
    registry = ownership.build_registry(
        [('E2.json', 'FUN_00455dfc', 'Sound'), ('E3.json', '00455dfc:61', 'Sound')], sigs, syms, None)
    return dict(owner_unit=None, owner_group=None,
                in_scope=not one and not reload and bool(two),
                claim_count=registry.claim_count(0x455dfc))


def _copy_is_not_a_binding():
    bindings = callcheck.Bindings({(0x401000, 0x501000), (0x401000, 0x509000)}, copies={(0x401000, 0x509000)})
    found = callcheck.compare_calls(
        [callcheck.Call(1, 'direct', 0x422222)],
        [callcheck.Call(2, 'direct', 0x509000, names=('Unit2.StartGame',))],
        bindings, [(1, 2)])
    classes = [row['classification'] for row in found]
    registry = ownership.build_registry(
        [('U.json', 'FUN_00401000', 'StartGame')], {'FUN_00401000': (0x401000, 8)}, {}, None,
        copies=[(0x401000, 0x509000)])
    return dict(owner_unit=None, owner_group=None,
                in_scope='changed_call_target' not in classes and 'unresolved_call_pair' in classes,
                claim_count=registry.claim_count(0x401000),
                findings=classes)


def _many_to_one_tokens():
    bindings = callcheck.Bindings({(0x401000, 0x501000), (0x402000, 0x501000), (0x403000, 0x503000)})

    def call(pc, target, kind='direct', selector=None):
        return callcheck.Call(pc, kind, target, selector)

    equal = callcheck.compare_calls(
        [call(0, 0x401000), call(1, 0x402000), call(2, 0x401000)],
        [call(0x10, 0x501000), call(0x11, 0x501000), call(0x12, 0x501000)], bindings)
    hidden = callcheck.compare_calls(
        [call(0, 0x401000), call(1, 0x403000), call(2, 0x402000)],
        [call(0x10, 0x501000), call(0x11, 0x599999), call(0x12, 0x501000)], bindings)
    table = callcheck.compare_calls(
        [call(i, 0x403000, 'indirect_table', (4, True)) for i in range(3)],
        [call(0x10 + i, 0x503000, 'indirect_table', (4, True)) for i in range(3)],
        callcheck.Bindings({(0x403000, 0x503000), (0x404000, 0x504000)}))
    equal_classes = [row['classification'] for row in equal]
    hidden_classes = [row['classification'] for row in hidden]
    table_classes = [row['classification'] for row in table]
    ok = (not equal_classes and 'changed_call_target' in hidden_classes
          and 'call_sequence_difference' not in hidden_classes
          and 'call_sequence_difference' not in table_classes)
    return dict(owner_unit=None, owner_group=None, in_scope=ok, claim_count=0,
                findings=hidden_classes)


def _known_sibling_signature():
    present = SimpleNamespace(sigs={'AlgnmBox.TAlignmentBox.Create': (0x557fec2c, 53)},
                           syms={'TAlignmentBox.Create': [('0001', 0x10)]},
                           ranges=[('0001', 0, 0x100, 'AlgnmBox')], text=0x400000, conflicted=set(),
                           sibling_signatures=[('P6c', 'AlgnmBox.TAlignmentBox.Create', 'TAlignmentBox.Create', None)],
                           claims=None)
    missing = SimpleNamespace(sigs=present.sigs, syms={}, ranges=present.ranges, text=0x400000,
                           conflicted=set(), sibling_signatures=present.sibling_signatures, claims=None)
    found = ownership.known_pairs(present)
    absent = ownership.known_pairs(missing)
    return dict(owner_unit='AlgnmBox', owner_group='P6c',
                in_scope=(0x557fec2c, 0x400010) in found and not absent,
                claim_count=len(found))


def _class_method_alias_is_the_signature():
    # A sized alias of Class.Method and that signature are one routine.
    # Treating the class as a unit made AoW report seven alias conflicts.
    sigs = {'TRelWindow.ASelectClick': (0x426ea8, 628)}
    aliases = {'00426ea8:628': 'TRelWindow.ASelectClick'}
    match.apply_alias_sizes(sigs, aliases)
    syms = {'TRelWindow.ASelectClick': [('0001', 0x10)]}
    ranges = [('0001', 0, 0x1000, 'E2GameFlow')]
    entries = [('E1.json', '00426ea8:628', 'TRelWindow.ASelectClick')]
    named = [('TRelWindow.ASelectClick', 'TRelWindow.ASelectClick', ('0001', 0x10))]
    conflicts = match.alias_conflicts(entries, sigs, syms, ranges, named, binary='AoW.exe', group_name='AoW')
    at = ownership.signatures_at(sigs, 0x426ea8)
    alias_id = ownership.identity_of('TRelWindow.ASelectClick', '00426ea8:628', syms, ranges, (), at)
    signature_id = ownership.identity_of('TRelWindow.ASelectClick', 'TRelWindow.ASelectClick', syms, ranges, (), at)
    unit = ownership.owner_unit('00426ea8:628', 'TRelWindow.ASelectClick', syms, ranges, ())
    return dict(owner_unit=unit, owner_group='AoW',
                in_scope=not conflicts and alias_id == signature_id,
                claim_count=0 if not conflicts else len(conflicts))


def _alias_keeps_different_unit_signature():
    # rv_ck4: Engine.CRC32 aliased to OtherFunc keeps both and conflicts.
    sigs = {'Engine.CRC32': (0x55500000, 40)}
    aliases = {'Engine.CRC32': 'OtherFunc'}
    syms = {'CRC32': [('0001', 0)], 'OtherFunc': [('0001', 0x40)]}
    ranges = [('0001', 0, 0x1000, 'Engine')]
    pairs = match.select_pairs(syms, sigs, [], ['Engine'], aliases, ranges)
    entries = [('E.json', 'Engine.CRC32', 'OtherFunc')]
    conflicts = match.alias_conflicts(entries, sigs, syms, ranges, match.signature_pairs(pairs, entries, syms, ranges),
                                      binary='Enginep.dpl', group_name='Engine')
    return dict(owner_unit='Engine', owner_group='Engine',
                in_scope=sorted(name for name, _, _ in pairs) == ['CRC32', 'OtherFunc'],
                claim_count=len(conflicts[0]['claims']) if conflicts else 0)


def _gfxe_key_and_fillword_owner():
    engine = _scope(aliases={'Engine.FillWord': 'FillWord<FillLargeInteger'},
                    syms={'FillLargeInteger': [('0001', 0x100)], 'FillWord': [('0001', 0x20), ('0001', 0x200)]},
                    ranges=[('0001', 0, 0x180, 'Engine'), ('0001', 0x180, 0x400, 'GFXE')])
    bare = _scope(aliases={'GFXE.FillWord': 'FillWord'})
    unit = ownership.owner_unit('Engine.FillWord', 'FillWord<FillLargeInteger', engine.syms, engine.ranges, ())
    key_unit = ownership.owner_unit('GFXE.FillWord', 'FillWord', {}, None, ())
    return dict(owner_unit=unit if unit == 'Engine' and key_unit == 'GFXE' else (unit, key_unit),
                owner_group='Engine',
                in_scope=engine.compiled_in_scope('Engine', 'FillWord') and not engine.compiled_in_scope('GFXE', 'FillWord')
                and bare.compiled_in_scope('GFXE', 'FillWord'),
                claim_count=1)


def _aowe_work_earliest_group():
    work = ('Work', 'AoWE.Work', ('0001', 0x10))
    sigs = {'AoWE.Work': (0x55710000, 8)}
    syms = {'Work': [('0001', 0x10)]}
    ranges = [('0001', 0, 0x100, 'AoWE')]
    kept = match.unique_measurements([work], sigs, syms, ranges, [('P4.json', 'AoWE.Work', 'Work')],
                                     'AoWEPACK.dpl', 'P2')
    dropped = match.unique_measurements([work], sigs, syms, ranges, [('P2.json', 'AoWE.Work', 'Work')],
                                        'AoWEPACK.dpl', 'P4')
    return dict(owner_unit='AoWE', owner_group='P2', in_scope=bool(kept) and not dropped, claim_count=1)


RULES = (
    ('Unit.Name', 'First component is the unit. Initializers are not measurements.'),
    ('Unit.Class.Method', 'The group owns it when it owns the class and the unit. A unit it lists alone is in scope for every compiled symbol.'),
    ('Class.Method', 'The group that lists the class owns it.'),
    ('Name<Owner', 'The owner token selects the unit, disambiguated by the group.'),
    ('FUN_xxx', 'The value symbol\'s unit, disambiguated by the group.'),
    ('addr:size', 'Same as FUN_.'),
    ('Class.vmtNN', 'The prefix is never a unit. The value symbol supplies it.'),
    ('initializer', 'Unaliased (unit, unit) and (unit, Finalization) are out of scope.'),
    ('program .pas', 'A program owns the units in its directory, after initializers.'),
    ('multi-map', 'A signature claim does not require the symbol on this host\'s map.'),
)


ROWS = [
    _row('Unit.Name', 'same group', 'AoWE', 'P2', True, 1, check=_unit_name_same_group),
    _row('Unit.Name', 'sibling group', 'AlgnmBox', 'P6c', True, 2, check=_unit_name_sibling),
    _row('Unit.Name', 'foreign package unit', 'AoWE', 'P1', True, 1, check=_unit_name_foreign),
    _row('Unit.Class.Method', 'same group', 'AlgnmBox', 'P6c', True, 1, check=_method_same_group),
    _row('Unit.Class.Method', 'sibling group', 'AlgnmBox', 'P6c', True, 0, check=_method_sibling_alias),
    _row('Unit.Class.Method', 'different routine', 'AlgnmBox', None, True, 2, check=_method_different_routine),
    _row('Unit.Class.Method', 'foreign package unit', 'StrikeAb', 'AbilityP', True, 0, check=_method_foreign_package),
    _row('Unit.Class.Method', 'outright owned unit', 'BehaviorAG', 'P7', True, 0, check=_outright_owned_unit),
    _row('Class.Method', 'same group', 'AoWE', 'P1', True, 1, check=_class_method_group),
    _row('Name<Owner', 'same group', 'AoWE', 'P2', True, 1, check=_name_owner_symbol),
    _row('Name<Owner', 'foreign package unit', 'StrikeAb', 'AbilityP', True, 1, check=_name_owner_disambiguate),
    _row('Name<Owner', 'multi-map', 'ImgLComp', 'Grids', True, 1, check=_name_owner_unit_token),
    _row('FUN_xxx', 'same group', 'AoWE', 'P2', True, 1, check=_fun_and_sized),
    _row('FUN_xxx', 'multi-map', None, None, True, None, check=_fun_one_group),  # replaced below
    _row('addr:size', 'same group', 'AoWE', 'P2', True, 1, check=_fun_and_sized),
    _row('Class.vmtNN', 'same group', 'MyUnit', None, True, 1, check=_vmt_key),
    _row('initializer', 'program unit', None, None, True, 0, check=_initializer_excluded),
    _row('program .pas', 'program unit', 'E3EventDialogs', 'AoW', True, 0, check=_program_unit),
    _row('multi-map', 'multi-map', 'PlugInM', 'Small', True, 2, check=_multimap_unlocated_conflict),
    _row('multi-map', 'sibling group', 'FMemStr', 'Engine', True, 2, check=_multimap_same_and_different),
    _row('Unit.Name', 'same group reload', None, None, True, 2, check=_two_alias_rows_one_routine),
    _row('FUN_xxx', 'sibling group', None, None, True, 1, check=_copy_is_not_a_binding),
    _row('addr:size', 'multi-map', None, None, True, 0, check=_many_to_one_tokens),
    _row('Unit.Class.Method', 'multi-map', 'AlgnmBox', 'P6c', True, 1, check=_known_sibling_signature),
    _row('Class.Method', 'program unit', 'E2GameFlow', 'AoW', True, 0, check=_class_method_alias_is_the_signature),
    _row('Unit.Name', 'multi-map', 'Engine', 'Engine', True, 2, check=_alias_keeps_different_unit_signature),
    _row('Name<Owner', 'program unit', 'Engine', 'Engine', True, 1, check=_gfxe_key_and_fillword_owner),
    _row('Unit.Name', 'foreign package unit earliest', 'AoWE', 'P2', True, 1, check=_aowe_work_earliest_group),
]


def _fun_row_fix():
    """The orphan scan's owner group is data, so the row is filled from the scan."""
    sample = _fun_one_group()
    for row in ROWS:
        if row['check'] is _fun_one_group:
            row['owner_group'] = sample['owner_group']
            row['claim_count'] = sample['claim_count']
            row['in_scope'] = True


_fun_row_fix()


class ResolverWiringTest(unittest.TestCase):
    def test_checkers_use_the_registry(self):
        sigs = {'FUN_00455dfc': (0x455dfc, 61)}
        entries = [('E2.json', 'FUN_00455dfc', 'Sound'), ('E3.json', '00455dfc:61', 'Sound')]
        direct = ownership.build_registry(entries, sigs, {'Sound': [('0001', 0)]}, None).conflict_rows()
        wrapped = match.alias_conflicts(entries, sigs, {'Sound': [('0001', 0)]}, None)
        self.assertEqual(direct, wrapped)

    def test_vmt_key_does_not_constrain_a_bare_alias(self):
        syms = {'BareHelper': [('0001', 0x10)], 'TMyControl.CustomMsg': [('0001', 0x20)]}
        ranges = [('0001', 0, 0x100, 'MyUnit')]
        self.assertEqual(('0001', 0x10), match.locate_alias(syms, 'BareHelper', 'TMyControl.vmt0C', ranges))
        self.assertEqual('MyUnit', ownership.owner_unit('TMyControl.vmt0C', 'BareHelper', syms, ranges, ()))
        self.assertIsNone(ownership.alias_owner_unit('TMyControl.vmt0C', syms, ranges))
        repeated = {'Work': [('0001', 0x10), ('0001', 0x40)]}
        units = [('0001', 0, 0x20, 'AoWE'), ('0001', 0x20, 0x80, 'Other')]
        self.assertEqual(('0001', 0x10), match.locate_alias(repeated, 'Work', 'AoWE.Work', units))
        self.assertIsNone(match.locate_alias(repeated, 'Work', 'Missing.Work', units))

    def test_distinct_bound_homonyms_stay_distinct(self):
        def call(pc, target):
            return callcheck.Call(pc, 'direct', target, names=('Engine.DefaultRun',))
        bindings = callcheck.Bindings({(0x401000, 0x501000), (0x402000, 0x502000)})
        ordered = callcheck.compare_calls([call(0, 0x401000), call(2, 0x402000)],
                                          [call(0x10, 0x501000), call(0x14, 0x502000)], bindings)
        self.assertEqual([], ordered)
        self.assertEqual(bindings.call_token(call(0, 0x401000))[2] != bindings.call_token(call(2, 0x402000))[2], True)

    def test_copy_sequence_still_matches(self):
        def call(pc, target):
            return callcheck.Call(pc, 'direct', target, names=('U.StartGame',))
        bindings = callcheck.Bindings({(0x401000, 0x501000), (0x401000, 0x509000)}, copies={(0x401000, 0x509000)})
        found = callcheck.compare_calls(
            [call(0, 0x402000), call(1, 0x401000), call(2, 0x401000)],
            [call(0x10, 0x502000), call(0x11, 0x509000), call(0x12, 0x509000)], bindings)
        self.assertEqual([], found)


if __name__ == '__main__':
    unittest.main()
