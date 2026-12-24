"""Fits of export hashes: the arithmetic on toy declarations, the source editing, and dcc32's view of a fit."""
from pathlib import Path
import re
import subprocess
import tempfile
import unittest

from exporthash import MASK, Model, SYMBOL, name_hash, predict
from exporthash import fit
import linkclock

INTEGER = dict(name='Integer', **{'import': 0xa04cf560})


def field(name, offset, ref):
    return dict(name=name, kind=13, flags=0, offset=offset, type=ref)


def fit_members(name, mark, ref):
    return [field('FHashFit_h' + mark, 8, ref),
            dict(name='HashFit', kind=17, flags=2, access=['FHashFit_h' + mark, '', ''])]


def symbol(name, kind, ref):
    return dict(name=name, kind=kind, type=ref)


def toy(members=(), extra=()):
    """TThing refers to TOther; V is a variable of type TThing."""
    types = [INTEGER, dict(name='THashFit', kind=17, members=[]),
             dict(name='TOther', kind=7, members=[field('FA', 4, 0)]),
             dict(name='TThing', kind=7, members=[field('FB', 4, 2), *members]), *extra]
    return {'U': dict(types=types, symbols=[symbol('TOther', 18, 2), symbol('TThing', 18, 3), symbol('V', 0, 3)])}


def hashes(units):
    return {k: v for k, (_, v) in predict(units).items()}


class Arithmetic(unittest.TestCase):
    def test_suffix(self):
        for target in (0, 1, 0x7fffffff, 0x80000000, MASK, 0x12345678, name_hash('FHashFit_h')):
            text = fit.suffix(target, 'FHashFit_h')
            self.assertEqual(name_hash('FHashFit_h' + text), target)
            self.assertRegex('FHashFit_h' + text, fit.MARK)

    def test_class_and_its_users(self):
        original = {'U.TOther': 0x11111111, 'U.TThing': 0x22222222,
                    'U.V': (0x22222222 + SYMBOL[0]) & MASK}
        classes, records, others = fit.plan(toy(), original, {})
        self.assertEqual(classes, {('U', 'TOther'): ['TOther'], ('U', 'TThing'): ['TThing']})
        self.assertEqual((records, others), ([], []))
        units = toy(fit_members('TThing', '00000001', 1))
        units['U']['types'][2]['members'] += fit_members('TOther', '00000002', 1)
        names = fit.solve_names(units, original)
        self.assertEqual(sorted(names), ['FHashFit_h00000001', 'FHashFit_h00000002'])
        for t in units['U']['types']:
            for m in t.get('members', ()):
                m['name'] = names.get(m['name'], m['name'])
                if 'access' in m:
                    m['access'][0] = names[m['access'][0]]
        self.assertEqual(hashes(units), original)
        # A second run has nothing to do.
        self.assertEqual(fit.solve_names(units, original), {})
        # TThing's own fit is still needed when TOther gets its original declaration, and TOther's is not.
        right = hashes(toy())
        classes, _, _ = fit.plan(units, dict(original, **{'U.TOther': right['U.TOther']}), {})
        self.assertEqual(list(classes), [('U', 'TThing')])

    def test_one_fit_for_a_recursive_group(self):
        types = [INTEGER, dict(name='THashFit', kind=17, members=[]),
                 dict(name='TA', kind=7, members=[field('F', 4, 3)]),
                 dict(name='TB', kind=7, members=[field('F', 4, 2)])]
        symbols = [symbol('TA', 18, 2), symbol('TB', 18, 3)]
        units = {'U': dict(types=types, symbols=symbols)}
        built = hashes(units)
        original = {k: (v + 0x1234567) & MASK for k, v in built.items()}
        self.assertEqual(fit.plan(units, original, {})[0], {('U', 'TA'): ['TA', 'TB']})
        types[2]['members'] += fit_members('TA', '00000001', 1)
        # An existing fit stays where it is.
        types[3]['members'], types[2]['members'] = (types[3]['members'] + types[2]['members'][1:],
                                                    types[2]['members'][:1])
        self.assertEqual(list(fit.plan(units, original, {})[0]), [('U', 'TB')])
        names = fit.solve_names(units, original)
        types[3]['members'][-1]['access'][0] = names['FHashFit_h00000001']
        self.assertEqual(hashes(units), original)
        # Two separate groups of the original cannot be one here.
        with self.assertRaisesRegex(ValueError, 'separate groups'):
            fit.plan(units, dict(original, **{'U.TA': 5}), {})

    def test_type_names(self):
        def unit(pointer, record):
            types = [INTEGER, dict(name=record, kind=17, members=[]),
                     dict(name='TInfo', kind=17, members=[field('A', 0, 0), field('HashFit', 4, 1)]),
                     dict(name=pointer, kind=6, base=0),
                     dict(name='', kind=9, result=0, convention=0, params=[['P', 1, 3], ['I', 2, 2]]),
                     dict(name='TUser', kind=7, members=[field('F', 4, 2)])]
            symbols = [symbol('Call', 9, 4), symbol('Other', 0, 3), symbol('TUser', 18, 5)]
            return {'U': dict(types=types, symbols=symbols)}
        right = unit('PHidden', 'THidden')
        model = Model(right['U'])
        known = {'U.TInfo': model.type(2)}
        units = unit('PData_HashFit_h00000001', 'THashFit_h00000002')
        original = hashes(right)
        names = fit.solve_names(units, original, known)
        self.assertEqual(len(names), 2)
        self.assertEqual(hashes(unit(names['PData_HashFit_h00000001'], names['THashFit_h00000002'])), original)
        # Two users that need different types.
        with self.assertRaisesRegex(ValueError, 'cannot satisfy'):
            fit.solve_names(units, dict(original, **{'U.Other': 7}), known)


