"""Controls of the strict stored-data result and of the stamp step (storecheck.py, stamps.py)."""
import hashlib
import json
import shutil
import struct
import tempfile
import unittest
import unittest.mock
from pathlib import Path

import buildgame
import layout_register
import modules
import peraw
import stamps
import storecheck

from .layout_support import fixture, pe32, resource_section, sha

NEUTRAL = {'schema': 1, 'entries': []}
TREE = {('id', 10): {('name', 'PACKAGEOPTIONS'): {('id', 0): b'options!'},
                     ('name', 'PACKAGEINFO'): {('id', 0): b'info....'}},
        ('id', 16): {('id', 1): {('id', 1033): b'version.'}}}


def synthetic(**options):
    sections = [('CODE', 0x180, bytes(range(256)) + b'\xc3' * 0x80, 0x60000020),
                ('DATA', 0x40, b'\x11' * 0x40, 0xc0000040)]
    return pe32(sections, resource=options.pop('resource', TREE), **options)


class Case(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix='storecheck-'))
        self.addCleanup(shutil.rmtree, self.dir, True)

    def register(self, entries):
        path = self.dir / ('register-%d.json' % len(list(self.dir.glob('register-*'))))
        path.write_text(json.dumps({'schema': 1, 'entries': entries}))
        return layout_register.load(path)

    def check(self, shipped, rebuilt, name='aowDPlay', register=NEUTRAL, raw=None, mode='none', record=None):
        build = self.dir / ('b%d' % len(list(self.dir.glob('b*'))))
        raw_in = rebuilt if raw is None else raw
        map_bytes, patches = b'', ()
        patch_entries = layout_register.post_link_entries(register, storecheck.module_file(name))
        if any(entry.get('resource_id') is not None for entry in patch_entries):
            raw_in = bytearray(raw_in)
            for entry in patch_entries:
                if entry.get('resource_id') is not None:
                    at, _, payload = layout_register.patch_span(entry)
                    raw_in[at:at + len(payload)] = bytes.fromhex(entry['unpatched_hex'])
            raw_in = bytes(raw_in)
        if patch_entries:
            code_sec = next(s for s in peraw.Image(raw_in).sections if s['name'] in ('CODE', '.text'))
            lines = []
            for entry in patch_entries:
                _, reg_va, payload = layout_register.patch_span(entry)
                sym_off = (reg_va - peraw.Image(raw_in).image_base - code_sec['rva']) - entry['symbol_offset']
                end_off = sym_off + entry['symbol_offset'] + len(payload) + len(bytes.fromhex(entry['after_hex']))
                lines.append(' 0001:%08X       %s\r\n 0001:%08X       _NextAfter_%s\r\n' % (
                    sym_off, entry['symbol'], end_off, entry['symbol']))
            map_bytes = ''.join(lines).encode('latin1')
            _, patches = layout_register.apply_post_link_patches(raw_in, map_bytes, patch_entries)
        fixture(build, name, rebuilt, raw=raw_in, mode=mode, record=record, map_bytes=map_bytes, patches=patches)
        original = self.dir / ('o%d' % len(list(self.dir.glob('o*'))))
        original.mkdir()
        (original / storecheck.module_file(name)).write_bytes(shipped)
        return storecheck.strict(name, original / storecheck.module_file(name), build, register,
                                 storecheck.read_manifest(build))

    def offsets(self, result):
        return [(r['file_offset'], r['length']) for r in result['runs']]


class StrictRawLayer(Case):
    def test_45_self_copy_is_verified(self):
        image = synthetic()
        r = self.check(image, image)
        self.assertEqual(r['verdict'], 'VERIFIED')
        self.assertTrue(r['raw_identical'])

    def test_33_header_slack_raw_pad_overlay_hole(self):
        image = synthetic()
        parsed = peraw.Image(image)
        slack = next(s for k, s, e, n in parsed.regions() if k == 'header_slack')
        pad = next(s for k, s, e, n in parsed.regions() if k == 'raw_pad')
        for offset in (slack, pad):
            mutant = bytearray(image)
            mutant[offset] ^= 0xff
            r = self.check(image, bytes(mutant))
            self.assertEqual(r['verdict'], 'DIFFERENT')
            self.assertEqual(self.offsets(r), [(offset, 1)])
            self.assertEqual(r['geometry'], [])
        r = self.check(image, image + b'\x00')
        self.assertEqual(r['verdict'], 'DIFFERENT')
        self.assertEqual(self.offsets(r), [(len(image), 1)])
        holed = synthetic(holes={1: b'\0' * 0x200})
        hole = next(s for k, s, e, n in peraw.Image(holed).regions() if k == 'hole')
        mutant = bytearray(holed)
        mutant[hole + 7] = 0x5a
        r = self.check(holed, bytes(mutant))
        self.assertEqual((r['verdict'], self.offsets(r), r['geometry']), ('DIFFERENT', [(hole + 7, 1)], []))

    def test_34_virtual_size_in_the_header_only(self):
        image = synthetic()
        parsed = peraw.Image(image)
        at = parsed.sections[1]['header_offset'] + 8
        mutant = bytearray(image)
        struct.pack_into('<I', mutant, at, parsed.sections[1]['virtual_size'] + 4)
        r = self.check(image, bytes(mutant))
        self.assertEqual(r['verdict'], 'DIFFERENT')
        self.assertEqual([g['field'] for g in r['geometry']], ['sections[1]'])
        self.assertEqual(self.offsets(r), [(at, 1)])

    def test_38_stale_shipped_hex_is_incomplete(self):
        image = synthetic()
        entry = {'id': 'x', 'kind': 'shipped_content', 'module': 'aowDPlay.dpl', 'source': [], 'evidence': '',
                 'original_sha256': sha(image),
                 'spans': [{'va': 0, 'file_offset': 0x400, 'length': 2, 'shipped_hex': (image[0x400:0x402] + b'').hex()}]}
        r = self.check(image, image, register=self.register([entry]))
        self.assertEqual(r['verdict'], 'VERIFIED')
        self.assertEqual(r['shipped_content'], 2)
        entry['spans'][0]['shipped_hex'] = 'ffff'
        r = self.check(image, image, register=self.register([entry]))
        self.assertEqual(r['verdict'], 'INCOMPLETE')
        self.assertTrue(any('stale register entry' in x for x in r['reasons']))

    def test_37_shipped_content_compared_exactly(self):
        image = synthetic()
        entry = {'id': 'sc', 'kind': 'shipped_content', 'module': 'aowDPlay.dpl', 'source': [], 'evidence': '',
                 'original_sha256': sha(image),
                 'spans': [{'va': 0, 'file_offset': 0x401, 'length': 3, 'shipped_hex': image[0x401:0x404].hex()}]}
        register = self.register([entry])
        for change in (b'\x01\x02\xff', b'\x8a\x04\x24'):
            mutant = bytearray(image)
            mutant[0x401:0x404] = change
            r = self.check(image, bytes(mutant), register=register)
            self.assertEqual(r['verdict'], 'DIFFERENT')
            self.assertEqual(r['shipped_content'], 0)
            self.assertIn('sc', r['register_ids'])

    def test_40_residual_needs_its_rebuilt_value(self):
        image = synthetic()
        span = {'va': 0, 'file_offset': 0x420, 'length': 4, 'shipped_hex': image[0x420:0x424].hex()}
        entry = {'id': 'res', 'kind': 'residual', 'module': 'aowDPlay.dpl', 'source': [], 'evidence': '',
                 'original_sha256': sha(image), 'spans': [dict(span, rebuilt_hex='41424344')]}
        register = self.register([entry])
        good = bytearray(image)
        good[0x420:0x424] = b'ABCD'
        r = self.check(image, bytes(good), register=register)
        self.assertEqual((r['verdict'], r['residual']), ('VERIFIED', 4))
        third = bytearray(image)
        third[0x420:0x424] = b'ABCE'
        self.assertEqual(self.check(image, bytes(third), register=register)['verdict'], 'DIFFERENT')
        r = self.check(image, image, register=register)
        self.assertEqual(r['verdict'], 'INCOMPLETE')
        unwritten = self.register([dict(entry, spans=[span])])
        self.assertEqual(self.check(image, bytes(good), register=unwritten)['verdict'], 'DIFFERENT')


