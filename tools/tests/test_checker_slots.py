"""Continuations through frame slots: JMP dword [EBP-n] (#31).

A slot jump is followed only where every path to it holds one relocated
local label in that slot; anything else stays an unresolved indirect jump.
"""
import os
import unittest

import match
from .support import Image, p32

MD = match.capstone.Cs(match.capstone.CS_ARCH_X86, match.capstone.CS_MODE_32)
MD.detail = True
BASE = 0x401000
GFX = os.path.join(os.environ.get('AOW_GAME', 'D:/Games/GOG/Age of Wonders'), 'Gfxepack.dpl')


def asm(parts):
    """Assemble (bytes | ('label', name) | ('lea', reg, name) | ('jcc', op, name) | ('jmp', name)).

    Returns (code, labels, relocs): LEA r32,[label] has a HIGHLOW on its
    displacement; short branches are two bytes.
    """
    labels, size = {}, 0
    for part in parts:
        if isinstance(part, tuple) and part[0] == 'label':
            labels[part[1]] = size
        else:
            size += len(part) if isinstance(part, bytes) else (6 if part[0] == 'lea' else 2)
    code, relocs = bytearray(), []
    for part in parts:
        if isinstance(part, bytes):
            code += part
        elif part[0] == 'lea':
            code += bytes([0x8d, 0x05 | (part[1] << 3)])
            relocs.append(0x1000 + len(code))
            code += p32(BASE + labels[part[2]])
        elif part[0] == 'jcc':
            code += bytes([part[1], (labels[part[2]] - (len(code) + 2)) & 0xff])
        elif part[0] == 'jmp':
            code += bytes([0xeb, (labels[part[1]] - (len(code) + 2)) & 0xff])
    return bytes(code), labels, relocs


PROLOGUE = bytes.fromhex('5589e551')           # PUSH EBP; MOV EBP,ESP; PUSH ECX (one slot)
STORE = bytes.fromhex('8945fc')                # MOV [EBP-4],EAX
JUMP = bytes.fromhex('ff65fc')                 # JMP [EBP-4]
EXIT = bytes.fromhex('c9c3')                   # LEAVE; RET


def fixture(before_store=b'', between=b'', label='L', store=STORE, after_label=b''):
    return asm([PROLOGUE, ('lea', 0, label), before_store, store, between, ('label', 'J'), JUMP,
                ('label', 'L'), after_label, EXIT])


def rebased(code, relocs, base=0x500000):
    """The same function linked at base + 0x1000: every relocated field moves."""
    code = bytearray(code)
    for rva in relocs:
        k = rva - 0x1000
        value = int.from_bytes(code[k:k + 4], 'little')
        code[k:k + 4] = p32(value - 0x400000 + base)
    image = Image(bytes(code), relocs=relocs)
    image.base = image.lo = base
    image.hi = base + 0x4000
    return image


def flow(a, b=None, relocs_a=None, relocs_b=None, rebase=True):
    """match.control_flow classes of the function at BASE (old) and its rebased peer (new)."""
    code_a, _, ra = a
    code_b, _, rb = b or a
    old = Image(code_a, relocs=ra if relocs_a is None else relocs_a)
    new = rebased(code_b, rb if relocs_b is None else relocs_b) if rebase else Image(code_b, relocs=rb)
    nva = (new.base + 0x1000) if rebase else BASE
    sigs = {'f': (BASE, len(code_a)), 'next': (BASE + len(code_a), 1)}
    return match.control_flow(MD, old, new, BASE, nva, len(code_a), len(code_b), sigs, ({}, {}))[2]


