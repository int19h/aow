"""Address fields are decided by base relocations, not by value ranges (#28, #14).

Every image here states its relocations (image.relocations, a complete
index) or deliberately states none (unknown coverage). Nothing is inferred
from a value lying inside an image.
"""
import unittest
from types import SimpleNamespace as NS

import addrcheck
import callcheck
import match
from .support import Image, on_exception_program, p32

MD = match.capstone.Cs(match.capstone.CS_ARCH_X86, match.capstone.CS_MODE_32)
MD.detail = True


def image(code, relocs=(), base=0x400000, size=0x4000, extras=(), known=True):
    """A fixture image at `base`; relocs are offsets of HIGHLOW fields in the code."""
    img = Image(bytes.fromhex(code) if isinstance(code, str) else code, extras)
    img.base = img.lo = base
    img.hi = base + size
    if len(img.data) < size:
        img.data.extend(bytes(size - len(img.data)))
    if known:
        img.relocations = [base + 0x1000 + offset for offset in relocs]
    return img


def rows(img, length=None):
    va = img.base + 0x1000
    length = length or len(img.data) - 0x1000
    return match.decode_stream(MD, img, va, length, None)


def same(a, b, length):
    """match.compare on the decoded streams: True when the CLI would call them equal."""
    x = [n for n, _ in rows(a, length)]
    y = [n for n, _ in rows(b, length)]
    return match.compare(x, y) == -1


def evidence(img, length):
    return [addrcheck.operands(ins, img) for _, ins in rows(img, length) if ins is not None]


class LiteralFieldTests(unittest.TestCase):
    def test_issue_28_constant_inside_one_image(self):
        # AoW.exe ends at 0x60c000, the rebuilt host at 0x67e000.
        code = 'ba76836700c3'
        old, new = image(code, size=0x20c000), image(code, size=0x27e000)
        self.assertTrue(same(old, new, 6))
        self.assertEqual([{}, {}], evidence(new, 6))
        # A different colour inside both images is a different literal.
        other = image('ba77835000c3', size=0x27e000)
        self.assertFalse(same(image('ba76835000c3', size=0x20c000), other, 6))

    def test_issue_14_literal_displacements_and_immediates(self):
        for a, b in (('8d8500204000c3', '8d8504204000c3'),          # lea eax, [ebp + n]
                     ('b801104000c3', 'b802104000c3'),              # mov eax, n
                     ('8d842400204000c3', '8d842404204000c3'),      # lea eax, [esp + n]
                     ('8d8500e0bfffc3', '8d8504e0bfffc3'),          # lea eax, [ebp - n]
                     ('8d048500204000c3', '8d048504204000c3'),      # lea eax, [eax*4 + n]
                     ('c7050020400001104000c3', 'c7050020400002104000c3')):  # two fields
            with self.subTest(a=a):
                n = len(bytes.fromhex(a))
                self.assertFalse(same(image(a), image(b), n))
                self.assertTrue(same(image(a), image(a), n))
                self.assertEqual([{}, {}], evidence(image(a), n))
                self.assertEqual([{}, {}], evidence(image(b), n))

    def test_implicit_shift_count_is_literal(self):
        # SAR EDX, 1 (D1 /7) has no encoded immediate.
        self.assertTrue(same(image('d1fac3'), image('d1fac3'), 3))
        self.assertFalse(same(image('d1fac3'), image('c1fa02c3'), 4))

    def test_fs_offset_is_literal(self):
        self.assertFalse(same(image('648b0500000000c3'), image('648b0504000000c3'), 8))


