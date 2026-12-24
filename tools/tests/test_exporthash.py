"""Toy declarations compiled with Delphi 3.02. No installed compiler needed."""
import sys
import unittest
from copy import deepcopy

from exporthash import MASK, Model, SYMBOL, TYPE, name_hash, predict, signature
from exporthash.directplay import char_array, prefix_delta, record
from exporthash.search import combinations, prepared_units, solve


def imported(name, value):
    return {'name': name, 'import': value}


def method(name, slot, index):
    return dict(name=name, kind=14, flags=66, slot=slot, type=index)


def routine(result, convention, params, name=''):
    return dict(name=name, kind=9, method=not name, result=result,
                convention=convention, params=params)


def symbol(name, kind, ref):
    return dict(name=name, kind=kind, type=ref)


INTEGER = imported('Integer', 0xa04cf560)
VOID = dict(name='', kind=0)


class Fingerprints(unittest.TestCase):
    def test_compiled_types_and_constants(self):
        # HP.dpl, unit HU. TRange = -2..6; TBytes = array[TRange] of Byte;
        # TSmall = string[11]; IFoo = interface(IUnknown) end;
        # TImpl = class(TInterfacedObject, IFoo) end;
        types = [INTEGER, dict(kind=5, size=4, bounds=[-2147483648, 2147483647], base=1),
                 dict(kind=5, name='TRange', size=1, bounds=[-2, 6], base=1),
                 imported('Byte', 0xcdadd063), dict(kind=16, name='TBytes', index=2, element=3),
                 dict(kind=12, name='TSmall', size=12), dict(kind=10, name='Double', format=[2, 0]),
                 dict(kind=15, name='IFoo', members=[]),
                 dict(kind=7, name='TImpl', members=[], implements=[[7, 12]]),
                 imported('AnsiString', 0x44481a84)]
        symbols = [symbol('TRange', 18, 2), symbol('A', 0, 4), symbol('B', 0, 5),
                   symbol('F', 0, 6), symbol('TImpl', 18, 8),
                   # HU.dcu stores the fingerprints of absolute variables and constants.
                   # AbsR: TRange absolute R; AbsN: Integer absolute $1234;
                   # const K = Integer(73); L = 'abc';
                   dict(symbol('AbsR', 4, 2), constant='R'),
                   dict(symbol('AbsN', 4, 0), constant=0x1234),
                   dict(symbol('K', 6, 0), constant=73),
                   dict(symbol('L', 6, 9), constant='abc')]
        hashes = predict({'HU': dict(types=types, symbols=symbols)})
        self.assertEqual([v for _, v in hashes.values()],
                         [0x6242ab55, 0x624aff61, 0x58136b63, 0x55e639c9, 0xf99a6a35,
                          0xdcf4e8e1, 0x1aff44ce, 0x48c19f01, 0xecbd3842])

    def test_anonymous_and_imported_nodes(self):
        types = [dict(name='.1', kind=0), INTEGER, routine(0, 0, [
            ['X', 1, 1], ['Result', 0, 999], ['ignored', 2, 999]], '.2')]
        graph = dict(types=types, symbols=[symbol('P', 9, 2), symbol('Alias', 18, 1),
                                          symbol('hu', 9, 2)])
        hashes = predict({'HU': graph})
        self.assertEqual(hashes['HU.P'][1], 0xa03dac8a)
        self.assertEqual(hashes['HU.Alias'], ('type', 0xa04cf560))
        self.assertEqual(hashes['HU.hu'][1], 0)
        self.assertEqual(signature(1, 0, [(0, 3), (1, 2)]), 1)
        self.assertEqual(types[0]['name'], '.1')
        with self.assertRaisesRegex(ValueError, 'bounds'):
            Model(dict(types=[dict(kind=5)]))

    def test_ignored_edges(self):
        prop = dict(kind=17, name='P', flags=2, type=1, access=['F', '', ''])
        types = [dict(kind=15, name='IFoo', members=[prop], implements=[[1, 12]]),
                 dict(kind=7, name='TUnvisited', members=[])]
        m = Model(dict(types=types))
        m.type(0)
        self.assertNotIn(1, m.values)

    @unittest.skipUnless(sys.platform == 'win32', 'Windows compiler reader')
    def test_reader_bytes(self):
        from exporthash.frontend import Reader
        # No live compiler. Simulate the signature header and two unnamed accessors.
        reader = Reader(None)
        page = bytearray(4096)
        reader.pages[0] = page
        page[64] = 9
        page[64+16] = 128
        page[64+24] = 0xff
        t = reader.types[reader.type(64)]
        self.assertEqual(t['convention'], -1)
        # A synthetic signed byte with a compensating result offset must give
        # the compiled value for procedure P(X: Integer) in HU.
        self.assertEqual((SYMBOL[9] + signature(TYPE[0]+59, t['convention'],
                                                [(1, INTEGER['import'])])) & MASK, 0xa03dac8a)
        page[160], page[164], page[224], page[236] = 14, 1, 13, 1
        read, write = reader.accessor(160), reader.accessor(224)
        self.assertEqual((read, write), (97, 101))
        # These numeric tokens equal the identifiers in the compiled toy
        # TAccess = class private a,e: Integer; public property Test: Integer read a write e; end;
        fields = [dict(kind=13, type=0, flags=0, offset=i) for i in (4, 8)]
        prop = dict(kind=17, flags=2, access=[read, write, ''])
        obj = dict(name='TAccess', kind=7, members=fields + [prop])
        self.assertEqual(Model(dict(types=[INTEGER, obj])).type(1), 0x8326217c)
        page[164:166] = b'\xff\xff'
        self.assertEqual(reader.accessor(160), -97)


    def test_symbol_dispatch(self):
        # The signature sentinel differs from a procedure returning void.
        graph = dict(types=[VOID, routine(0, 0, [], 'TProc')],
                     symbols=[dict(name='Other', kind=12),
                              symbol('Empty', 9, 0), symbol('Proc', 9, 1)])
        hashes = predict({'HU': graph})
        self.assertEqual(hashes['HU.Other'][1], 0)
        self.assertEqual(hashes['HU.Empty'][1], SYMBOL[9])
        self.assertEqual(hashes['HU.Proc'][1], (SYMBOL[9] + TYPE[0]) & MASK)
        built = {k: v for k, (_, v) in hashes.items()}
        self.assertEqual(solve({'HU': graph}, built, built), {})

    def test_member_inputs(self):
        field = dict(kind=13, name='F', type=0, offset=4, flags=0)
        prop = dict(kind=17, name='P', access=['F', 'SetP', 'False'], flags=2)
        obj = dict(name='TObj', kind=7, members=[field, prop])
        graph = dict(types=[INTEGER, obj], symbols=[])
        original = Model(graph).type(1)
        field['name'], prop['name'] = 'Other', 'OtherProp'
        self.assertEqual(Model(graph).type(1), original)
        prop['flags'] |= 0x20
        prop['access'][1] = 'setP'
        field['flags'] = 4
        delta = 25 * 4 + 5 * (0x20 + 3 * (name_hash('setP') - name_hash('SetP')))
        self.assertEqual(Model(graph).type(1), (original + delta) & MASK)

    def test_interface_self_and_record(self):
        # TRec = record f: Integer; b: Byte end;
        # IFoo = interface(IUnknown)
        #   function f(i: Integer; var a: DWORD; const b: TRec): HRESULT; stdcall;
        # end;
        fields = [dict(kind=13, name='f', type=0, offset=0, flags=2, slot=-6),
                  dict(kind=13, name='b', type=1, offset=4, flags=2, slot=-6)]
        types = [INTEGER, imported('Byte', 0xcdadd063),
                 dict(kind=17, name='TRec', members=fields),
                 dict(kind=15, name='IFoo', members=[method('f', 3, 4)]),
                 routine(0, 3, [('Self', 1, 3), ('i', 1, 0), ('a', 2, 0), ('b', 2, 2)])]
        graph = dict(types=types, symbols=[symbol('A', 0, 2), symbol('IFoo', 18, 3)])
        hashes = predict({'HU': graph})
        self.assertEqual(hashes['HU.A'], ('variable', 0xdbfe39ce))
        self.assertEqual(hashes['HU.IFoo'], ('interface', 0xf82820f6))
        types[3]['members'][0]['name'] = 'Renamed'
        self.assertEqual(hashes, predict({'HU': graph}))

    def test_callback_wide_strings_and_calling_conventions(self):
        # TCallback = function(a: Integer; const b: TRec): BOOL; stdcall;
        # TRec here contains two Integers. The second interface method
        # takes untyped var, const, out and typed arguments, using cdecl.
        rec = record('TRec', [(0, INTEGER['import']), (4, INTEGER['import'])])
        types = [INTEGER, imported('TRec', rec), imported('LongBool', 0x2cc15ca2),
                 routine(2, 3, [('a', 1, 0), ('b', 2, 1)], 'TCallback'),
                 imported('PWideChar', 0x9b243bca), imported('WideString', 0xee2758fa),
                 VOID, imported('IUnknown', 0x9810cd45), imported('PByte', 0xcac71009),
                 imported('String', 0x44481a84),
                 dict(name='ITest', kind=15, members=[method('Test', 3, 11), method('Foo', 4, 12)]),
                 routine(0, 3, [('Self', 1, 10), ('a', 1, 0), ('b', 2, 0), ('c', 1, 0),
                                ('d', 2, 0), ('e', 2, 1), ('f', 1, 4), ('g', 1, 5), ('h', 1, 3)]),
                 routine(6, 1, [('Self', 1, 10), ('x', 2, 6), ('y', 2, 6), ('z', 2, 6),
                                ('unk', 1, 7), ('pw', 1, 4), ('hwnd', 1, 0), ('by', 1, 8),
                                ('ws', 1, 5), ('a', 1, 9)])]
        graph = dict(types=types, symbols=[symbol('CB', 0, 3), symbol('W', 0, 5),
                                          symbol('ITest', 18, 10)])
        values = predict({'HU': graph})
        self.assertEqual(values['HU.CB'][1], 0xce7964bb)
        self.assertEqual(values['HU.W'][1], 0xee40bf08)
        self.assertEqual(values['HU.ITest'][1], 0x2a4978fa)
        model = Model(graph)
        full = model.type(10)
        delta = prefix_delta(graph, model, types[10], 1)
        types[10]['members'].pop(0)
        self.assertEqual((full + delta) & MASK, Model(graph).type(10))

    def test_property_and_metaclass(self):
        # TObj = class private F: Integer; public property X: Integer read F write F; end;
        field = dict(name='F', kind=13, flags=0, offset=4, type=0, slot=-6)
        prop = dict(name='X', kind=17, flags=2, access=['F', 'F', ''])
        types = [INTEGER, dict(name='TObj', kind=7, members=[field, prop]),
                 dict(name='', kind=8, base=1)]
        unit = dict(types=types, symbols=[symbol('.TObj', 7, 2), symbol('TObj', 18, 1)])
        original = predict({'HU': unit})
        self.assertEqual(original['HU.TObj'][1], 0xccb16706)
        self.assertEqual(original['HU..TObj'][1], 0x90d237df)
        prop['name'] = 'Y'
        self.assertEqual(predict({'HU': unit}), original)
        field['flags'] = 2
        changed = predict({'HU': unit})
        self.assertNotEqual(changed, original)
        answers = solve({'HU': unit}, {k: v for k, (_, v) in changed.items()},
                        {k: v for k, (_, v) in original.items()})
        self.assertIn('TObj.F private', answers['HU.TObj']['candidates'])
        self.assertEqual(answers['HU..TObj']['residual'], 0)

    def test_resource_string_passes(self):
        graph = dict(types=[], symbols=[dict(kind=21, name='R', referenced=True),
                                        dict(kind=21, name='S', referenced=False)])
        values = predict({'HU': graph})
        self.assertEqual(values['HU.R'][1], 0x8276fcc3)
        self.assertEqual(values['HU.S'][1], 0x04ecfcc5)

    def test_routine_and_array(self):
        self.assertEqual((name_hash('TAr') + char_array(32)) & MASK, 0xb6121816)
        self.assertEqual((SYMBOL[9] + signature(TYPE[0], 0, [(1, INTEGER['import'])])) & MASK,
                         0xa03dac8a)

    def test_cycle(self):
        types = [dict(name='A', kind=6, base=1), dict(name='B', kind=6, base=0)]
        model = Model(dict(types=types, symbols=[]))
        common = 2*TYPE[6] + name_hash('A') + name_hash('B')
        for i, name in enumerate(('A', 'B')):
            self.assertEqual(model.type(i), (common + name_hash(name)) & MASK)

    def test_solver_connects_a_callback_and_its_owner(self):
        types = [VOID, dict(kind=7, name='TBase', members=[]),
                 routine(0, 0, [['Sender', 1, 1]], 'TEvent'),
                 dict(kind=7, name='TOwner', members=[
                     dict(kind=13, name='Event', type=2, flags=0, slot=-6, offset=4)])]
        graph = dict(types=types, symbols=[symbol('TEvent', 18, 2), symbol('TOwner', 18, 3)])

        def hashes():
            return {k: v for k, (_, v) in predict({'HU': graph}).items()}

        built = hashes()
        types[2]['params'][0][2] = 3
        target = hashes()
        types[2]['params'][0][2] = 1
        answers = solve({'HU': graph}, built, target)
        for key in target:
            self.assertIn('TEvent.Sender -> TOwner', answers[key]['candidates'])
        self.assertEqual(hashes(), built)

    def test_no_cycle_leak_to_dependent_symbols(self):
        types = [VOID, dict(kind=7, name='TBase', members=[]),
                 routine(0, 0, [['Sender', 1, 1]], 'TEvent'),
                 dict(kind=7, name='TOwner', members=[
                     dict(kind=13, name='Event', type=2, flags=0, offset=4)])]
        graph = dict(types=types, symbols=[symbol('TEvent', 18, 2), symbol('TOwner', 18, 3),
                                          symbol('V', 0, 3), symbol('C', 8, 3)])
        built = {k: v for k, (_, v) in predict({'HU': graph}).items()}
        goal = deepcopy(graph)
        goal['types'][2]['params'][0][2] = 3
        for s in goal['symbols'][2:]:
            s['type'] = 1
        target = {k: v for k, (_, v) in predict({'HU': goal}).items()}
        answers = solve({'HU': graph}, built, target)
        self.assertEqual(answers['HU.V']['candidates'], [])
        self.assertEqual(answers['HU.C']['candidates'], [])
        self.assertIn('TEvent.Sender -> TOwner', answers['HU.TEvent']['candidates'])

    def test_pinned_and_unpinned_group(self):
        field = dict(kind=13, name='F', type=0, offset=4, flags=0)
        types = [INTEGER, dict(kind=7, name='TObj', members=[field])]
        graph = dict(types=types, symbols=[symbol('V', 0, 1), symbol('TObj', 18, 1)])
        built = {k: v for k, (_, v) in predict({'HU': graph}).items()}
        field['flags'] = 2
        target = {k: v for k, (_, v) in predict({'HU': graph}).items()}
        field['flags'] = 0
        target['HU.TObj'] = built['HU.TObj']
        self.assertFalse(solve({'HU': graph}, built, target)['HU.V']['candidates'])
        del target['HU.TObj']
        self.assertIn('TObj.F public', solve({'HU': graph}, built, target)['HU.V']['candidates'])
        self.assertEqual(field['flags'], 0)

    def test_replay_checks_real_effect(self):
        # A shared method signature makes a single argument edit affect both
        # entries. A local delta alone would accept the first method.
        types = [VOID, INTEGER, routine(0, 0, [['X', 1, 1]]),
                 dict(kind=15, name='IFoo', members=[method('A', 3, 2), method('B', 4, 2)])]
        graph = dict(types=types, symbols=[symbol('IFoo', 18, 3)])
        built = {k: v for k, (_, v) in predict({'HU': graph}).items()}
        goal = deepcopy(graph)
        goal['types'].append(routine(0, 0, [['X', 2, 1]]))
        goal['types'][3]['members'][0]['type'] = 4
        target = {k: v for k, (_, v) in predict({'HU': goal}).items()}
        self.assertFalse(solve({'HU': graph}, built, target)['HU.IFoo']['candidates'])
        types.append(routine(0, 0, [['X', 1, 1]]))
        types[3]['members'][0]['type'] = 4
        self.assertIn('IFoo.A.X var/out', solve({'HU': graph}, built, target)['HU.IFoo']['candidates'])

    def test_directplay_replay(self):
        from exporthash.directplay import replay_matches
        from exporthash.search import Dependencies
        types = [INTEGER, routine(0, 3, [['Self', 1, 2], ['X', 1, 0]]),
                 dict(kind=15, name='IFoo', members=[method('A', 3, 1)])]
        graph = dict(types=types, symbols=[symbol('IFoo', 18, 2)])
        target = Model(graph).type(2)
        model = Dependencies(graph, {2: target})
        candidates = [('wrong',), ('same',)]
        options = {'wrong': [(1, 1, 1)], 'same': [(1, 1, INTEGER['import'])]}
        self.assertEqual(list(replay_matches(model, 'HU', 2, options, candidates, target)), ['same'])


    def test_search_preserves_collisions_and_wraps(self):
        groups = [[(MASK, 'var'), (MASK, 'const')], [(3, 'alternate'), (0, '')]]
        self.assertCountEqual(list(combinations(groups, 2)),
                              [('var', 'alternate'), ('const', 'alternate')])
        self.assertEqual(list(combinations(groups, 1)), [])