class SlotTests(unittest.TestCase):
    def test_issue_fixture_and_direct_control(self):
        code, labels, relocs = fixture()
        self.assertEqual(18, len(code))
        self.assertEqual([0x1006], relocs)
        self.assertEqual([], flow((code, labels, relocs)))
        direct = code[:13] + b'\xeb\x01\x90' + code[16:]
        self.assertEqual([], flow((direct, labels, [0x1006])))

    def test_target_inside_an_instruction(self):
        code, labels, relocs = fixture()
        inside = bytearray(code)
        inside[6:10] = p32(BASE + labels['J'] + 1)    # the ModRM byte of the slot jump
        self.assertIn('coverage_gap', flow((bytes(inside), labels, relocs)))

    def test_changed_label_on_one_side(self):
        a = fixture(after_label=b'\x90')
        code, labels, relocs = a
        b = bytearray(code)
        b[6:10] = p32(BASE + labels['L'] + 1)    # the NOP after the label: a valid start
        self.assertNotEqual([], flow(a, (bytes(b), labels, relocs)))

    def test_missing_fixup(self):
        a = fixture()
        self.assertIn('unresolved_indirect_jump', flow(a, relocs_a=[], relocs_b=[]))

    def test_store_bypassed(self):
        code, labels, relocs = asm([PROLOGUE, b'\x85\xc9', ('jcc', 0x74, 'J'), ('lea', 0, 'L'), STORE,
                                    ('label', 'J'), JUMP, ('label', 'L'), EXIT])
        self.assertIn('unresolved_indirect_jump', flow((code, labels, relocs)))
        # Without the store at all.
        self.assertIn('unresolved_indirect_jump', flow(fixture(store=b'\x90\x90\x90')))

    def test_byte_overwritten_through_esp(self):
        self.assertIn('unresolved_indirect_jump', flow(fixture(between=b'\x88\x04\x24')))   # MOV [ESP],AL
        # A push below the slot leaves it intact.
        self.assertEqual([], flow(fixture(between=b'\x50\x58')))

    def test_partial_register_clobber_before_store(self):
        self.assertIn('unresolved_indirect_jump', flow(fixture(before_store=b'\xb0\x01')))  # MOV AL,1
        self.assertIn('unresolved_indirect_jump', flow(fixture(before_store=b'\x66\x40')))  # INC AX

    def test_late_unknown_predecessor(self):
        # The label's own code overwrites the slot and jumps back.
        code, labels, relocs = asm([PROLOGUE, ('lea', 0, 'L'), STORE, ('label', 'J'), JUMP,
                                    ('label', 'L'), b'\x85\xc0', ('jcc', 0x74, 'E'),
                                    b'\x89\x4d\xfc', ('jmp', 'J'), ('label', 'E'), EXIT])
        self.assertIn('unresolved_indirect_jump', flow((code, labels, relocs)))

    def test_correlated_diamond(self):
        # Two slots set together on each path; a merged state would allow L1 with M2.
        parts = [bytes.fromhex('5589e55151'), b'\x85\xc9', ('jcc', 0x74, 'A'),
                 ('lea', 0, 'L1'), b'\x89\x45\xfc', ('lea', 0, 'M1'), b'\x89\x45\xf8', ('jmp', 'B'),
                 ('label', 'A'), ('lea', 0, 'L2'), b'\x89\x45\xfc', ('lea', 0, 'M2'), b'\x89\x45\xf8',
                 ('label', 'B'), JUMP,
                 ('label', 'L1'), b'\xb0\x01', b'\xff\x65\xf8',
                 ('label', 'L2'), b'\xb0\x02', b'\xff\x65\xf8',
                 ('label', 'M1'), b'\xb4\x01', EXIT,
                 ('label', 'M2'), b'\xb4\x02', EXIT]
        a = asm(parts)
        self.assertEqual([], flow(a))
        code, labels, relocs = a
        old = Image(code, relocs=relocs)
        rows = match.control_flow(MD, old, old, BASE, BASE, len(code), len(code),
                                  {'f': (BASE, len(code)), 'next': (BASE + len(code), 1)}, ({}, {}))[0]
        slots = [row for row, _ in rows if row[0] == '.slots']
        self.assertEqual(3, len(slots))
        # Swap the second slot's labels on one path only.
        swapped = list(parts)
        swapped[5], swapped[11] = ('lea', 0, 'M2'), ('lea', 0, 'M1')
        self.assertNotEqual([], flow(a, asm(swapped)))

    def test_loop_keeps_the_slot(self):
        loop = asm([PROLOGUE, ('lea', 0, 'L'), STORE, b'\xb9\x03\x00\x00\x00', ('label', 'T'),
                    b'\x49', ('jcc', 0x75, 'T'), JUMP, ('label', 'L'), EXIT])
        self.assertEqual([], flow(loop))

    def test_esp_counter_loop(self):
        # MOV [EBP-8],ESP; MOV ESP,3; DEC ESP loop; MOV ESP,[EBP-8]: ESP unknown, no stack use.
        parts = [bytes.fromhex('5589e55151'), ('lea', 0, 'L'), STORE, b'\x89\x65\xf8',
                 b'\xbc\x03\x00\x00\x00', ('label', 'T'), b'\x4c', ('jcc', 0x75, 'T'),
                 b'\x8b\x65\xf8', JUMP, ('label', 'L'), EXIT]
        self.assertEqual([], flow(asm(parts)))
        # The jump before ESP is restored is still fine; a PUSH while ESP is unknown is not.
        pushed = list(parts)
        pushed[6] = b'\x4c\x50\x58'
        self.assertIn('unresolved_indirect_jump', flow(asm(pushed)))

    def test_no_use_after_teardown(self):
        code, labels, relocs = asm([PROLOGUE, ('lea', 0, 'L'), STORE, b'\x89\xec', JUMP, ('label', 'L'),
                                    b'\x5d\xc3'])
        self.assertIn('unresolved_indirect_jump', flow((code, labels, relocs)))

    def test_stack_effects_use_the_real_width(self):
        # PUSH AX moves ESP by two, so MOV byte [ESP+2],20h rewrites the
        # label's low byte: the jump lands at +20h, not at the stored +17h.
        def pair(between):
            code, labels, relocs = fixture(between=between)
            code = code.ljust(0x20, b'\x90')
            return [(code + b'\xb8' + p32(value) + EXIT, labels, relocs) for value in (1, 2)]
        a, b = pair(bytes.fromhex('6650c644240220'))
        self.assertIn('unresolved_indirect_jump', flow(a, b))
        for between in ('66ff75f8',      # PUSH word [EBP-8]
                        '6658',          # POP AX
                        '06',            # PUSH ES
                        '5c50',          # POP ESP; PUSH EAX
                        '8f45f8'):       # POP dword [EBP-8]
            self.assertIn('unresolved_indirect_jump', flow(fixture(between=bytes.fromhex(between))), between)
        # A 32-bit PUSH is modelled: the byte write lands below the slot.
        a, b = pair(bytes.fromhex('50c64424022058'))
        self.assertEqual([], flow(a))
        self.assertEqual([], flow(a, b))     # +20h is not reached on either side

    def test_writes_are_decided_by_operand_position(self):
        # The decoder marks these memory destinations as read; they still
        # overwrite the slot (PUSH EAX first, so [ESP+4] is the slot).
        for store in ('dd5c2404',        # FSTP qword [ESP+4]
                      '0f7f442404',      # MOVQ [ESP+4],MM0
                      '0fc74c2404'):     # CMPXCHG8B [ESP+4]
            between = bytes.fromhex('50' + store + '58')
            self.assertIn('unresolved_indirect_jump', flow(fixture(between=between)), store)
        # Instructions outside the modelled set lose the frame.
        self.assertIn('unresolved_indirect_jump', flow(fixture(between=bytes.fromhex('0ff7c1'))))  # MASKMOVQ
        # A read of the slot's neighbourhood keeps it.
        self.assertEqual([], flow(fixture(between=bytes.fromhex('8b4df8'))))       # MOV ECX,[EBP-8]

    def test_a_register_bit_offset_reaches_past_the_operand(self):
        # BTS/BTC [EBP-8],reg with reg = 37 or 35 changes [EBP-4]; the
        # slot's label then moves. The same with an immediate offset is a
        # write of [EBP-8] alone and keeps the slot.
        for name, op in (('bts', 'b9250000000fab4df8'), ('btc', 'b9230000000fbb4df8'),
                         ('btr', 'b9250000000fb34df8')):
            code, labels, relocs = fixture(between=b'\x51' + bytes.fromhex(op) + b'\x59')
            self.assertIn('unresolved_indirect_jump', flow((code, labels, relocs)), name)
        for name, op in (('bts', '0fba6df805'), ('bt', 'b9250000000fa34df8')):
            code, labels, relocs = fixture(between=b'\x51' + bytes.fromhex(op) + b'\x59')
            self.assertEqual([], flow((code, labels, relocs)), name)
        # A repeated string store has no proved reach either.
        code, labels, relocs = fixture(between=bytes.fromhex('5751b9010000008d7df8f3ab595f'))
        self.assertIn('unresolved_indirect_jump', flow((code, labels, relocs)))

    def test_a_cursor_advance_must_be_literal(self):
        # LEA EDI,[EDI+disp32] with a relocation on the displacement.
        between = bytes.fromhex('8dbf00104000')
        code, labels, relocs = fixture(between=between)
        at = 0x1000 + code.index(between) + 2
        self.assertIn('unresolved_indirect_jump', flow((code, labels, relocs + [at]), rebase=False))
        self.assertEqual([], flow((code, labels, relocs), rebase=False))

    def test_stack_arithmetic_must_be_literal(self):
        # SUB ESP,imm32 with a base relocation on the immediate.
        code, labels, relocs = fixture(between=bytes.fromhex('81ec00104000') + bytes.fromhex('81c400104000'))
        offset = code.index(bytes.fromhex('81ec')) + 2
        self.assertIn('unresolved_indirect_jump', flow((code, labels, relocs + [0x1000 + offset]),
                                                       rebase=False))
        self.assertEqual([], flow((code, labels, relocs), rebase=False))

    def test_a_recognized_root_into_the_jump_knows_nothing(self):
        # MOV FS:[0],EAX; PUSH offset J: a finally root at the jump, which
        # fallthrough already decoded. That entry holds no proven label.
        root = bytes.fromhex('6489050000000068') + p32(0)
        code, labels, relocs = fixture(between=root)
        code = bytearray(code)
        at = code.index(root) + 8
        code[at:at + 4] = p32(BASE + labels['J'])
        self.assertIn('unresolved_indirect_jump', flow((bytes(code), labels, relocs + [0x1000 + at])))
        # The same PUSH without the FS store is not a finally root.
        code[at - 8:at - 1] = b'\x90' * 7
        self.assertEqual([], flow((bytes(code), labels, relocs + [0x1000 + at])))

    def test_destination_stores_need_the_contract(self):
        # MOV EDI,[EBP+18h]; MOV [EDI],AL between the store and the jump.
        a = fixture(between=b'\x8b\x7d\x18\x88\x07')
        self.assertIn('unresolved_indirect_jump', flow(a))


