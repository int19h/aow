"""Data read by Delphi case dispatches and direct constant-pool loads."""
import struct

import capstone

import match_fields

X = capstone.x86_const


def _relocated_disp(ins, image):
    """Whether the instruction's displacement is a relocated address field."""
    return any(f.role == 'mem' and f.kind == 'address' for f in match_fields.fields(ins, image))


def case_table(image, start, size, instructions, code=None):
    """Return the table used by the last instruction, or None.

    Delphi emits CMP selector, high; JA default (or JAE); [MOVZX selector,
    index[selector] or MOV low8(selector), index[selector]]; JMP
    addresses[selector*4]. Only that bound licenses a count: the CMP's
    32-bit register is the JMP's index, the guard is unsigned, the byte
    load writes the same register (a MOV to its low byte only for at most
    256 cases, so the upper bits are zero), and the addressing is flat.
    The result is provisional: `sequence` lists the instructions from the
    CMP to the JMP, and the caller must prove that only fallthrough enters
    the guard, the load and the JMP. A table without that bound (an
    unguarded assembler table) is an unproved dispatch; its contiguous
    pointer run is kept for the diagnostic only. Table storage must be
    read-only, every entry relocated and inside the function.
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
    # A table base is an address only with a base relocation on the field.
    base_relocated = _relocated_disp(ins, image)
    flat = not mem.segment and ins.addr_size == 4 and 0x66 not in ins.prefix and ins.operands[0].size == 4
    def read(address, length):
        if code is not None and start <= address and address + length <= start + len(code):
            return code[address-start:address-start+length]
        return image.bytes_at(address, length)
    index_base = None
    index_relocated = False
    low_byte = False
    sequence = [ins.address]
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
            target = load.operands[0].reg
            if (((load.mnemonic == 'movzx' and target == mem.index)
                    or (load.mnemonic == 'mov' and target == low.get(mem.index)))
                    and src.base == mem.index and not src.index and not src.segment
                    and load.addr_size == 4):
                index_base = src.disp & 0xffffffff
                index_relocated = _relocated_disp(load, image)
                low_byte = load.mnemonic == 'mov'
                sequence.insert(0, load.address)
                previous -= 1
    count = None
    bound_literal = True
    if previous >= 1:
        guard, cmp = instructions[previous], instructions[previous - 1]
        if (guard.mnemonic in ('ja', 'jae') and cmp.mnemonic == 'cmp'
                and len(cmp.operands) == 2 and cmp.operands[0].type == X.X86_OP_REG
                and cmp.operands[0].reg == mem.index and cmp.operands[0].size == 4
                and cmp.operands[1].type == X.X86_OP_IMM):
            count = (cmp.operands[1].imm & 0xffffffff) + (guard.mnemonic == 'ja')
            bound_literal = all(f.kind == 'literal' for f in match_fields.fields(cmp, image) if f.role == 'imm')
            sequence[:0] = [cmp.address, guard.address]
            default = guard.operands[0].imm if guard.operands else None
            if default in sequence[1:]:
                # The guard's taken edge lands inside the dispatch it guards.
                count, sequence = None, sequence[2:]
    error = None
    indices = b''
    if count is not None and not bound_literal:
        error = 'selector bound is not a literal'
    elif not base_relocated:
        error = 'table base without a relocation'
    elif not flat:
        error = 'dispatch addressing is not flat 32-bit'
    elif index_base is not None and not index_relocated:
        error = 'index table base without a relocation'
    elif count is not None and not 0 < count <= 65536:
        error = 'invalid selector bound'
    elif index_base is not None and count is not None and low_byte and count > 256:
        error = 'byte load into a selector with live upper bits'
    elif index_base is not None:
        if count is None:
            error = 'unbounded byte index table'
        else:
            indices, reason = match_fields.checked_read(image, index_base, count, writable=False)
            if reason:
                error = 'byte index table: ' + reason
                indices = b''
            else:
                count = max(indices) + 1
    unproved = count is None
    if count is None and not error:
        # Diagnostic only: an unguarded table proves no bound.
        count = 0
        while base + 4 * count + 4 <= start + size:
            raw = read(base + 4 * count, 4)
            if len(raw) != 4 or not start <= struct.unpack('<I', raw)[0] < start + size:
                break
            count += 1
    entries = []
    if not error and count:
        raw = read(base, count * 4)
        if len(raw) != count * 4:
            error = 'truncated address table'
        elif match_fields.initialized(image, base, count * 4, writable=False)[1]:
            error = 'address table: ' + match_fields.initialized(image, base, count * 4, writable=False)[1]
        else:
            entries = [t - start for (t,) in struct.iter_unpack('<I', raw)]
            if any(not 0 <= t < size for t in entries):
                error = 'address table target outside function'
            elif any(match_fields.word(image, base + 4 * j)[0] != 'address' for j in range(count)):
                # Every entry is a code address, hence a base relocation.
                error = 'address table entry without a relocation'
    if unproved and not error:
        error = 'unproved dispatch: no selector bound'
    elif unproved and not count:
        error = error or 'unbounded address table'
    end = base + 4 * (count or 0)
    # Inline tables precede the first arm. Never skip arbitrary code for an
    # out-of-line table, or conceal a table extending beyond this decode extent.
    inline = ins.address + ins.size <= base < start + size
    skip = min(end, start + size) if inline else ins.address + ins.size
    return dict(pc=ins.address, base=base, index_base=index_base,
                indices=indices, entries=entries, end=skip, error=error,
                sequence=sequence, proved=not unproved)


def table_stream(table):
    out = [(('.table', ' '.join('%x' % e for e in table['entries'])), None)]
    if table['index_base'] is not None:
        out.append((('.index', table['indices'].hex()), None))
    if table['error']:
        out.append((('.table_error', table['error']), None))
    return out


def constant_bytes(image, address, width, readonly=True):
    """Read initialized, relocation-free bytes; require read-only on the original.

    Original mutable globals and pointers need identity/state checks, not
    file-byte equality. match_fields.checked_read is the one range check.
    """
    if not hasattr(image, 'pe'):
        return None
    return match_fields.checked_read(image, address, width, writable=not readonly)[0]


def compare_constants(a, b, old, new, reached=None):
    problems = []
    for k, ((an, ai), (bn, bi)) in enumerate(zip(a, b)):
        if ai is None or bi is None or an != bn or (reached is not None and k not in reached):
            continue
        for j, (x, y) in enumerate(zip(ai.operands, bi.operands)):
            if (x.type != X.X86_OP_MEM or y.type != X.X86_OP_MEM
                    or x.mem.base or x.mem.index or y.mem.base or y.mem.index):
                continue
            # The shared classifier decides the mode and the reach.
            xa, ya = match_fields.access(ai, j), match_fields.access(bi, j)
            if xa.mode in ('write', 'address') or ya.mode in ('write', 'address'):
                continue
            oa, na = x.mem.disp & 0xffffffff, y.mem.disp & 0xffffffff
            if not xa.fixed or not ya.fixed or xa.width != ya.width:
                # A read whose reach is not proved (BT with a register bit
                # offset) of a read-only original cell cannot be compared.
                if constant_bytes(old, oa, max(x.size, 1)) is not None:
                    problems.append(dict(classification='unverified_constant', index=k, operand=j,
                                         original_address=hex(oa), compiled_address=hex(na),
                                         reason='read reach not proved'))
                continue
            oc = constant_bytes(old, oa, xa.width)
            if oc is None:
                continue
            # Static hosts put some package constants in writable DATA. Their
            # initial value still must agree; PE section placement is not an
            # identity or mutability proof for a Pascal declaration.
            nc = constant_bytes(new, na, ya.width, readonly=False)
            if nc is None or oc != nc:
                problems.append(dict(classification='unverified_constant' if nc is None else 'changed_constant', index=k, operand=j,
                                     original_address=hex(oa), compiled_address=hex(na),
                                     original=oc.hex(), compiled=None if nc is None else nc.hex()))
    return problems
