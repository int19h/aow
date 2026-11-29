"""Mutations of data that formerly escaped both MATCH and addrcheck."""
import unittest
from types import SimpleNamespace as NS

import match
from match_data import constant_bytes
from .support import Image, p32


def sparse(base=0x401000):
    code = bytes.fromhex('83f80377198a80') + p32(base+18)
    code += bytes.fromhex('ff2485') + p32(base+22)
    return code + bytes([0, 1, 0, 1]) + p32(base+30) + p32(base+36) + bytes.fromhex('b801000000c3b802000000c3')


class MatchDataTests(unittest.TestCase):
    def test_data_changes_are_not_classified_as_layout(self):
        from match_flow import primary_classification
        self.assertEqual('changed_control_flow', primary_classification(['changed_case_index']))
        self.assertEqual('changed_constant_data', primary_classification(['changed_constant']))
        self.assertEqual('invalid_case_table', primary_classification(['invalid_case_table']))

    def compare(self, a, b, old=None, new=None):
        old, new = old or Image(a), new or Image(b)
        md = match.capstone.Cs(match.capstone.CS_ARCH_X86, match.capstone.CS_MODE_32)
        md.detail = True
        return match.control_flow(md, old, new, 0x401000, 0x401000, len(a), len(b),
                                  {'next': (0x401000+len(a), 1)}, ({}, {}))[2]

    def test_sparse_index_swap(self):
        a = sparse()
        self.assertEqual([], self.compare(a, a))
        b = bytearray(a)
        b[18:22] = bytes([1, 0, 0, 1])
        self.assertIn('changed_case_index', self.compare(a, b))

    def test_each_address_entry(self):
        a = sparse()
        for offset in (22, 26):
            with self.subTest(offset=offset):
                b = bytearray(a)
                b[offset:offset+4] = p32(0x401024 if offset == 22 else 0x40101e)
                self.assertIn('changed_edge', self.compare(a, b))

    def test_invalid_first_entry_is_not_skipped(self):
        a = sparse()
        b = bytearray(a)
        b[22:26] = p32(0)
        self.assertIn('invalid_case_table', self.compare(a, b))

    def test_dense_bound_covers_invalid_last_entry(self):
        a = bytes.fromhex('83f801770fff2485') + p32(0x40100c)
        a += p32(0x401014) + p32(0x40101a) + bytes.fromhex('b801000000c3b802000000c3')
        self.assertEqual([], self.compare(a, a))
        b = bytearray(a)
        b[16:20] = p32(0x402000)
        self.assertIn('invalid_case_table', self.compare(a, b))

    def test_relocated_sparse_table(self):
        a, b = sparse(), sparse(0x501000)
        old, new = Image(a), Image(b)
        new.base = new.lo = 0x500000
        new.hi = 0x504000
        md = match.capstone.Cs(match.capstone.CS_ARCH_X86, match.capstone.CS_MODE_32)
        md.detail = True
        self.assertEqual([], match.control_flow(md, old, new, 0x401000, 0x501000, len(a), len(b),
                         {'next': (0x401000+len(a), 1)}, ({}, {}))[2])

    def test_out_of_line_case_tables(self):
        code = bytes.fromhex('83f80377138a80') + p32(0x402000)
        code += bytes.fromhex('ff2485') + p32(0x402100)
        code += bytes.fromhex('b801000000c3b802000000c3')
        extras = [(0x2000, bytes([0, 1, 0, 1])),
                  (0x2100, p32(0x401012) + p32(0x401018))]
        old, new = Image(code, extras), Image(code, extras)
        self.assertEqual([], self.compare(code, code, old, new))
        new.data[0x2000] = 1
        self.assertIn('changed_case_index', self.compare(code, code, old, new))

    def test_constant_value_and_relocation_exclusions(self):
        code = bytes.fromhex('a100204000c3')
        images = [Image(code, [(0x2000, p32(v))], readonly=True) for v in (1, 32)]
        for image in images:
            for section in image.pe.sections:
                section.SizeOfRawData = section.Misc_VirtualSize
        self.assertIn('changed_constant', self.compare(code, code, *images))
        images[1].pe.sections[1].Characteristics |= 0x80000000
        self.assertIn('changed_constant', self.compare(code, code, *images))
        images[1].data[0x2000:0x2004] = p32(1)
        self.assertEqual([], self.compare(code, code, *images))
        images[1].pe.sections[1].Characteristics &= ~0x80000000
        images[0].pe.sections[1].Characteristics |= 0x80000000
        self.assertEqual([], self.compare(code, code, *images))
        images[0].pe.sections[1].Characteristics &= ~0x80000000
        images[0].pe.DIRECTORY_ENTRY_BASERELOC = [NS(entries=[NS(rva=0x2000, type=3)])]
        del images[0]._match_data_relocations
        self.assertIsNone(constant_bytes(images[0], 0x402001, 1))
        self.assertEqual([], self.compare(code, code, *images))

    def test_audit_reports_unpaired_tables(self):
        from casecheck import audit
        code = sparse()
        inp = NS(functions=[], sigs={'missing': (0x401000, len(code))},
                 old=Image(code), new=Image(code), old_exception=None, new_exception=None,
                 syms={}, text=0x401000)
        _, findings = audit(inp)
        self.assertEqual(['unpaired_case_table'], [r['classification'] for r in findings])


if __name__ == '__main__':
    unittest.main()
