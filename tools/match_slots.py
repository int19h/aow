"""Continuations through frame slots: JMP dword ptr [EBP-n] (#31).

Some assembler routines keep local code labels in their stack frame and
jump through them: LEA r32, [label] then MOV [EBP-n], r32, and later
JMP dword ptr [EBP-n]. resolve() follows such jumps with a finite,
path-sensitive abstract interpretation from the entry, and only where
every state that reaches the jump holds one valid label in that slot. It
never infers a next PC and never accepts two unknowns as equal.

State: the eight registers (a local label, the destination cursor, the
saved stack pointer or unknown), the EBP frame (before, live, torn down),
ESP as an offset from EBP or unknown, and the aligned four-byte local
slots. A label comes only from LEA r32, [disp32] with no base or index,
a HIGHLOW exactly on the displacement and a target inside the function.
Any write that can reach a slot kills it: partial, ESP-relative with an
unknown ESP, string and other implicit stores, calls and stores through a
register that is not the destination cursor.

Only the instructions in MODELLED are stepped; any other instruction loses
the frame, because its implicit memory and stack effects are not known.
The decoder's access flags are not trusted: match_fields.access decides,
by operand position, which memory operands are written and how far each
reaches; a write whose reach is not proved (BTS/BTR/BTC with a register
bit offset, a repeated string store) kills every slot. PUSH and POP move ESP by
their real operand width, and only a 32-bit push of a general register,
an immediate or a dword in memory, or a 32-bit pop into a general register
other than ESP, is modelled; 16-bit pushes and pops, segment registers,
POP ESP and POP to memory lose the frame. Stack arithmetic and frame
displacements must be literal fields, and so must the displacement of a
destination-cursor LEA.

Destination stores. Ten Gfxepack assembler routines copy rows into a
caller's buffer through EDI while their labels sit in the frame. For them
alone (CONTRACTS, keyed by address and bytes, inside the shipped Gfxepack.dpl
named by CONTRACT_MODULE: file name and file SHA-256) the checker
assumes the documented precondition that a valid store into the
destination buffer cannot touch the routine's private frame. EDI is the
destination cursor only when it is loaded from the declared destination
argument and then moved by saved cursor loads and stores, INC, LEA
[EDI+constant] or ADD EDI with the declared row stride; only MOV of a
byte, word or dword to [EDI+constant] is such a store. Any other EDI store
kills every slot. No other routine gets a non-alias assumption.
"""
import hashlib
import os

import capstone

import match_fields

X = capstone.x86_const
STATE_LIMIT = 20000
ESP_LIMIT = 4096
REGS = (X.X86_REG_EAX, X.X86_REG_ECX, X.X86_REG_EDX, X.X86_REG_EBX,
        X.X86_REG_ESP, X.X86_REG_EBP, X.X86_REG_ESI, X.X86_REG_EDI)
FAMILY = {}
for _full, _parts in ((X.X86_REG_EAX, (X.X86_REG_AX, X.X86_REG_AL, X.X86_REG_AH)),
                      (X.X86_REG_ECX, (X.X86_REG_CX, X.X86_REG_CL, X.X86_REG_CH)),
                      (X.X86_REG_EDX, (X.X86_REG_DX, X.X86_REG_DL, X.X86_REG_DH)),
                      (X.X86_REG_EBX, (X.X86_REG_BX, X.X86_REG_BL, X.X86_REG_BH)),
                      (X.X86_REG_ESP, (X.X86_REG_SP,)), (X.X86_REG_EBP, (X.X86_REG_BP,)),
                      (X.X86_REG_ESI, (X.X86_REG_SI,)), (X.X86_REG_EDI, (X.X86_REG_DI,))):
    FAMILY[_full] = _full
    for _part in _parts:
        FAMILY[_part] = _full
INDEX = {reg: k for k, reg in enumerate(REGS)}
EDI = INDEX[X.X86_REG_EDI]