class RelocatedFieldTests(unittest.TestCase):
    def peers(self, code_a, code_b, relocs_a, relocs_b, base_b=0x500000):
        return image(code_a, relocs_a), image(code_b, relocs_b, base=base_b)

    def test_rebased_peers_with_paired_fixups(self):
        a, b = self.peers('a100204000c3', 'a100205000c3', [1], [1])
        self.assertTrue(same(a, b, 6))
        self.assertEqual([{(1, 'mem'): 0x402000}, {}], evidence(a, 6))
        self.assertEqual([{(1, 'mem'): 0x502000}, {}], evidence(b, 6))
        # Two fields, only the displacement relocated: the immediate stays literal.
        a, b = self.peers('c7050020400001000000c3', 'c7050020500001000000c3', [2], [2])
        self.assertTrue(same(a, b, 11))
        self.assertEqual({(0, 'mem'): 0x402000}, evidence(a, 11)[0])
        a, b = self.peers('c7050020400001000000c3', 'c7050020500002000000c3', [2], [2])
        self.assertFalse(same(a, b, 11))
        # Both relocated: a pointer stored into a pointer cell.
        a, b = self.peers('c7050020400010204000c3', 'c7050020500010205000c3', [2, 6], [2, 6])
        self.assertTrue(same(a, b, 11))
        self.assertEqual({(0, 'mem'): 0x402000, (1, 'imm'): 0x402010}, evidence(a, 11)[0])

    def test_fixup_mutations_are_rejected(self):
        code_a, code_b = 'a100204000c3', 'a100205000c3'
        for name, relocs_b in (('removed', []), ('shifted', [2]), ('early', [0])):
            with self.subTest(fixup=name):
                a, b = self.peers(code_a, code_b, [1], relocs_b)
                self.assertFalse(same(a, b, 6))
                self.assertEqual({}, evidence(b, 6)[0])
        a, b = self.peers(code_a, code_b, [1], [1])
        b.relocations = [0x501001, 0x501001]
        self.assertFalse(same(a, b, 6))
        # A stripped directory: the same bytes against themselves are not equal.
        stripped = image(code_a, known=False)
        self.assertFalse(same(stripped, stripped, 6))
        self.assertEqual({}, evidence(stripped, 6)[0])

    def test_table_needs_relocated_base_and_entries(self):
        code = bytes.fromhex('83f801770fff2485') + p32(0x40100c)
        code += p32(0x401014) + p32(0x40101a) + bytes.fromhex('b801000000c3b802000000c3')
        relocs = [8, 12, 16]
        old, new = image(code, relocs), image(code, relocs)
        flow = lambda a, b: match.control_flow(MD, a, b, 0x401000, 0x401000, len(code), len(code),
                                               {'next': (0x401000 + len(code), 1)}, ({}, {}))[2]
        self.assertEqual([], flow(old, new))
        for missing in relocs:
            with self.subTest(missing=missing):
                broken = image(code, [r for r in relocs if r != missing])
                self.assertIn('invalid_case_table', flow(old, broken))

    def test_exception_words_need_relocations(self):
        code = on_exception_program(False)
        marker = code.index(p32(2) + p32(0x402000))
        relocs = [7, marker + 4, marker + 8, marker + 12, marker + 16]
        handlers = ({0x401300: '@HandleOnException'},) * 2

        def classes(a, b):
            streams = [match.decode_stream(MD, img, 0x401000, len(code), 0x401300) for img in (a, b)]
            from match_flow import compare_cfg
            return compare_cfg(*streams, 0x401000, 0x401000, len(code), len(code), a, b, handlers)[0]
        self.assertEqual([], classes(image(code, relocs), image(code, relocs)))
        for missing in relocs[1:]:
            with self.subTest(missing=missing):
                self.assertNotEqual([], classes(image(code, relocs), image(code, [r for r in relocs if r != missing])))

    def test_absolute_call_slot_needs_a_relocation(self):
        code = bytes.fromhex('ff1500204000c3')
        names = NS(get=lambda side, target: {'Unit.Proc'} if target == 0x402000 else set(),
                   destination=lambda side, image, target: target, supplier=lambda side, target: None)

        def kinds(relocs):
            img = image(code, relocs)
            inp = NS(old=img, new=img, sigs={'f': (0x401000, len(code)), 'next': (0x401000 + len(code), 1)},
                     syms={}, text=0x401000, original_path=callcheck.Path('fixture.exe'),
                     functions=[addrcheck.Function('f', 'f', 0x401000, len(code), 0x401000, len(code))])
            inventory = callcheck.audit(inp, names)['inventory'][0]
            return [c['kind'] for c in inventory['original_calls']]
        self.assertEqual(['direct'], kinds([2]))
        self.assertEqual(['indirect_literal'], kinds([]))

    def test_import_thunk_needs_a_relocated_cell(self):
        from match_flow import helper_addresses
        for relocs, expected in (([3], {0x401001: '@HandleOnException'}), ([], {})):
            img = image('90ff2500214000', relocs)
            img.pe.DIRECTORY_ENTRY_IMPORT = [NS(imports=[NS(name=b'System.@HandleOnException@x', address=0x402100)])]
            self.assertEqual(expected, helper_addresses(NS(old=img, syms={}, text=0x401000))[0])

    def test_loop_edge(self):
        # A loop's rel8 destination is a transfer target, never a field.
        flow = lambda a, b: match.control_flow(MD, image(a), image(b), 0x401000, 0x401000, 5, 5,
                                               {'next': (0x401005, 1)}, ({}, {}))[2]
        self.assertEqual([], flow('9090e2fcc3', '9090e2fcc3'))
        self.assertNotEqual([], flow('9090e2fcc3', '9090e2fdc3'))