class StampStep(Case):
    def raw_and_original(self, **options):
        original = synthetic(**options)
        raw = bytearray(original)
        for offset in peraw.stamp_fields(peraw.Image(original)).values():
            struct.pack_into('<I', raw, offset, 0x2A000000)
        return original, bytes(raw)

    def deliver(self, original, raw, name='aowDPlay'):
        folder = self.dir / ('d%d' % len(list(self.dir.glob('d*'))))
        folder.mkdir()
        (folder / 'raw.dpl').write_bytes(raw)
        (folder / 'orig.dpl').write_bytes(original)
        result = stamps.deliver(name, folder / 'raw.dpl', folder / 'out.dpl', folder / 'orig.dpl', folder / 'stamps', 'copy')
        return result, folder

    def test_copy_replaces_exactly_the_stamps(self):
        original, raw = self.raw_and_original()
        result, folder = self.deliver(original, raw)
        self.assertEqual(result['mode'], 'copy')
        self.assertEqual((folder / 'out.dpl').read_bytes(), original)
        record = json.loads((folder / 'stamps' / 'aowDPlay.json').read_text())
        self.assertEqual(len(record['nodes']), len(peraw.resource_tree(peraw.Image(original))['nodes']))
        self.assertEqual(stamps.check_record(folder / 'raw.dpl', folder / 'out.dpl', folder / 'stamps' / 'aowDPlay.json'), [])

    def test_reordered_siblings_match_by_path(self):
        original = synthetic()
        import tests.layout_support as support
        saved = support.resource_section
        support.resource_section = lambda tree, rva, stamp=0x2A000000, order=None: saved(
            tree, rva, stamp, lambda keys: list(reversed(keys)))
        try:
            raw = synthetic()
        finally:
            support.resource_section = saved
        self.assertNotEqual([n['path'] for n in peraw.resource_tree(peraw.Image(raw))['nodes']],
                            [n['path'] for n in peraw.resource_tree(peraw.Image(original))['nodes']])
        result, folder = self.deliver(original, raw)
        self.assertEqual(result['mode'], 'copy')
        out = (folder / 'out.dpl').read_bytes()
        self.assertEqual({n['path']: n['stamp'] for n in peraw.resource_tree(peraw.Image(out))['nodes']},
                         {n['path']: n['stamp'] for n in peraw.resource_tree(peraw.Image(original))['nodes']})
        self.assertEqual(len(peraw.differing_runs(raw, out)), len(peraw.resource_tree(peraw.Image(raw))['nodes']))

    def test_missing_duplicate_and_payload_pointing_nodes_block(self):
        original, _ = self.raw_and_original()
        missing = dict(TREE)
        del missing[('id', 16)]
        result, folder = self.deliver(original, synthetic(resource=missing))
        self.assertEqual(result['mode'], 'blocked')
        self.assertFalse((folder / 'stamps').exists())
        self.assertEqual((folder / 'out.dpl').read_bytes(), (folder / 'raw.dpl').read_bytes())
        # A duplicate node: two directory entries with one name under #10.
        image = bytearray(original)
        tree = peraw.resource_tree(peraw.Image(original))
        node10 = next(n for n in tree['nodes'] if n['path'] == (('id', 10),))
        first, second = node10['offset'] + 16, node10['offset'] + 24
        image[second:second + 4] = image[first:first + 4]
        result, folder = self.deliver(original, bytes(image))
        self.assertEqual(result['mode'], 'blocked')
        # An entry whose directory offset points into payload.
        image = bytearray(original)
        leaf = tree['leaves'][0]
        rsrc = peraw.Image(original).directories[2][0]
        payload = peraw.Image(original).rva_to_offset(leaf['data_rva']) - peraw.Image(original).rva_to_offset(rsrc)
        struct.pack_into('<I', image, first + 4, 0x80000000 | payload)
        result, folder = self.deliver(original, bytes(image))
        self.assertEqual(result['mode'], 'blocked')

    def test_39_stamp_validation(self):
        original, raw = self.raw_and_original()
        result, folder = self.deliver(original, raw)
        record = json.loads((folder / 'stamps' / 'aowDPlay.json').read_text())
        delivered = (folder / 'out.dpl').read_bytes()
        r = self.check(original, delivered, raw=raw, mode='copy', record=record)
        self.assertEqual((r['verdict'], r['copied_stamp']), ('VERIFIED', 4 * len(record['nodes'])))
        # (a) one copied stamp changed in the delivered file only.
        a = bytearray(delivered)
        a[record['nodes'][0]['raw_offset']] ^= 1
        r = self.check(original, bytes(a), raw=raw, mode='copy', record=dict(record, output_sha256=sha(bytes(a))))
        self.assertEqual((r['verdict'], r['copied_stamp']), ('INCOMPLETE', 0))
        self.assertEqual(self.offsets(r), [(record['nodes'][0]['raw_offset'], 1)])
        # (b) one byte outside the stamps.
        b = bytearray(delivered)
        b[0x405] ^= 1
        r = self.check(original, bytes(b), raw=raw, mode='copy', record=dict(record, output_sha256=sha(bytes(b))))
        self.assertIn('stamp step wrote other bytes', r['reasons'])
        # (c) the PE header stamp in the delivered file only.
        c = bytearray(delivered)
        c[peraw.Image(delivered).timestamp_offset] ^= 1
        r = self.check(original, bytes(c), raw=raw, mode='copy', record=dict(record, output_sha256=sha(bytes(c))))
        self.assertEqual(r['verdict'], 'INCOMPLETE')
        # (d) the PE header stamp in raw and delivered, rebound.
        d_raw, d_out = bytearray(raw), bytearray(delivered)
        at = peraw.Image(raw).timestamp_offset
        d_raw[at] ^= 1
        d_out[at] ^= 1
        rec = dict(record, raw_sha256=sha(bytes(d_raw)), output_sha256=sha(bytes(d_out)))
        r = self.check(original, bytes(d_out), raw=bytes(d_raw), mode='copy', record=rec)
        self.assertEqual(r['verdict'], 'DIFFERENT')
        self.assertEqual([g['field'] for g in r['geometry']], ['timestamp'])
        # (e) a tree that does not match: no record.
        result, folder = self.deliver(original, synthetic(resource={('id', 10): TREE[('id', 10)]}))
        self.assertEqual(result['mode'], 'blocked')
        self.assertFalse((folder / 'stamps').exists())

    def test_one_byte_change_outside_stamps_is_caught(self):
        original, raw = self.raw_and_original()
        result, folder = self.deliver(original, raw)
        out = bytearray((folder / 'out.dpl').read_bytes())
        out[0x500] ^= 0x80
        record = json.loads((folder / 'stamps' / 'aowDPlay.json').read_text())
        self.assertIn('stamp step wrote other bytes', stamps.verify_substitution(raw, bytes(out), record))


GAME = modules.GAME