# The ten Gfxepack assembler routines whose destination stores may not touch
# the frame (doc/match.md). Keyed by the original VA and the SHA-256 of its
# bytes up to its bound, so no other routine and no edited copy qualifies.
# Values: routine, destination argument and row stride, as EBP displacements.
CONTRACTS = {
    (0x55003558, 'dd9c6eeb4a6d500712236b4a31e1d535faaaff4be772f07fc2f54846276bd5c7'): ('RegisterBltRect', 0x18, 0x10),
    (0x55004340, 'a73d8f5ecd06db1615755f2084c72e812ae42f87a865944cd6a594bc8f69a46d'): ('BltTransparent555', 0x18, -0x18),
    (0x55004220, '38e1c1adcff9ca549474e6f7d0457d983e4e9ba662782ca63dd4cb4e70e31708'): ('BltTransparent565', 0x18, -0x18),
    (0x550076a8, '0a82f53d3d15cda290f9bd76da87b48f6255be610589c0f81c90ae6e04cdee80'): ('RemapSurface16to08', 0x1c, -0x18),
    (0x55007594, '8d65ef4648545f5009d8b495b47a57df43b206b2c677de6a0c26781928ad86e7'): ('RemapSurface16to16', 0x1c, -0x1c),
    (0x55007798, 'ab759bcd062f8ea77db43c2f4374839761663f51ecb2963b23d7dc525e68572c'): ('RemapSurface16to32', 0x1c, -0x18),
    (0x55007888, 'f2060ff3cd89f0f99f0ee00ba24be07cd3dd47f315196dd0b15f8159b34e127c'): ('RemapSurface555to32', 0x18, -0x18),
    (0x55007b38, '2997c03235b70e98fad5a9fdf06726feaa45e06681fa1854bc265603f86ea182'): ('RemapSurface555to565', 0x18, -0x18),
    (0x550079e0, '96b92d9cc17e206bbcdbd6a4750aeb2cc0895348e93c926191246d38095756c9'): ('RemapSurface565to32', 0x18, -0x18),
    (0x55007c50, '8832b263d286d0c83622275a3704672e5d865258ec05e3b44d80414a62bee11f'): ('RemapSurface565to555', 0x18, -0x18),
}


# The module the contracts belong to: the shipped Gfxepack.dpl, by file name
# and the SHA-256 of the whole file. A byte-identical routine at the same VA
# of any other image gets no contract.
CONTRACT_MODULE = ('gfxepack.dpl', 'ed42364f8a8c93666a688d758d71157a123888a160483eafadb17c432a1fa83d')
_module_digests = {}


def module_identity(image):
    """(file name, SHA-256 of the file) of the image's module, or None."""
    path = getattr(image, 'path', None)
    if not path:
        return None
    if path not in _module_digests:
        try:
            with open(path, 'rb') as f:
                _module_digests[path] = hashlib.sha256(f.read()).hexdigest()
        except OSError:
            _module_digests[path] = None
    digest = _module_digests[path]
    return None if digest is None else (os.path.basename(path).casefold(), digest)


def contract(image, start, end):
    """(destination argument, stride) of a bound original routine, else None."""
    if module_identity(image) != CONTRACT_MODULE:
        return None
    digest = hashlib.sha256(bytes(image.bytes_at(start, end - start))).hexdigest()
    entry = CONTRACTS.get((start, digest))
    return None if entry is None else entry[1:]


def is_slot_jump(ins):
    """JMP dword ptr [EBP-n]: FF /4, flat 32-bit, no index or segment."""
    if ins.mnemonic != 'jmp' or len(ins.operands) != 1 or ins.operands[0].type != X.X86_OP_MEM:
        return False
    mem = ins.operands[0].mem
    return (mem.base == X.X86_REG_EBP and not mem.index and not mem.segment and mem.disp < 0
            and ins.addr_size == 4 and ins.operands[0].size == 4 and 0x66 not in ins.prefix
            and ins.bytes[0] == 0xff)


class State(tuple):
    """(regs, frame, esp, alloc, slots, dirty): hashable, compared exactly.

    frame is 'entry', 'pushed', 'live', 'torn' or 'lost'. esp is ESP - EBP
    or None. alloc is the fixed local allocation once known. slots maps
    aligned EBP displacements to values: ('L', target) a local label, ('D',)
    the destination cursor, ('S', offset) a saved ESP. dirty records a
    possible write to the destination argument.
    """
    __slots__ = ()

    def __new__(cls, regs, frame, esp=None, alloc=None, slots=(), dirty=False):
        return tuple.__new__(cls, (regs, frame, esp, alloc, slots, dirty))

    regs = property(lambda self: self[0])
    frame = property(lambda self: self[1])
    esp = property(lambda self: self[2])
    alloc = property(lambda self: self[3])
    slots = property(lambda self: self[4])
    dirty = property(lambda self: self[5])