class CountTests(unittest.TestCase):
    """Every word a checker reads as a count or an identity is checked first."""

    def descriptor(self, count_relocated):
        # JMP @HandleOnException; count 1; class 0 (else); handler +17; RET.
        import match_flow
        code = b'\xe9' + p32(0x1000 - 5) + p32(1) + p32(0) + p32(0x401011) + b'\xc3'
        handlers = {0x402000: '@HandleOnException'}
        a = Image(code, relocs=[0x100d])
        b = Image(code, relocs=[0x100d] + ([0x1005] if count_relocated else []))
        sigs = {'f': (0x401000, len(code)), 'g': (0x401000 + len(code), 1)}
        return match_flow.analyze_pair(MD, a, b, 0x401000, 0x401000, len(code), len(code), sigs,
                                       (handlers, handlers)).classes

    def test_a_relocated_descriptor_count(self):
        self.assertIn('incomplete_exception_table', self.descriptor(True))
        self.assertEqual([], self.descriptor(False))

    def test_legacy_and_graph_readers_need_a_literal_count(self):
        import match_flow
        code = b'\xe9' + p32(0x1000 - 5) + p32(1) + p32(0) + p32(0x401011) + b'\xc3'
        for relocs, expected in (([0x100d], 1), ([0x1005, 0x100d], None)):
            img = Image(code, relocs=relocs)
            self.assertEqual(expected, match_flow.descriptor_count(img, 0x401005, 0x401000 + len(code)))
            stream = match.decode_stream(MD, img, 0x401000, len(code), 0x402000)
            handlers = [n for n, _ in stream if n[0] == '.handlers']
            self.assertEqual(['INCOMPLETE'] if expected is None else ['0x0:11'], [n[1] for n in handlers])
            problems = match_flow.exception_tables(stream, 0x401000, len(code), img,
                                                   {0x402000: '@HandleOnException'})[1]
            self.assertEqual(expected is None, any(p['classification'] == 'incomplete_exception_table'
                                                    for p in problems))

    def test_incomplete_coverage_settles_no_word(self):
        import match_fields
        import reloc_index
        img = Image(bytes.fromhex('b801000000c3'), relocs=[0x1001, 0x1001])
        self.assertFalse(reloc_index.relocations(img).complete)
        self.assertEqual('unverified', match_fields.word(img, 0x401001)[0])
        self.assertEqual('unverified', match_fields.word(img, 0x401010)[0])
        ins = next(MD.disasm(bytes.fromhex('c6050020400001'), 0x401100))   # MOV byte [402000], 1
        self.assertEqual({'unverified'}, {f.kind for f in match_fields.fields(ins, img)})
        good = Image(bytes.fromhex('b801000000c3'), relocs=[0x1001])
        self.assertEqual(('address', 1), match_fields.word(good, 0x401001))
        self.assertEqual({'literal'}, {f.kind for f in match_fields.fields(ins, good)})

    def test_a_relocated_selector_bound(self):
        # CMP EAX, imm32 with a relocation on the bound.
        wide = bytes.fromhex('3d01000000770fff2485') + p32(0x40100e)
        wide += p32(0x401016) + p32(0x40101c) + bytes.fromhex('b801000000c3b802000000c3')
        flow = lambda a, b: match.control_flow(MD, a, b, 0x401000, 0x401000, len(wide), len(wide),
                                               {'next': (0x401000 + len(wide), 1)}, ({}, {}))[2]
        good = image(wide, [10, 14, 18])
        self.assertEqual([], flow(good, image(wide, [10, 14, 18])))
        self.assertIn('invalid_case_table', flow(good, image(wide, [1, 10, 14, 18])))

    def test_class_words_need_relocations(self):
        import addrcheck
        # A self pointer at +0 (VMT at +64), its name pointer at VMT-32.
        def names(name_relocated):
            vmt = 0x402040
            extras = [(0x2000, p32(vmt)), (vmt - 32 - 0x400000, p32(0x402100)), (0x2100, b'\x03Foo')]
            img = Image(b'\xc3', extras, relocs=[0x2000] + ([0x2020] if name_relocated else []))
            n = NS(relocs=[{0x402000}, {0x402000}], metadata=[set(), set()], names=[{0x401000: {'U.F'}, 0x403000: {'U.Foo.X'}}, {}],
                   layout=NS(owner_at=lambda address: 'U'), add=lambda side, address, name: None)
            addrcheck.Names.class_names(n, NS(old=img, new=img))
            return n.names[1].get(0x402000)
        self.assertEqual({'U..Foo'}, names(True))
        self.assertIsNone(names(False))


