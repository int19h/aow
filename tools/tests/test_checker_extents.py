"""Independent bounds and comparison through the reachable closure (#29).

The original's declared size is only a hint: each side is bounded by the
next known start (or its section end) and compared on the rows reached from
the entry. Every fixture states its relocations.
"""
import unittest
from types import SimpleNamespace as NS

import match
from .support import Image, p32

MD = match.capstone.Cs(match.capstone.CS_ARCH_X86, match.capstone.CS_MODE_32)
MD.detail = True
BASE = 0x401000


def rel(source, size, target):
    return p32((target - (source + size)) & 0xffffffff)


def far_body(value=1, pad=200):
    """JMP over `pad` bytes of INT3 to MOV EAX, value; RET."""
    target = BASE + 5 + pad
    return b'\xe9' + rel(BASE, 5, target) + b'\xcc' * pad + b'\xb8' + p32(value) + b'\xc3'


def flow(a, b, hint=5, relocs=((), ()), next_start=True, nsize=None, sigs=None, images=None):
    """Classes of match.control_flow for the function at BASE on both sides."""
    old, new = images or (Image(a, relocs=list(relocs[0])), Image(b, relocs=list(relocs[1])))
    if sigs is None:
        sigs = {'f': (BASE, hint)}
        if next_start:
            sigs['next'] = (BASE + len(a), 1)
    if nsize is None:
        nsize = len(b) if next_start else 0x1000
    return match.control_flow(MD, old, new, BASE, BASE, hint, nsize, sigs, ({}, {}))[2]