@unittest.skipUnless((GAME / 'aowDPlay.dpl').is_file(), 'needs the installed game')
class GameControls(Case):
    def test_33_header_slack_of_aowdplay(self):
        image = (GAME / 'aowDPlay.dpl').read_bytes()
        self.assertEqual([k for k, s, e, n in peraw.Image(image).regions() if s <= 0x338 < e], ['header_slack'])
        mutant = bytearray(image)
        mutant[0x338] ^= 0xff
        r = self.check(image, bytes(mutant))
        self.assertEqual((r['verdict'], self.offsets(r), r['geometry']), ('DIFFERENT', [(0x338, 1)], []))

    def test_36_live_register_on_self_copies(self):
        register = layout_register.load()
        for name in modules.PACKAGES + modules.PROGRAMS:
            image = (GAME / storecheck.module_file(name)).read_bytes()
            r = self.check(image, image, name=name, register=register)
            self.assertEqual(r['verdict'], 'VERIFIED', name)
        image = (GAME / 'AoWEPACK.dpl').read_bytes()
        r = self.check(image, image, name='AoWEPACK', register=register)
        self.assertEqual(r['shipped_content'], 3 + 7 + 56 + 70)

    def test_37_shipped_content_regions_and_natural_pascal(self):
        register = layout_register.load()
        for name, offset in (('AoWEPACK', 0x3F84), ('AoWEPACK', 0x970B7), ('AoWEd', 0x27905)):
            image = (GAME / storecheck.module_file(name)).read_bytes()
            mutant = bytearray(image)
            mutant[offset] ^= 0x01
            r = self.check(image, bytes(mutant), name=name, register=register)
            self.assertEqual(r['verdict'], 'DIFFERENT')
            self.assertEqual(self.offsets(r), [(offset, 1)])
        # Mutating inside a post_link_patch span (0x5790 in cd-inserted) breaks post-link delivery (INCOMPLETE,
        # 0 credit for the 56-byte patched span); under source delivery it reports DIFFERENT at (0x5790, 1).
        image = (GAME / 'AoWEPACK.dpl').read_bytes()
        mutant_cd = bytearray(image)
        mutant_cd[0x5790] ^= 0x01
        raw_unpatched = bytearray(image)
        r_plp = self.check(image, bytes(mutant_cd), raw=bytes(raw_unpatched), name='AoWEPACK', register=register)
        self.assertEqual(r_plp['verdict'], 'INCOMPLETE')
        self.assertEqual(self.offsets(r_plp), [(0x5790, 1)])
        self.assertEqual(r_plp['shipped_content'], 3 + 7)
        source_reg = json.loads(json.dumps(register))
        for e in source_reg['entries']:
            if e['id'] == 'cd-inserted':
                e.pop('delivery', None)
        r_src = self.check(image, bytes(mutant_cd), name='AoWEPACK', register=source_reg)
        self.assertEqual(r_src['verdict'], 'DIFFERENT')
        self.assertEqual(self.offsets(r_src), [(0x5790, 1)])
        natural = bytearray(image)
        natural[0x3F84:0x3F87] = b'\x8a\x04\x24'
        r = self.check(image, bytes(natural), name='AoWEPACK', register=register)
        self.assertEqual(r['verdict'], 'DIFFERENT')
        self.assertIn('lang-getlanguage', r['register_ids'])

    def test_40_adcpack_residual_third_hash(self):
        image = (GAME / 'Adcpack.dpl').read_bytes()
        # The hash of the import GFXE.DD, which the link variant of Adcpack makes the original's: as a residual,
        # one other value would be right and no third one.
        filled = {'id': 'adcpack-gfxe-dd', 'kind': 'residual', 'module': 'Adcpack.dpl',
                  'evidence': 'import GFXE.DD@AC9CF96C (import cell 004063BC)',
                  'original_sha256': hashlib.sha256(image).hexdigest(),
                  'source': [{'path': 'src/delphi3/Adcpack/AdvancedDisplay.pas', 'line': 153,
                              'text': 'DD.SetCooperativeLevel('}],
                  'spans': [{'file_offset': 16196, 'length': 8, 'va': 4223812,
                             'shipped_hex': b'AC9CF96C'.hex(), 'rebuilt_hex': b'8F53B98C'.hex()}]}
        local = self.register([filled])
        good, third = bytearray(image), bytearray(image)
        good[0x3F44:0x3F4C] = b'8F53B98C'
        third[0x3F44:0x3F4C] = b'5C24DBA0'
        self.assertEqual(self.check(image, bytes(good), name='Adcpack', register=local)['verdict'], 'VERIFIED')
        self.assertEqual(self.check(image, bytes(third), name='Adcpack', register=local)['verdict'], 'DIFFERENT')


if __name__ == '__main__':
    unittest.main()


class MapNoise(unittest.TestCase):
    """Only publics of segment 0002 beyond DATA and BSS on both sides may differ between two builds, in their
    offset digits only, at the same line of the same listing, with both listings of each map agreeing."""

    def setUp(self):
        path = modules.GAME / 'aowDPlay.dpl'
        if not path.is_file():
            self.skipTest('no shipped aowDPlay.dpl')
        self.image = peraw.Image(path.read_bytes())
        self.limit = storecheck.data_extent(self.image)
        sections = {x['name']: x for x in self.image.sections}
        self.head = ('\r\n Start         Length     Name                   Class\r\n'
                     ' 0001:00000000 %08XH .text                   CODE\r\n'
                     ' 0002:00000000 %08XH .data                   DATA\r\n'
                     ' 0002:%08X %08XH .bss                    BSS\r\n\r\n' % (
                         sections['CODE']['virtual_size'], sections['DATA']['virtual_size'],
                         sections['DATA']['virtual_size'], sections['BSS']['virtual_size']))

    def map(self, by_name, by_value=None):
        return (self.head + '  Address         Publics by Name\r\n\r\n' + by_name +
                '\r\n  Address         Publics by Value\r\n\r\n' + (by_name if by_value is None else by_value)).encode()

    def noise(self, a, b, a_value=None, b_value=None, head=None):
        return storecheck.map_noise(self.map(a, a_value), self.map(b, b_value), self.image, self.image)

    @staticmethod
    def line(offset, name='GUID_NULL', segment='0002', end='\r\n'):
        return ' %s:%08X       %s%s' % (segment, offset, name, end)

    def test_imported_data_beyond_bss_is_noise(self):
        r = self.noise(self.line(0x0257D6B0), self.line(0x00BCD6B0))
        self.assertEqual((r['noise'], r['other'], r['first_other']), (2, 0, None))
        self.assertEqual(r['validated'], [True, True])
        self.assertEqual({(x['listing'], x['name'], x['a'], x['b']) for x in r['records']},
                         {(k, 'GUID_NULL', '0257D6B0', '00BCD6B0') for k in ('name', 'value')})

    def test_an_address_inside_data_or_bss_is_a_difference(self):
        self.assertEqual(self.noise(self.line(self.limit - 4), self.line(0x0257D6B0))['other'], 2)
        self.assertEqual(self.noise(self.line(self.limit), self.line(0x0257D6B0))['other'], 0)

    def test_other_names_segments_line_ends_and_lines_are_differences(self):
        self.assertEqual(self.noise(self.line(0x0257D6B0), self.line(0x00BCD6B0, 'IID_NULL'))['other'], 2)
        self.assertEqual(self.noise(self.line(0x0257D6B0, segment='0001'),
                                    self.line(0x00BCD6B0, segment='0001'))['other'], 2)
        self.assertEqual(self.noise(self.line(0x0257D6B0), self.line(0x00BCD6B0, end='\n'))['other'], 2)
        self.assertGreater(self.noise(self.line(0x0257D6B0), '')['other'], 0)

    def test_listings_that_disagree_are_a_difference(self):
        r = self.noise(self.line(0x0257D6B0), self.line(0x00BCD6B0), b_value=self.line(0x00BCD6B4))
        self.assertEqual(r['noise'], 0)
        self.assertEqual(r['other'], 2)

    def test_a_reordered_listing_is_a_difference(self):
        a = self.line(0x02000000, 'A') + self.line(0x03000000, 'B')
        b = self.line(0x04000000, 'A') + self.line(0x03000000, 'B')
        b_value = self.line(0x03000000, 'B') + self.line(0x04000000, 'A')
        r = self.noise(a, b, b_value=b_value)
        self.assertGreater(r['other'], 0)

    def test_an_unvalidated_data_mapping_gives_no_noise(self):
        a, b = self.map(self.line(0x0257D6B0)), self.map(self.line(0x00BCD6B0))
        b = b.replace(b'.bss   ', b'.bsx   ')
        r = storecheck.map_noise(a, b, self.image, self.image)
        self.assertEqual(r['validated'], [True, False])
        self.assertEqual(r['noise'], 0)