class Variant(unittest.TestCase):
    def test_a_name_for_another_hash_of_a_function(self):
        def unit(mark):
            types = [INTEGER, dict(name='PData_HashFit_h' + mark, kind=6, base=0),
                     dict(name='', kind=9, result=0, convention=0, params=[['Self', 1, 3], ['P', 1, 1]]),
                     dict(name='IThing', kind=15, members=[dict(name='Run', kind=14, flags=66, slot=3, type=2)]),
                     dict(name='', kind=9, result=3, convention=0, params=[]),
                     dict(name='', kind=9, result=0, convention=0, params=[['A', 1, 0]])]
            symbols = [symbol('IThing', 18, 3), symbol('Get', 9, 4), symbol('V', 0, 3), symbol('Two', 9, 5)]
            return {'U': dict(types=types, symbols=symbols)}
        units = unit('00000001')
        original = hashes(units)
        for name in ('U.Get', 'U.V'):
            old, new = fit.variant_name(units, original, {}, name, 0xAC9CF96C)
            self.assertEqual(old, 'PData_HashFit_h00000001')
            changed = hashes(unit(new[-8:]))
            self.assertEqual(changed[name], 0xAC9CF96C)
            self.assertEqual(changed['U.Two'], original['U.Two'])
        with self.assertRaisesRegex(ValueError, 'has parameters'):
            fit.variant_name(units, original, {}, 'U.Two', 1)


UNIT = '''unit Toy;

interface

uses Classes;

{ The type of the comment does not count. }
type
  TInfo = record
    A: Integer;
    case Integer of
      0: (B: Integer);
      1: (C: Integer);
  end;
  TPlain = record A: Integer end;
  TLater = class;
  TThing = class(TPersistent)
  private
    FA: Integer; { not the end; }
    FS: string;
  public
    procedure Run; virtual;
  published
    property A: Integer read FA;
  end; { TThing }
  TEmpty = class(TThing);
  TLater = class(TThing)
  private
    FB: TInfo;
    FI: IUnknown;
    procedure Run; override;
  end;

procedure Use(const Info: TInfo; Plain: TPlain);

implementation

procedure TThing.Run; begin FA := 1; end;
procedure TLater.Run; begin inherited Run; FB.B := 2; end;
procedure Use(const Info: TInfo; Plain: TPlain);
var T: TLater;
begin T := TLater.Create; T.FB := Info; T.A.ToString; end;

end.
'''.replace(' T.A.ToString;', ' T.Run; T.Free;').replace('\n', '\r\n')


