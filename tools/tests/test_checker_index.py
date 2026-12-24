"""The relocation index, checked span reads and the analysis record.

reloc_index stands alone; read() reports one status per span and every
relocation record that intersects it; an analysis keeps its claims, its
unclaimed gaps and its typed fields.
"""
import os
import subprocess
import sys
import unittest
from types import SimpleNamespace as NS

import reloc_index as ri
from .support import Image, p32

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def image(relocs=(), raw=0x800):
    result = Image(b'\xc3', relocs=list(relocs))
    result.pe.sections[1].SizeOfRawData = raw
    return result


class IndexTests(unittest.TestCase):
    def test_imports_without_capstone_or_match(self):
        code = ("import sys; sys.modules['capstone'] = None; import reloc_index; "
                "assert 'match' not in sys.modules and 'match_fields' not in sys.modules")
        subprocess.run([sys.executable, '-B', '-c', code], cwd=TOOLS, check=True)

    def test_one_cached_index_per_image(self):
        img = image([0x2000])
        self.assertIs(ri.relocations(img), ri.relocations(img))
        self.assertTrue(ri.relocations(img).complete)

    def test_intersecting_includes_a_record_starting_before(self):
        index = ri.relocations(image([0x2000, 0x2008]))
        self.assertEqual([ri.Record(0x402000, 4, ri.HIGHLOW)], index.intersecting(0x402003, 1))
        self.assertEqual([], index.intersecting(0x402004, 4))
        self.assertEqual([ri.Record(0x402008, 4, ri.HIGHLOW)], index.intersecting(0x402004, 5))
        self.assertEqual(2, len(index.intersecting(0x401ffd, 0x10)))
        with self.assertRaises(ValueError):
            index.intersecting(0x402000, 0)

    def test_problems_never_answer_empty(self):
        for relocs in ([0x2000, 0x2002], [0x2000, 0x2000]):
            index = ri.relocations(image(relocs))
            self.assertFalse(index.complete)
            self.assertTrue(index.problems)
            with self.assertRaises(ri.RelocationsIncomplete):
                index.intersecting(0x402000, 4)
        with self.assertRaises(ri.RelocationsIncomplete):
            ri.relocations(Image(b'\xc3')).intersecting(0x402000, 4)

    def test_record_types(self):
        def entries(*pairs):
            img = Image(b'\xc3')
            img.pe.DIRECTORY_ENTRY_BASERELOC = [NS(entries=[NS(rva=rva, type=kind) for rva, kind in pairs])]
            return ri.relocations(img)
        index = entries((0x2000, ri.HIGHLOW), (0x2004, ri.ABSOLUTE))
        self.assertTrue(index.complete)
        self.assertEqual([ri.Record(0x402000, 4, ri.HIGHLOW)], index.records)
        unsupported = entries((0x2000, ri.HIGHLOW), (0x2010, ri.DIR64))
        self.assertFalse(unsupported.complete)
        self.assertIn(ri.Record(0x402010, 8, ri.DIR64), unsupported.records)
        self.assertTrue(any('unsupported' in p for p in unsupported.problems))


class ReadTests(unittest.TestCase):
    def test_statuses(self):
        img = image([0x2010])
        img.data[0x2000:0x2004] = p32(0x11223344)
        cases = {
            ri.OK: (0x402000, 4),
            ri.BAD_LENGTH: (0x402000, 0),
            ri.UNMAPPED: (0x400800, 4),
            ri.CROSS_SECTION: (0x401ffe, 4),
            ri.SHORT_RAW: (0x4027fe, 4),
            ri.ZERO_FILL: (0x402900, 4),
        }
        for status, (va, n) in cases.items():
            span = ri.read(img, va, n)
            self.assertEqual(status, span.status, hex(va))
            self.assertEqual(p32(0x11223344) if status == ri.OK else None, span.data)
        self.assertEqual(ri.BAD_LENGTH, ri.read(img, 0xfffffffe, 4).status)
        self.assertEqual(ri.BAD_LENGTH, ri.read(img, 0x402000, -1).status)

    def test_relocations_with_the_bytes(self):
        img = image([0x2010])
        span = ri.read(img, 0x402012, 2)
        self.assertEqual((ri.OK, 2), (span.status, len(span.data)))
        self.assertEqual([ri.Record(0x402010, 4, ri.HIGHLOW)], span.relocations)
        self.assertEqual([], ri.read(img, 0x402014, 4).relocations)
        # Unknown coverage is None, never an empty list.
        self.assertIsNone(ri.read(Image(b'\xc3'), 0x402000, 4).relocations)

    def test_scalar_callers_accept_only_clean_ok(self):
        import match_fields
        img = image([0x2010], raw=0x1000)
        img.pe.sections[1].Characteristics = 0x40000040
        self.assertEqual((bytes(4), None), match_fields.checked_read(img, 0x402000, 4, writable=False))
        self.assertIsNone(match_fields.checked_read(img, 0x40200e, 4)[0])      # meets the HIGHLOW at +10
        self.assertIsNone(match_fields.checked_read(img, 0x402013, 1)[0])      # inside it
        self.assertIsNone(match_fields.checked_read(Image(b'\xc3'), 0x402000, 4)[0])
        short = image([0x2010])
        self.assertIsNone(match_fields.checked_read(short, 0x4027fe, 4)[0])
        self.assertIsNone(match_fields.checked_read(short, 0x402900, 4)[0])