class AccessTests(unittest.TestCase):
    """One classifier decides the mode and the proved reach of a memory operand."""

    def access(self, code):
        import match_fields
        ins = next(MD.disasm(bytes.fromhex(code), 0x401000))
        return [tuple(a) for _, a in match_fields.memory_operands(ins)]

    def test_fixed_reaches(self):
        for code, expected in (
                ('a100104000', [('read', 4, True)]),               # MOV EAX,[m]
                ('a300104000', [('write', 4, True)]),              # MOV [m],EAX
                ('ff3500104000', [('read', 4, True)]),             # PUSH [m]
                ('8f0500104000', [('write', 4, True)]),            # POP [m]
                ('ff1500104000', [('control', 4, True)]),          # CALL [m]
                ('ff2500104000', [('control', 4, True)]),          # JMP [m]
                ('ff1d00104000', [('control', 6, True)]),          # CALL FAR m16:32
                ('d91d00104000', [('write', 4, True)]),            # FSTP dword
                ('db2d00104000', [('read', 10, True)]),            # FLD tbyte
                ('0fc70d00104000', [('write', 8, True)]),          # CMPXCHG8B
                ('0fae0500104000', [('write', 512, True)]),        # FXSAVE
                ('0fae0d00104000', [('read', 512, True)]),         # FXRSTOR
                ('dd3500104000', [('write', 108, True)]),          # FNSAVE
                ('dd2500104000', [('read', 108, True)]),           # FRSTOR
                ('d93500104000', [('write', 28, True)]),           # FNSTENV
                ('d92500104000', [('read', 28, True)]),            # FLDENV
                ('620500104000', [('read', 8, True)]),             # BOUND
                ('0f010500104000', [('write', 6, True)]),          # SGDT
                ('0f011500104000', [('read', 6, True)]),           # LGDT
                ('c40500104000', [('read', 6, True)]),             # LES
                ('0fba2d0010400005', [('write', 4, True)]),        # BTS [m],5
                ('0fba250010400005', [('read', 4, True)]),         # BT [m],5
                ('a5', [('write', 4, True), ('read', 4, True)]),   # MOVSD
                ('aa', [('write', 1, True)]),                      # STOSB
                ('ac', [('read', 1, True)]),                       # LODSB
                ('a6', [('read', 1, True), ('read', 1, True)]),    # CMPSB
                ('8d0500104000', [('address', 0, True)]),          # LEA
                ('0f1f00', [('address', 0, True)])):               # NOP [EAX]
            self.assertEqual(expected, self.access(code), code)

    def test_variable_reaches(self):
        for code, mode in (
                ('0fa30500104000', 'read'),     # BT [m],EAX
                ('0fab0500104000', 'write'),    # BTS [m],EAX
                ('0fb30500104000', 'write'),    # BTR [m],EAX
                ('0fbb45f8', 'write'),          # BTC [EBP-8],EAX
                ('f3a5', 'write'),              # REP MOVSD (and its source)
                ('f3ab', 'write'),              # REP STOSD
                ('f3a6', 'read'),               # REPE CMPSB
                ('64a100000000', 'read'),       # MOV EAX,FS:[0]
                ('67a10010', 'read')):          # 16-bit addressing
            found = self.access(code)
            self.assertEqual(mode, found[0][0], code)
            self.assertTrue(all(width is None and not fixed for _, width, fixed in found), code)