class ExtentTests(unittest.TestCase):
    def test_late_target_beyond_the_old_window(self):
        a = far_body()
        self.assertEqual([], flow(a, a))
        self.assertIn('reachable_suffix_shape', flow(a, far_body(2)))

    def test_short_prefix_on_either_side(self):
        a = far_body()
        # The original's hint covers only the JMP; the compiled side is the map interval.
        self.assertEqual([], flow(a, a, hint=5))
        # A longer hint than the reached code is still only a hint.
        self.assertEqual([], flow(a, a, hint=len(a)))
        # A hint past the next start is an incomplete extent, not a borrowed neighbour.
        self.assertIn('extent_truncated_by_next_signature', flow(a, a, hint=len(a) + 4))

    def test_last_table_arm(self):
        arms = b'\xb8' + p32(1) + b'\xc3' + b'\xcc' * 150 + b'\xb8' + p32(2) + b'\xc3'
        head = bytes.fromhex('83f801770c') + bytes.fromhex('ff2485') + p32(BASE + 12)
        table_at = len(head)
        body = head + b'\0' * 8 + b'\xc3' + arms
        first, last = len(head) + 9, len(body) - 6
        code = bytearray(body)
        code[table_at:table_at + 8] = p32(BASE + first) + p32(BASE + last)
        code[4] = len(head) + 8 - 5  # JA to the RET after the table
        relocs = [0x1008, 0x1000 + table_at, 0x1000 + table_at + 4]
        self.assertEqual([], flow(bytes(code), bytes(code), relocs=(relocs, relocs)))
        changed = bytearray(code)
        changed[last + 1] = 3
        self.assertIn('reachable_suffix_shape', flow(bytes(code), bytes(changed), relocs=(relocs, relocs)))

    def test_local_call_and_continuation(self):
        pad = 160
        callee = 5 + 1 + pad
        code = b'\xe8' + rel(BASE, 5, BASE + callee) + b'\xc3' + b'\xcc' * pad + b'\xb8' + p32(7) + b'\xc3'
        self.assertEqual([], flow(code, code))
        changed = code[:-5] + p32(8) + b'\xc3'
        self.assertIn('reachable_suffix_shape', flow(code, changed))

    def test_later_reachable_fallthrough(self):
        # JZ over padding to a late block, then the fallthrough RET.
        pad = 150
        code = b'\x85\xc0' + b'\x0f\x84' + rel(BASE + 2, 6, BASE + 8 + 1 + pad) + b'\xc3' + b'\xcc' * pad
        code += b'\xb8' + p32(1) + b'\xc3'
        self.assertEqual([], flow(code, code))
        self.assertIn('reachable_suffix_shape', flow(code, code[:-5] + p32(2) + b'\xc3'))

    def test_final_symbol_runs_to_the_section_end(self):
        a = far_body()
        self.assertEqual([], flow(a, a, next_start=False))
        self.assertIn('reachable_suffix_shape', flow(a, far_body(2), next_start=False))

    def test_next_function_mutation_leaves_this_one(self):
        a = far_body() + b'\xb8' + p32(5) + b'\xc3'
        b = far_body() + b'\xb8' + p32(6) + b'\xc3'
        sigs = {'f': (BASE, 5), 'g': (BASE + len(far_body()), 6)}
        n = len(far_body())
        self.assertEqual([], match.control_flow(MD, Image(a, relocs=[]), Image(b, relocs=[]), BASE, BASE, 5, n,
                                                sigs, ({}, {}))[2])

    def test_fallthrough_past_the_bound(self):
        code = b'\x90' * 4
        self.assertIn('coverage_gap', flow(code, code, hint=4))

    def test_conflicting_alias_sizes(self):
        a = far_body()
        sigs = {'00401000:5': (BASE, 5), '00401000:9': (BASE, 9), 'next': (BASE + len(a), 1)}
        self.assertIn('conflicting_extent_hints', flow(a, a, sigs=sigs))
        sigs['f'] = (BASE, 5)
        self.assertEqual([], flow(a, a, sigs=sigs))

    def test_target_inside_a_table(self):
        head = bytes.fromhex('83f801770c') + bytes.fromhex('ff2485') + p32(BASE + 12)
        code = bytearray(head + b'\0' * 8 + b'\xc3' + b'\xb8' + p32(1) + b'\xc3')
        code[12:20] = p32(BASE + 21) + p32(BASE + 21)
        code[4] = 20 - 5
        relocs = [0x1008, 0x100c, 0x1010]
        self.assertEqual([], flow(bytes(code), bytes(code), relocs=(relocs, relocs)))
        bad = bytearray(code)
        bad += b'\xeb' + bytes([(12 - (len(code) + 2)) & 0xff])  # never reached: ignored
        self.assertEqual([], flow(bytes(bad), bytes(bad), relocs=(relocs, relocs)))
        bad = bytearray(code)
        bad[4] = 12 - 5  # JA into the table bytes
        self.assertIn('coverage_gap', flow(bytes(bad), bytes(bad), relocs=(relocs, relocs)))

    def test_unexplained_outside_branch(self):
        code = b'\xe9' + rel(BASE, 5, BASE + 0x300) + b'\xc3'
        self.assertIn('unexplained_external_target', flow(code, code))

    def test_unexplained_outside_call(self):
        a = b'\xe8' + rel(BASE, 5, 0x402000) + b'\xc3'
        b = b'\xe8' + rel(BASE, 5, 0x403000) + b'\xc3'
        self.assertIn('unexplained_external_target', flow(a, b))
        self.assertIn('unexplained_external_target', flow(a, a))
        # Known entries on both sides: the call layer compares the callees.
        old, new = Image(a, relocs=[]), Image(b, relocs=[])
        sigs = {'f': (BASE, len(a)), 'g': (0x402000, 1)}
        found = match.control_flow(MD, old, new, BASE, BASE, len(a), len(b), sigs, ({}, {}),
                                   starts=((), {BASE, 0x403000}))[2]
        self.assertEqual([], found)
        # A helper or an import thunk is known too: executable, through an import cell.
        thunk = Image(a, [(0x1000 + 0x1000, b'\xff\x25' + p32(0x403000))], relocs=[0x2002])
        run = lambda: match.control_flow(MD, thunk, thunk, BASE, BASE, len(a), len(a),
                                         {'f': (BASE, len(a))}, ({}, {}), starts=((), {BASE}))[2]
        thunk.pe.sections[1].SizeOfRawData = 0x1000
        self.assertIn('unexplained_external_target', run())
        thunk.pe.DIRECTORY_ENTRY_IMPORT = [NS(imports=[NS(name=b'K.F', address=0x403000)])]
        thunk.__dict__.pop('_checker_import_cells', None)
        self.assertIn('unexplained_external_target', run())
        thunk.pe.sections[1].Characteristics |= 0x20000000
        self.assertEqual([], run())

    def test_missing_bytes(self):
        img = Image(b'', relocs=[])
        img.data[0x1ffe:0x2000] = b'\xb8\x01'  # MOV EAX, imm32 cut by the section end
        self.assertIn('coverage_gap', match.control_flow(MD, img, img, 0x401ffe, 0x401ffe, 2, 2,
                                                         {'f': (0x401ffe, 2)}, ({}, {}))[2])



