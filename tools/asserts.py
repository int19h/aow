"""List the Assert calls of a Delphi module: line, filename and message.

dcc32 compiles Assert(Cond, Msg) to `mov ecx, Line; mov edx, Filename;
mov eax, Msg; call System.@Assert`. This finds every call to the
System.@Assert import and reads the three arguments from the instructions
before it. Filename and message are the string literals the immediates point
to; a message built at run time prints as `<eax: ...>`.

Usage: python tools/asserts.py [--where] MODULE [MODULE2]
With two modules, prints both lists and exits 1 unless they agree: the
same calls (filename, line, message), counted with repeats, in any order.
--where adds the function each call is in: from data/signatures for a game
module, from the .map next to a compiled module.
"""
import bisect
import json
import os
import re
import struct
import sys

import capstone
from pathlib import Path

sys.dont_write_bytecode = True
import match


def _literal(img, va):
    """The AnsiString literal at va (its length is the dword before it)."""
    if not img.contains(va - 4):
        return None
    length, = struct.unpack('<i', img.bytes_at(va - 4, 4))
    if not 0 <= length < 4096:
        return None
    return img.bytes_at(va, length).decode('latin1')


def _arguments(md, img, call):
    """ecx/edx/eax immediates of the instructions that end at call.

    Tries every start up to 48 bytes back and keeps the longest decode that
    lands exactly on the call. The last write to each register wins.
    """
    best = None
    for back in range(48, 0, -1):
        start = call - back
        code = img.bytes_at(start, back)
        insns = list(md.disasm(code, start))
        if not insns or insns[-1].address + insns[-1].size != call:
            continue
        best = insns
        break
    found = {}
    for ins in best or ():
        for reg in ('ecx', 'edx', 'eax'):
            if ins.op_str.startswith(reg + ','):
                operand = ins.op_str.split(',', 1)[1].strip()
                if ins.mnemonic == 'mov' and re.fullmatch(r'0x[0-9a-f]+|\d+', operand):
                    found[reg] = int(operand, 0)
                else:
                    found[reg] = ins.mnemonic + ' ' + operand
    return found


def _assert_thunks(img):
    """Every 'jmp [iat]' thunk of an import named System.@Assert.

    A module can import it twice (two hashes), so match.find_import_thunk,
    which returns one, is not enough.
    """
    match.parse_imports_once(img)
    found = set()
    data = bytes(img.data)
    for entry in getattr(img.pe, 'DIRECTORY_ENTRY_IMPORT', []):
        for imp in entry.imports:
            if imp.name and imp.name.decode('latin1').split('@')[:2] == ['System.', 'Assert']:
                offset = data.find(bytes([0xFF, 0x25]) + struct.pack('<I', imp.address))
                if offset >= 0:
                    found.add(img.base + offset)
    return found


def asserts(path):
    img = match.Image(path)
    thunks = _assert_thunks(img)
    if not thunks:
        return []
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    section = img.pe.sections[0]
    lo = section.VirtualAddress
    data = bytes(img.data[lo:lo + section.Misc_VirtualSize])
    rows = []
    for position in range(len(data) - 4):
        if data[position] != 0xE8:
            continue
        call = img.base + lo + position
        target = (call + 5 + struct.unpack_from('<i', data, position + 1)[0]) & 0xFFFFFFFF
        if target not in thunks:
            continue
        args = _arguments(md, img, call)
        line = args.get('ecx')
        if not isinstance(line, int):
            continue
        filename = args.get('edx')
        filename = _literal(img, filename) if isinstance(filename, int) else '<edx: %s>' % filename
        message = args.get('eax')
        message = _literal(img, message) if isinstance(message, int) else '<eax: %s>' % message
        rows.append((line, filename, message, call))
    return rows


def _functions(path):
    """(start addresses, names) of the module's functions, or None."""
    img = match.Image(path)
    signature = Path(__file__).resolve().parents[1] / 'data' / 'signatures' / (os.path.basename(path) + '.json')
    mapfile = os.path.splitext(path)[0] + '.map'
    found = []
    if os.path.isfile(mapfile):
        syms, _ = match.map_symbols(mapfile)
        base = img.base + img.pe.sections[0].VirtualAddress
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
            print('  %6d  %s  %r%s' % (line, filename, message, suffix))
    lists = [[row[:3] for row in rows] for rows in lists]
    if len(lists) == 2:
        # Address order follows the link order of units, which a program's
        # uses clause sets; the comparison is of the calls, in any order.
        if sorted(lists[0]) == sorted(lists[1]):
            order = '' if lists[0] == lists[1] else ' (in another address order)'
            print('same: %d asserts%s' % (len(lists[0]), order))
            return 0
        for row in sorted(set(lists[0]) ^ set(lists[1])):
            print('only in %s: %r' % (argv[0] if row in lists[0] else argv[1], row))
        print('DIFFERENT')
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
