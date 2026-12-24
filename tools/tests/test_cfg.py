"""Control flow of two routines: edges, tables, exception descriptors and the address evidence they allow."""
import re
import unittest
from unittest.mock import patch

import addrcheck
import match
from match_flow import compare_cfg, original_extent
from .support import Image, on_exception_program, p32


def exception_relocs(code):
    """RVAs of on_exception_program's descriptor PUSH and handler words."""
    marker = code.find(p32(2) + p32(0x402000))
    if marker < 0:
        marker = code.find(p32(2) + p32(0x402010))
    words = [marker + 4 + 4 * j for j in range(4)]
    return [0x1000 + offset for offset in [7] + words if offset + 4 <= len(code)]


def masked(ins, image):
    """A row with every in-image value masked, so that only the flow layer can tell two targets apart."""
    text = re.sub(r'0x[0-9a-f]+', lambda m: 'ADDR' if image.contains(int(m.group(0), 16)) else m.group(0), ins.op_str)
    if ins.mnemonic[0] == 'j' or ins.mnemonic == 'call':
        text = re.sub(r'^(0x[0-9a-f]+|ADDR)$', 'TARGET', text)
    return ins.mnemonic, text


def stream(hexcode, address=0x401000):
    md = match.capstone.Cs(match.capstone.CS_ARCH_X86, match.capstone.CS_MODE_32)
    md.detail = True
    image = Image(bytes.fromhex(hexcode))
    return [(masked(i, image), i) for i in md.disasm(bytes.fromhex(hexcode), address)]