class ThunkTests(unittest.TestCase):
    """Only a JMP through one of the image's import cells is an import thunk."""

    def images(self, code, extras, relocs, imports=(), executable=True):
        out = []
        for _ in range(2):
            img = Image(code, extras, relocs=relocs)
            for section in img.pe.sections:
                section.SizeOfRawData = section.Misc_VirtualSize
            if not executable:
                img.pe.sections[0].Characteristics &= ~0x20000000
            img.pe.DIRECTORY_ENTRY_IMPORT = [NS(imports=[NS(name=b'K.F', address=a) for a in imports])]
            out.append(img)
        return out

    def test_a_private_cell_inside_the_bound(self):
        # CALL +3; RET; NOP; NOP; JMP [C] with C a local cell naming
        # MOV EAX,1 or MOV EAX,2 after it.
        head = bytes.fromhex('e803000000c39090ff25') + p32(BASE + 16) + b'\x90\x90' + p32(BASE + 20)
        a, b = head + b'\xb8' + p32(1) + b'\xc3', head + b'\xb8' + p32(2) + b'\xc3'
        relocs = [0x100a, 0x1010]
        found = flow(a, b, hint=len(a), images=[self.images(a, (), relocs)[0], self.images(b, (), relocs)[0]])
        self.assertIn('unresolved_indirect_jump', found)
        # Control: the same JMP through an import cell is a thunk, not local code.
        cell = [(0x2000, p32(0))]
        imp = bytes.fromhex('e803000000c39090ff25') + p32(0x402000) + b'\xc3'
        self.assertEqual([], flow(imp, imp, hint=len(imp),
                                  images=self.images(imp, cell, [0x100a], imports=[0x402000])))

    def test_a_private_cell_outside_the_bound(self):
        # CALL a JMP [C] stub after the bound: no import cell, no known entry.
        code = bytes.fromhex('e8fb000000c3')
        stub = [(0x1100, bytes.fromhex('ff25') + p32(0x402000)), (0x2000, p32(BASE + 0x200))]
        found = flow(code, code, hint=6, images=self.images(code, stub, [0x1102]))
        self.assertIn('unexplained_external_target', found)
        self.assertEqual([], flow(code, code, hint=6, images=self.images(code, stub, [0x1102], imports=[0x402000])))
        # An import cell, but the stub is not in an executable section.
        found = flow(code, code, hint=6, images=self.images(code, stub, [0x1102], imports=[0x402000],
                                                            executable=False))
        self.assertIn('unexplained_external_target', found)

    def test_addrcheck_and_the_closure_agree(self):
        import addrcheck
        import match_fields
        code = bytes.fromhex('e8fb000000c3')
        stub = [(0x1100, bytes.fromhex('ff25') + p32(0x402000)), (0x2000, p32(BASE + 0x200))]
        for imports, expected in (((), None), ((0x402000,), 0x402000)):
            img = self.images(code, stub, [0x1102], imports=imports)[0]
            self.assertEqual(expected, match_fields.thunk_cell(img, 0x401100))
            names = NS(imports=[{a: 'K.F' for a in imports}], destination_cache=[{}])
            self.assertEqual(0x401100 if expected is None else 0x402000,
                             addrcheck.Names.destination(names, 0, img, 0x401100))


def pointer_code(literal, op=b'\x68', at=0x10, tail=b'\x58\xc3'):
    """`op` imm32 (a relocated pointer to BASE+at), `tail`, then `literal` placed so that
    BASE+at is the pointer's target; returns (code, relocs)."""
    code = op + p32(BASE + at) + tail
    lead = at - (8 if literal.startswith(b'\xff\xff\xff\xff') else 0)
    code = code.ljust(lead, b'\x90') + literal
    return code, [0x1000 + len(op)]


