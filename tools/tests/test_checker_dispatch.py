"""Case dispatch bounds proved on every path into the dispatch (#15).

A table's count comes only from CMP selector, imm; JA/JAE default, with
the optional byte index load and the JMP, entered only by fallthrough from
the CMP. Every fixture states its relocations and keeps its tables in
read-only data.
"""
import unittest

import match
from .support import Image, p32

MD = match.capstone.Cs(match.capstone.CS_ARCH_X86, match.capstone.CS_MODE_32)
MD.detail = True
BASE = 0x401000
# The fixture of the issue: JE bypasses CMP EAX,0; JA to the JMP.
BYPASS = '740583f8007707ff248500204000b801000000c3b802000000c3'


def image(code, table, index=None, relocs=(), readonly=True):
    extras = [(0x2000, table)] + ([(0x2100, index)] if index is not None else [])
    result = Image(code, extras, readonly=readonly, relocs=list(relocs))
    for section in result.pe.sections:
        section.SizeOfRawData = section.Misc_VirtualSize
    return result


def classes(code, table, other=None, other_table=None, index=None, other_index=None,
            relocs=(), readonly=True):
    """match.control_flow classes of the function at BASE against `other`."""
    code = bytes.fromhex(code) if isinstance(code, str) else bytes(code)
    other = code if other is None else (bytes.fromhex(other) if isinstance(other, str) else bytes(other))
    old = image(code, table, index, relocs, readonly)
    new = image(other, table if other_table is None else other_table,
                index if other_index is None else other_index, relocs, readonly)
    sigs = {'f': (BASE, len(code)), 'next': (BASE + len(code), 1)}
    return match.control_flow(MD, old, new, BASE, BASE, len(code), len(other), sigs, ({}, {}))[2]


def entries(*targets):
    return b''.join(p32(t) for t in targets)


def dense(prefix=b'', arms=2, bound=None):
    """CMP EAX,n; JA ret; JMP [EAX*4+402000]; arms of MOV EAX,k; RET.

    `prefix` precedes the CMP; returns (code, table, relocs, offsets).
    """
    bound = arms - 1 if bound is None else bound
    cmp_at = len(prefix)
    head = prefix + b'\x83\xf8' + bytes([bound]) + b'\x77\x00' + b'\xff\x24\x85' + p32(0x402000)
    arm_at = [len(head) + 6 * k for k in range(arms)]
    code = bytearray(head + b''.join(b'\xb8' + p32(k + 1) + b'\xc3' for k in range(arms)) + b'\xc3')
    code[cmp_at + 4] = len(code) - 1 - (cmp_at + 5)
    relocs = [0x1000 + cmp_at + 8] + [0x2000 + 4 * k for k in range(arms)]
    table = entries(*(BASE + a for a in arm_at))
    return bytes(code), table, relocs, dict(cmp=cmp_at, ja=cmp_at + 3, jmp=cmp_at + 5, arms=arm_at)


