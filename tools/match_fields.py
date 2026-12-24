"""Decoded instruction fields and the PE base relocations that make one an address.

A 32-bit immediate or displacement is an address only when the image has a
HIGHLOW base relocation exactly at its four encoded bytes. Its value range is
no evidence either way: a colour such as $678376 can fall inside one image and
outside the other, and two different constants can fall inside both. Every
checker asks this module, never a substring of the disassembly.

relocations(image) indexes an image's relocation directory once. Only a
complete directory licenses a conclusion: a field with no relocation in a
complete directory is a literal, a field with one is a rebased address, and a
sized field of an image whose directory is missing, stripped,
truncated, malformed or uses an unsupported record type is unverified. An
unverified field never compares equal and never becomes address evidence.

fields(ins, image) lists the instruction's encoded fields by operand position
and role ('imm', 'mem', 'target'), with the encoded VA and width, the literal
value and the kind:

  literal     no relocation; compare the value
  address     a validated HIGHLOW at exactly this four-byte field
  target      a direct relative CALL/JMP/Jcc/JCXZ/LOOP destination
  unverified  the coverage or the encoding cannot settle it

FS-relative offsets are literals. An instruction that any known relocation
record touches anywhere but exactly on one of its four-byte fields (whatever
the record's type) is unverified as a whole, and so is every instruction of
an image whose relocation directory could not be read to its end (an opaque
index: the loader may patch bytes no record names). An immediate whose bytes
the decoder does not locate (ENTER, a far pointer) is unverified unless the
index is complete; then no record may touch the instruction at all.
"""
import capstone

from reloc_index import (ABSOLUTE, HIGHLOW, RELOCS_STRIPPED, Relocations, UNKNOWN,  # noqa: F401
                         explicit, forget, relocations)
import reloc_index

X = capstone.x86_const
BRANCHES = ('call', 'jmp', 'jcxz', 'jecxz', 'loop', 'loope', 'loopne')


class Field:
    __slots__ = ('position', 'role', 'kind', 'value', 'address', 'size', 'target', 'reason')

    def __init__(self, position, role, kind, value, address, size, target=None, reason=None):
        self.position, self.role, self.kind = position, role, kind
        self.value, self.address, self.size = value, address, size
        self.target, self.reason = target, reason

    def __repr__(self):
        return 'Field(%d, %s, %s, %#x, @%#x/%d%s)' % (
            self.position, self.role, self.kind, self.value, self.address, self.size,
            ', ' + self.reason if self.reason else '')


def is_branch(ins):
    return ins.mnemonic in BRANCHES or ins.mnemonic.startswith('j')


def relative_transfer(ins):
    """The destination of a direct relative transfer, or None."""
    if not is_branch(ins) or len(ins.operands) != 1 or ins.operands[0].type != X.X86_OP_IMM:
        return None
    return ins.operands[0].imm & 0xffffffff


def _raw(ins, offset, size):
    data = bytes(ins.bytes[offset:offset + size])
    if offset < 0 or size <= 0 or len(data) != size or offset + size > ins.size:
        return None
    return int.from_bytes(data, 'little')