class CoverageTests(unittest.TestCase):
    """Relocation and span checks hold for every record type and every word."""

    def test_multiple_immediates_need_complete_coverage(self):
        import match_fields
        code = bytes.fromhex('c80400009a001040001b00')     # ENTER 4, 0; LCALL 1Bh:401000h
        unknown = Image(code)                               # no relocations stated
        complete = Image(code, relocs=[])
        for ins in MD.disasm(code, 0x401000):
            self.assertEqual({'unverified'}, {f.kind for f in match_fields.fields(ins, unknown)})
            self.assertNotEqual(match_fields.normalize(ins, unknown, md=MD),
                                match_fields.normalize(ins, unknown, md=MD))
            # Control: a complete index with no record on them leaves them literal.
            self.assertEqual({'literal'}, {f.kind for f in match_fields.fields(ins, complete)})
        # A HIGHLOW on the far pointer's offset is not one of the fields.
        relocated = Image(code, relocs=[0x1005])
        far = list(MD.disasm(code, 0x401000))[1]
        self.assertEqual({'unverified'}, {f.kind for f in match_fields.fields(far, relocated)})

    def test_a_record_of_any_type_on_an_instruction(self):
        import match_fields
        import reloc_index
        code = bytes.fromhex('89c3e800000000c3')           # MOV EBX, EAX; CALL $+5; RET
        img = Image(code, relocs=[])
        img._checker_relocations = reloc_index._validate([reloc_index.Record(0x401000, 2, reloc_index.LOW)], [])
        self.assertFalse(reloc_index.relocations(img).complete)
        first, call, ret = MD.disasm(code, 0x401000)
        self.assertEqual({'unverified'}, {f.kind for f in match_fields.fields(first, img)})
        self.assertNotEqual(match_fields.normalize(first, img, md=MD), match_fields.normalize(first, img, md=MD))
        # Control: instructions the record does not touch keep their kinds.
        self.assertEqual({'target'}, {f.kind for f in match_fields.fields(call, img)})
        self.assertEqual([], match_fields.fields(ret, img))
        self.assertEqual([reloc_index.Record(0x401000, 2, reloc_index.LOW)],
                         reloc_index.relocations(img).overlapping(0x401001, 1))

    def test_an_unreadable_directory_leaves_no_instruction_verified(self):
        import match_fields
        import reloc_index
        img = Image(bytes.fromhex('89c3c3'), relocs=[])
        img._checker_relocations = reloc_index._opaque(['truncated relocation directory'])
        ins = next(MD.disasm(bytes.fromhex('89c3'), 0x401000))
        self.assertEqual({'unverified'}, {f.kind for f in match_fields.fields(ins, img)})
        # A missing directory is not opaque: an instruction without fields stays verified.
        self.assertEqual([], match_fields.fields(ins, Image(bytes.fromhex('89c3c3'))))

    def test_a_relocated_jump_is_not_followed_to_a_destination(self):
        # JMP rel32 at 401100 to 401200: a HIGHLOW on the displacement moves it.
        code = bytes(0x100) + b'\xe9' + p32(0x401200 - 0x401105)
        names = NS(imports=[{}], destination_cache=[{}])
        self.assertEqual(0x401200, addrcheck.Names.destination(names, 0, Image(code, relocs=[]), 0x401100))
        for relocs in ([0x1101], None):
            names = NS(imports=[{}], destination_cache=[{}])
            self.assertEqual(0x401100, addrcheck.Names.destination(names, 0, Image(code, relocs=relocs), 0x401100))

    def test_words_are_read_through_the_span_check(self):
        import match_fields
        import reloc_index
        truncated = Image(p32(1), relocs=[])
        truncated.pe.__data__ = b'0' * 8
        truncated.pe.sections[0].PointerToRawData = 8
        self.assertEqual(reloc_index.SHORT_RAW, reloc_index.read(truncated, 0x401000, 4).status)
        self.assertEqual('unverified', match_fields.word(truncated, 0x401000)[0])
        zero = Image(p32(1), relocs=[])
        zero.pe.sections[0].SizeOfRawData = 0
        self.assertEqual(reloc_index.ZERO_FILL, reloc_index.read(zero, 0x401000, 4).status)
        self.assertEqual('unverified', match_fields.word(zero, 0x401000)[0])
        across = Image(p32(1), relocs=[])
        self.assertEqual('unverified', match_fields.word(across, 0x401ffe)[0])
        # Control: initialized bytes with complete coverage.
        self.assertEqual(('literal', 1), match_fields.word(Image(p32(1), relocs=[]), 0x401000))
        self.assertEqual(('address', 1), match_fields.word(Image(p32(1), relocs=[0x1000]), 0x401000))


if __name__ == '__main__':
    unittest.main()