class RuntimeDefine(unittest.TestCase):
    """RUNTIME_PACKAGES is passed to a module only while one of its sources tests it without defining it."""

    def defines(self, **files):
        root = Path(tempfile.mkdtemp(prefix='defines-'))
        self.addCleanup(shutil.rmtree, root, True)
        (root / 'M').mkdir()
        for name, text in files.items():
            (root / 'M' / (name + '.pas')).write_text(text)
        return buildgame.module_defines('M', root)

    def test_a_test_needs_the_define(self):
        self.assertEqual(self.defines(A='implementation {$IFDEF RUNTIME_PACKAGES} uses B; {$ENDIF}'),
                         ['RUNTIME_PACKAGES'])
        self.assertEqual(self.defines(A='uses X, {$IFNDEF RUNTIME_PACKAGES} Y, {$ENDIF} Z;'), ['RUNTIME_PACKAGES'])

    def test_a_local_definition_replaces_it(self):
        self.assertEqual(self.defines(A='{$DEFINE RUNTIME_PACKAGES}\nimplementation {$IFDEF RUNTIME_PACKAGES} uses B; '
                                        '{$ENDIF}', B='unit B;'), [])
        self.assertEqual(self.defines(A='{$DEFINE RUNTIME_PACKAGES}\n{$IFDEF RUNTIME_PACKAGES}{$ENDIF}',
                                      B='{$IFDEF RUNTIME_PACKAGES}{$ENDIF}'), ['RUNTIME_PACKAGES'])

    def test_a_mention_is_not_a_test(self):
        self.assertEqual(self.defines(A='{ built with or without RUNTIME_PACKAGES }'), [])


class AliasPatch(unittest.TestCase):
    def test_the_patch_appends_one_semicolon_to_the_unique_default(self):
        import linkclock
        if not linkclock.DCC32.is_file():
            self.skipTest('no dcc32')
        record = linkclock.alias_patch()
        data = linkclock.DCC32.read_bytes()
        start = record['file_offset'] - len(linkclock.ALIASES)
        self.assertEqual(data[start:record['file_offset'] + 2], linkclock.ALIASES + b'\0\0')
        self.assertEqual((record['old'], record['new']), ('0000', '3b00'))