NONE = (None,) * 8
ENTRY = State(NONE, 'entry')
LOST = State(NONE, 'lost')
ESP, EBP = INDEX[X.X86_REG_ESP], INDEX[X.X86_REG_EBP]
# Instructions whose ESP effect is modelled; any other ESP writer loses the frame.
ESP_WRITERS = ('push', 'pop', 'mov', 'add', 'sub', 'inc', 'dec')
# Instructions with no memory or stack effect beyond their explicit operands
# (PUSH, POP and LEAVE are modelled below). Anything else loses the frame.
MODELLED = {
    'mov', 'movzx', 'movsx', 'lea', 'add', 'adc', 'sub', 'sbb', 'and', 'or', 'xor', 'not', 'neg',
    'inc', 'dec', 'cmp', 'test', 'shl', 'sal', 'shr', 'sar', 'rol', 'ror', 'rcl', 'rcr', 'shld', 'shrd',
    'imul', 'mul', 'div', 'idiv', 'cdq', 'cwde', 'cbw', 'cwd', 'xchg', 'bswap', 'bt', 'bts', 'btr', 'btc',
    'bsf', 'bsr', 'nop', 'clc', 'stc', 'cmc', 'cld', 'std', 'lahf', 'sahf', 'jmp', 'jecxz', 'jcxz',
    'push', 'pop', 'leave'}
# Implicit register writes, in addition to the decoder's.
IMPLICIT = {'mul': ('eax', 'edx'), 'div': ('eax', 'edx'), 'idiv': ('eax', 'edx'), 'cdq': ('edx',),
            'cwd': ('edx',), 'cwde': ('eax',), 'cbw': ('eax',), 'lahf': ('eax',)}
_NAMES = {'eax': X.X86_REG_EAX, 'edx': X.X86_REG_EDX}


def modelled(mnemonic):
    return mnemonic in MODELLED or mnemonic.startswith(('set', 'cmov', 'j'))


def written_memory(ins):
    """[(operand, width)] of the memory operands ins may write, by the shared
    classifier (match_fields.access); width is None when the reach is not
    proved (a register-selected bit string, a repeated string store)."""
    return [(ins.operands[k], a.width) for k, a in match_fields.memory_operands(ins) if a.mode == 'write']


def stack_width(ins, full):
    """Bytes a PUSH or POP moves ESP by, when it is modelled exactly; else None."""
    ops = ins.operands
    if len(ops) != 1 or 0x66 in ins.prefix or ins.addr_size != 4:
        return None
    op = ops[0]
    if ins.mnemonic == 'push':
        if op.type == X.X86_OP_IMM or (op.type == X.X86_OP_MEM and op.size == 4) or full(op):
            return 4
        return None
    if full(op) and FAMILY.get(op.reg) != X.X86_REG_ESP:
        return 4
    return None


def signed(value):
    value &= 0xffffffff
    return value - (1 << 32) if value & 0x80000000 else value


