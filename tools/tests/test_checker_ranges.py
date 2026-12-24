"""One initialized-range check for scalar constants and pooled reads (#25).

A pooled constant may have two compiled partners only when both slices are
initialized, relocation-free and equal, and every reference that can touch
the slice is a direct read wholly inside it. The fixtures state their raw
sizes, read sites and relocation index explicitly.
"""
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace as NS

import addrcheck
from match_data import constant_bytes
from .support import Image, p32


def read_word(address):
    """mov ax, word ptr [address]: the displacement is at +2."""
    return bytes.fromhex('66a1') + p32(address)


def image(code, data, readonly, relocs):
    img = Image(code, [(0x2000, data)], readonly=readonly, relocs=relocs)
    for section in img.pe.sections:
        section.SizeOfRawData = section.Misc_VirtualSize
    # The same relocations as a parsed directory, for readers of pefile's form.
    img.pe.DIRECTORY_ENTRY_BASERELOC = [NS(entries=[NS(rva=rva, type=3) for rva in relocs])]
    return img


class PoolFixture:
    """One original function reading `reads[0]`, one compiled reading `reads[1]`.

    Each element of reads is a list of addresses read with a 16-bit load;
    the code is the loads followed by any `extra` instructions and RET.
    """

    def __init__(self, original_reads, compiled_reads, extra=(b'', b''),
                 data=(None, None), relocs=((), ())):
        self.codes = []
        self.relocs = []
        for side, (reads, more) in enumerate(zip((original_reads, compiled_reads), extra)):
            code = b''.join(read_word(a) for a in reads)
            fields = [0x1000 + 6 * k + 2 for k in range(len(reads))]
            if more:
                fields += [0x1000 + len(code) + offset for offset in more[1]]
                code += more[0]
            code += b'\xc3'
            self.codes.append(code)
            self.relocs.append(sorted(fields + [r - 0x400000 for r in relocs[side]]))
        payload = bytes(range(0x40, 0x80)) * 16
        self.data = [data[0] or payload, data[1] or payload]

    def findings(self, conflicted=()):
        old = image(self.codes[0], self.data[0], True, self.relocs[0])
        new = image(self.codes[1], self.data[1], False, self.relocs[1])
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, 'host.map')
            open(path, 'w').close()
            inp = NS(old=old, new=new, map_path=path, syms={}, text=0x401000, show=None,
                     sigs={'f': (0x401000, len(self.codes[0])), 'next': (0x401800, 1)},
                     original_path=Path(tmp) / 'fixture.exe', conflicted=set(conflicted),
                     functions=[addrcheck.Function('f', 'f', 0x401000, len(self.codes[0]),
                                                   0x401000, len(self.codes[1]))])
            names = addrcheck.Names(inp)
            evidence = addrcheck.collect(inp, names)
            self.evidence = evidence
            self.flow = inp.flow_rejections
            self.exempt = names.constant_pairs
            return [f for f in addrcheck.findings(evidence, names) if f.kind == 'inconsistency']