class PostLinkPatch(Case):
    """Post-link binary patches declared in register.json: validation, ordering with stamps, and negative controls."""

    PROLOGUE = bytes.fromhex('5356575133db')
    PATCHED_BODY = b'\xb3\x01' + b'\x90' * 54
    TAIL = bytes.fromhex('8bc35a5f5e5bc38d4000')

    def build_pair(self, body=None, prologue=None, tail=None, fn_off=0x20, reloc_rvas=(0x1004,), checksum=0):
        body = bytes(range(56)) if body is None else body
        prologue = self.PROLOGUE if prologue is None else prologue
        tail = self.TAIL if tail is None else tail
        prefix = b'\x90' * 4 + b'\x12\x34\x40\x00' + b'\x90' * (fn_off - 8)
        raw_code = prefix + prologue + body + tail + b'\xc3' * 16
        ship_code = prefix + prologue + self.PATCHED_BODY + self.TAIL + b'\xc3' * 16
        entries = [0x3000 | (rva & 0xfff) for rva in reloc_rvas]
        if len(entries) % 2:
            entries.append(0)
        reloc = struct.pack('<II' + 'H' * len(entries), 0x1000, 8 + 2 * len(entries), *entries)

        def make_pe(code, rsrc_stamp):
            sections = [('CODE', len(code), code, 0x60000020),
                        ('DATA', 0x20, b'\x11' * 0x20, 0xc0000040),
                        ('.reloc', len(reloc), reloc, 0x42000040)]
            img = bytearray(pe32(sections, image_base=0x55700000, resource=TREE))
            parsed = peraw.Image(bytes(img))
            reloc_sec = next(s for s in parsed.sections if s['name'] == '.reloc')
            struct.pack_into('<II', img, 0x98 + 96 + 8 * 5, reloc_sec['rva'], len(reloc))
            if checksum:
                struct.pack_into('<I', img, 0x98 + 64, checksum)
            for off in peraw.stamp_fields(peraw.Image(bytes(img))).values():
                struct.pack_into('<I', img, off, rsrc_stamp)
            return bytes(img)

        shipped = make_pe(ship_code, 0x282C9F6E)
        raw = make_pe(raw_code, 0x2A000000)
        parsed_ship = peraw.Image(shipped)
        code_sec = parsed_ship.sections[0]
        reg_off = code_sec['file_offset'] + 0x20 + len(self.PROLOGUE)
        reg_va = parsed_ship.image_base + code_sec['rva'] + 0x20 + len(self.PROLOGUE)
        next_off = fn_off + len(prologue) + len(body) + len(tail)
        map_bytes = (
            ' Start         Length     Name                   Class\r\n'
            ' 0001:00000000 %08XH .text                   CODE\r\n'
            ' 0002:00000000 00000020H .data                   DATA\r\n\r\n'
            '  Address         Publics by Name\r\n\r\n'
            ' 0001:%08X       AoWCDInserted\r\n'
            ' 0001:%08X       GuaranteeAoWCD\r\n\r\n'
            '  Address         Publics by Value\r\n\r\n'
            ' 0001:%08X       AoWCDInserted\r\n'
            ' 0001:%08X       GuaranteeAoWCD\r\n' % (len(raw_code), fn_off, next_off, fn_off, next_off)
        ).encode('latin1')
        entry = {
            'id': 'cd-inserted',
            'kind': 'shipped_content',
            'delivery': 'post_link_patch',
            'module': 'AoWEPACK.dpl',
            'original_sha256': sha(shipped),
            'symbol': 'AoWCDInserted',
            'symbol_offset': 6,
            'before_hex': self.PROLOGUE.hex(),
            'after_hex': self.TAIL.hex(),
            'source': [],
            'evidence': 'test',
            'spans': [
                {'file_offset': reg_off, 'va': reg_va, 'length': 2, 'shipped_hex': 'b301'},
                {'file_offset': reg_off + 2, 'va': reg_va + 2, 'length': 54, 'shipped_hex': '90' * 54},
            ],
        }
        return shipped, raw, map_bytes, entry

    def make_real_build(self, tag, shipped, raw, map_bytes, entry, mode='copy'):
        build = self.dir / tag
        (build / 'raw').mkdir(parents=True)
        (build / 'src').mkdir()
        if mode == 'clock':
            ship_stamp = (stamps.module_stamp(peraw.Image((GAME / 'AoWEPACK.dpl').read_bytes()))
                          if (GAME / 'AoWEPACK.dpl').is_file() else stamps.module_stamp(peraw.Image(shipped)))
            ship_img = bytearray(shipped)
            for off in peraw.stamp_fields(peraw.Image(bytes(ship_img))).values():
                struct.pack_into('<I', ship_img, off, ship_stamp)
            shipped = bytes(ship_img)
            raw_img = bytearray(raw)
            for off in peraw.stamp_fields(peraw.Image(bytes(raw_img))).values():
                struct.pack_into('<I', raw_img, off, ship_stamp)
            raw = bytes(raw_img)
            entry = dict(entry, original_sha256=sha(shipped))
        (build / 'raw' / 'AoWEPACK.dpl').write_bytes(raw)
        (build / 'AoWEPACK.map').write_bytes(map_bytes)
        patched, patch_records = layout_register.apply_post_link_patches(raw, map_bytes, [entry])
        stage = build / '.stage.dpl'
        stage.write_bytes(patched)
        orig_dir = self.dir / (tag + '-orig')
        orig_dir.mkdir(parents=True, exist_ok=True)
        orig_path = orig_dir / 'AoWEPACK.dpl'
        orig_path.write_bytes(shipped)
        rec = stamps.deliver('AoWEPACK', stage, build / 'AoWEPACK.dpl', orig_path, build / 'stamps', mode)
        stage.unlink()
        info = {
            'raw_sha256': sha(raw),
            'map_sha256': sha(map_bytes),
            'delivered_sha256': sha((build / 'AoWEPACK.dpl').read_bytes()),
            'post_link_patches': patch_records,
            'stamp_mode': rec['mode'],
            'stamp_record_sha256': rec.get('record_sha256'),
            'arguments': ['dcc32'],
            'compile_recipe': 'single_stage_v1',
            'input_emulation': [],
        }
        manifest = {
            'schema': 2,
            'complete': True,
            'stamp_mode': mode,
            'alias_mode': 'ide',
            'modules': {'AoWEPACK.dpl': info['delivered_sha256']},
            'build': {'AoWEPACK': info},
            'snapshot': {'sha256': 'snap1'},
        }
        (build / 'build.json').write_text(json.dumps(manifest, indent=2))
        return build, orig_path, self.register([entry])

    def _reg_file(self, reg):
        path = self.dir / ('reg-tmp-%d.json' % len(list(self.dir.glob('reg-tmp-*'))))
        path.write_text(json.dumps(reg, indent=2), encoding='utf-8')
        return path

    def _assert_delivery_consumers_accept(self, b1, b2, orig, reg):
        reg_file = self._reg_file(reg)
        self.assertEqual(buildgame.validate_manifest(b1, modules=['AoWEPACK'], register=reg), [])
        r = storecheck.strict('AoWEPACK', orig, b1, reg, storecheck.read_manifest(b1))
        self.assertEqual((r['verdict'], r['shipped_content'], r['differing_bytes']), ('VERIFIED', 56, 0))
        with unittest.mock.patch.object(layout_register, 'DEFAULT', reg_file):
            rep = storecheck.repro_module(b1, b2, 'AoWEPACK')
        self.assertEqual((rep['status'], rep['reasons']), ('stable', []))

    def _assert_delivery_consumers_reject(self, b1, b2, orig, reg, label):
        reg_file = self._reg_file(reg)
        probs = buildgame.validate_manifest(b1, modules=['AoWEPACK'], register=reg)
        self.assertTrue(probs, f'{label}: validate_manifest accepted malformed build')
        r = storecheck.strict('AoWEPACK', orig, b1, reg, storecheck.read_manifest(b1))
        self.assertEqual(r['verdict'], 'INCOMPLETE', f'{label}: strict returned {r}')
        with unittest.mock.patch.object(layout_register, 'DEFAULT', reg_file):
            rep = storecheck.repro_module(b1, b2, 'AoWEPACK')
        self.assertNotEqual(rep['status'], 'stable', f'{label}: repro_module returned {rep}')
        self.assertTrue(rep['reasons'], f'{label}: repro_module recorded no reasons')

    def test_patch_then_copy_stamps_verifies_and_repros(self):
        shipped, raw, map_bytes, entry = self.build_pair()
        for mode in ('copy', 'clock', 'none'):
            with self.subTest(mode=mode):
                b1, orig, reg = self.make_real_build(f'plp-{mode}-b1', shipped, raw, map_bytes, entry, mode=mode)
                b2, _, _ = self.make_real_build(f'plp-{mode}-b2', shipped, raw, map_bytes, entry, mode=mode)
                if mode in ('copy', 'clock'):
                    self._assert_delivery_consumers_accept(b1, b2, orig, reg)
                    if mode == 'copy':
                        r = storecheck.strict('AoWEPACK', orig, b1, reg, storecheck.read_manifest(b1))
                        self.assertGreater(r['copied_stamp'], 0)
                else:
                    self.assertEqual(buildgame.validate_manifest(b1, modules=['AoWEPACK'], register=reg), [])
                    with unittest.mock.patch.object(layout_register, 'DEFAULT', self._reg_file(reg)):
                        rep = storecheck.repro_module(b1, b2, 'AoWEPACK')
                    self.assertEqual(rep['status'], 'provisional')

    def test_negative_controls_reject_bad_length_surroundings_shift_reloc_and_extra_writes(self):
        # 1. A 57-byte body + 9-byte tail (same 72-byte symbol-to-symbol span!) is rejected by after_hex.
        _, raw57, map57, entry57 = self.build_pair(body=bytes(range(57)),
                                                   tail=bytes.fromhex('8bc35a5f5e5bc38bc0'))
        with self.assertRaisesRegex(layout_register.RegisterError, 'body\\+tail length|epilogue'):
            layout_register.apply_post_link_patches(raw57, map57, [entry57])
        # 2. Wrong prologue bytes before the span are rejected.
        _, raw_pro, map_pro, entry_pro = self.build_pair(prologue=bytes.fromhex('5356575133c0'))
        with self.assertRaisesRegex(layout_register.RegisterError, 'prologue'):
            layout_register.apply_post_link_patches(raw_pro, map_pro, [entry_pro])
        # 3. Shifted symbol (fn_off=0x28 while registered span is at 0x20+6) is rejected in module mode.
        _, raw_sh, map_sh, entry_sh = self.build_pair(fn_off=0x28)
        with self.assertRaisesRegex(layout_register.RegisterError, 'registered span'):
            layout_register.apply_post_link_patches(raw_sh, map_sh, [entry_sh])
        # 4. A base relocation intersecting the 56-byte patch span is rejected.
        _, raw_rel, map_rel, entry_rel = self.build_pair(reloc_rvas=(0x1004, 0x1030))
        with self.assertRaisesRegex(layout_register.RegisterError, 'relocation'):
            layout_register.apply_post_link_patches(raw_rel, map_rel, [entry_rel])
        # 5. Non-zero PE OptionalHeader CheckSum is rejected.
        _, raw_cs, map_cs, entry_cs = self.build_pair(checksum=0x12345678)
        with self.assertRaisesRegex(layout_register.RegisterError, 'checksum'):
            layout_register.apply_post_link_patches(raw_cs, map_cs, [entry_cs])
        # 6. Extra modified byte in delivered (starting from a fresh valid clock build) fails every consumer.
        shipped, raw, map_bytes, entry = self.build_pair()
        b_valid1, orig, reg = self.make_real_build('plp-base1', shipped, raw, map_bytes, entry, mode='clock')
        b_valid2, _, _ = self.make_real_build('plp-base2', shipped, raw, map_bytes, entry, mode='clock')
        self._assert_delivery_consumers_accept(b_valid1, b_valid2, orig, reg)

        with self.subTest(case='extra_delivered_byte_clock'):
            b_extra1, orig_extra, reg_extra = self.make_real_build('plp-extra1', shipped, raw, map_bytes, entry, mode='clock')
            b_extra2, _, _ = self.make_real_build('plp-extra2', shipped, raw, map_bytes, entry, mode='clock')
            for b_cur in (b_extra1, b_extra2):
                delivered = bytearray((b_cur / 'AoWEPACK.dpl').read_bytes())
                delivered[0x400] ^= 0xff
                (b_cur / 'AoWEPACK.dpl').write_bytes(bytes(delivered))
                manifest = json.loads((b_cur / 'build.json').read_text())
                manifest['build']['AoWEPACK']['delivered_sha256'] = sha(bytes(delivered))
                manifest['modules']['AoWEPACK.dpl'] = sha(bytes(delivered))
                (b_cur / 'build.json').write_text(json.dumps(manifest, indent=2))
            self._assert_delivery_consumers_reject(b_extra1, b_extra2, orig_extra, reg_extra, 'extra_delivered_byte')

        # 7. Empty post_link_patches in manifest (starting from a fresh valid clock build) fails every consumer.
        with self.subTest(case='empty_post_link_patches_clock'):
            b_empty1, orig_empty, reg_empty = self.make_real_build('plp-empty1', shipped, raw, map_bytes, entry, mode='clock')
            b_empty2, _, _ = self.make_real_build('plp-empty2', shipped, raw, map_bytes, entry, mode='clock')
            for b_cur in (b_empty1, b_empty2):
                manifest = json.loads((b_cur / 'build.json').read_text())
                manifest['build']['AoWEPACK']['post_link_patches'] = []
                (b_cur / 'build.json').write_text(json.dumps(manifest, indent=2))
            self._assert_delivery_consumers_reject(b_empty1, b_empty2, orig_empty, reg_empty, 'empty_post_link_patches')

    def test_fixture_flag_does_not_bypass_patch_or_map_validation(self):
        shipped, raw, map_bytes, entry = self.build_pair()
        for mode in ('clock', 'copy'):
            with self.subTest(case='deleted_patches_with_fixture_flag', mode=mode):
                b1, orig, reg = self.make_real_build(f'plp-fix-del1-{mode}', shipped, raw, map_bytes, entry, mode=mode)
                b2, _, _ = self.make_real_build(f'plp-fix-del2-{mode}', shipped, raw, map_bytes, entry, mode=mode)
                self._assert_delivery_consumers_accept(b1, b2, orig, reg)
                for b_cur in (b1, b2):
                    manifest = json.loads((b_cur / 'build.json').read_text())
                    del manifest['build']['AoWEPACK']['post_link_patches']
                    manifest['build']['AoWEPACK']['fixture'] = True
                    (b_cur / 'build.json').write_text(json.dumps(manifest, indent=2))
                self._assert_delivery_consumers_reject(b1, b2, orig, reg, f'deleted_patches_fixture_{mode}')

            # Single-fault missing map file (starting from a fresh valid build with post_link_patches and map_sha256 kept).
            with self.subTest(case='missing_map_file_only', mode=mode):
                b_m1, orig_m, reg_m = self.make_real_build(f'plp-nomap1-{mode}', shipped, raw, map_bytes, entry, mode=mode)
                b_m2, _, _ = self.make_real_build(f'plp-nomap2-{mode}', shipped, raw, map_bytes, entry, mode=mode)
                self._assert_delivery_consumers_accept(b_m1, b_m2, orig_m, reg_m)
                for b_cur in (b_m1, b_m2):
                    (b_cur / 'AoWEPACK.map').unlink()
                    manifest = json.loads((b_cur / 'build.json').read_text())
                    manifest['build']['AoWEPACK']['fixture'] = True
                    (b_cur / 'build.json').write_text(json.dumps(manifest, indent=2))
                self._assert_delivery_consumers_reject(b_m1, b_m2, orig_m, reg_m, f'missing_map_{mode}')

    def test_unsupported_stamp_mode_and_deleted_patch_field_rejected(self):
        shipped, raw, map_bytes, entry = self.build_pair()

        with self.subTest(case='deleted_patches_clock'):
            b_del1, orig_del, reg_del = self.make_real_build('plp-del-clock1', shipped, raw, map_bytes, entry, mode='clock')
            b_del2, _, _ = self.make_real_build('plp-del-clock2', shipped, raw, map_bytes, entry, mode='clock')
            reg_path = self._reg_file(reg_del)
            self._assert_delivery_consumers_accept(b_del1, b_del2, orig_del, reg_del)
            for b_cur in (b_del1, b_del2):
                manifest = json.loads((b_cur / 'build.json').read_text())
                del manifest['build']['AoWEPACK']['post_link_patches']
                (b_cur / 'build.json').write_text(json.dumps(manifest, indent=2))
            with unittest.mock.patch.object(layout_register, 'DEFAULT', reg_path):
                self.assertTrue(any('post-link patch' in x for x in buildgame.validate_manifest(b_del1, modules=['AoWEPACK'])))
                rep_default = storecheck.repro_module(b_del1, b_del2, 'AoWEPACK')
                self.assertNotEqual(rep_default['status'], 'stable', rep_default)
            self._assert_delivery_consumers_reject(b_del1, b_del2, orig_del, reg_del, 'deleted_patches_clock')

        with self.subTest(case='unsupported_stamp_mode'):
            b_mode1, orig_mode, reg_mode = self.make_real_build('plp-badmode1', shipped, raw, map_bytes, entry, mode='clock')
            b_mode2, _, _ = self.make_real_build('plp-badmode2', shipped, raw, map_bytes, entry, mode='clock')
            self._assert_delivery_consumers_accept(b_mode1, b_mode2, orig_mode, reg_mode)
            for b_cur in (b_mode1, b_mode2):
                m_cur = json.loads((b_cur / 'build.json').read_text())
                m_cur['build']['AoWEPACK']['stamp_mode'] = 'unsupported_mode'
                (b_cur / 'build.json').write_text(json.dumps(m_cur, indent=2))
            self._assert_delivery_consumers_reject(b_mode1, b_mode2, orig_mode, reg_mode, 'unsupported_stamp_mode')

        with self.subTest(case='missing_stamp_record_sha256'):
            b_rec1, orig_rec, reg_rec = self.make_real_build('plp-nostamprec1', shipped, raw, map_bytes, entry, mode='copy')
            b_rec2, _, _ = self.make_real_build('plp-nostamprec2', shipped, raw, map_bytes, entry, mode='copy')
            self._assert_delivery_consumers_accept(b_rec1, b_rec2, orig_rec, reg_rec)
            for b_cur in (b_rec1, b_rec2):
                m_cur = json.loads((b_cur / 'build.json').read_text())
                m_cur['build']['AoWEPACK']['stamp_record_sha256'] = None
                (b_cur / 'build.json').write_text(json.dumps(m_cur, indent=2))
            self._assert_delivery_consumers_reject(b_rec1, b_rec2, orig_rec, reg_rec, 'missing_stamp_record_sha256')

        with self.subTest(case='missing_register'):
            b_reg1, orig_reg, reg_ok = self.make_real_build('plp-missreg1', shipped, raw, map_bytes, entry, mode='clock')
            b_reg2, _, _ = self.make_real_build('plp-missreg2', shipped, raw, map_bytes, entry, mode='clock')
            self._assert_delivery_consumers_accept(b_reg1, b_reg2, orig_reg, reg_ok)
            missing_reg = self.dir / 'does-not-exist-register.json'
            with unittest.mock.patch.object(layout_register, 'DEFAULT', missing_reg):
                self.assertTrue(buildgame.validate_manifest(b_reg1, modules=['AoWEPACK']))
                r_miss = storecheck.strict('AoWEPACK', orig_reg, b_reg1, None, storecheck.read_manifest(b_reg1))
                self.assertEqual(r_miss['verdict'], 'INCOMPLETE')
                rep_miss = storecheck.repro_module(b_reg1, b_reg2, 'AoWEPACK')
                self.assertNotEqual(rep_miss['status'], 'stable')

    def test_truncated_map_without_end_boundary_rejected(self):
        _, raw, _, entry = self.build_pair()
        trunc_map = b' 0001:00000020       AoWCDInserted\r\n'
        with self.assertRaisesRegex(layout_register.RegisterError, 'end boundary|length'):
            layout_register.apply_post_link_patches(raw, trunc_map, [entry])

        # Positive and negative controls when the symbol is the last CODE public, bounded by Detailed map of segments.
        exact_end = 0x20 + len(self.PROLOGUE) + 56 + len(self.TAIL)
        seg_map_ok = (
            'Detailed map of segments\r\n\r\n'
            ' 0001:00000000 %08X C=CODE     S=.text    G=(none)   M=AoWReg   ACBP=A9\r\n\r\n'
            '  Address         Publics by Value\r\n\r\n'
            ' 0001:00000020       AoWCDInserted\r\n' % exact_end
        ).encode('latin1')
        patched, recs = layout_register.apply_post_link_patches(raw, seg_map_ok, [entry])
        self.assertEqual(len(recs), 1)
        self.assertNotEqual(patched, raw)

        seg_map_bad = (
            'Detailed map of segments\r\n\r\n'
            ' 0001:00000000 %08X C=CODE     S=.text    G=(none)   M=AoWReg   ACBP=A9\r\n\r\n'
            '  Address         Publics by Value\r\n\r\n'
            ' 0001:00000020       AoWCDInserted\r\n' % (exact_end + 4)
        ).encode('latin1')
        with self.assertRaisesRegex(layout_register.RegisterError, 'body\\+tail length'):
            layout_register.apply_post_link_patches(raw, seg_map_bad, [entry])


