"""List the Assert calls of a Delphi module: line, filename and message.

dcc32 compiles Assert(Cond, Msg) to `mov ecx, Line; mov edx, Filename;
mov eax, Msg; call System.@Assert`. This finds every call to the
System.@Assert import (through its jmp thunk or the import cell) and reads
the three arguments from the instructions before it. Filename and message are
the string literals the immediates point to. Every call is listed: an
argument that is not such an immediate prints as `<ecx: ...>`, `<edx: ...>` or
`<eax: ...>` with the instruction that sets it (a message built at run time),
or says that no instruction before the call sets it or that no string is at
the address.

Usage: python tools/asserts.py [--where] MODULE [MODULE2]
With two modules, prints both lists and exits 1 unless they agree: the
same calls (filename, line, message), counted with repeats, in any order.
--where adds the function each call is in: from data/signatures for a game
module, from the .map next to a compiled module.
"""
import bisect
import collections
import json
import os
import re
import struct
import sys

import capstone
from capstone import x86
from pathlib import Path

sys.dont_write_bytecode = True
import match
import peraw


def _literal(img, va):
    """The AnsiString literal at va (its length is the dword before it), or None.

    The length dword, the text and its terminating zero must all lie in the
    image; a literal that does not end in a zero byte is not one.
    """
    if not (img.contains(va - 4) and img.contains(va - 1)):
        return None
    length, = struct.unpack('<i', img.bytes_at(va - 4, 4))
    if not 0 <= length < 4096 or not img.contains(va + length):
        return None
    text = img.bytes_at(va, length + 1)
    if len(text) != length + 1 or text[-1] != 0:
        return None
    return text[:-1].decode('latin1')


# The registers that hold each argument, with their parts: a write to any of
# them (also an implicit one, as pop or xchg) replaces the argument.
_REGISTERS = {
    'ecx': {x86.X86_REG_ECX, x86.X86_REG_CX, x86.X86_REG_CL, x86.X86_REG_CH},
    'edx': {x86.X86_REG_EDX, x86.X86_REG_DX, x86.X86_REG_DL, x86.X86_REG_DH},
    'eax': {x86.X86_REG_EAX, x86.X86_REG_AX, x86.X86_REG_AL, x86.X86_REG_AH},
}
WINDOW = 48


def _arguments(md, img, call):
    """What sets ecx/edx/eax in the instructions that end at call.

    Tries every start up to WINDOW bytes back and keeps the longest decode
    that lands exactly on the call. The last write to each register wins: an
    int for `mov reg, imm`, else the text of the instruction. A register that
    no instruction writes is missing from the result.
    """
    best = None
    for back in range(WINDOW, 0, -1):
        start = call - back
        code = img.bytes_at(start, back)
        insns = list(md.disasm(code, start))
        if not insns or insns[-1].address + insns[-1].size != call:
            continue
        best = insns
        break
    found = {}
    for ins in best or ():
        written = set(ins.regs_access()[1])
        for reg, parts in _REGISTERS.items():
            if not written & parts:
                continue
            operand = ins.op_str.split(',', 1)[1].strip() if ins.op_str.startswith(reg + ',') else None
            if ins.mnemonic == 'mov' and operand and re.fullmatch(r'0x[0-9a-f]+|\d+', operand):
                found[reg] = int(operand, 0)
            else:
                found[reg] = (ins.mnemonic + ' ' + ins.op_str).strip()
    return found


def _assert_imports(img):
    """The import cells of System.@Assert and every 'jmp [cell]' thunk to them.

    A module can import it twice (two hashes), so match.find_import_thunk,
    which returns one, is not enough.
    """
    cells, thunks = set(), set()
    data = img.mapped()
    for entry in peraw.imports(img):
        for imp in entry.imports:
            if imp.name is not None and imp.name.split('@')[:2] == ['System.', 'Assert']:
                cells.add(imp.address)
                pattern = bytes([0xFF, 0x25]) + struct.pack('<I', imp.address)
                offset = data.find(pattern)
                while offset >= 0:
                    thunks.add(img.image_base + offset)
                    offset = data.find(pattern, offset + 1)
    return cells, thunks