class CFGTests(unittest.TestCase):
    def compare(self, old, new):
        return compare_cfg(stream(old), stream(new), 0x401000, 0x401000,
                           len(bytes.fromhex(old)), len(bytes.fromhex(new)))[0]

    def test_retargeted_branch(self):
        a, b = '85c97405b801000000c3', '85c97400b801000000c3'
        self.assertEqual(-1, match.compare([n for n, _ in stream(a)], [n for n, _ in stream(b)]))
        self.assertIn('changed_edge', self.compare(a, b))

    def test_middle_of_instruction(self):
        self.assertIn('invalid_target_boundary', self.compare('85c97405b801000000c3', '85c97401b801000000c3'))

    def test_reachable_suffix(self):
        self.assertIn('coverage_gap', self.compare('90', '90b801000000c3'))
        self.assertIn('changed_reachability', self.compare('90', '90b801000000c3'))

    def test_unreachable_padding(self):
        self.assertEqual([], self.compare('c3', 'c3909090'))

    def test_layout_only(self):
        self.assertEqual(['layout_only'], self.compare('85c974029090c3', '85c90f84020000009090c3'))

    def test_relocated_entry(self):
        a, b = stream('85c97400c3'), stream('85c97400c3', 0x501000)
        self.assertEqual([], compare_cfg(a, b, 0x401000, 0x501000, 5, 5)[0])

    def test_literal_push_is_not_code_root(self):
        # The pushed literal is inside the range but points at undecodable data.
        self.assertEqual([], self.compare('6807104000c3900f', '6807104000c3900f'))

    def test_case_table(self):
        md = match.capstone.Cs(match.capstone.CS_ARCH_X86, match.capstone.CS_MODE_32)
        md.detail = True
        # Without CMP/JA the run of pointers proves no bound.
        unguarded = bytes.fromhex('ff24850810400090') + p32(0x401010) + p32(0x401016)
        unguarded += bytes.fromhex('b801000000c3b802000000c3')
        image = Image(unguarded, relocs=[0x1003, 0x1008, 0x100c])
        stream = addrcheck.decode(md, image, 0x401000, len(unguarded), None)
        self.assertIn('invalid_case_table', compare_cfg(stream, stream, 0x401000, 0x401000,
                                                        len(unguarded), len(unguarded))[0])
        code = bytes.fromhex('83f801771cff24850d10400090') + p32(0x401015) + p32(0x40101b)
        code += bytes.fromhex('b801000000c3b802000000c3c3')
        image = Image(code, relocs=[0x1008, 0x100d, 0x1011])
        table_stream = addrcheck.decode(md, image, 0x401000, len(code), None)
        self.assertTrue(any(n[0] == '.table' for n, _ in table_stream))
        self.assertEqual([], compare_cfg(table_stream, table_stream, 0x401000, 0x401000,
                                         len(code), len(code))[0])
        data = bytes(image.data)
        reader = lambda address, size: data[address - image.base:address - image.base + size]
        with patch.object(image, 'bytes_at', side_effect=reader), patch.object(image, 'data', None): self.assertEqual([], match.control_flow(md, image, image, 0x401000, 0x401000, len(code), len(code), {'next': (0x401000 + len(code), 1)}, ({}, {}))[2])

    def test_control_size_prefix(self):
        self.assertIn('control_operand_size', self.compare('c3', '66c3'))

    def exception_compare(self, old, new):
        images = [Image(code, relocs=exception_relocs(code)) for code in (old, new)]
        md = match.capstone.Cs(match.capstone.CS_ARCH_X86, match.capstone.CS_MODE_32)
        md.detail = True
        streams = [addrcheck.decode(md, img, 0x401000, len(code), 0x401300)
                   for img, code in zip(images, (old, new))]
        self.assertTrue(any(n[0] == '.handlers' for n, _ in streams[0]))
        return compare_cfg(*streams, 0x401000, 0x401000, len(old), len(new), *images,
                           ({0x401300: '@HandleOnException'},)*2)[0]

    def test_exception_handler_target(self):
        a = on_exception_program(False)
        b = bytearray(a)
        marker = a.index(p32(2) + p32(0x402000))
        b[marker+8:marker+12], b[marker+16:marker+20] = b[marker+16:marker+20], b[marker+8:marker+12]
        self.assertIn('changed_exception_table', self.exception_compare(a, b))
        b[marker+8:marker+12] = p32(0x401002)
        self.assertIn('invalid_target_boundary', self.exception_compare(a, b))

    def test_classes_are_address_obligations(self):
        self.assertEqual([], self.exception_compare(on_exception_program(False), on_exception_program(True)))

    def test_truncated_exception_table(self):
        code = on_exception_program(False)
        cut = code.index(p32(2) + p32(0x402000)) + 6
        self.assertIn('incomplete_exception_table', self.exception_compare(code[:cut], code[:cut]))

    def test_overlapping_signature_is_logged(self):
        md = match.capstone.Cs(match.capstone.CS_ARCH_X86, match.capstone.CS_MODE_32)
        md.detail = True
        image = Image(bytes.fromhex('90c3'))
        _, _, classes, details, ra, rb = match.control_flow(md, image, image, 0x401000, 0x401000,
            2, 2, {'f': (0x401000, 2), 'next': (0x401001, 1)}, ({}, {}), include_reached=True)
        self.assertIn('extent_truncated_by_next_signature', classes)
        self.assertTrue(ra and rb)

    def test_extent_bound(self):
        self.assertEqual(20, original_extent({'f': (100, 5), 'g': (120, 1)}, 100, 5))
        self.assertEqual(133, original_extent({'f': (100, 5)}, 100, 5))

    def test_loop_target(self):
        self.assertIn('changed_edge', self.compare('e20090c3', 'e20190c3'))

    def test_ordered_case_entries(self):
        a = bytes.fromhex('ff24850810400090') + p32(0x401010) + p32(0x401016)
        a += bytes.fromhex('b801000000c3b802000000c3')
        b = a[:8] + a[12:16] + a[8:12] + a[16:]
        md = match.capstone.Cs(match.capstone.CS_ARCH_X86, match.capstone.CS_MODE_32)
        md.detail = True
        streams = [addrcheck.decode(md, Image(c, relocs=[0x1003, 0x1008, 0x100c]), 0x401000, len(c), None)
                   for c in (a, b)]
        self.assertIn('changed_edge', compare_cfg(*streams, 0x401000, 0x401000, len(a), len(b))[0])

    def address_evidence(self, a, b, exception=False):
        from types import SimpleNamespace as NS
        a, b = (bytes.fromhex(x) if isinstance(x, str) else x for x in (a, b))
        old, new = Image(a), Image(b)
        inp = NS(old=old, new=new, syms={'fixture': [('0001', 0)]}, text=0x401000, show=None, module_matches=[],
                 sigs={'fixture': (0x401000, len(a))},
                 functions=[NS(name='fixture', original_name='fixture', ova=0x401000, osize=len(a),
                               nva=0x401000, nsize=len(b))])
        if exception:
            # The original reaches the handler through an import thunk, the rebuilt host by its map.
            old.pe.DIRECTORY_ENTRY_IMPORT = [NS(imports=[NS(name=b'System.@HandleOnException@fixture',
                                                             address=0x402100)])]
            old.data[0x1300:0x1306] = b'\xff\x25' + p32(0x402100)
            inp.syms['@HandleOnException'] = [('0001', 0x300)]
            # The descriptor words and the import thunk's cell are relocated.
            old.relocations = [0x400000 + rva for rva in exception_relocs(a) + [0x1302]]
            new.relocations = [0x400000 + rva for rva in exception_relocs(b)]
        naming = NS(read_sites=set(), check_constants=lambda *args: None,
                    reference_pair=lambda inp, o, n, kind: (o, n), get=lambda *args: [], same=lambda *args: False)
        self.last_read_sites = naming.read_sites
        return addrcheck.collect(inp, naming), inp.flow_rejections

    def test_unreachable_tail_has_no_address_evidence(self):
        evidence, rejected = self.address_evidence('c3 a100204000', 'c3 a110204000')
        self.assertFalse(rejected)
        self.assertFalse(evidence)
        self.assertFalse(self.last_read_sites)

    def test_addrcheck_rejects_changed_flow(self):
        evidence, rejected = self.address_evidence('85c97405b801000000c3', '85c97400b801000000c3')
        self.assertFalse(evidence)
        self.assertIn('changed_edge', rejected['fixture'])

    def test_addrcheck_collects_class_identities(self):
        evidence, rejected = self.address_evidence(on_exception_program(False), on_exception_program(True), True)
        self.assertFalse(rejected)
        self.assertIn((0x402000, 0x402010), evidence)
        self.assertIn((0x402010, 0x402000), evidence)


if __name__ == '__main__':
    unittest.main()


