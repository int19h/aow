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


# Base relocations of sparse(): index base, table base and both entries.
SPARSE_RELOCS = [0x1007, 0x100e, 0x1016, 0x101a]
DENSE_RELOCS = [0x1008, 0x100c, 0x1010]


class MatchDataTests(unittest.TestCase):
    def test_data_changes_are_not_classified_as_layout(self):
        from match_flow import primary_classification
        self.assertEqual('changed_control_flow', primary_classification(['changed_case_index']))
        self.assertEqual('changed_constant_data', primary_classification(['changed_constant']))
        self.assertEqual('invalid_case_table', primary_classification(['invalid_case_table']))

    def compare(self, a, b, old=None, new=None, relocs=SPARSE_RELOCS):
        old, new = old or Image(a, relocs=relocs), new or Image(b, relocs=relocs)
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
        self.assertEqual([], self.compare(a, a, relocs=DENSE_RELOCS))
        b = bytearray(a)
        b[16:20] = p32(0x402000)
        self.assertIn('invalid_case_table', self.compare(a, b, relocs=DENSE_RELOCS))

    def test_relocated_sparse_table(self):
        a, b = sparse(), sparse(0x501000)
        old, new = Image(a, relocs=SPARSE_RELOCS), Image(b, relocs=SPARSE_RELOCS)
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
        relocs = [0x1007, 0x100e, 0x2100, 0x2104]
        old, new = (Image(code, extras, readonly=True, relocs=relocs),
                    Image(code, extras, readonly=True, relocs=relocs))
        self.assertEqual([], self.compare(code, code, old, new))
        new.data[0x2000] = 1
        self.assertIn('changed_case_index', self.compare(code, code, old, new))

    def test_constant_value_and_relocation_exclusions(self):
        code = bytes.fromhex('a100204000c3')
        images = [Image(code, [(0x2000, p32(v))], readonly=True, relocs=[0x1001]) for v in (1, 32)]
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
        # A HIGHLOW starting one byte before the read still covers it.
        images[0].relocations = [0x401001, 0x402000]
        self.assertIsNone(constant_bytes(images[0], 0x402001, 1))
        self.assertEqual([], self.compare(code, code, *images))

    def test_a_read_of_unproved_reach_is_not_compared_as_equal(self):
        # MOV ECX,32; BT dword [402000],ECX; SETC AL; RET: BT reads 402004.
        code = bytes.fromhex('b9200000000fa30d00204000') + bytes.fromhex('0f92c0c3')
        def images(second):
            out = [Image(code, [(0x2000, p32(0) + p32(v))], readonly=True, relocs=[0x1008]) for v in (0, second)]
            for image in out:
                for section in image.pe.sections:
                    section.SizeOfRawData = section.Misc_VirtualSize
            return out
        for second in (0, 1):
            self.assertIn('unverified_constant', self.compare(code, code, *images(second)), second)
        # Control: an immediate bit offset reads the operand's own dword.
        imm = bytes.fromhex('0fba250020400000') + bytes.fromhex('0f92c0c3')
        def imm_images(first):
            out = [Image(imm, [(0x2000, p32(v))], readonly=True, relocs=[0x1003]) for v in (0, first)]
            for image in out:
                for section in image.pe.sections:
                    section.SizeOfRawData = section.Misc_VirtualSize
            return out
        self.assertEqual([], self.compare(imm, imm, *imm_images(0)))
        self.assertIn('changed_constant', self.compare(imm, imm, *imm_images(1)))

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