class PrecompiledSeedManifestValidation(unittest.TestCase):
    """Manifest validation for Adcpack two-stage precompiled seed provenance and lookup isolation."""

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix='seed-manifest-'))
        self.addCleanup(shutil.rmtree, self.dir, True)

    @staticmethod
    def _synth_dcu(unit_name, intf_stored):
        import unitsim
        out = bytearray(unitsim.UNIT_MAGIC + b'\x00' * 8)
        src = (unit_name + '.pas').encode('latin1')
        out += bytes([0x70, len(src)]) + src + b'\x00\x00\x00\x00\x00'
        for u in intf_stored:
            ub = u.encode('latin1')
            out += bytes([0x64, len(ub)]) + ub + b'\x00\x00\x00\x00'
        out += b'\xff'
        return bytes(out)

    @staticmethod
    def _pad_lines(header_lines, target_lines):
        body = list(header_lines)
        while len(body) + 1 < target_lines:
            body.append('')
        body.append('end.')
        return '\r\n'.join(body) + '\r\n'

    def _make_adcpack_build(self, tag, pkg_log_text='200 lines, 0.03 seconds, 9444 bytes code, 105 bytes data.\n',
                            seed_log_text='186 lines, 0.02 seconds, 1820 bytes code, 4 bytes data.\n',
                            mod_name='Adcpack'):
        from . import layout_support
        bdir = self.dir / tag
        mod_file = storecheck.module_file(mod_name)
        ship_stamp = (stamps.module_stamp(peraw.Image((GAME / mod_file).read_bytes()))
                      if (GAME / mod_file).is_file() else 0x282C9F6E)
        rsrc = layout_support.resource_section(TREE, 0x2000, stamp=ship_stamp)
        pe_bytes = bytearray(layout_support.pe32(
            [('CODE', 16, b'\xc3' * 16, 0x60000020), ('.rsrc', len(rsrc), rsrc, 0x40000040)],
            image_base=0x400000))
        struct.pack_into('<II', pe_bytes, 0x98 + 96 + 16, 0x2000, len(rsrc))
        pe_bytes = bytes(pe_bytes)
        map_bytes = (
            b' Start         Length     Name                   Class\r\n'
            b' 0001:00000000 00000010H .text                   CODE\r\n'
            b' 0002:00000000 00000000H .data                   DATA\r\n\r\n'
            b'  Address         Publics by Name\r\n\r\n'
            b'  Address         Publics by Value\r\n'
        )
        layout_support.fixture(bdir, mod_name, pe_bytes, raw=pe_bytes, mode='clock', map_bytes=map_bytes)
        orig_dir = self.dir / (tag + '-orig')
        orig_dir.mkdir(parents=True, exist_ok=True)
        (orig_dir / storecheck.module_file(mod_name)).write_bytes(pe_bytes)

        (bdir / 'src' / mod_name).mkdir(parents=True, exist_ok=True)
        (bdir / 'src' / 'Gfxepack').mkdir(parents=True, exist_ok=True)
        (bdir / 'src' / 'Gfxepack' / 'Gfxepack.dpk').write_text(
            'package GFXEPACK;\r\nrequires vcl30;\r\ncontains GFXE;\r\nend.\r\n', encoding='latin1')
        (bdir / 'Gfxepack.dcp').write_bytes(self._synth_dcu('GFXE', ['Windows', 'SysInit', 'System']))
        dpk_text = self._pad_lines(
            [f'package {mod_name.upper()};', '{$DESIGNONLY}', 'requires vcl30, Gfxepack;',
             'contains ZoomControl, AdvancedDisplay;'], 19)
        zc_text = self._pad_lines(
            ['unit ZoomControl;', 'interface',
             'uses Windows, Messages, SysUtils, Classes, Graphics, Controls, Forms, Dialogs;',
             'implementation'], 184)
        ad_text = self._pad_lines(
            ['unit AdvancedDisplay;', 'interface',
             'uses Windows, Messages, SysUtils, Classes, Graphics, Controls, Forms, Dialogs, GFXE;',
             'implementation'], 177)
        dpk_file = bdir / 'src' / mod_name / f'{mod_name}.dpk'
        zc_file = bdir / 'src' / mod_name / 'ZoomControl.pas'
        ad_file = bdir / 'src' / mod_name / 'AdvancedDisplay.pas'
        dpk_file.write_bytes(dpk_text.encode('latin1'))
        zc_file.write_bytes(zc_text.encode('latin1'))
        ad_file.write_bytes(ad_text.encode('latin1'))

        (bdir / 'dcu' / mod_name).mkdir(parents=True, exist_ok=True)
        (bdir / 'logs').mkdir(parents=True, exist_ok=True)
        dcu_path = bdir / 'dcu' / mod_name / 'ZoomControl.dcu'
        dcu_path.write_bytes(self._synth_dcu(
            'ZoomControl',
            ['Dialogs', 'Forms', 'Controls', 'Graphics', 'Classes', 'SysUtils', 'Messages', 'Windows', 'SysInit', 'System']))
        (bdir / 'dcu' / mod_name / 'AdvancedDisplay.dcu').write_bytes(self._synth_dcu(
            'AdvancedDisplay',
            ['GFXE', 'Dialogs', 'Forms', 'Controls', 'Graphics', 'Classes', 'SysUtils', 'Messages', 'Windows', 'SysInit', 'System']))
        pkg_log = bdir / 'logs' / f'{mod_name}.log'
        pkg_log.write_text(pkg_log_text, encoding='utf-8')
        snap_files = {
            f'{mod_name}/{mod_name}.dpk': sha(dpk_file.read_bytes()),
            f'{mod_name}/ZoomControl.pas': sha(zc_file.read_bytes()),
            f'{mod_name}/AdvancedDisplay.pas': sha(ad_file.read_bytes()),
            'Gfxepack/Gfxepack.dpk': sha((bdir / 'src' / 'Gfxepack' / 'Gfxepack.dpk').read_bytes()),
        }
        m = json.loads((bdir / 'build.json').read_text())
        m['stamp_mode'] = 'clock'
        m['alias_mode'] = 'ide'
        m['modules'] = {storecheck.module_file(mod_name): sha(pe_bytes)}
        m['snapshot'] = {'sha256': 'snap_adc', 'files': snap_files}
        info = m['build'][mod_name]
        info['project'] = f'{mod_name}/{mod_name}.dpk'
        info['defines'] = []
        info['input_emulation'] = []
        info['log_sha256'] = sha(pkg_log.read_bytes())
        m['tools'] = {'buildgame.py': '79203501e89f313fbf7f5c98a56b61af877ccb49e65aecf281e32c6a4bac59a5'}
        info['compile_recipe'] = 'two_stage_seed_v1'
        info['arguments'] = [
            'C:\\Tools\\Delphi3\\BIN\\DCC32.EXE', '-GD', '-B', '-Q',
            f'-U..\\..\\..\\out\\dcu\\{mod_name};..\\..\\..\\out;..\\..\\..\\out\\imports', '-O..',
            '-E..\\..\\..\\out', f'-N..\\..\\..\\out\\dcu\\{mod_name}',
            '-LE..\\..\\..\\out', f'-LN..\\..\\..\\out\\isolated-dcp\\{mod_name}',
            '-K400000', f'{mod_name}.dpk',
        ]
        info['search'] = [
            {'text': f'..\\..\\..\\out\\dcu\\{mod_name}', 'tree': f'out/dcu/{mod_name}'},
            {'text': '..\\..\\..\\out', 'tree': 'out'},
        ]
        seed_log = bdir / 'logs' / f'{mod_name}-seed-ZoomControl.log'
        seed_log.write_text(seed_log_text, encoding='utf-8')
        info['precompiled_seeds'] = [{
            'unit': 'ZoomControl',
            'source': f'{mod_name}/ZoomControl.pas',
            'source_sha256': sha(zc_file.read_bytes()),
            'cwd': f'C:\\workspace\\out\\seeds\\{mod_name}',
            'arguments': ['C:\\Tools\\Delphi3\\BIN\\DCC32.EXE', '-GD', '-B', '-Q', 'ZoomControl.pas'],
            'defines': [],
            'search': [],
            'seed_dcu_path': f'dcu/{mod_name}/ZoomControl.dcu',
            'seed_dcu_sha256': sha(dcu_path.read_bytes()),
            'consumed_dcu_sha256': sha(dcu_path.read_bytes()),
            'log': f'logs/{mod_name}-seed-ZoomControl.log',
            'log_sha256': sha(seed_log.read_bytes()),
            'compiled_lines': 186,
            'package_compiled_lines': 200,
            'lookup_isolation': {
                'seed_staged_outside_package_dir': True,
                'source_reachable_in_package_compile': False,
                'seed_in_other_module_search_paths': False,
                'dcp_in_other_module_search_paths': False,
                'reused_without_recompile': True,
            },
        }]
        (bdir / 'build.json').write_text(json.dumps(m, indent=2))
        return bdir, orig_dir

    def _assert_seed_consumers_accept(self, b1, b2, orig_dir, reg):
        import unitsim
        reg_file = self.dir / 'empty-reg-seed.json'
        reg_file.write_text(json.dumps(reg, indent=2), encoding='utf-8')
        self.assertEqual(buildgame.validate_manifest(b1, modules=['Adcpack'], register=reg), [])
        r = storecheck.strict('Adcpack', orig_dir / 'Adcpack.dpl', b1, reg, storecheck.read_manifest(b1))
        self.assertEqual(r['verdict'], 'VERIFIED', r)
        with unittest.mock.patch.object(layout_register, 'DEFAULT', reg_file):
            rep = storecheck.repro_module(b1, b2, 'Adcpack')
        self.assertEqual((rep['status'], rep['reasons']), ('stable', []))
        if (modules.DELPHI / 'LIB').is_dir():
            comp = unitsim.Compiled(b1, 'Adcpack')
            self.assertEqual(comp.problems, [])
            self.assertEqual(comp.table().index('commdlg'), 5)

    def _assert_seed_consumers_reject(self, b1, b2, orig_dir, reg, label):
        import unitsim
        reg_file = self.dir / 'empty-reg-seed.json'
        reg_file.write_text(json.dumps(reg, indent=2), encoding='utf-8')
        probs = buildgame.validate_manifest(b1, modules=['Adcpack'], register=reg)
        self.assertTrue(probs, f'{label}: validate_manifest accepted malformed seed build')
        r = storecheck.strict('Adcpack', orig_dir / 'Adcpack.dpl', b1, reg, storecheck.read_manifest(b1))
        self.assertEqual(r['verdict'], 'INCOMPLETE', f'{label}: strict returned {r}')
        with unittest.mock.patch.object(layout_register, 'DEFAULT', reg_file):
            rep = storecheck.repro_module(b1, b2, 'Adcpack')
        self.assertNotEqual(rep['status'], 'stable', f'{label}: repro_module returned {rep}')
        if (modules.DELPHI / 'LIB').is_dir():
            comp = unitsim.Compiled(b1, 'Adcpack')
            self.assertTrue(comp.problems, f'{label}: unitsim.Compiled recorded no problems')
            self.assertEqual(comp.table().index('commdlg'), 17, f'{label}: unitsim still used two-stage order')

    def test_valid_and_invalid_precompiled_seed_manifests(self):
        empty_reg = {'schema': 1, 'entries': []}
        b_ok1, orig_ok = self._make_adcpack_build('ok1')
        b_ok2, _ = self._make_adcpack_build('ok2')
        self._assert_seed_consumers_accept(b_ok1, b_ok2, orig_ok, empty_reg)

        with self.subTest(case='single_stage'):
            for recipe in ('historical_single_stage', 'single_stage_v1', None):
                builds = [self._make_adcpack_build('single-%s-%d' % (recipe, i), pkg_log_text='386 lines, 0.04 seconds\n')
                          for i in range(2)]
                for folder, _ in builds:
                    m_cur = json.loads((folder / 'build.json').read_text())
                    info = m_cur['build']['Adcpack']
                    del info['precompiled_seeds'], info['compile_recipe']
                    if recipe:
                        info['compile_recipe'] = recipe
                    (folder / 'build.json').write_text(json.dumps(m_cur, indent=2))
                self._assert_seed_consumers_reject(builds[0][0], builds[1][0], builds[0][1], empty_reg, 'single_stage')

        with self.subTest(case='redirected_seed_dcu_path'):
            b_red1, orig_red = self._make_adcpack_build('redir1')
            b_red2, _ = self._make_adcpack_build('redir2')
            for b_cur in (b_red1, b_red2):
                raw_dcu = (b_cur / 'dcu' / 'Adcpack' / 'ZoomControl.dcu').read_bytes()
                (b_cur / 'copy.dcu').write_bytes(raw_dcu)
                (b_cur / 'dcu' / 'Adcpack' / 'ZoomControl.dcu').write_bytes(b'')
                m_cur = json.loads((b_cur / 'build.json').read_text())
                m_cur['build']['Adcpack']['precompiled_seeds'][0]['seed_dcu_path'] = 'copy.dcu'
                (b_cur / 'build.json').write_text(json.dumps(m_cur, indent=2))
            self._assert_seed_consumers_reject(b_red1, b_red2, orig_red, empty_reg, 'redirected_seed_dcu_path')

        with self.subTest(case='deleted_precompiled_seeds'):
            b_strip1, orig_strip = self._make_adcpack_build('strip1')
            b_strip2, _ = self._make_adcpack_build('strip2')
            for b_cur in (b_strip1, b_strip2):
                m_cur = json.loads((b_cur / 'build.json').read_text())
                del m_cur['build']['Adcpack']['precompiled_seeds']
                (b_cur / 'build.json').write_text(json.dumps(m_cur, indent=2))
            self._assert_seed_consumers_reject(b_strip1, b_strip2, orig_strip, empty_reg, 'deleted_precompiled_seeds')

        with self.subTest(case='forged_package_compiled_lines'):
            b_cnt1, orig_cnt = self._make_adcpack_build(
                'forged_cnt1', pkg_log_text='386 lines, 0.03 seconds, 9444 bytes code, 105 bytes data.\n')
            b_cnt2, _ = self._make_adcpack_build(
                'forged_cnt2', pkg_log_text='386 lines, 0.03 seconds, 9444 bytes code, 105 bytes data.\n')
            for b_cur in (b_cnt1, b_cnt2):
                m_cur = json.loads((b_cur / 'build.json').read_text())
                m_cur['build']['Adcpack']['precompiled_seeds'][0]['package_compiled_lines'] = 386
                (b_cur / 'build.json').write_text(json.dumps(m_cur, indent=2))
            self._assert_seed_consumers_reject(b_cnt1, b_cnt2, orig_cnt, empty_reg, 'forged_package_compiled_lines')

        with self.subTest(case='tampered_package_commands'):
            b_cmd1, orig_cmd = self._make_adcpack_build('bad_cmd1')
            b_cmd2, _ = self._make_adcpack_build('bad_cmd2')
            for b_cur in (b_cmd1, b_cmd2):
                m_cur = json.loads((b_cur / 'build.json').read_text())
                m_cur['build']['Adcpack']['arguments'] = [
                    a.replace('isolated-dcp\\Adcpack', '') for a in m_cur['build']['Adcpack']['arguments']]
                (b_cur / 'build.json').write_text(json.dumps(m_cur, indent=2))
            self._assert_seed_consumers_reject(b_cmd1, b_cmd2, orig_cmd, empty_reg, 'tampered_package_commands')

        # 5. Source fallback, mutated DCU on disk, broken lookup_isolation flag, and unauthorized module all fail.
        b_fb1, orig_fb = self._make_adcpack_build(
            'fallback1', pkg_log_text='ZoomControl.pas(119) Hint: x\n386 lines, 0.03 seconds, 9444 bytes code, 105 bytes data.\n')
        b_fb2, _ = self._make_adcpack_build(
            'fallback2', pkg_log_text='ZoomControl.pas(119) Hint: x\n386 lines, 0.03 seconds, 9444 bytes code, 105 bytes data.\n')
        self._assert_seed_consumers_reject(b_fb1, b_fb2, orig_fb, empty_reg, 'source_fallback')

        b_st1, orig_st = self._make_adcpack_build('stale1')
        b_st2, _ = self._make_adcpack_build('stale2')
        for b_cur in (b_st1, b_st2):
            (b_cur / 'dcu' / 'Adcpack' / 'ZoomControl.dcu').write_bytes(b'OTHER_DCU')
        self._assert_seed_consumers_reject(b_st1, b_st2, orig_st, empty_reg, 'mutated_consumed_dcu')

        b_iso1, orig_iso = self._make_adcpack_build('iso1')
        b_iso2, _ = self._make_adcpack_build('iso2')
        for b_cur in (b_iso1, b_iso2):
            m_iso = json.loads((b_cur / 'build.json').read_text())
            m_iso['build']['Adcpack']['precompiled_seeds'][0]['lookup_isolation']['source_reachable_in_package_compile'] = True
            (b_cur / 'build.json').write_text(json.dumps(m_iso, indent=2))
        self._assert_seed_consumers_reject(b_iso1, b_iso2, orig_iso, empty_reg, 'broken_lookup_isolation')

        b_unauth, _ = self._make_adcpack_build('unauth', mod_name='Gfxepack')
        self.assertTrue(buildgame.validate_manifest(b_unauth, modules=['Gfxepack'], register=empty_reg))