@unittest.skipUnless(os.path.exists(GFX), 'needs the original Gfxepack.dpl')
class GfxepackTests(unittest.TestCase):
    """The ten routines bound to the destination contract (doc/match.md)."""

    @classmethod
    def setUpClass(cls):
        import json
        global match_flow, match_slots
        import match_flow
        import match_slots
        cls.image = match.Image(GFX)
        root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        sigs = json.load(open(os.path.join(root, 'data', 'signatures', 'Gfxepack.dpl.json'), encoding='utf-8'))
        cls.sigs = {f['name']: (int(f['addr'], 16), f['size']) for f in sigs}

    def analysis(self, va, image=None):
        size = next(s for a, s in self.sigs.values() if a == va)
        return match_flow.original_analysis(MD, image or self.image, va, size, self.sigs, {})

    def test_all_ten_resolve_under_the_contract(self):
        producers = 0
        for (va, _), (name, _, _) in match_slots.CONTRACTS.items():
            a = self.analysis(va)
            self.assertIsNotNone(a.rules, name)
            self.assertEqual([], a.problems, name)
            jumps = [pc for pc, ins in a.decoded.items() if match_slots.is_slot_jump(ins)]
            self.assertTrue(jumps, name)
            labels = [ins for ins in a.decoded.values()
                      if ins.mnemonic == 'lea' and match_slots.Machine(self.image, a.start, a.end, None).label(ins)]
            for ins in labels:
                self.assertIn(ins.operands[1].mem.disp & 0xffffffff, a.reached, (name, hex(ins.address)))
            producers += len(labels)
        self.assertEqual(45, producers)

    def test_register_blt_rect_chain(self):
        a = self.analysis(0x55003558)
        slots = {ins.address - a.start: row for (row, ins), (next_row, _) in zip(a.rows, a.rows[1:])
                 for row in [next_row] if row[0] == '.slots' and ins is not None}
        self.assertIn(0x8d, slots)
        self.assertEqual(-0x1c, a.decoded[a.start + 0x8d].operands[0].mem.disp)

    def test_blt_transparent565_paths(self):
        a = self.analysis(0x55004220)
        rows = dict((ins.address - a.start, nxt[0]) for (_, ins), nxt in zip(a.rows, a.rows[1:])
                    if ins is not None and nxt[0][0] == '.slots')
        self.assertEqual(-0x10, a.decoded[a.start + 0x9e].operands[0].mem.disp)
        self.assertEqual(('.slots', 'a1 de'), rows[0x9e])
        self.assertEqual(-4, a.decoded[a.start + 0xdb].operands[0].mem.disp)
        self.assertIn(0xdb, rows)

    def test_contract_is_bound_to_the_routine(self):
        a = self.analysis(0x55004220)
        self.assertIsNotNone(a.rules)
        # Any other routine, or a changed copy of this one, gets no contract.
        self.assertIsNone(match_slots.contract(self.image, 0x55004220, a.end - 1))
        self.assertIsNone(match_slots.contract(self.image, 0x55004221, a.end))

    def test_contract_is_bound_to_the_module(self):
        import shutil
        import tempfile
        a = self.analysis(0x55004220)
        self.assertIsNotNone(match_slots.contract(self.image, 0x55004220, a.end))
        # The same bytes at the same VA of another image: no contract.
        copy = Bytes(self.image, None)
        self.assertIsNone(match_slots.contract(copy, 0x55004220, a.end))
        with tempfile.TemporaryDirectory() as tmp:
            for name, tail in (('Other.dpl', b''), ('Gfxepack.dpl', b'\0')):
                path = os.path.join(tmp, name)
                shutil.copyfile(GFX, path)
                with open(path, 'ab') as f:
                    f.write(tail)
                self.assertIsNone(match_slots.contract(Bytes(self.image, path), 0x55004220, a.end), name)

    def test_one_mutated_arm_per_family(self):
        for va, offset in ((0x55003558, 0x93), (0x55004220, 0xc5), (0x550076a8, None)):
            a = self.analysis(va)
            if offset is None:
                offset = min(pc for pc in a.reached if pc - va > 0x40 and a.decoded[pc].mnemonic == 'mov') - va
            data = bytearray(self.image.bytes_at(va, a.end - va))
            ins = a.decoded[va + offset]
            data[offset:offset + ins.size] = b'\x90' * ins.size
            patched = Patched(self.image, va, bytes(data))
            pair = match_flow.analyze_pair(MD, self.image, patched, va, va, a.end - va, a.end - va,
                                           self.sigs, ({}, {}))
            self.assertNotEqual([], pair.classes, (hex(va), hex(offset)))
            same = match_flow.analyze_pair(MD, self.image, self.image, va, va, a.end - va, a.end - va,
                                           self.sigs, ({}, {}))
            self.assertEqual([], same.classes, hex(va))

    def test_contract_rejects_other_cursors_and_stores(self):
        va = 0x55004220
        a = self.analysis(va)
        original = self.image.bytes_at(va, a.end - va)
        self.assertEqual(bytes.fromhex('8b7d18'), original[0x12:0x15])    # MOV EDI,[EBP+18h]
        self.assertEqual(bytes.fromhex('8907'), original[0xce:0xd0])      # MOV [EDI],EAX
        for offset, replacement in ((0x12, '8d7de0'),     # LEA EDI,[EBP-20h]: a stack-derived cursor
                                    (0x12, '8b7d14'),     # MOV EDI,[EBP+14h]: not the destination
                                    (0xce, '8906')):      # MOV [ESI],EAX: an unclassified store
            data = bytearray(original)
            data[offset:offset + len(replacement) // 2] = bytes.fromhex(replacement)
            pair = match_flow.analyze_pair(MD, self.image, Patched(self.image, va, bytes(data)), va, va,
                                           a.end - va, a.end - va, self.sigs, ({}, {}))
            self.assertIn('unresolved_indirect_jump', pair.classes, (hex(offset), replacement))


class Bytes:
    """The same bytes as image, from another path (or none)."""

    def __init__(self, image, path):
        self.image, self.path = image, path

    def __getattr__(self, name):
        return getattr(self.image, name)


class Patched:
    """An image whose bytes at [va, va+len(data)) are replaced."""

    def __init__(self, image, va, data):
        self.image, self.va, self.data = image, va, data

    def __getattr__(self, name):
        return getattr(self.image, name)

    def bytes_at(self, address, size):
        raw = bytearray(self.image.bytes_at(address, size))
        for k in range(len(raw)):
            if self.va <= address + k < self.va + len(self.data):
                raw[k] = self.data[address + k - self.va]
        return bytes(raw)


if __name__ == '__main__':
    unittest.main()