class SourceText(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.path = Path(self.folder.name) / 'Toy.pas'
        self.path.write_bytes(UNIT.encode('ascii'))

    def add_all(self):
        source = fit.Source(self.folder.name)
        source.add('Toy', 'TThing', '00000001')
        source.add('Toy', 'TEmpty', '00000002')
        source.add('Toy', 'TLater', '00000003')
        source.add_to_record('Toy', 'TInfo', '00000004')
        source.add_to_record('Toy', 'TPlain', '00000005')
        source.share('Toy')
        source.write()
        return self.path.read_bytes().decode('ascii')

    def test_lines_stay_and_removal_restores_the_text(self):
        text = self.add_all()
        self.assertEqual(text.count('\r\n'), UNIT.count('\r\n'))
        self.assertEqual(text.count(fit.NOTE), 5)
        self.assertEqual(len(fit.MARK.findall(text)), 2 * 3 + 2 * 2)
        self.assertEqual(text.count(fit.SHARED), 1)
        self.assertIn('type' + fit.SHARED, text)
        source = fit.Source(self.folder.name)
        self.assertEqual(next(source.provisional()), '00000006')
        for name in ('TThing', 'TEmpty', 'TLater', 'TInfo', 'TPlain'):
            source.remove('Toy', name)
        source.share('Toy')
        source.write()
        restored = self.path.read_bytes().decode('ascii')
        self.assertNotRegex(restored, 'HashFit')
        self.assertEqual(re.sub(r'\s+|;', '', restored), re.sub(r'\s+|;', '', UNIT).replace(
            'TEmpty=class(TThing)', 'TEmpty=class(TThing)end'))

    def test_rename(self):
        self.add_all()
        source = fit.Source(self.folder.name)
        source.rename({'FHashFit_h00000001': 'FHashFit_hABCDEFGH'})
        source.write()
        text = self.path.read_text('ascii')
        self.assertEqual(text.count('FHashFit_hABCDEFGH'), 2)
        self.assertNotIn('FHashFit_h00000001', text)
        self.assertEqual(text.count('00000003'), 2)

    @unittest.skipUnless(linkclock.DCC32.exists(), 'needs Delphi 3.02')
    def test_the_compiler_only_sees_other_hashes(self):
        def build():
            out = Path(self.folder.name) / 'out'
            out.mkdir(exist_ok=True)
            (Path(self.folder.name) / 'Host.dpk').write_text('package Host;\r\nrequires vcl30;\r\ncontains Toy;\r\nend.\r\n')
            lib = linkclock.DCC32.parent.parent / 'LIB'
            done = subprocess.run([linkclock.DCC32, '-B', '-GD', '-Q', '-U' + str(lib), '-N' + str(out),
                                   '-LE' + str(out), '-LN' + str(out), 'Host.dpk'], cwd=self.folder.name,
                                  capture_output=True)
            self.assertEqual(done.returncode, 0, done.stdout[-600:])
            return (out / 'Host.dpl').read_bytes(), (out / 'Host.map').read_bytes()
        plain = build()
        self.add_all()
        fitted = build()
        self.assertEqual(plain[1], fitted[1])                       # map: every address
        self.assertEqual(len(plain[0]), len(fitted[0]))
        digits = {i for image in (plain[0], fitted[0])
                  for m in re.finditer(rb'@[0-9A-F]{8}\0', image) for i in range(*m.span())}
        other = [i for i, (a, b) in enumerate(zip(plain[0], fitted[0])) if a != b and i not in digits]
        self.assertEqual(other[4:], [], 'only the time stamp may differ')
        names = [sorted(re.findall(rb'(Toy\.[\w.]+)@', image)) for image in (plain[0], fitted[0])]
        self.assertEqual(names[0], names[1])
        self.assertNotEqual(plain[0], fitted[0])


if __name__ == '__main__':
    unittest.main()