def fields(ins, image):
    """The instruction's encoded fields; see the module comment."""
    index = relocations(image)
    out = []
    problems = []
    immediates = [k for k, op in enumerate(ins.operands) if op.type == X.X86_OP_IMM]
    target = relative_transfer(ins)
    for position, op in enumerate(ins.operands):
        if op.type == X.X86_OP_IMM:
            if target is not None:
                size = ins.imm_size
                if size not in (1, 4) or 0x66 in ins.prefix or 0x67 in ins.prefix:
                    out.append(Field(position, 'target', 'unverified', target, ins.address + ins.imm_offset, size,
                                     target, 'unsupported transfer size'))
                else:
                    out.append(Field(position, 'target', 'target', target, ins.address + ins.imm_offset, size, target))
                continue
            if len(immediates) != 1:
                # ENTER and friends: the encoded offset names one of them only.
                out.append(Field(position, 'imm', 'literal', op.imm & 0xffffffff, ins.address, 0,
                                 reason='multiple immediates'))
                continue
            size, offset = ins.imm_size, ins.imm_offset
            if size == 0 and not offset:
                # An implicit constant (SAR r, 1 is D1 /7): no encoded field.
                out.append(Field(position, 'imm', 'literal', op.imm & 0xffffffff, ins.address, 0,
                                 reason='implicit'))
                continue
            raw = _raw(ins, offset, size)
            mask = (1 << (8 * size)) - 1 if size else 0
            if raw is None or raw != op.imm & mask:
                problems.append('immediate field does not match the encoding')
                out.append(Field(position, 'imm', 'unverified', op.imm & 0xffffffff, ins.address, 0,
                                 reason='immediate field does not match the encoding'))
                continue
            out.append(Field(position, 'imm', 'literal', raw, ins.address + offset, size))
        elif op.type == X.X86_OP_MEM:
            mem = op.mem
            size, offset = ins.disp_size, ins.disp_offset
            if not size:
                continue
            raw = _raw(ins, offset, size)
            mask = (1 << (8 * size)) - 1
            if raw is None or raw != mem.disp & mask:
                out.append(Field(position, 'mem', 'unverified', mem.disp & 0xffffffff, ins.address, 0,
                                 reason='displacement field does not match the encoding'))
                continue
            field = Field(position, 'mem', 'literal', raw, ins.address + offset, size)
            if mem.segment == X.X86_REG_FS:
                field.reason = 'fs offset'
            out.append(field)
    if index.opaque:
        reason = 'relocation directory unreadable'
        for field in out:
            field.kind, field.reason = 'unverified', reason
        return out or [Field(-1, 'instruction', 'unverified', 0, ins.address, ins.size, reason=reason)]
    # Bind relocations to fields.
    span = index.overlapping(ins.address, ins.size)
    claimed = set()
    for field in out:
        if field.kind != 'literal':
            continue
        if field.size == 0:
            if field.reason == 'multiple immediates' and not index.complete:
                # Its bytes are not located, so no coverage settles it.
                field.kind, field.reason = 'unverified', 'relocation coverage unknown'
            continue
        if not index.complete:
            # Unknown coverage: any sized field could be rebased in part.
            field.kind, field.reason = 'unverified', 'relocation coverage unknown'
            claimed.add(field.address)
        elif field.address in index.set:
            if field.size != 4 or field.reason == 'fs offset':
                field.kind, field.reason = 'unverified', 'relocation on a %d-byte %s field' % (
                    field.size, 'fs' if field.reason == 'fs offset' else field.role)
            else:
                field.kind = 'address'
                field.target = field.value
            claimed.add(field.address)
    stray = [r.va for r in span if not (r.type == HIGHLOW and r.va in claimed)]
    if stray or problems:
        reason = 'relocation at %#x is not one of the fields' % stray[0] if stray else problems[0]
        for field in out:
            if field.kind != 'unverified':
                field.kind, field.reason = 'unverified', reason
        if not out:
            out.append(Field(-1, 'instruction', 'unverified', 0, ins.address, ins.size, reason=reason))
    return out


# Instructions that only read their memory operands.
READ_ONLY = frozenset({
    'cmp', 'test', 'bt', 'push', 'lea', 'nop', 'prefetchnta', 'prefetcht0', 'prefetcht1', 'prefetcht2',
    'fld', 'fild', 'fbld', 'fadd', 'fiadd', 'fsub', 'fisub', 'fsubr', 'fisubr', 'fmul', 'fimul',
    'fdiv', 'fidiv', 'fdivr', 'fidivr', 'fcom', 'fcomp', 'ficom', 'ficomp', 'fldcw', 'fldenv', 'frstor',
    'fxrstor', 'lgdt', 'lidt', 'lldt', 'ltr', 'lmsw', 'verr', 'verw', 'prefetchw', 'clflush',
    'lods', 'lodsb', 'lodsw', 'lodsd', 'cmpsb', 'cmpsw', 'cmpsd', 'scasb', 'scasw', 'scasd', 'outsb', 'outsw', 'outsd'})
