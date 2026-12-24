"""pescan.py: every import descriptor counts, and Delphi 3 export names give units and classes."""
import struct
import unittest
from pathlib import Path
import tempfile

import modules
import peraw
import pescan

from .layout_support import pe32

GAME = modules.GAME


class Imports(unittest.TestCase):
    def test_repeated_descriptors_of_one_dll(self):
        rva, blob = 0x2000, bytearray(0x200)
        struct.pack_into('<5I', blob, 0, 0x2080, 0, 0, 0x2100, 0x2080)
        struct.pack_into('<5I', blob, 20, 0x2090, 0, 0, 0x2100, 0x2090)
        struct.pack_into('<3I', blob, 0x80, 0x2110, 0x2120, 0)
        struct.pack_into('<2I', blob, 0x90, 0x80000007, 0)
        blob[0x100:0x10e] = b'kernel32.dll\0\0'
        blob[0x112:0x118] = b'Sleep\0'
        blob[0x122:0x127] = b'Beep\0'
        data = bytearray(pe32([('CODE', 0x10, b'\xc3' * 0x10, 0x60000020),
                               ('.idata', len(blob), bytes(blob), 0xc0000040)]))
        struct.pack_into('<II', data, 0x98 + 96 + 8, rva, 60)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'a.dll'
            path.write_bytes(data)
            self.assertEqual(dict(pescan.parse(path)['imports']), {'kernel32.dll': ['Sleep', 'Beep', '#7']})

    @unittest.skipUnless((GAME / 'Gfxepack.dpl').is_file(), 'needs the installed game')
    def test_game_modules(self):
        for name in ('Gfxepack.dpl', 'AoWEPACK.dpl', 'AoW.exe'):
            with self.subTest(module=name):
                want = {}
                for entry in peraw.file_imports(GAME / name):
                    want.setdefault(entry.dll, []).extend(i.name or '#%d' % i.ordinal for i in entry.imports)
                self.assertEqual(dict(pescan.parse(GAME / name)['imports']), want)


class Exports(unittest.TestCase):
    def test_types_are_not_classes(self):
        units, classes = pescan.units_and_classes([
            'StrikeAb..TStrikeAbility@3C7ECDE7', 'StrikeAb.TStrikeAbility@23EDC2EF', 'StrikeAb.TStrikeAbility.Create@23EDC2EF',
            'StrikeAb..TKind@00000001', 'UnitAb.THidden.Run@00000002', 'UnitAb.Register@00000003',
            'UnitAb.@Helper@00000004', '@GetPackageInfoTable', 'Initialize'])
        self.assertEqual(dict(units), {'StrikeAb': 4, 'UnitAb': 3})
        self.assertEqual(classes, {('StrikeAb', 'TStrikeAbility'), ('UnitAb', 'THidden')})

    @unittest.skipUnless((GAME / 'AbilityP.dpl').is_file(), 'needs the installed game')
    def test_abilityp(self):
        units, classes = pescan.units_and_classes(pescan.parse(GAME / 'AbilityP.dpl')['exports'])
        self.assertIn('StrikeAb', units)
        self.assertIn(('StrikeAb', 'TStrikeAbility'), classes)


if __name__ == '__main__':
    unittest.main()