class SolverConstraints(unittest.TestCase):
    @staticmethod
    def hashes(graph):
        return {k: v for k, (_, v) in predict({'U': graph}).items()}

    @staticmethod
    def aliases():
        field = dict(kind=13, name='F', type=0, offset=4, flags=2)
        owner = dict(kind=7, name='T1', members=[field])
        return dict(types=[INTEGER, owner], symbols=[symbol('T1', 18, 1), symbol('T2', 18, 1)])

    def test_original_only_alias_does_not_pin_owner(self):
        graph = self.aliases()
        fields = [dict(kind=13, name='Ref', type=1, offset=4, flags=0),
                  dict(kind=13, name='G', type=0, offset=8, flags=0)]
        graph['types'].append(dict(kind=7, name='T3', members=fields))
        graph['symbols'].append(symbol('T3', 18, 2))
        built = self.hashes(graph)
        del built['U.T2']
        goal = deepcopy(graph)
        goal['types'][1]['members'][0]['flags'] = 0
        shipped = self.hashes(goal)
        shipped['U.T2'] = (shipped['U.T1'] - 2) & MASK
        for _ in range(2):
            answers = solve({'U': graph}, built, shipped)
            self.assertEqual(answers['U.T1']['candidates'], ['T1.F private'])
            self.assertEqual(answers['U.T3']['residual'], 0)
            self.assertEqual(answers['U.T3']['candidates'], [])
            graph['symbols'].reverse()

    def test_alias_conflicts_in_either_order(self):
        graph = self.aliases()
        graph['types'][1]['members'][0]['flags'] = 0
        built = self.hashes(graph)
        shipped = dict(built)
        shipped['U.T2'] += 10
        for _ in range(2):
            units = {'U': graph}
            _, model, _ = next(prepared_units(units, built, shipped))
            self.assertIsNone(model.targets[1])
            self.assertEqual(model.type(1), built['U.T1'])
            self.assertEqual(solve(units, built, shipped)['U.T2']['candidates'], [])
            graph['symbols'].reverse()
        shipped['U.T1'] = shipped['U.T2']
        for result in solve(units, built, shipped).values():
            self.assertEqual(result['candidates'], ['T1.F public'])

    def test_shared_record_rename_preserves_exact_routine(self):
        rec = dict(kind=17, name='TRec', members=[
            dict(kind=13, name='A', type=1, offset=0, flags=2)])
        proc = dict(kind=9, name='', method=False, result=0, convention=0, params=[['x', 1, 2]])
        graph = dict(types=[VOID, INTEGER, rec, proc, deepcopy(proc)],
                     symbols=[symbol('P1', 9, 3), symbol('P2', 9, 4)])
        built = self.hashes(graph)
        renamed = deepcopy(graph)
        renamed['types'][2]['name'] = 'PRec'
        shipped = self.hashes(renamed)
        allowed = solve({'U': graph}, built, shipped)
        self.assertIn('x type spelling PRec', allowed['U.P2']['candidates'])
        shipped['U.P1'] = built['U.P1']
        self.assertEqual(solve({'U': graph}, built, shipped)['U.P2']['candidates'], [])

    def test_pin_does_not_mask_regression_in_variable(self):
        graph = self.aliases()
        graph['symbols'][1] = symbol('V', 0, 1)
        built = self.hashes(graph)
        goal = deepcopy(graph)
        goal['types'][1]['members'][0]['flags'] = 0
        shipped = self.hashes(goal)
        shipped['U.V'] = built['U.V']
        self.assertEqual(solve({'U': graph}, built, shipped)['U.T1']['candidates'], [])

    @staticmethod
    def interface(name, properties):
        # IP.dpl, unit IU. GetX: Integer and Bar are stdcall methods in
        # slots 3 and 4. Each intervening property reads GetX.
        members = [method('GetX', 3, 2)]
        members.extend(dict(name=p, kind=17, flags=2, slot=-6, access=['GetX', '', ''])
                       for p in properties)
        members.append(method('Bar', 4, 3))
        return dict(types=[VOID, INTEGER, routine(1, 3, [['Self', 1, 4]]),
                           routine(0, 3, [['Self', 1, 4]]),
                           dict(kind=15, name=name, members=members)],
                    symbols=[symbol(name, 18, 4)])

    def test_interface_properties_do_not_consume_slots(self):
        compiled = [('IFooPlain', '', 0xe8071b5b), ('IFooWith1', 'X', 0xde91a843),
                    ('IFooWith2', 'XY', 0x9562899f)]
        for name, props, digest in compiled:
            graph = self.interface(name, props)
            self.assertEqual(predict({'IU': graph})['IU.' + name][1], digest)
        # Hold the type name and recursive Self fixed while removing properties.
        key = 'IU.IFooPlain'
        for props, edit in [('X', 'omit X'), ('XY', 'omit X, Y')]:
            units = {'IU': self.interface('IFooPlain', props)}
            built = {key: predict(units)[key][1]}
            answers = solve(units, built, {key: 0xe8071b5b})
            self.assertEqual(answers[key]['candidates'], ['IFooPlain.' + edit])
            # A duplicated slot 3 for Bar would subtract 5 from the final fold.
            wrong = solve(units, built, {key: 0xe8071b5b - 5})
            self.assertEqual(wrong[key]['candidates'], [])

    def test_prefix_stops_before_invalid_result_reference(self):
        proc = routine(0, 3, [['Self', 1, 3], ['X', 1, 1], ['Result', 0, 999]])
        iface = dict(name='IFoo', kind=15, members=[method('M', 3, 2)])
        graph = dict(types=[VOID, INTEGER, proc, iface], symbols=[symbol('IFoo', 18, 3)])
        model = Model(graph)
        full = model.type(3)
        delta = prefix_delta(graph, model, model.types[3], 1)
        empty = Model(dict(types=[dict(iface, members=[])])).type(0)
        self.assertEqual((full + delta) & MASK, empty)
