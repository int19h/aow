"""storecheck's names of differing bytes: routines and variables by the map, class data by the exports,
resources by their path, and a map of another link that is refused."""
import contextlib
import io
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import peraw
import storecheck

from .layout_support import pe32
from .test_storage_strict import TREE

MAP = '''\
 Start         Length     Name                   Class
 0001:00000000 %08XH .text                   CODE
 0002:00000000 00000020H .data                   DATA
 0002:00000020 00000010H .bss                    BSS


Detailed map of segments

 0001:00000000 00000040 C=CODE     S=.text    G=(none)   M=System   ACBP=A9
 0001:00000040 000000C0 C=CODE     S=.text    G=(none)   M=Toy      ACBP=A9
 0002:00000000 00000020 C=DATA     S=.data    G=DGROUP   M=Toy      ACBP=A9
 0002:00000020 00000010 C=BSS      S=.bss     G=DGROUP   M=Toy      ACBP=A9

  Address         Publics by Name

 0001:00000080       First

  Address         Publics by Value

 0001:00000080       First
 0001:00000090       TToy.Second
 0002:00000008       Table
 0002:00000024       InBss
 0002:AB5AF488       RandSeed
'''


def toy():
    return pe32([('CODE', 0x100, b'\xc3' * 0x100, 0x60000020), ('DATA', 0x20, b'\x11' * 0x20, 0xc0000040)],
                resource=TREE)


class Names(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix='storecheck-places-'))
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.data = toy()
        self.image = peraw.Image(self.data)
        self.code, self.initialized = (s['file_offset'] for s in self.image.sections[:2])
        self.map = self.dir / 'aowDPlay.map'
        self.map.write_text(MAP % 0x100, encoding='latin1')

    def test_each_kind_of_place(self):
        places = storecheck.Places(self.data, self.map)
        self.assertIsNone(places.problem)
        leaf = next(x for x in peraw.resource_tree(self.image, strict=False)['leaves'] if x['path'][0] == ('id', 16))
        for offset, name in ((0, 'header'), (self.code, 'System'), (self.code + 0x7f, 'Toy+0x3f'),
                             (self.code + 0x80, 'Toy.First'), (self.code + 0x8f, 'Toy.First+0xf'),
                             (self.code + 0x91, 'Toy.TToy.Second+0x1'), (self.code + 0x100, 'CODE raw pad'),
                             (self.initialized + 4, 'Toy+0x4'), (self.initialized + 8, 'Toy.Table'),
                             (self.initialized + 0x20, 'DATA raw pad'),
                             (self.image.rva_to_offset(leaf['data_rva']), 'resource #16/#1/#1033'),
                             (len(self.data), 'past the end')):
            self.assertEqual(places.at(offset), name)

    def test_a_run_is_divided_between_its_places(self):
        places = storecheck.Places(self.data, self.map)
        got = places.summary([(self.code + 0x8e, 4), (self.code + 0x94, 1), (len(self.data) - 1, 3)])
        self.assertEqual([(p['name'], p['differing_bytes']) for p in got[:2]], [('Toy.First', 2), ('Toy.TToy.Second', 3)])
        self.assertEqual(got[0]['file_offset'], self.code + 0x8e)
        self.assertEqual((got[-1]['name'], got[-1]['differing_bytes']), ('past the end', 2))
        self.assertEqual(sum(p['differing_bytes'] for p in got), 8)

    def test_exports_name_what_the_map_does_not(self):
        exports = [peraw.Export(0x1010, 'System..TObject@00000001', 1, 0),
                   peraw.Export(0x1080, 'Toy.Other@00000002', 2, 0), peraw.Export(0x9000000, 'Toy.Gone@00000003', 3, 0)]
        with mock.patch.object(peraw, 'exports', return_value=exports):
            places = storecheck.Places(self.data, self.map)
        self.assertEqual(places.at(self.code + 0x12), 'System..TObject+0x2')
        self.assertEqual(places.at(self.code + 0x80), 'Toy.First')

    def test_a_map_of_another_link_names_nothing(self):
        self.map.write_text(MAP % 0x104, encoding='latin1')
        for path in (self.map, self.dir / 'missing.map'):
            places = storecheck.Places(self.data, path)
            self.assertTrue(places.problem)
            self.assertEqual(places.at(self.code + 0x80), 'CODE+0x80')

    def test_status_names_the_first_places(self):
        original, build = self.dir / 'original', self.dir
        original.mkdir()
        (original / 'aowDPlay.dpl').write_bytes(self.data)
        changed = bytearray(self.data)
        changed[self.code + 0x85] ^= 1
        changed[self.code + 0x86] ^= 1
        (build / 'aowDPlay.dpl').write_bytes(changed)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = storecheck.main(['status', str(build), '--original', str(original), 'aowDPlay'])
        self.assertEqual(code, 1)
        self.assertIn('2 bytes differ (REGRESSION', out.getvalue())
        self.assertIn('Toy.First: 2 bytes, from %#x' % (self.code + 0x85), out.getvalue())


if __name__ == '__main__':
    unittest.main()