# Two-operand instructions whose first operand is the only destination: a
# memory operand in a later position is only read.
DESTINATION_FIRST = frozenset({
    'mov', 'movzx', 'movsx', 'add', 'adc', 'sub', 'sbb', 'and', 'or', 'xor', 'imul', 'bsf', 'bsr',
    'shld', 'shrd', 'movd', 'movq', 'movaps', 'movups', 'movapd', 'movupd', 'movss', 'movsd',
    'lddqu', 'bound', 'lds', 'les', 'lfs', 'lgs', 'lss', 'lar', 'lsl'})


def written_positions(ins):
    """Operand positions of the memory operands ins may write.

    By operand position, not the decoder's access flags, which mark some
    stores (FSTP, MOVQ to memory, CMPXCHG8B) as reads: a memory operand
    is only read in READ_ONLY instructions, transfers and CMOVcc, the
    one-operand IMUL, MUL and DIV forms, and after the first position of a
    DESTINATION_FIRST instruction. Every other memory operand is a write.
    """
    m = ins.mnemonic
    m = m.split()[-1] if m.startswith(('rep', 'lock')) else m
    out = set()
    for position, op in enumerate(ins.operands):
        if op.type != X.X86_OP_MEM:
            continue
        if m in READ_ONLY or m.startswith(('j', 'cmov', 'call', 'loop')):
            continue
        if m in ('movsb', 'movsw', 'movsd') and position == 1 and ins.operands[0].type == X.X86_OP_MEM:
            continue        # string MOVS reads its source and writes es:[edi]
        if m in ('imul', 'mul', 'div', 'idiv') and len(ins.operands) == 1:
            continue
        if position >= 1 and (m in DESTINATION_FIRST or m.startswith('cmov')):
            continue
        out.add(position)
    return out


# Bytes an instruction touches through its memory operand when the decoder's
# operand size is not that (FPU and processor state images, far pointers,
# descriptor-table registers, BOUND's two limits).
STATE_WIDTHS = {
    'fxsave': 512, 'fxrstor': 512, 'fsave': 108, 'fnsave': 108, 'frstor': 108,
    'fstenv': 28, 'fnstenv': 28, 'fldenv': 28, 'sgdt': 6, 'sidt': 6, 'lgdt': 6, 'lidt': 6,
    'lds': 6, 'les': 6, 'lfs': 6, 'lgs': 6, 'lss': 6, 'cmpxchg8b': 8,
}
STRING_OPS = frozenset(op + w for op in ('movs', 'stos', 'lods', 'cmps', 'scas', 'ins', 'outs') for w in 'bwd')
# Register-selected bit strings: the selected word lies anywhere relative to
# the operand's address unless the bit offset is an immediate.
BIT_STRING = frozenset({'bt', 'bts', 'btr', 'btc'})
# No memory access at all: the operand is only an address computation.
NO_ACCESS = frozenset({'lea', 'nop', 'prefetchnta', 'prefetcht0', 'prefetcht1', 'prefetcht2', 'prefetchw'})


class Access(tuple):
    """How an instruction uses one memory operand.

    mode is 'read', 'write' (a store, read-modify-write included), 'control'
    (CALL or JMP through memory: a pointer read, then a transfer) or
    'address' (LEA, NOP and prefetches: no access). width is the number of
    bytes touched from the effective address and fixed is True only when
    [EA, EA+width) is proved to hold every byte the instruction touches
    through this operand. A register-selected bit string, a repeated string
    operation, 16-bit addressing, an FS/GS-relative operand and an operand
    of unknown size are not fixed: their reach is variable.
    """
    __slots__ = ()

    def __new__(cls, mode, width, fixed):
        return tuple.__new__(cls, (mode, width, fixed))

    mode = property(lambda self: self[0])
    width = property(lambda self: self[1])
    fixed = property(lambda self: self[2])