def ansistring(text):
    return b'\xff\xff\xff\xff' + p32(len(text)) + text + b'\0'


class LocalPointerTests(unittest.TestCase):
    """A relocated pointer into the function names code, claimed data or a literal."""

    def test_push_ret_to_unreached_code(self):
        a = b'\x68' + p32(BASE + 6) + b'\xc3' + b'\xb8' + p32(1) + b'\xc3'
        b = b'\x68' + p32(BASE + 6) + b'\xc3' + b'\xb8' + p32(2) + b'\xc3'
        found = flow(a, b, relocs=([0x1001], [0x1001]))
        self.assertIn('unfollowed_local_pointer', found)
        self.assertIn('unfollowed_local_pointer', flow(a, a, relocs=([0x1001], [0x1001])))
        # MOV EAX, offset; JMP EAX and CALL EAX take the same pointer.
        for use in (b'\xff\xe0', b'\xff\xd0\xc3'):
            code = b'\xb8' + p32(BASE + 8) + use
            code = code.ljust(8, b'\x90') + b'\xb8' + p32(1) + b'\xc3'
            self.assertIn('unfollowed_local_pointer', flow(code, code, relocs=([0x1001], [0x1001])))

    def test_literals_are_claimed_and_compared(self):
        for make, other in ((ansistring(b'abc'), ansistring(b'abd')),
                            (b'open\0', b'opem\0'),
                            (b'\x05Hello', b'\x05Hellp')):
            a, relocs = pointer_code(make)
            b, _ = pointer_code(other)
            self.assertEqual([], flow(a, a, relocs=(relocs, relocs)), make)
            self.assertIn('changed_constant', flow(a, b, relocs=(relocs, relocs)), make)
        # A relocation inside the literal, or bytes of no recognized shape.
        a, relocs = pointer_code(ansistring(b'abcdefgh'))
        self.assertIn('unfollowed_local_pointer', flow(a, a, relocs=(relocs + [0x1012], relocs + [0x1012])))
        a, relocs = pointer_code(b'\x01\x02\x03\0')
        self.assertIn('unfollowed_local_pointer', flow(a, a, relocs=(relocs, relocs)))

    def test_every_reference_to_a_shared_literal_has_its_row(self):
        import match_flow
        # Two PUSHes of one '\\' literal.
        one = b'\x68' + p32(BASE + 0x10) + b'\x68' + p32(BASE + 0x10) + b'\x58\x58\xc3'
        one = one.ljust(0x10, b'\x90') + b'\x01\\'
        relocs = [0x1001, 0x1006]
        a = match_flow.analyze(MD, Image(one, relocs=relocs), BASE, BASE + len(one))
        self.assertEqual([], a.problems)
        self.assertEqual([('.shortstring', '015c')] * 2, [n for n, _ in a.rows if n[0] == '.shortstring'])
        self.assertEqual(2, a.data_bytes)
        self.assertEqual([], flow(one, one, relocs=(relocs, relocs)))
        other = one[:0x10] + b'\x01/'
        self.assertIn('changed_constant', flow(one, other, relocs=(relocs, relocs)))
        # Two copies where the other side shares one: the second reference moves.
        two = one[:6] + p32(BASE + 0x12) + one[10:] + b'\x01\\'
        self.assertIn('changed_local_reference', flow(two, one, relocs=(relocs, relocs)))

    def test_pooled_constants_may_share_bytes(self):
        # FMUL dword [C]; MOV AL, byte [C]; RET; C = 0.5f: the byte load reads the dword's first byte.
        code = b'\xd8\x0d' + p32(BASE + 0x10) + b'\xa0' + p32(BASE + 0x10) + b'\xc3'
        code = code.ljust(0x10, b'\x90') + p32(0x3f000000)
        relocs = [0x1002, 0x1007]
        self.assertEqual([], flow(code, code, relocs=(relocs, relocs)))
        changed = code[:0x10] + p32(0x3f000001)
        self.assertIn('changed_constant', flow(code, changed, relocs=(relocs, relocs)))
        # A constant over a literal's bytes is still an overlap.
        text = b'\x68' + p32(BASE + 0x10) + b'\xa0' + p32(BASE + 0x11) + b'\x58\xc3'
        text = text.ljust(0x10, b'\x90') + b'abc\0'
        self.assertIn('coverage_gap', flow(text, text, relocs=([0x1001, 0x1006], [0x1001, 0x1006])))

    def test_a_register_bit_offset_is_not_a_constant_read(self):
        # MOV ECX,32; BT dword [C],ECX; SETC AL; RET; C: two dwords. BT reads
        # bit 0 of the second dword, outside the operand's four bytes.
        code = bytes.fromhex('b9200000000fa30d') + p32(BASE + 16) + bytes.fromhex('0f92c0c3') + p32(0)
        relocs = [0x1008]
        for second in (0, 1):
            found = flow(code + p32(0), code + p32(second), relocs=(relocs, relocs))
            self.assertIn('unfollowed_local_pointer', found, second)
        # A byte read of the same constant beside it is no proof either.
        mixed = b'\xa0' + p32(BASE + 21) + bytes.fromhex('b9200000000fa30d') + p32(BASE + 21)
        mixed += bytes.fromhex('0f92c0c3') + p32(0)
        self.assertIn('unfollowed_local_pointer', flow(mixed + p32(0), mixed + p32(1),
                                                       relocs=([0x1001, 0x100d], [0x1001, 0x100d])))
        # Control: the same constant read with an immediate bit offset.
        imm = bytes.fromhex('0fba25') + p32(BASE + 12) + bytes.fromhex('050f92c0c3') + p32(0)
        self.assertEqual([], flow(imm, imm, relocs=([0x1003], [0x1003])))
        changed = imm[:-4] + p32(1)
        self.assertIn('changed_constant', flow(imm, changed, relocs=([0x1003], [0x1003])))

    def test_stores_and_transfers_through_a_local_cell_are_not_constants(self):
        # MOV [C],EAX / CALL [C] / JMP [C] / FSTP [C] / INC [C]: the cell is not a constant.
        for op in ('a3', 'ff15', 'ff25', 'd91d', 'ff05'):
            code = bytes.fromhex(op) + p32(BASE + 0x10)
            code = (code + b'\xc3').ljust(0x10, b'\x90') + p32(0x401000)
            at = 0x1000 + len(bytes.fromhex(op))
            self.assertIn('unfollowed_local_pointer', flow(code, code, relocs=([at], [at])), op)

    def test_direct_load_compares_its_constant(self):
        # FLD dword [BASE+0x10]; RET; the constant.
        a, relocs = pointer_code(p32(0x3f800000), op=b'\xd9\x05', tail=b'\xc3')
        b, _ = pointer_code(p32(0x40000000), op=b'\xd9\x05', tail=b'\xc3')
        self.assertEqual([], flow(a, a, relocs=(relocs, relocs)))
        self.assertIn('changed_constant', flow(a, b, relocs=(relocs, relocs)))

    def test_pointer_into_an_instruction(self):
        code = b'\x68' + p32(BASE + 1) + b'\x58\xc3'
        self.assertIn('coverage_gap', flow(code, code, relocs=([0x1001], [0x1001])))

    def test_outside_pointer_into_an_instruction(self):
        # A relocated word in the data section names the middle of MOV EAX, 1.
        code = b'\xb8' + p32(1) + b'\xc3'
        for target, found in ((BASE + 1, ['coverage_gap']), (BASE, [])):
            images = [Image(code, [(0x2000, p32(target))], relocs=[0x2000]) for _ in range(2)]
            self.assertEqual(found, flow(code, code, images=images), hex(target))

    def test_pointer_to_reached_code(self):
        # A finally-style PUSH of a reached label is followed code, not data.
        code = b'\x68' + p32(BASE + 6) + b'\x58' + b'\xc3'
        self.assertEqual([], flow(code, code, relocs=([0x1001], [0x1001])))


if __name__ == '__main__':
    unittest.main()