class TruncationTests(unittest.TestCase):
    def file(self, length):
        img = Image(b'\xc3', relocs=[])
        img.pe.__data__ = b'\xc3' * length
        img.pe.sections[0].PointerToRawData = 8
        return img

    def test_missing_file_bytes_are_short_raw(self):
        # 4096 declared raw bytes at file offset 8, in a file of 8 bytes.
        self.assertEqual(ri.SHORT_RAW, ri.read(self.file(8), 0x401000, 1).status)
        self.assertEqual(ri.SHORT_RAW, ri.read(self.file(10), 0x401001, 2).status)
        # Present bytes are ok, and past the declared raw data is zero fill.
        whole = self.file(8 + 0x1000)
        self.assertEqual(ri.OK, ri.read(whole, 0x401000, 1).status)
        whole.pe.sections[0].SizeOfRawData = 0x800
        self.assertEqual(ri.ZERO_FILL, ri.read(whole, 0x401900, 4).status)

    def test_the_bound_stops_where_the_file_does(self):
        import capstone
        import match_flow
        md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
        md.detail = True
        img = Image(b'\x90' * 8 + b'\xc3', relocs=[])
        img.pe.__data__ = b'\0' * 8 + b'\x90' * 4
        img.pe.sections[0].PointerToRawData = 8
        self.assertEqual(0x401004, match_flow.executable_end(img, 0x401000))
        a = match_flow.analyze(md, img, 0x401000, match_flow.executable_end(img, 0x401000))
        self.assertIn('fallthrough past end', [p.get('reason') for p in a.problems])


def dispatch(first, second):
    """Two guarded dispatches on one table at 402000: `first` and `second` cases."""
    def one(count, skip):
        return bytes.fromhex('83f8') + bytes([count - 1]) + b'\x77' + bytes([skip]) + b'\xff\x24\x85' + p32(0x402000)
    # JE second; first dispatch; second dispatch; RET (arm and default).
    code = b'\x74\x0c' + one(first, 7 + 12) + one(second, 7) + b'\xc3'
    relocs = [0x100a, 0x1016, 0x2000, 0x2004]
    return code, relocs


class ClaimTests(unittest.TestCase):
    def analysis(self, first, second):
        import capstone
        import match_flow
        md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
        md.detail = True
        code, relocs = dispatch(first, second)
        ret = 0x401000 + len(code) - 1
        img = Image(code, [(0x2000, p32(ret) * 2)], readonly=True, relocs=relocs)
        for section in img.pe.sections:
            section.SizeOfRawData = section.Misc_VirtualSize
        return match_flow.analyze(md, img, 0x401000, 0x401000 + len(code))

    def test_one_table_with_two_lengths_is_an_overlap(self):
        for first, second in ((1, 2), (2, 1)):     # both traversal orders
            a = self.analysis(first, second)
            self.assertIn('overlap', [p.get('reason') for p in a.problems], (first, second))

    def test_shared_storage_keeps_every_origin(self):
        a = self.analysis(2, 2)
        self.assertEqual([], a.problems)
        tables = [c for c in a.claims if c.kind == 'table']
        self.assertEqual(2, len(tables))
        self.assertEqual({(0x402000, 0x402008)}, {(c.start, c.end) for c in tables})
        self.assertEqual(2, len({c.origin for c in tables}))


class AnalysisRecordTests(unittest.TestCase):
    def test_claims_unclaimed_and_fields(self):
        import capstone
        import match_flow
        md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
        md.detail = True
        base = 0x401000
        # CMP EAX,1; JA ret; JMP [EAX*4+table]; NOP; table; two arms; RET; padding; then a far MOV.
        code = bytes.fromhex('83f801771cff24850d10400090') + p32(base + 0x15) + p32(base + 0x1b)
        code += bytes.fromhex('b801000000c3b802000000c3c3') + b'\xcc' * 8
        img = Image(code, readonly=True, relocs=[0x1008, 0x100d, 0x1011])
        a = match_flow.analyze(md, img, base, base + len(code))
        self.assertEqual([], a.problems)
        kinds = {(c.start - base, c.kind) for c in a.claims}
        self.assertIn((0xd, 'table'), kinds)
        self.assertIn((0, 'instruction'), kinds)
        # The NOP after the JMP and the INT3 padding are unclaimed, not dropped.
        self.assertEqual([(base + 0xc, base + 0xd), (base + 0x22, base + 0x2a)], a.unclaimed)
        entries = [f for f in a.fields if f.role == 'table_entry']
        self.assertEqual([(base + 0xd, base + 0x15, True), (base + 0x11, base + 0x1b, True)],
                         [(f.va, f.target, f.relocated) for f in entries])
        disp = [f for f in a.fields if f.origin == ('instruction', base + 5) and f.role == 'mem']
        self.assertEqual([(base + 8, 4, True)], [(f.va, f.width, f.relocated) for f in disp])
        covered = sum(c.end - c.start for c in a.claims)
        self.assertEqual(len(code), covered + sum(hi - lo for lo, hi in a.unclaimed))


if __name__ == '__main__':
    unittest.main()