def _far_indirect(ins):
    """CALL/JMP m16:32 (FF /3, FF /5)."""
    return bool(ins.opcode[0] == 0xff and ins.modrm is not None and (ins.modrm >> 3) & 7 in (3, 5))


def access(ins, position):
    """The Access of memory operand `position`, or None when it is not one.

    The one classifier every checker uses for a memory operand's reach:
    match_flow, match_data, match_slots and addrcheck.
    """
    ops = ins.operands
    if not 0 <= position < len(ops) or ops[position].type != X.X86_OP_MEM:
        return None
    op = ops[position]
    m = ins.mnemonic
    base = m.split()[-1] if m.startswith(('rep', 'lock')) else m
    if base in NO_ACCESS:
        return Access('address', 0, True)
    if base in ('call', 'jmp') or base.startswith(('lcall', 'ljmp')):
        mode = 'control'
    elif position in written_positions(ins):
        mode = 'write'
    else:
        mode = 'read'
    width = STATE_WIDTHS.get(base)
    if width is None and base in ('call', 'jmp') and _far_indirect(ins):
        width = 6
    if width is None and base == 'bound':
        width = 2 * ops[0].size
    if width is None:
        width = op.size
    fixed = bool(width and width > 0)
    if ins.addr_size != 4 or op.mem.segment in (X.X86_REG_FS, X.X86_REG_GS):
        fixed = False       # 16-bit addressing wraps; another segment base
    if base in BIT_STRING and len(ops) == 2 and ops[1].type != X.X86_OP_IMM:
        fixed = False       # EA + 4 * (Signed(reg) >> 5) for a dword operand
    if base in STRING_OPS and any(p in ins.prefix for p in (0xf2, 0xf3)):
        fixed = False       # repeated: ECX elements in either direction
    return Access(mode, width if fixed else None, fixed)


def memory_operands(ins):
    """[(position, Access)] of every memory operand of ins."""
    return [(k, access(ins, k)) for k, op in enumerate(ins.operands) if op.type == X.X86_OP_MEM]


class Unverified(str):
    """Operand text that equals nothing, not even another unverified text."""

    def __eq__(self, other):
        return self is other

    def __ne__(self, other):
        return self is not other

    __hash__ = object.__hash__


def normalize(ins, image, start=None, end=None, md=None):
    """(mnemonic, operand text) with relocated fields masked by role.

    Literal fields keep the value capstone prints. A rebased field is ADDR,
    or LOCAL when it points into [start, end); its value is checked by the
    flow and address layers. A direct relative transfer is TARGET. A row
    with an unverified field equals no other row.
    """
    found = fields(ins, image)
    if any(f.kind == 'unverified' for f in found):
        reasons = sorted({f.reason for f in found if f.kind == 'unverified'})
        return ins.mnemonic, Unverified('%s ?{%s}' % (ins.op_str, '; '.join(reasons)))
    if relative_transfer(ins) is not None:
        return ins.mnemonic, 'TARGET'
    masked = [f for f in found if f.kind == 'address']
    if not masked:
        return ins.mnemonic, ins.op_str
    code = bytearray(ins.bytes)
    for f in masked:
        offset = f.address - ins.address
        code[offset:offset + 4] = b'\0\0\0\0'
    md = md or _md()
    canonical = next(md.disasm(bytes(code), ins.address), None)
    if canonical is None or canonical.size != ins.size or canonical.mnemonic != ins.mnemonic:
        return ins.mnemonic, Unverified('%s ?{canonical form}' % ins.op_str)
    roles = []
    for f in masked:
        local = start is not None and end is not None and start <= f.value < end
        roles.append('%d:%s' % (f.position, 'LOCAL' if local else 'ADDR'))
    return ins.mnemonic, '%s {%s}' % (canonical.op_str, ','.join(roles))


_MD = None


def _md():
    global _MD
    if _MD is None:
        _MD = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    return _MD