class PoolTests(unittest.TestCase):
    def split(self, p, relocs=((), ()), extra=(b'', b''), data=(None, None), rejected=()):
        """The original reads p twice; the compiled reads two partners.

        A compiled slice that fails the range check also fails the scalar
        constant check of the matched function (`rejected`); its addrcheck
        result is then the control-flow finding, never an exemption.
        """
        fixture = PoolFixture([p, p], [p + 0x100, p + 0x200], extra, data, relocs)
        found = fixture.findings()
        self.assertEqual({'f': list(rejected)} if rejected else {}, fixture.flow)
        if rejected or found:
            self.assertFalse({(p, p + 0x100), (p, p + 0x200)} <= fixture.exempt)
        else:
            self.assertTrue({(p, p + 0x100), (p, p + 0x200)} <= fixture.exempt)
        return found

    def assert_inconsistent(self, found, p):
        self.assertEqual(1, len(found), found)
        self.assertEqual(p, found[0].original)
        self.assertIn('original-partners', found[0].detail)
        for partner in (p + 0x100, p + 0x200):
            self.assertIn('%08X/' % partner, found[0].detail)

    def test_positive_control(self):
        for p in (0x402001, 0x402011):
            with self.subTest(p=hex(p)):
                self.assertEqual([], self.split(p))

    def test_relocation_starts_intersecting_the_read(self):
        # A two-byte read at p meets [r, r+4) for r in p-3 .. p+1.
        for side in (0, 1):
            for delta in (-3, -2, -1, 0, 1):
                for p in (0x402011,) + ((0x402001,) if delta >= -1 else ()):
                    with self.subTest(side=side, delta=delta, p=hex(p)):
                        start = p + delta + (0x100 if side else 0)
                        if side == 0:
                            self.assert_inconsistent(self.split(p, ((start,), ())), p)
                        else:
                            self.split(p, ((), (start,)), rejected=['unverified_constant'])

    def test_any_unbounded_reference_blocks_the_exemption(self):
        # A relocated word in data, disjoint from the read: some code may
        # index from it, and nothing bounds how far.
        for side in (0, 1):
            for delta in (-4, 2):
                with self.subTest(side=side, delta=delta):
                    p = 0x402011
                    start = p + delta + (0x100 if side else 0)
                    relocs = ((start,), ()) if side == 0 else ((), (start,))
                    self.assert_inconsistent(self.split(p, relocs), p)

    def test_map_symbols_do_not_bound_an_index(self):
        # MOV [ECX+ConstA-1],DL (a 1-based array) reaches ConstA although a
        # map symbol starts there; so does BTS with a register bit offset.
        p = 0x402040
        for name, store in (('indexed', bytes.fromhex('b9040000008891')), ('bit', bytes.fromhex('b9200000000fab0d'))):
            def code(side):
                dest = p + (0x100 if side else 0x300)
                data = store + p32(dest - 4) + read_word(p + 0x100 if side else p)
                data += read_word(p + 0x200 if side else p) + b'\xc3'
                img = image(data, bytes(range(0x40, 0x80)) * 16, not side,
                            [0x1000 + len(store) + k for k in (0, 6, 12)])
                return img, len(data)
            (old, n), (new, _) = code(0), code(1)
            with tempfile.TemporaryDirectory() as tmp:
                path = os.path.join(tmp, 'host.map')
                Path(path).write_text(' 0002:00000000 00001000H DATA DATA\n')
                # Starts between the store's displacement and the slice: a
                # signature on the original, map symbols on the compiled side.
                for syms, cut in (({}, {}), ({'Pool': [('0002', 0x100)], 'ConstA': [('0002', 0x140)]},
                                             {'Other': (0x402200, 1)})):
                    inp = NS(old=old, new=new, map_path=path, syms=syms, text=0x401000, show=None,
                             sigs=dict({'f': (0x401000, n), 'next': (0x401800, 1)}, **cut),
                             original_path=Path(tmp) / 'fixture.exe', conflicted=set(),
                             functions=[addrcheck.Function('f', 'f', 0x401000, n, 0x401000, n)])
                    names = addrcheck.Names(inp)
                    found = addrcheck.findings(addrcheck.collect(inp, names), names)
                    with self.subTest(store=name, symbols=sorted(syms)):
                        self.assertFalse({(p, p + 0x100), (p, p + 0x200)} <= names.constant_pairs)
                        self.assertIn('inconsistency', [f.kind for f in found])

    def test_changed_byte(self):
        p = 0x402011
        data = bytearray(bytes(range(0x40, 0x80)) * 16)
        data[p + 0x100 - 0x402000] ^= 1
        self.split(p, data=(None, bytes(data)), rejected=['changed_constant'])

    def test_truncated_raw_data(self):
        p = 0x402011
        fixture = PoolFixture([p, p], [p + 0x100, p + 0x200])
        old = image(fixture.codes[0], fixture.data[0], True, fixture.relocs[0])
        old.pe.sections[1].SizeOfRawData = 0x12
        self.assertIsNone(constant_bytes(old, p, 2))
        old.pe.sections[1].SizeOfRawData = 0x13
        self.assertIsNotNone(constant_bytes(old, p, 2, readonly=False))

    def test_escaping_interior_pointer(self):
        p = 0x402011
        push = (bytes.fromhex('68') + p32(p + 0x101), [1])
        self.assert_inconsistent(self.split(p, extra=(push, push)), p)

    def test_write_straddling_the_start(self):
        p = 0x402011
        # mov dword ptr [p+0x100-2], eax on the compiled side only.
        write = (bytes.fromhex('a3') + p32(p + 0x100 - 2), [1])
        other = (bytes.fromhex('a3') + p32(0x402300), [1])
        self.assert_inconsistent(self.split(p, extra=(other, write)), p)

    def test_read_starting_before_the_slice(self):
        p = 0x402011
        before = (bytes.fromhex('a1') + p32(p + 0x100 - 2), [1])
        # The original's partner read holds the same four bytes.
        other = (bytes.fromhex('a1') + p32(0x402300 + (p + 0x100 - 2) % 0x40), [1])
        self.assert_inconsistent(self.split(p, extra=(other, before)), p)

    def test_indexed_store_reaches_the_slice(self):
        # MOV [ECX+partner-delta],DL: with ECX=delta it writes the partner.
        p = 0x402040
        for delta in (0, 1, 17):
            def store(value):
                return bytes.fromhex('8891') + p32(value - delta), [2]
            fixture = PoolFixture([p, p], [p + 0x100, p + 0x200], (store(p + 0x300), store(p + 0x100)))
            found = fixture.findings()
            self.assertFalse({(p, p + 0x100), (p, p + 0x200)} <= fixture.exempt, delta)
            self.assertTrue(any(f.original == p and 'original-partners' in f.detail for f in found),
                            (delta, found))

    def test_store_the_decoder_calls_a_read(self):
        # FSTP qword [p] on the original, FSTP qword elsewhere on the compiled side.
        p = 0x402011
        original = (bytes.fromhex('dd1d') + p32(p), [2])
        compiled = (bytes.fromhex('dd1d') + p32(0x402300), [2])
        self.assert_inconsistent(self.split(p, extra=(original, compiled)), p)

    def test_a_register_bit_offset_store_reaches_the_slice(self):
        # MOV ECX,32; BTS/BTC dword [partner-4],ECX sets bit 0 of the partner.
        p = 0x402040
        for opcode in ('0fab0d', '0fbb0d'):
            def bit(v):
                return bytes.fromhex('b920000000' + opcode) + p32(v - 4), [8]
            fixture = PoolFixture([p, p], [p + 0x100, p + 0x200], (bit(p + 0x300), bit(p + 0x100)))
            found = fixture.findings()
            self.assertFalse({(p, p + 0x100), (p, p + 0x200)} <= fixture.exempt, opcode)
            self.assertTrue(any(f.original == p and 'original-partners' in f.detail for f in found), opcode)

    def test_a_conflicted_routine_gives_no_positional_evidence(self):
        fixture = PoolFixture([0x402011], [0x402111])
        fixture.findings()
        self.assertTrue(fixture.evidence)
        fixture.findings(conflicted={0x401000})
        self.assertFalse(fixture.evidence)

    def test_reverse_pairing(self):
        p = 0x402111
        fixture = PoolFixture([p - 0x100, p - 0x80], [p, p])
        self.assertEqual([], fixture.findings())
        fixture = PoolFixture([p - 0x100, p - 0x80], [p, p], relocs=((p - 0x100 - 1,), ()))
        found = fixture.findings()
        self.assertEqual(1, len(found), found)
        self.assertEqual(p, found[0].compiled)
        self.assertIn('compiled-partners', found[0].detail)


if __name__ == '__main__':
    unittest.main()