def _argument(img, args, reg, kind):
    """The text of a filename or message argument."""
    value = args.get(reg)
    if value is None:
        return '<%s: not set in the %d bytes before the call>' % (reg, WINDOW)
    if not isinstance(value, int):
        return '<%s: %s>' % (reg, value)
    text = _literal(img, value)
    return text if text is not None else '<%s: 0x%x, no %s string there>' % (reg, value, kind)


def asserts(path, image=None):
    """(line, filename, message, call address) of every call to System.@Assert.

    line is an int, or a `<ecx: ...>` text when the call does not pass an
    immediate; no call is left out.
    """
    img = image if image is not None else peraw.Image(Path(path).read_bytes())
    cells, thunks = _assert_imports(img)
    if not cells:
        return []
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    md.detail = True
    mapped = img.mapped()
    rows = []
    for section in img.sections:
        if not section['characteristics'] & 0x20000000:  # IMAGE_SCN_MEM_EXECUTE
            continue
        lo = section['rva']
        data = mapped[lo:lo + section['virtual_size']]
        for position in range(len(data) - 4):
            call = img.image_base + lo + position
            if data[position] == 0xE8:
                target = (call + 5 + struct.unpack_from('<i', data, position + 1)[0]) & 0xFFFFFFFF
                if target not in thunks:
                    continue
            elif data[position] == 0xFF and data[position + 1] == 0x15 and position + 6 <= len(data):
                if struct.unpack_from('<I', data, position + 2)[0] not in cells:
                    continue
            else:
                continue
            args = _arguments(md, img, call)
            line = args.get('ecx')
            if not isinstance(line, int):
                line = '<ecx: %s>' % (line if line is not None else 'not set in the %d bytes before the call' % WINDOW)
            rows.append((line, _argument(img, args, 'edx', 'filename'),
                         _argument(img, args, 'eax', 'message'), call))
    return rows


def _functions(path):
    """(start addresses, names) of the module's functions, or None."""
    img = peraw.Image(Path(path).read_bytes())
    signature = Path(__file__).resolve().parents[1] / 'data' / 'signatures' / (os.path.basename(path) + '.json')
    mapfile = os.path.splitext(path)[0] + '.map'
    found = []
    if os.path.isfile(mapfile):
        syms, _ = match.map_symbols(mapfile)
        base = img.image_base + img.sections[0]['rva']
        found = [(base + off, name) for name, locs in syms.items() for seg, off in locs if seg == '0001']
    elif signature.is_file():
        found = [(int(row['addr'], 16), row['name']) for row in json.loads(signature.read_text())]
    found.sort()
    return [a for a, _ in found], [n for _, n in found]


def main(argv):
    where = '--where' in argv
    argv = [a for a in argv if a != '--where']
    if len(argv) not in (1, 2):
        raise SystemExit(__doc__)
    lists = [asserts(path) for path in argv]
    for path, rows in zip(argv, lists):
        print('%s: %d asserts' % (path, len(rows)))
        starts, names = _functions(path) if where else ([], [])
        for line, filename, message, call in rows:
            k = bisect.bisect_right(starts, call) - 1
            suffix = '  in ' + names[k] if where and k >= 0 else ''
            print('  %6s  %s  %r%s' % (line, filename, message, suffix))
    lists = [[row[:3] for row in rows] for rows in lists]
    if len(lists) == 2:
        # Address order is the order in which dcc32 lays out the units: a
        # depth-first postorder over the interface and implementation uses of
        # every unit, starting from the program's or package's own clause.
        # A unit graph that differs from the original's (a split or merged
        # unit) moves calls without changing them, so the comparison is of
        # the calls, counted with repeats, in any order.
        first, second = collections.Counter(lists[0]), collections.Counter(lists[1])
        if first == second:
            order = '' if lists[0] == lists[1] else ' (in another address order)'
            print('same: %d asserts%s' % (len(lists[0]), order))
            return 0
        for row in sorted((first - second) + (second - first), key=repr):
            print('only in %s: %r' % (argv[0] if first[row] > second[row] else argv[1], row))
        print('DIFFERENT')
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