def initialized(image, address, width, writable=True):
    """(section, None) when [address, address+width) is initialized file data
    inside one section (reloc_index.read status OK), else (None, reason).
    writable=False also rejects a writable section. Relocations are the
    caller's business."""
    span = reloc_index.read(image, address, width)
    if span.status != reloc_index.OK:
        return None, REASONS[span.status] if span.status != reloc_index.BAD_LENGTH else (
            'non-positive width' if width <= 0 else 'span wraps')
    if not writable and span.section.Characteristics & 0x80000000:
        return None, 'writable section'
    return span.section, None


REASONS = {
    reloc_index.UNMAPPED: 'unmapped',
    reloc_index.CROSS_SECTION: 'crosses the section end',
    reloc_index.SHORT_RAW: 'straddles the end of raw data',
    reloc_index.ZERO_FILL: 'zero fill past raw data',
}


def checked_read(image, address, width, writable=True):
    """(bytes, None) for exactly `width` initialized, relocation-free bytes,
    else (None, reason).

    reloc_index.read must report OK: a positive width, no wrap, wholly inside
    one section's virtual size and raw data, so neither a zero-filled tail
    nor a slice across sections is read. No relocation record may intersect
    the span, including one that starts before it. Unknown relocation
    coverage is no proof of absence. writable=False also rejects a writable
    section.
    """
    section, reason = initialized(image, address, width, writable)
    if reason:
        return None, reason
    span = reloc_index.read(image, address, width)
    if span.relocations is None:
        return None, 'relocation coverage unknown'
    if span.relocations:
        return None, 'relocation intersects the span'
    return span.data, None


IMAGE_SCN_MEM_EXECUTE = 0x20000000


def import_cells(image):
    """The image's import address cells (IAT entries), from its import directory."""
    cached = getattr(image, '_checker_import_cells', None)
    if cached is None:
        import match
        match.parse_imports_once(image)
        cached = frozenset(imp.address for entry in getattr(image.pe, 'DIRECTORY_ENTRY_IMPORT', None) or ()
                           for imp in entry.imports)
        try:
            image._checker_import_cells = cached
        except AttributeError:
            pass
    return cached


def unpatched(image, address, size):
    """Whether [address, address+size) is initialized file data that the
    loader provably leaves alone: status OK under a complete index with no
    record touching it."""
    span = reloc_index.read(image, address, size)
    return span.status == reloc_index.OK and span.relocations == []


def thunk_cell(image, address):
    """The import cell of the thunk JMP dword [cell] at address, or None.

    The one test of an import thunk for every checker: six initialized bytes
    in an executable section, FF 25 with a lone HIGHLOW exactly on the cell
    operand, and the cell one of the image's import address cells. A JMP
    through any other cell (a private pointer, a data word) is local code
    or another routine, never an import.
    """
    span = reloc_index.read(image, address, 6)
    if (span.status != reloc_index.OK or not span.section.Characteristics & IMAGE_SCN_MEM_EXECUTE
            or span.data[:2] != b'\xff\x25'):
        return None
    kind, cell = word(image, address + 2)
    if kind != 'address' or cell not in import_cells(image):
        return None
    return cell


def word(image, address, size=4):
    """(kind, value) of a data word: 'address' with a HIGHLOW at exactly it,
    'literal' without one, both only in a complete index, else 'unverified'.

    The word is read through reloc_index.read: it must be initialized file
    data inside one section (status OK); a short or zero-filled word, one
    across sections or one in no section is unverified. A word that a
    relocation only partly covers, or one of another type, is unverified.
    """
    data = image.bytes_at(address, size)[:size]
    value = int.from_bytes(data, 'little') if len(data) == size else None
    span = reloc_index.read(image, address, size)
    if span.status != reloc_index.OK or span.relocations is None:
        # Missing bytes or unknown coverage settle nothing, even a record exactly here.
        return 'unverified', value
    value = int.from_bytes(span.data, 'little')
    if not span.relocations:
        return 'literal', value
    if size == 4 and len(span.relocations) == 1:
        (r,) = span.relocations
        if r.va == address and r.type == HIGHLOW and r.size == 4:
            return 'address', value
    return 'unverified', value
