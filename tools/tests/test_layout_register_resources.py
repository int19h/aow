import re
import unittest

import pefile

import buildgame
import layout_register


IDS = ('nul-copublished', 'nul-northamerica', 'nul-europe')


class ResourceStringPatches(unittest.TestCase):
    def setUp(self):
        self.shipped = (buildgame.GAME / 'AoWEPACK.dpl').read_bytes()
        register = layout_register.load()
        self.entries = [entry for entry in layout_register.post_link_entries(register, 'AoWEPACK.dpl')
                        if entry['id'] in IDS]

    def test_blank_resource_text_preserves_shipped_bytes(self):
        self.assertEqual(len(self.entries), 3)
        raw = bytearray(self.shipped)
        expected_unpatched = {}
        for entry in self.entries:
            at, va, payload = layout_register.patch_span(entry)
            replacement = 'Europe'.encode('utf-16le') if entry['id'] == 'nul-europe' else b'X\0' * (len(payload) // 2)
            self.assertEqual(len(replacement), len(payload))
            raw[at:at + len(payload)] = replacement
            expected_unpatched[entry['id']] = replacement
        patched, records = layout_register.apply_post_link_patches(raw, b'', self.entries)
        self.assertEqual(patched, self.shipped)
        self.assertEqual({record['id'] for record in records}, set(IDS))
        for record in records:
            self.assertEqual(record['unpatched_hex'], expected_unpatched[record['id']].hex())
            self.assertEqual(record['patched_hex'], bytes(len(expected_unpatched[record['id']])).hex())

    def test_changed_resource_length_rejected(self):
        entry = next(entry for entry in self.entries if entry['id'] == 'nul-northamerica')
        at, _, _ = layout_register.patch_span(entry)
        raw = bytearray(self.shipped)
        raw[at - 2:at] = b'\0\0'
        with self.assertRaisesRegex(layout_register.RegisterError, '64656.*length'):
            layout_register.apply_post_link_patches(raw, b'', [entry])

    def test_same_length_substitutions_rejected(self):
        self.assertEqual(len(self.entries), 3)
        for entry in self.entries:
            at, _, payload = layout_register.patch_span(entry)
            raw = bytearray(self.shipped)
            raw[at:at + len(payload)] = b'Z\0' * (len(payload) // 2)
            with self.subTest(id=entry['id']), self.assertRaisesRegex(layout_register.RegisterError, 'compiled text'):
                layout_register.apply_post_link_patches(raw, b'', [entry])

    def test_resource_file_offset_may_move_with_section_layout(self):
        image = pefile.PE(data=self.shipped, fast_load=True)
        section = next(section for section in image.sections if section.Name.rstrip(b'\0') == b'.rsrc')
        old_offset = section.PointerToRawData
        new_offset = old_offset + 0x200
        raw = bytearray(self.shipped[:old_offset] + bytes(0x200) + self.shipped[old_offset:])
        raw[section.get_file_offset() + 20:section.get_file_offset() + 24] = new_offset.to_bytes(4, 'little')
        for entry in self.entries:
            at, _, payload = layout_register.patch_span(entry)
            raw[at + 0x200:at + 0x200 + len(payload)] = bytes.fromhex(entry['unpatched_hex'])
        patched, records = layout_register.apply_post_link_patches(raw, b'', self.entries)
        expected = bytearray(raw)
        for entry in self.entries:
            at, _, payload = layout_register.patch_span(entry)
            expected[at + 0x200:at + 0x200 + len(payload)] = payload
        self.assertEqual(patched, expected)
        self.assertEqual({record['file_offset'] - layout_register.patch_span(entry)[0]
                          for record, entry in zip(records, self.entries)}, {0x200})

    def test_a_module_without_the_strings_is_refused(self):
        other = (buildgame.GAME / 'AoWEd.exe').read_bytes()
        with self.assertRaisesRegex(layout_register.RegisterError, 'not found'):
            layout_register.apply_post_link_patches(other, b'', self.entries)

    def test_source_placeholder_lengths(self):
        source = (buildgame.REPO / 'src' / 'delphi3' / 'AoWEPACK' / 'inc' / 'intf_P1_01.inc').read_text(encoding='cp1252')
        self.assertIn("CoPublishedByRStr = 'XXXXXXXXXXXXXXXX';", source)
        self.assertIn("NorthAmericaRStr = 'XXXXXXXXXXXXX';", source)
        self.assertIn("EuropeRStr = 'Europe';", source)
        self.assertEqual(source.count('original text is unknown'), 2)


ROUTINE = re.compile(r'(?i)(?:class )?(?:procedure|function|constructor|destructor) ([\w.]+)')


class SourceLines(unittest.TestCase):
    """Each source line of the register holds the text and lies in the routine that the entry gives."""

    def test_source_lines(self):
        for entry in layout_register.load()['entries']:
            self.assertTrue(entry['source'], entry['id'])
            for place in entry['source']:
                with self.subTest(id=entry['id'], path=place['path'], line=place['line']):
                    lines = (buildgame.REPO / place['path']).read_text(encoding='cp1252').splitlines()
                    self.assertLessEqual(place['line'], len(lines))
                    self.assertIn(place['text'], lines[place['line'] - 1])
                    if 'routine' in place:
                        headings = [found[1] for found in map(ROUTINE.match, lines[:place['line']]) if found]
                        self.assertEqual(headings[-1], place['routine'])
            if 'symbol' in entry:
                self.assertTrue(any(entry['symbol'] in place['text'] for place in entry['source']), entry['id'])


if __name__ == '__main__':
    unittest.main()