class DispatchTests(unittest.TestCase):
    def test_issue_fixture_reports_the_bypass_against_itself(self):
        relocs = [0x100a, 0x2000]
        for target in (0x40100e, 0x401014):
            self.assertIn('invalid_case_table', classes(BYPASS, entries(target), relocs=relocs))

    def test_issue_fixture_entered_at_the_cmp_is_clean(self):
        relocs = [0x100a, 0x2000]
        control = '7400' + BYPASS[4:]
        self.assertEqual([], classes(control, entries(0x40100e), relocs=relocs))
        self.assertIn('changed_edge', classes(control, entries(0x40100e), control,
                                              entries(0x401014), relocs=relocs))

    def test_edges_into_the_guard_load_and_jump(self):
        # A JE ahead of the CMP lands on the JA, then on the JMP.
        for into in ('ja', 'jmp'):
            prefix = b'\x74\x00'
            code, table, relocs, at = dense(prefix)
            code = bytearray(code)
            code[1] = at[into] - 2
            self.assertIn('invalid_case_table', classes(code, table, relocs=relocs), into)
        # The guard's own taken edge into the dispatch it guards.
        code, table, relocs, at = dense()
        code = bytearray(code)
        code[at['ja'] + 1] = at['jmp'] - (at['ja'] + 2)
        self.assertIn('invalid_case_table', classes(code, table, relocs=relocs))
        # The same into the byte load of a sparse dispatch.
        code = bytearray(bytes.fromhex('7400' '83f80377' '13' '8a80') + p32(0x402100)
                         + bytes.fromhex('ff2485') + p32(0x402000)
                         + bytes.fromhex('b801000000c3b802000000c3'))
        code += b'\xc3'
        code[6] = len(code) - 1 - 7
        table = entries(BASE + 20, BASE + 26)
        relocs = [0x1009, 0x1010, 0x2000, 0x2004]
        self.assertEqual([], classes(code, table, index=bytes([0, 1, 0, 1]), relocs=relocs))
        code[1] = 7 - 2
        self.assertIn('invalid_case_table', classes(code, table, index=bytes([0, 1, 0, 1]), relocs=relocs))

    def test_later_backedge_into_the_dispatch(self):
        code, table, relocs, at = dense()
        self.assertEqual([], classes(code, table, relocs=relocs))
        # The first arm jumps back to the JMP instead of returning.
        code = bytearray(code)
        arm = at['arms'][0]
        code[arm + 5:arm + 6] = b'\xc3'
        back = bytearray(code)
        back[arm:arm + 5] = b'\xeb' + bytes([(at['jmp'] - (arm + 2)) & 0xff]) + b'\x90\x90\x90'
        self.assertIn('invalid_case_table', classes(back, table, relocs=relocs))

    def test_arm_entering_its_own_dispatch(self):
        code, table, relocs, at = dense()
        for into in ('ja', 'jmp'):
            self_justifying = entries(BASE + at[into], BASE + at['arms'][1])
            self.assertIn('invalid_case_table', classes(code, self_justifying, relocs=relocs), into)

    def test_upper_byte_contamination(self):
        # MOV AL, index[EAX] leaves EAX's upper bits live: at most 256 cases.
        code = bytearray(bytes.fromhex('3d00010000' '77' '13' '8a80') + p32(0x402100)
                         + bytes.fromhex('ff2485') + p32(0x402000)
                         + bytes.fromhex('b801000000c3b802000000c3c3'))
        code[6] = len(code) - 1 - 7
        table = entries(BASE + 20, BASE + 26)
        relocs = [0x1009, 0x1010, 0x2000, 0x2004]
        index = bytes([0, 1]) * 128 + b'\x00'
        self.assertIn('invalid_case_table', classes(code, table, index=index, relocs=relocs))
        # MOVZX zero-extends: the same bound is fine.
        movzx = bytearray(code[:7]) + bytes.fromhex('0fb680') + p32(0x402100) + code[13:]
        movzx[6] = len(movzx) - 1 - 7
        table = entries(BASE + 21, BASE + 27)
        relocs = [0x100a, 0x1011, 0x2000, 0x2004]
        self.assertEqual([], classes(movzx, table, index=index, relocs=relocs))
        # A load into another register's low byte is no index of this selector.
        other = bytearray(code)
        other[8] = 0x90  # MOV DL, [EAX+...]
        self.assertIn('invalid_case_table', classes(other, entries(BASE + 20, BASE + 26), index=index,
                                                    relocs=[0x1009, 0x1010, 0x2000, 0x2004]))

    def test_missing_guard(self):
        # An inline run of valid relocated pointers, but no CMP/JA bound.
        code = (bytes.fromhex('ff2485') + p32(BASE + 8) + b'\x90' + entries(BASE + 16, BASE + 22)
                + bytes.fromhex('b801000000c3b802000000c3'))
        self.assertIn('invalid_case_table', classes(code, b'', relocs=[0x1003, 0x1008, 0x100c]))

    def test_sparse_index_flip(self):
        code = bytearray(bytes.fromhex('83f80377' '13' '8a80') + p32(0x402100)
                         + bytes.fromhex('ff2485') + p32(0x402000)
                         + bytes.fromhex('b801000000c3b802000000c3c3'))
        code[4] = len(code) - 1 - 5
        table = entries(BASE + 18, BASE + 24)
        relocs = [0x1007, 0x100e, 0x2000, 0x2004]
        self.assertEqual([], classes(code, table, index=bytes([0, 1, 0, 1]), relocs=relocs))
        self.assertIn('changed_case_index', classes(code, table, index=bytes([0, 1, 0, 1]),
                                                    other_index=bytes([0, 1, 1, 1]), relocs=relocs))

    def test_last_dense_entry_and_invalid_first_entry(self):
        code, table, relocs, at = dense(arms=3)
        self.assertEqual([], classes(code, table, relocs=relocs))
        last = table[:8] + p32(BASE + at['arms'][1])
        self.assertIn('changed_edge', classes(code, table, other_table=last, relocs=relocs))
        # Entry zero outside the function, then without its relocation.
        self.assertIn('invalid_case_table', classes(code, p32(0x402000) + table[4:], relocs=relocs))
        self.assertIn('invalid_case_table', classes(code, table, relocs=[r for r in relocs if r != 0x2000]))

    def test_writable_table_storage(self):
        code, table, relocs, at = dense()
        self.assertEqual([], classes(code, table, relocs=relocs))
        self.assertIn('invalid_case_table', classes(code, table, relocs=relocs, readonly=False))



# MOV FS:[0],EAX; PUSH root: a recognized finally/descriptor root.
ROOTED = '64890500000000' + '68'


class RootTests(unittest.TestCase):
    """Recognized roots are edges whatever was decoded first."""

    def rooted(self, target):
        code = (bytes.fromhex(ROOTED) + p32(BASE + target) + bytes.fromhex('83f8017707ff248500204000')
                + b'\xb8' + p32(1) + b'\xc3')
        return code, entries(BASE + 0x18, BASE + 0x18), [0x1008, 0x1014, 0x2000, 0x2004]

    def test_root_into_an_already_decoded_dispatch(self):
        # The root enters the JMP after the CMP/JA, which fallthrough decoded first.
        code, table, relocs = self.rooted(0x11)
        self.assertIn('invalid_case_table', classes(code, table, relocs=relocs))
        # A root into an arm leaves the dispatch proved.
        code, table, relocs = self.rooted(0x18)
        self.assertEqual([], classes(code, table, relocs=relocs))

    def test_root_inside_its_own_push_is_tried_once(self):
        import match_flow
        from unittest import mock
        code = bytes.fromhex(ROOTED) + p32(BASE + 8) + b'\xc3'
        calls = []
        real = match_flow._pushes_handler

        def counted(*args):
            calls.append(args)
            if len(calls) > 50:
                raise AssertionError('the root is scheduled again and again')
            return real(*args)

        with mock.patch.object(match_flow, '_pushes_handler', counted):
            found = classes(code, b'', relocs=[0x1008])
        self.assertIn('coverage_gap', found)
        self.assertLessEqual(len(calls), 6)


if __name__ == '__main__':
    unittest.main()