class Machine:
    def __init__(self, image, start, end, rules):
        self.image, self.start, self.end, self.rules = image, start, end, rules
        self.stores = set()     # destination stores admitted under the contract

    def label(self, ins):
        """The local label an LEA r32, [disp32] produces, or None."""
        if ins.mnemonic != 'lea' or len(ins.operands) != 2 or ins.operands[0].size != 4:
            return None
        mem = ins.operands[1].mem
        if mem.base or mem.index or mem.segment or ins.addr_size != 4:
            return None
        found = match_fields.fields(ins, self.image)
        if not any(f.role == 'mem' and f.kind == 'address' for f in found):
            return None
        target = mem.disp & 0xffffffff
        return ('L', target) if self.start <= target < self.end else None

    def step(self, state, ins):
        """The state after ins."""
        frame = state.frame
        m, ops = ins.mnemonic, ins.operands

        def reg(op):
            return INDEX.get(FAMILY.get(op.reg)) if op.type == X.X86_OP_REG else None

        def full(op):
            return op.type == X.X86_OP_REG and op.size == 4 and reg(op) is not None

        if frame == 'entry':
            if m == 'push' and len(ops) == 1 and full(ops[0]) and reg(ops[0]) == EBP:
                return State(NONE, 'pushed')
            return LOST
        if frame == 'pushed':
            if (m == 'mov' and len(ops) == 2 and full(ops[0]) and reg(ops[0]) == EBP
                    and full(ops[1]) and reg(ops[1]) == ESP):
                return State(NONE, 'live', 0, None)
            return LOST
        if frame != 'live':
            return State(NONE, frame)

        regs, esp, alloc = list(state.regs), state.esp, state.alloc
        slots, dirty = dict(state.slots), state.dirty
        if ins.addr_size != 4 or any(op.type == X.X86_OP_MEM and op.mem.segment for op in ops):
            return LOST     # Segment and address-size overrides are not modelled.
        if m == 'leave':
            return State(NONE, 'torn')
        if not modelled(m) or any(p in ins.prefix for p in (0xf0, 0xf2, 0xf3)):
            return LOST     # Calls, string operations, ENTER, PUSHAD and anything unlisted.
        if m in ('push', 'pop') and stack_width(ins, full) is None:
            return LOST     # A 16-bit, segment, ESP or memory pop/push: ESP moves otherwise.
        reads, writes = ins.regs_access()
        writes = list(writes) + [_NAMES[r] for r in IMPLICIT.get(m, ())]
        written = {INDEX.get(FAMILY.get(r)) for r in writes} - {None}
        for f in match_fields.fields(ins, self.image):
            if f.kind == 'unverified':
                return LOST
            if f.kind == 'address' and (
                    (f.role == 'mem' and (ops[f.position].mem.base or ops[f.position].mem.index))
                    or (f.role == 'imm' and ESP in written and m != 'push')):
                # A rebased frame displacement, stack adjustment or cursor
                # advance (LEA EDI, [EDI+disp32] must move by a literal).
                return LOST
        if ESP in written and m not in ESP_WRITERS:
            return LOST
        if EBP in written and m != 'pop':
            return State(NONE, 'torn')
        if alloc is None and not (m in ('sub', 'add') and full(ops[0]) and reg(ops[0]) == ESP
                                  and ops[1].type == X.X86_OP_IMM) and not (
                m == 'push' and ops[0].type != X.X86_OP_MEM):
            alloc = -esp if esp is not None else 0

        def kill_all():
            nonlocal dirty
            slots.clear()
            dirty = True

        def write_region(lo, hi):
            nonlocal dirty
            for off in [o for o in slots if o < hi and lo < o + 4]:
                del slots[off]
            if self.rules is not None and lo < self.rules[0] + 4 and self.rules[0] < hi:
                dirty = True

        def mem_value(mem):
            """The value of an aligned EBP slot read, if tracked."""
            if FAMILY.get(mem.base) == X.X86_REG_EBP and mem.base == X.X86_REG_EBP and not mem.index:
                return slots.get(mem.disp)
            return None

        destination = reg(ops[0]) if ops and full(ops[0]) else None
        result = None
        if m == 'lea' and destination is not None:
            result = self.label(ins)
            mem = ops[1].mem
            if (result is None and destination == EDI and regs[EDI] == ('D',)
                    and mem.base == X.X86_REG_EDI and not mem.index):
                result = ('D',)
        elif m == 'mov' and destination is not None and len(ops) == 2:
            src = ops[1]
            if full(src):
                index = reg(src)
                result = (None if esp is None else ('S', esp)) if index == ESP else regs[index]
            elif src.type == X.X86_OP_MEM and src.mem.base == X.X86_REG_EBP and not src.mem.index:
                disp = src.mem.disp
                if self.rules is not None and disp == self.rules[0] and destination == EDI and not dirty:
                    result = ('D',)
                else:
                    result = slots.get(disp)
                    if result == ('D',) and destination != EDI:
                        result = None
        elif m == 'inc' and destination == EDI and regs[EDI] == ('D',):
            result = ('D',)
        elif (m == 'add' and destination == EDI and regs[EDI] == ('D',) and self.rules is not None
              and ops[1].type == X.X86_OP_MEM and ops[1].mem.base == X.X86_REG_EBP
              and not ops[1].mem.index and ops[1].mem.disp == self.rules[1] and ops[1].size == 4):
            result = ('D',)

        # The stack pointer.
        if m == 'push':
            width = stack_width(ins, full)
            if esp is None:
                kill_all()
            else:
                esp -= width
                write_region(esp, esp + width)
        elif m == 'pop':
            if destination == EBP:
                return State(NONE, 'torn')
            if esp is None:
                kill_all()
            else:
                esp += stack_width(ins, full)
        elif ESP in written:
            if m == 'mov' and destination == ESP:
                src = ops[1]
                value = (('S', 0) if full(src) and reg(src) == EBP else
                         mem_value(src.mem) if src.type == X.X86_OP_MEM else None)
                esp = value[1] if value is not None and value[0] == 'S' else None
            elif m in ('add', 'sub') and destination == ESP and ops[1].type == X.X86_OP_IMM and esp is not None:
                esp += signed(ops[1].imm) * (1 if m == 'add' else -1)
            else:
                esp = None
        if esp is not None and not -ESP_LIMIT <= esp <= 0:
            esp = None
        if esp is not None:
            # Below the stack pointer nothing is kept.
            for off in [o for o in slots if o < esp]:
                del slots[off]

        # Explicit memory writes, by the shared access classifier.
        for op, width in written_memory(ins):
            mem, base = op.mem, FAMILY.get(op.mem.base)
            if width is None:
                kill_all()      # A write whose reach is not proved can hit any slot.
                continue
            if base == X.X86_REG_EBP and mem.base == X.X86_REG_EBP and not mem.index:
                lo, hi = mem.disp, mem.disp + width
                write_region(lo, hi)
                if (m == 'mov' and op is ops[0] and op.size == 4 and full(ops[1]) and lo % 4 == 0
                        and alloc is not None and -alloc <= lo and hi <= 0
                        and esp is not None and esp <= lo):
                    index = reg(ops[1])
                    value = ('S', esp) if index == ESP else regs[index]
                    if value is not None:
                        slots[lo] = value
            elif base == X.X86_REG_ESP and mem.base == X.X86_REG_ESP and not mem.index and esp is not None:
                write_region(esp + mem.disp, esp + mem.disp + width)
            elif (base == X.X86_REG_EDI and mem.base == X.X86_REG_EDI and not mem.index
                  and regs[EDI] == ('D',) and m == 'mov' and op is ops[0] and op.size in (1, 2, 4)
                  and len(ops) == 2 and ops[1].type == X.X86_OP_REG):
                self.stores.add(ins.address)   # The destination-buffer contract.
            else:
                kill_all()

        for index in written:
            regs[index] = None
        if destination is not None and destination in written and destination != ESP:
            regs[destination] = result
        return State(tuple(regs), 'live', esp, alloc, tuple(sorted(slots.items())), dirty)


