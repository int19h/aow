"""Data read by Delphi case dispatches and direct constant-pool loads."""
import bisect
import struct

import capstone

X = capstone.x86_const


def case_table(image, start, size, instructions, code=None):
    """Return the bounded table used by the last instruction, or None.

    Delphi emits CMP selector, high; JA default; [MOV AL, index[selector]];
    JMP addresses[selector*4]. Use that bound, not a run of plausible pointers:
    an invalid entry must not disappear, and sparse index bytes are live data.
    Unguarded assembler tables have no selector bound; retain their contiguous
    local-pointer extent, without skipping invalid leading entries.
    """
    ins = instructions[-1]
    if ins.mnemonic != 'jmp' or not ins.operands or ins.operands[0].type != X.X86_OP_MEM:
        return None
    mem = ins.operands[0].mem
    if mem.base or not mem.index or mem.scale != 4:
        return None
    base = mem.disp & 0xffffffff
    if not image.contains(base):
        return None
    def read(address, length):
        if code is not None and start <= address and address + length <= start + len(code):
            return code[address-start:address-start+length]
        return image.bytes_at(address, length)
    index_base = None
    previous = len(instructions) - 2
    if previous >= 0:
        load = instructions[previous]
        if (load.mnemonic in ('mov', 'movzx') and len(load.operands) == 2
                and load.operands[0].type == X.X86_OP_REG
                and load.operands[1].type == X.X86_OP_MEM
                and load.operands[1].size == 1):
            src = load.operands[1].mem
            low = {X.X86_REG_EAX: X.X86_REG_AL, X.X86_REG_EBX: X.X86_REG_BL,
                   X.X86_REG_ECX: X.X86_REG_CL, X.X86_REG_EDX: X.X86_REG_DL}
            if (load.operands[0].reg in (mem.index, low.get(mem.index))
                    and src.base == mem.index and not src.index):
                index_base = src.disp & 0xffffffff
                previous -= 1
    count = None
    if previous >= 1:
        guard, cmp = instructions[previous], instructions[previous - 1]
        if (guard.mnemonic in ('ja', 'jae') and cmp.mnemonic == 'cmp'
                and len(cmp.operands) == 2 and cmp.operands[0].type == X.X86_OP_REG
                and cmp.operands[0].reg == mem.index and cmp.operands[1].type == X.X86_OP_IMM):
            count = cmp.operands[1].imm + (guard.mnemonic == 'ja')
    error = None
    indices = b''
    if count is not None and not 0 < count <= 65536:
        error = 'invalid selector bound'
    elif index_base is not None:
        if count is None:
            error = 'unbounded byte index table'
        else:
            indices = read(index_base, count) if image.contains(index_base) else b''
            if len(indices) != count:
                error = 'truncated byte index table'
            else:
                count = max(indices) + 1
    if count is None and not error:
        count = 0
        while base + 4 * count + 4 <= start + size:
            raw = read(base + 4 * count, 4)
            if len(raw) != 4 or not start <= struct.unpack('<I', raw)[0] < start + size:
                break
            count += 1
        if not count:
            error = 'unbounded address table'
    entries = []
    if not error:
        raw = read(base, count * 4)
        if len(raw) != count * 4:
            error = 'truncated address table'
        else:
            entries = [t - start for (t,) in struct.iter_unpack('<I', raw)]
            if any(not 0 <= t < size for t in entries):
                error = 'address table target outside function'
    end = base + 4 * (count or 0)
    # Inline tables precede the first arm. Never skip arbitrary code for an
    # out-of-line table, or conceal a table extending beyond this decode extent.
    inline = ins.address + ins.size <= base < start + size
    skip = min(end, start + size) if inline else ins.address + ins.size
    return dict(pc=ins.address, base=base, index_base=index_base,
                indices=indices, entries=entries, end=skip, error=error)


def table_stream(table):
    out = [(('.table', ' '.join('%x' % e for e in table['entries'])), None)]
    if table['index_base'] is not None:
        out.append((('.index', table['indices'].hex()), None))
    if table['error']:
        out.append((('.table_error', table['error']), None))
    return out


def relocations(image):
    if not hasattr(image, '_match_data_relocations'):
        image.pe.parse_data_directories(directories=[5])
        image._match_data_relocations = sorted(
            image.base + e.rva for block in getattr(image.pe, 'DIRECTORY_ENTRY_BASERELOC', [])
            for e in block.entries if e.type)
    return image._match_data_relocations


def constant_bytes(image, address, width, readonly=True):
    """Read initialized, relocation-free bytes; require read-only on the original.

    Original mutable globals and pointers need identity/state checks, not
    file-byte equality. Reject relocations starting before the requested slice.
    """
    if not hasattr(image, 'pe'):
        return None
    section = next((s for s in image.pe.sections
                    if image.base + s.VirtualAddress <= address
                    and address + width <= image.base + s.VirtualAddress +
                    min(s.Misc_VirtualSize, getattr(s, 'SizeOfRawData', 0))), None)
    if section is None or readonly and section.Characteristics & 0x80000000:
        return None
    relocs = relocations(image)
    i = bisect.bisect_left(relocs, address - 3)
    if i < len(relocs) and relocs[i] < address + width:
        return None
    data = image.bytes_at(address, width)
    return data if len(data) == width else None


def compare_constants(a, b, old, new, reached=None):
    problems = []
    for k, ((an, ai), (bn, bi)) in enumerate(zip(a, b)):
        if ai is None or bi is None or an != bn or (reached is not None and k not in reached):
            continue
        for j, (x, y) in enumerate(zip(ai.operands, bi.operands)):
            if (x.type != X.X86_OP_MEM or y.type != X.X86_OP_MEM
                    or x.mem.base or x.mem.index or y.mem.base or y.mem.index
                    or not x.size or x.size != y.size
                    or not x.access & capstone.CS_AC_READ or x.access & capstone.CS_AC_WRITE
                    or not y.access & capstone.CS_AC_READ or y.access & capstone.CS_AC_WRITE):
                continue
            oa, na = x.mem.disp & 0xffffffff, y.mem.disp & 0xffffffff
            oc = constant_bytes(old, oa, x.size)
            if oc is None:
                continue
            # Static hosts put some package constants in writable DATA. Their
            # initial value still must agree; PE section placement is not an
            # identity or mutability proof for a Pascal declaration.
            nc = constant_bytes(new, na, y.size, readonly=False)
            if nc is None or oc != nc:
                problems.append(dict(classification='unverified_constant' if nc is None else 'changed_constant', index=k, operand=j,
                                     original_address=hex(oa), compiled_address=hex(na),
                                     original=oc.hex(), compiled=None if nc is None else nc.hex()))
    return problems