def resolve(image, start, end, decoded, successors, roots=(), rules=None):
    """Follow slot jumps from the entry with one abstract state per path.

    decoded maps every reached pc to its instruction; successors maps a pc
    that is not a slot jump to its closure edges. Returns (targets, failed,
    stores): targets maps each slot jump that every reaching state resolves
    to the union of its labels; failed maps the others to a reason; stores
    lists the destination stores admitted under the routine's contract.
    """
    machine = Machine(image, start, end, rules)
    seen = set()
    todo = [(start, ENTRY)] + [(pc, LOST) for pc in roots]
    targets, failed = {}, {}
    while todo:
        pc, state = todo.pop()
        if (pc, state) in seen:
            continue
        seen.add((pc, state))
        if len(seen) > STATE_LIMIT:
            jumps = [p for p, ins in decoded.items() if is_slot_jump(ins)]
            return {}, {p: 'state limit' for p in jumps}, set()
        ins = decoded.get(pc)
        if ins is None:
            continue
        if is_slot_jump(ins):
            disp = ins.operands[0].mem.disp
            value = dict(state.slots).get(disp) if state.frame == 'live' else None
            if value is None or value[0] != 'L':
                failed.setdefault(pc, 'slot %d holds no local label on some path' % disp)
                continue
            targets.setdefault(pc, set()).add(value[1])
            todo.append((value[1], state))
            continue
        after = machine.step(state, ins)
        for target in successors.get(pc, ()):
            todo.append((target, after))
    resolved = {pc: sorted(t) for pc, t in targets.items() if pc not in failed}
    return resolved, failed, machine.stores
