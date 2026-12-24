"""Shared conservative MATCH control-flow/table checks; external identities are separate."""
import bisect
import collections
import re
import struct
import capstone
import match_fields
import reloc_index
from match_data import case_table, table_stream, compare_constants
import match_slots


def u32(image, address):
    data = image.bytes_at(address, 4)
    return struct.unpack('<I', data)[0] if len(data) == 4 else None


def original_extent(signatures, va, size):
    """The pre-closure decode window; kept for callers outside the checkers."""
    starts = sorted({address for address, _ in signatures.values()})
    pos = bisect.bisect_right(starts, va)
    limit = starts[pos] if pos < len(starts) else va + size + 128
    return max(0, min(limit-va, size+128))

def decode(md, img, va, size, on_exception, normalize):
    """match.disasm_skipping_tables, retaining raw instructions for operands."""
    out = []
    code = img.bytes_at(va, size)
    pos = 0
    instructions = []
    while pos < size:
        insns = list(md.disasm(code[pos:], va + pos))
        if not insns:
            break
        for ins in insns:
            out.append((normalize(ins, img), ins))
            instructions.append(ins)
            pos = ins.address - va + ins.size
            table = case_table(img, va, size, instructions, code)
            if table is not None:
                out.extend(table_stream(table))
                if table['end'] > va + pos:
                    pos = table['end'] - va
                    break
            if ins.mnemonic == 'jmp' and on_exception is not None:
                try:
                    target = int(ins.op_str, 16)
                except ValueError:
                    target = None
                if target == on_exception:
                    n = descriptor_count(img, va + pos, va + len(code))
                    if n is not None:
                        entries = []
                        unverified = False
                        for j in range(n):
                            cls, handler = struct.unpack_from('<II', code, pos + 4 + 8*j)
                            label, ok = handler_entry(img, va + pos + 4 + 8*j, cls, handler)
                            entries.append('%s:%x' % (label, handler-va))
                            unverified |= not ok
                        text = ' '.join(entries)
                        out.append((('.handlers', match_fields.Unverified(text) if unverified else text), None))
                        pos += 4 + 8 * n
                        if pos >= size:
                            return out
                        break
                    out.append((('.handlers', 'INCOMPLETE'), None))
                    return out
        else:
            break
    return out


X = capstone.x86_const


def descriptor_count(image, address, limit):
    """The entry count of an on-exception descriptor at address, or None.

    The count must be a literal word (no relocation, complete coverage),
    0 < n < 16, and the n entries must end by limit.
    """
    kind, n = match_fields.word(image, address)
    if kind != 'literal' or not 0 < n < 16 or address + 4 + 8 * n > limit:
        return None
    return n


def handler_entry(image, entry, cls, handler):
    """(class label, verified) of one on-exception descriptor entry.

    The class word is an address with a base relocation (ADDR), or the
    literal null sentinel of an 'else' handler. The handler word must be a
    relocated code address. Anything else is not verified.
    """
    kind, _ = match_fields.word(image, entry)
    target_kind, _ = match_fields.word(image, entry + 4)
    if kind == 'address':
        label = 'ADDR'
    elif kind == 'literal' and cls == 0:
        label = hex(cls)
    else:
        return '?' + hex(cls), False
    return label, target_kind == 'address'


def relocated_operand(norm, position):
    """Whether the normalized row masks operand `position` as a relocated field."""
    text = norm[1] if norm else ''
    if not isinstance(text, str) or not text.endswith('}') or '{' not in text:
        return False
    roles = text[text.rindex('{') + 1:-1].split(',')
    return any(role.split(':')[0] == str(position) and role.split(':', 1)[1] in ('ADDR', 'LOCAL')
               for role in roles if ':' in role)


def issue(kind, **fields):
    return dict(classification=kind, **fields)


def handler_pointer(stream, k, pcs, handlers):
    """Recognize descriptor/normal-finally PUSHes; literal pools are not code roots."""
    ins = stream[k][1]
    if ins is None or ins.mnemonic != 'push' or not ins.operands:
        return False
    op = ins.operands[0]
    if op.type != X.X86_OP_IMM or not relocated_operand(stream[k][0], 0):
        # A literal is not a code pointer, whatever its value.
        return False
    target = stream[pcs[op.imm]][1] if op.imm in pcs else None
    if (target is not None and target.mnemonic == 'jmp' and target.operands
            and target.operands[0].type == X.X86_OP_IMM
            and target.operands[0].imm in (handlers or {})):
        return True
    following = [i for _, i in stream[k+1:k+3]]
    if len(following) == 2 and all(i is not None for i in following) and following[0].mnemonic == 'push' and following[1].mnemonic == 'mov' and 'fs:' in following[1].op_str:
        return True
    previous = stream[k - 1][1] if k else None
    return bool(previous is not None and previous.mnemonic == 'mov' and len(previous.operands) == 2
                and previous.operands[0].type == X.X86_OP_MEM
                and previous.reg_name(previous.operands[0].mem.segment) == 'fs'
                and previous.operands[1].type == X.X86_OP_REG
                and previous.reg_name(previous.operands[1].reg) != 'esp')


def foreign(target, start, handlers, image):
    """A helper or an import thunk inside the bound is still not local code."""
    return target != start and (target in (handlers or {}) or (image is not None and is_thunk(image, target)))


def graph(stream, start, size, image=None, handlers=None):
    """Reachability, including case tables and referenced local handler roots.

    Calls to other functions fall through; external jumps are terminal. No
    identity claim is made for them. PUSHed local code pointers are roots so
    finally continuations cannot disappear behind an intermediate RET.
    """
    pcs = {ins.address: k for k, (_, ins) in enumerate(stream) if ins is not None}
    tables = {}
    for k, (norm, ins) in enumerate(stream):
        if norm[0] in ('.table', '.slots') and k and stream[k - 1][1] is not None:
            tables[stream[k - 1][1].address] = [start + int(v, 16) for v in norm[1].split()]
    todo, seen, edges, problems, code_pushes = [start], set(), {}, [], set()
    while todo:
        pc = todo.pop()
        if pc in seen:
            continue
        if pc not in pcs:
            problems.append(issue('coverage_gap', pc=hex(pc), offset=pc - start,
                                  reason='outside_extent' if not start <= pc < start + size else 'decode_gap'))
            continue
        k = pcs[pc]
        _, ins = stream[k]
        seen.add(pc)
        op = ins.operands[0] if ins.operands else None
        mnemonic = ins.mnemonic
        outgoing = []
        if mnemonic.startswith('ret'):
            pass
        elif mnemonic == 'jmp' or mnemonic.startswith('j') or mnemonic.startswith('loop'):
            if op is not None and op.type == X.X86_OP_IMM:
                target = op.imm
                if start <= target < start + size and not foreign(target, start, handlers, image):
                    outgoing.append(target)
                elif handlers and target in handlers and image is not None:
                    kind = handlers[target]
                    if kind == '@HandleOnException':
                        table = ins.address + ins.size
                        n = descriptor_count(image, table, start + size)
                        if n is None:
                            problems.append(issue('incomplete_exception_table', pc=hex(pc)))
                        else:
                            for j in range(n):
                                entry = table + 4 + 8 * j
                                if not handler_entry(image, entry, u32(image, entry), u32(image, entry + 4))[1]:
                                    problems.append(issue('unverified_exception_entry', pc=hex(pc), handler=j))
                            outgoing += [u32(image, table + 8 + 8 * j) for j in range(n)]
                    else:
                        outgoing.append(ins.address + ins.size)
            elif pc in tables:
                outgoing += tables[pc]
            else:
                problems.append(issue('unresolved_indirect_jump', pc=hex(pc)))
            if mnemonic != 'jmp':
                outgoing.append(ins.address + ins.size)
        else:
            outgoing.append(ins.address + ins.size)
        # Exception descriptors, normal finally continuations and nested callbacks.
        if handler_pointer(stream, k, pcs, handlers):
            code_pushes.add(k)
            todo.append(op.imm)
        if (mnemonic == 'call' and op is not None and op.type == X.X86_OP_IMM and start <= op.imm < start + size
                and not foreign(op.imm, start, handlers, image)):
            todo.append(op.imm)
        edges[k] = outgoing
        todo.extend(outgoing)
    return seen, edges, problems, pcs, code_pushes


def exception_tables(stream, start, size, image, handlers):
    """Class addresses are masked: their identities remain address-layer obligations."""
    tables, problems = {}, []
    pcs = {ins.address for _, ins in stream if ins is not None}
    if image is None:
        return tables, problems
    for k, (_, ins) in enumerate(stream):
        if (ins is None or ins.mnemonic != 'jmp' or not ins.operands
                or ins.operands[0].type != X.X86_OP_IMM
                or (handlers or {}).get(ins.operands[0].imm) != '@HandleOnException'):
            continue
        table = ins.address + ins.size
        n = descriptor_count(image, table, start + size)
        if n is None:
            problems.append(issue('incomplete_exception_table', index=k))
            continue
        entries = []
        for j in range(n):
            cls, target = (u32(image, table + 4 + 8*j),
                           u32(image, table + 8 + 8*j))
            label, verified = handler_entry(image, table + 4 + 8*j, cls, target)
            entries.append((label, target - start))
            if not verified:
                problems.append(issue('unverified_exception_entry', index=k, handler=j))
            if target not in pcs or not start <= target < start + size:
                problems.append(issue('invalid_target_boundary', index=k, handler=j, offset=target-start))
        tables[k] = entries
    return tables, problems


def compare_cfg(a, b, ova, nva, osize, nsize, old=None, new=None, handlers=(None, None), reached_out=None):
    """Strict relative-offset comparison with classifications for benign layout.

    The instruction-index mapping is only the old MATCH's positional mapping;
    changes outside its prefix must also agree on all reached instruction shapes.
    This fails closed on layout differences; it is not graph isomorphism.
    """
    at, ap = exception_tables(a, ova, osize, old, handlers[0])
    bt, bp = exception_tables(b, nva, nsize, new, handlers[1])
    ga = graph(a, ova, osize, old, handlers[0])
    gb = graph(b, nva, nsize, new, handlers[1])
    problems = [dict(side=side, **p) for side, g in enumerate((ga, gb)) for p in g[2]]
    problems += [dict(side=side, **p) for side, ps in enumerate((ap, bp)) for p in ps]
    jump_tables = [[norm for norm, _ in stream if norm[0] == '.table'] for stream in (a, b)]
    if jump_tables[0] != jump_tables[1]:
        problems.append(issue('changed_edge', original_tables=jump_tables[0], compiled_tables=jump_tables[1]))
    slot_rows = [[(k, norm) for k, (norm, _) in enumerate(stream) if norm[0] in ('.slots', '.store')]
                 for stream in (a, b)]
    if slot_rows[0] != slot_rows[1]:
        # Frame-slot successors and contract stores must correspond row for row.
        problems.append(issue('changed_edge', original_slots=slot_rows[0], compiled_slots=slot_rows[1]))
    literal_rows = [[(k, norm) for k, (norm, _) in enumerate(stream) if norm[0][1:] in DATA_KINDS]
                    for stream in (a, b)]
    if literal_rows[0] != literal_rows[1]:
        # Claimed constants and literals named by local pointers must agree byte for byte.
        problems.append(issue('changed_constant', original_data=literal_rows[0], compiled_data=literal_rows[1]))
    index_tables = [[norm for norm, _ in stream if norm[0] == '.index'] for stream in (a, b)]
    if index_tables[0] != index_tables[1]:
        problems.append(issue('changed_case_index', original=index_tables[0], compiled=index_tables[1]))
    for side, stream in enumerate((a, b)):
        for norm, _ in stream:
            if norm[0] == '.table_error':
                problems.append(issue('invalid_case_table', side=side, reason=norm[1]))
    if at != bt:
        problems.append(issue('changed_exception_table', original=at, compiled=bt,
                              class_identity='address-layer obligation'))
    reached = [{g[3][pc] for pc in g[0]} for g in (ga, gb)]
    if reached_out is not None:
        reached_out.extend(reached)
    if old is not None and new is not None:
        problems.extend(compare_constants(a, b, old, new, reached[0] & reached[1]))
    for k in sorted(reached[0] | reached[1]):
        if k not in reached[0] or k not in reached[1]:
            problems.append(issue('changed_reachability', index=k,
                                  original=k in reached[0], compiled=k in reached[1]))
            continue
        (an, ai), (bn, bi) = a[k], b[k]
        if an != bn:
            problems.append(issue('reachable_suffix_shape', index=k, original=an, compiled=bn))
        if ai is None or bi is None:
            continue
        if ai.mnemonic in ('call', 'jmp', 'ret') or (ai.mnemonic.startswith('j') or ai.mnemonic.startswith('loop')):
            if ai.addr_size != bi.addr_size or (0x66 in ai.prefix) != (0x66 in bi.prefix):
                problems.append(issue('control_operand_size', index=k))
        for j, (x, y) in enumerate(zip(ai.operands, bi.operands)):
            transfer = ai.mnemonic in ('call', 'jmp') or (ai.mnemonic.startswith('j') or ai.mnemonic.startswith('loop'))
            if (not transfer and k not in ga[4] and k not in gb[4]
                    and relocated_operand(an, j) and relocated_operand(bn, j)):
                # A relocated field into the function itself (code or its
                # data) must name the same relative place on both sides.
                xv = (x.imm if x.type == X.X86_OP_IMM else x.mem.disp) & 0xffffffff
                yv = (y.imm if y.type == X.X86_OP_IMM else y.mem.disp) & 0xffffffff
                ax, bx = ova <= xv < ova + osize, nva <= yv < nva + nsize
                if ax != bx:
                    problems.append(issue('changed_target_locality', index=k, operand=j,
                                          old_offset=xv - ova, new_offset=yv - nva))
                elif ax:
                    ta, tb = ga[3].get(xv), gb[3].get(yv)
                    if ta != tb or xv - ova != yv - nva:
                        problems.append(issue('changed_local_reference', index=k, operand=j,
                                              old_offset=xv - ova, new_offset=yv - nva,
                                              old_target_index=ta, new_target_index=tb))
                continue
            if not transfer and k not in ga[4] and k not in gb[4]:
                continue
            if x.type != X.X86_OP_IMM or y.type != X.X86_OP_IMM:
                continue
            ax = ova <= x.imm < ova + osize and not foreign(x.imm, ova, handlers[0], old)
            bx = nva <= y.imm < nva + nsize and not foreign(y.imm, nva, handlers[1], new)
            if not ax and not bx:
                continue  # External target identity is a separate address-layer obligation.
            ta, tb = ga[3].get(x.imm), gb[3].get(y.imm)
            if not ax or not bx:
                kind = 'changed_target_locality'
            elif ta is None or tb is None:
                kind = 'invalid_target_boundary'
            elif ta != tb:
                kind = 'changed_edge'
            elif x.imm - ova != y.imm - nva:
                kind = 'layout_only'
            else:
                continue
            problems.append(issue(kind, index=k, operand=j, old_offset=x.imm - ova,
                                  new_offset=y.imm - nva, old_target_index=ta, new_target_index=tb))
        ae, be = ga[1][k], gb[1][k]
        if len(ae) != len(be):
            problems.append(issue('changed_successor_count', index=k, original=len(ae), compiled=len(be)))
    # Bound verbose diagnostics while retaining distinct classes for every function.
    classes = sorted({p['classification'] for p in problems})
    return classes, problems[:40]


# ---------------------------------------------------------------------------
# Bounds and reachable closure (one analysis per side, shared by every checker)

CODE_CHARACTERISTICS = 0x00000020 | 0x20000000
BUDGET = 200000
ROUNDS = 32


def executable_end(image, va):
    """End of the initialized executable section holding va, or None.

    Initialized means present in the file: the declared raw data, cut
    short by a truncated file (reloc_index.file_end).
    """
    for s in getattr(getattr(image, 'pe', None), 'sections', None) or ():
        if not s.Characteristics & CODE_CHARACTERISTICS:
            continue
        lo = image.base + s.VirtualAddress
        raw = getattr(s, 'SizeOfRawData', None)
        end = lo + s.Misc_VirtualSize if raw is None else min(lo + s.Misc_VirtualSize,
                                                              reloc_index.file_end(image, s))
        if lo <= va < end:
            return end
    return None


ALIAS_KEY = re.compile(r'[0-9a-fA-F]{8}:\d+$')
_STARTS = {}


def original_starts(sigs, extra=()):
    """Sorted distinct starts of every signature and address:size entry."""
    key = (id(sigs), len(sigs), tuple(extra))
    cached = _STARTS.get(key)
    if cached is None or cached[0] is not sigs:
        starts = sorted({address for address, _ in sigs.values()} | set(extra))
        cached = _STARTS[key] = (sigs, starts)
    return cached[1]


def hint_at(sigs, va, size):
    """The declared size for va: a signature's over an alias's, and why not."""
    signature, alias = set(), set()
    for name, (address, declared) in sigs.items():
        if address == va:
            (alias if ALIAS_KEY.match(name) else signature).add(declared)
    sizes = signature or alias
    if len(sizes) > 1:
        return None, 'conflicting_extent_hints'
    hint = next(iter(sizes), size)
    if not hint or hint <= 0:
        return None, 'invalid_extent_hint'
    return hint, None


def bound(image, va, starts):
    """(hard end, problem): the next strictly greater start or section end."""
    end = executable_end(image, va)
    if end is None:
        return va, 'outside_code_section'
    pos = bisect.bisect_right(starts, va)
    if pos < len(starts) and starts[pos] < end:
        return starts[pos], None
    return end, None


Claim = collections.namedtuple('Claim', 'start end kind origin')
FieldRecord = collections.namedtuple('FieldRecord', 'va width role target relocated kind origin')


class Analysis:
    """One side's function: bound, reached rows and what is unknown.

    rows are (normalized, instruction) for every reached instruction in
    address order, each followed by the data rows it owns (case table,
    index bytes, exception descriptor). problems make the extent
    incomplete; they are never a MATCH.

    Nothing is discarded. claims lists every span the closure owns as
    Claim(start, end, kind, origin), kind 'instruction', 'table', 'index'
    or 'handler' and origin the instruction that owns it; an out-of-line
    table or index lies outside [start, end) and is listed too. unclaimed
    lists the (start, end) gaps inside the bound that nothing reached:
    padding or unreached data, neither compared nor counted as covered.
    fields lists every typed field as FieldRecord(va, width, role, target,
    relocated, kind, origin): instruction fields (match_fields.fields), table
    entries, index bytes and exception descriptor words.
    """

    def __init__(self, start, end):
        self.start, self.end = start, end
        self.rows, self.problems, self.tables = [], [], []
        self.reached = set()
        self.code_bytes = self.data_bytes = 0
        self.decoded, self.rules = {}, None
        self.claims, self.unclaimed, self.fields = [], [], []

    @property
    def size(self):
        return self.end - self.start


def is_thunk(image, address):
    """An import thunk by match_fields.thunk_cell: executable, a relocated
    cell operand, and the cell one of the image's import cells."""
    return match_fields.thunk_cell(image, address) is not None


def analyze(md, image, start, end, handlers=None, entries=None, hint_problems=(), rules=None):
    """Reachable closure of the function at start inside [start, end).

    A case dispatch is recognized provisionally and proved after closure:
    every instruction after its CMP must be entered only by fallthrough
    from the instruction before it. A dispatch that fails is retracted (its
    arms are no evidence) and the closure is recomputed; the failure stays.
    JMP dword [EBP-n] is followed only where match_slots proves a label on
    every path (rules: the routine's destination contract, or None); each
    proof can add code, so the closure is recomputed until nothing changes.
    """
    rejected, slots, stores, unresolvable = {}, {}, set(), set()
    budget = [BUDGET]   # decoded instructions, shared by every round
    for _ in range(ROUNDS):
        result, edges = _closure(md, image, start, end, handlers, entries, hint_problems, rejected,
                                 slots, stores, budget)
        if budget[0] < 0:
            return result
        result.rules = rules
        failed = {}
        for table in result.tables:
            if table['error'] or not table.get('proved'):
                continue
            sequence = table['sequence']
            for k in range(1, len(sequence)):
                if (sequence[k] == start or edges.get(sequence[k], []) != [(sequence[k - 1], 'fall')]):
                    failed[table['pc']] = 'unproved dispatch: an edge enters the guarded sequence at +%x' % (
                        sequence[k] - start)
                    break
        if set(failed) - set(rejected):
            rejected.update(failed)
            continue
        decoded = result.decoded
        if not any(match_slots.is_slot_jump(ins) for ins in decoded.values()):
            return result
        # Every entry that is not an edge of the code itself (a pushed root,
        # an exception handler, a helper's return) starts with nothing known.
        successors, roots = {}, []
        for target, sources in edges.items():
            for source, kind in sources:
                if kind in ('push', 'handler', 'return'):
                    roots.append(target)
                elif source is not None and not match_slots.is_slot_jump(decoded[source]):
                    successors.setdefault(source, []).append(target)
        found, failed, admitted = match_slots.resolve(image, start, end, decoded, successors, roots, rules)
        # A jump that failed once stays unresolved, even if the path that
        # broke it disappears with its continuation.
        unresolvable.update(failed)
        found = {pc: targets for pc, targets in found.items() if pc not in unresolvable}
        if found == slots and admitted == stores:
            return result
        slots, stores = found, admitted
    result.problems.append(issue('coverage_gap', pc=hex(start), offset=0, reason='budget'))
    return result


def _closure(md, image, start, end, handlers, entries, hint_problems, rejected, slots, stores, budget):
    """One closure; `rejected` maps dispatch PCs to the reason they failed,
    `slots` maps proved frame-slot jumps to their targets and `stores` lists
    the destination stores admitted under the routine's contract. `budget`
    is a one-element list of instructions left to decode, shared by every
    closure of one analysis; below zero the analysis stops.

    Every recognized root (a finally or descriptor PUSH) is an edge of its
    target, whether or not the target was already decoded, so the dispatch
    and slot proofs see it; each target is scheduled once, and a target
    that fails is reported once.

    Fallthrough, both conditional edges, loops, local calls and their
    continuation, case arms, exception descriptors and their handlers and
    finally pushes are followed from the entry. RET stops. A transfer out of
    [start, end) must reach a known entry, an import thunk or a helper. An
    unexplained outside branch, a fallthrough past end, a target inside an
    instruction or data, an instruction crossing end, a decode failure or an
    exhausted budget is a problem. Unreached bytes are ignored.
    """
    handlers = handlers or {}
    on_exception = next((p for p, n in handlers.items() if n == '@HandleOnException'), None)
    result = Analysis(start, end)
    problems = result.problems
    problems.extend(hint_problems)
    decoded = {}
    owner = {}      # byte -> (start of the instruction or data span, kind)
    attached = {}   # instruction pc -> data rows that follow its row
    todo = [start]
    edges = {start: [(None, 'entry')]}   # target -> [(source pc, kind)]

    claimed = set()
    descriptors = []    # (jump pc, descriptor address, count)

    def claim(lo, hi, kind, pc):
        """Own [lo, hi) for one origin. Storage shared by several origins
        must be the same span of the same kind; any other overlap, inside
        the bound or out of line, is a problem. Only pooled constants may
        overlap each other (a byte load of a dword constant's first byte):
        every one is a checked read-only direct load, compared as its own
        row, so each keeps its own span and origin."""
        for byte in range(lo, hi):
            previous = owner.get(byte)
            if previous is not None and previous != (lo, hi, kind) and not (kind == previous[2] == 'constant'):
                problems.append(issue('coverage_gap', pc=hex(pc), offset=byte - start, reason='overlap'))
                return False
        for byte in range(lo, hi):
            owner.setdefault(byte, (lo, hi, kind))
        if (lo, hi, kind, pc) not in claimed:
            claimed.add((lo, hi, kind, pc))
            result.claims.append(Claim(lo, hi, kind, pc))
        return True

    def known(target):
        """A helper, another known entry or an import thunk: never local code."""
        return target != start and (target in handlers or (entries is not None and target in entries)
                                    or is_thunk(image, target))

    def external(pc, target, reason='branch'):
        if not known(target):
            problems.append(issue('unexplained_external_target', pc=hex(pc), target=hex(target), reason=reason))

    def history(pc):
        out = []
        while pc is not None:
            ins = decoded.get(pc)
            if ins is None:
                break
            out.append(ins)
            pc = previous.get(pc)
        return out[::-1][-8:]

    previous = {}
    recognized, attempted = set(), set()
    while True:
        while todo:
            pc = todo.pop()
            if pc in decoded:
                continue
            if not start <= pc < end:
                problems.append(issue('coverage_gap', pc=hex(pc), offset=pc - start, reason='outside_extent'))
                continue
            if pc in owner:
                problems.append(issue('coverage_gap', pc=hex(pc), offset=pc - start,
                                      reason='data_target' if owner[pc][2] != 'instruction' else 'decode_gap'))
                continue
            budget[0] -= 1
            if budget[0] < 0:
                problems.append(issue('coverage_gap', pc=hex(pc), offset=pc - start, reason='budget'))
                todo.clear()
                break
            code = image.bytes_at(pc, min(16, end - pc))
            ins = next(md.disasm(code, pc), None)
            if ins is None:
                problems.append(issue('coverage_gap', pc=hex(pc), offset=pc - start,
                                      reason='truncated' if len(code) < 16 else 'decode_failure'))
                continue
            if not claim(pc, pc + ins.size, 'instruction', pc):
                continue
            decoded[pc] = ins
            following = pc + ins.size
            op = ins.operands[0] if ins.operands else None
            mnemonic = ins.mnemonic
            outgoing = []
            kinds = {}
            falls = not (mnemonic.startswith('ret') or mnemonic == 'jmp')
            if mnemonic == 'jmp' or mnemonic.startswith('j') or mnemonic.startswith('loop'):
                if op is not None and op.type == X.X86_OP_IMM:
                    target = op.imm & 0xffffffff
                    if start <= target < end and not known(target):
                        outgoing.append(target)
                    elif target in handlers and handlers[target] == '@HandleOnException':
                        n = descriptor_count(image, following, end)
                        if n is None:
                            problems.append(issue('incomplete_exception_table', pc=hex(pc)))
                        elif claim(following, following + 4 + 8 * n, 'handler', pc):
                            descriptors.append((pc, following, n))
                            entries_text = []
                            unverified = False
                            for j in range(n):
                                entry = following + 4 + 8 * j
                                cls, handler = u32(image, entry), u32(image, entry + 4)
                                label, ok = handler_entry(image, entry, cls, handler)
                                unverified |= not ok
                                if not ok:
                                    problems.append(issue('unverified_exception_entry', pc=hex(pc), handler=j))
                                entries_text.append('%s:%x' % (label, handler - start))
                                outgoing.append(handler)
                                kinds.setdefault(handler, 'handler')
                            text = ' '.join(entries_text)
                            attached[pc] = [(('.handlers', match_fields.Unverified(text) if unverified else text), None)]
                            result.data_bytes += 4 + 8 * n
                    elif target in handlers:
                        # @HandleFinally and friends return to the next instruction.
                        outgoing.append(following)
                        kinds[following] = 'return'
                    else:
                        external(pc, target)
                elif mnemonic == 'jmp' and pc in slots:
                    for target in slots[pc]:
                        outgoing.append(target)
                        kinds.setdefault(target, 'slot')
                    attached[pc] = [(('.slots', ' '.join('%x' % (t - start) for t in slots[pc])), None)]
                elif mnemonic == 'jmp':
                    table = case_table(image, start, end - start, history(pc))
                    if table is not None:
                        if pc in rejected and not table['error']:
                            table['error'] = rejected[pc]
                        attached[pc] = table_stream(table)
                        result.tables.append(table)
                        if not table['error']:
                            for e in table['entries']:
                                outgoing.append(start + e)
                                kinds.setdefault(start + e, 'arm')
                            spans = [(table['base'], table['base'] + 4 * len(table['entries']), 'table')]
                            if table['index_base'] is not None:
                                spans.append((table['index_base'], table['index_base'] + len(table['indices']),
                                              'index'))
                            for lo, hi, kind in spans:
                                if lo < end and start < hi:
                                    if lo < start or hi > end:
                                        problems.append(issue('coverage_gap', pc=hex(pc), offset=lo - start,
                                                              reason='table crosses the extent'))
                                    elif claim(lo, hi, kind, pc):
                                        result.data_bytes += hi - lo
                                else:
                                    # Checked out-of-line storage: owned, outside the bound,
                                    # under the same overlap rule.
                                    claim(lo, hi, kind, pc)
                    else:
                        problems.append(issue('unresolved_indirect_jump', pc=hex(pc)))
            elif mnemonic == 'call' and op is not None and op.type == X.X86_OP_IMM:
                target = op.imm & 0xffffffff
                if start <= target < end and not known(target):
                    outgoing.append(target)
                    kinds[target] = 'call'
                elif not start <= target < end:
                    # The call layer compares the callee by name or address
                    # only when it is a known entry, helper or thunk.
                    external(pc, target, 'call')
            if falls:
                if following >= end:
                    problems.append(issue('coverage_gap', pc=hex(pc), offset=following - start,
                                          reason='fallthrough past end'))
                else:
                    previous[following] = pc
                    if following in outgoing:
                        # A branch to the next instruction is a second edge.
                        edges.setdefault(following, []).append((pc, kinds.get(following, 'branch')))
                    outgoing.append(following)
                    kinds[following] = 'fall'
            for target in dict.fromkeys(outgoing):
                edges.setdefault(target, []).append((pc, kinds.get(target, 'branch')))
            result.code_bytes += ins.size
            # Depth first along the fallthrough keeps a dispatch's guard in its history.
            todo.extend(t for t in outgoing if t != following)
            if following in outgoing:
                todo.append(following)
        # Finally and descriptor pushes are roots; a nested routine's start too.
        rows = [(None, decoded[pc]) for pc in sorted(decoded)]
        pcs = {ins.address: k for k, (_, ins) in enumerate(rows)}
        pushed = []
        for k, (_, ins) in enumerate(rows):
            if ins.mnemonic == 'push' and ins.operands and ins.operands[0].type == X.X86_OP_IMM:
                target = ins.operands[0].imm & 0xffffffff
                fields = match_fields.fields(ins, image)
                relocated = any(f.kind == 'address' for f in fields)
                if (relocated and start <= target < end and (ins.address, target) not in recognized
                        and _pushes_handler(rows, k, handlers, image, md, end)):
                    recognized.add((ins.address, target))
                    edges.setdefault(target, []).append((None, 'push'))
                    if target not in attempted:
                        attempted.add(target)
                        pushed.append(target)
        if not pushed or budget[0] < 0:
            break
        todo.extend(pushed)
    _local_pointers(result, image, start, end, decoded, owner, claim, attached)
    result.reached = set(decoded)
    result.decoded = decoded
    result.claims.sort()
    _record_fields(result, image, descriptors)
    for pc in sorted(decoded):
        ins = decoded[pc]
        result.rows.append((match_fields.normalize(ins, image, start, end, md), ins))
        if pc in stores:
            result.rows.append((('.store', 'destination'), None))
        result.rows.extend(attached.get(pc, ()))
    return result, edges


TEXT = frozenset(range(0x20, 0x7f)) | {9, 10, 13}
DATA_KINDS = ('constant', 'string', 'text', 'shortstring')


def literal_span(image, target, start, end):
    """(lo, hi, kind) of a compiler literal a pointer names, or None.

    'string': an AnsiString literal, refcount -1 and length before the
    characters and a NUL after them. 'text': printable characters up to a
    NUL (a PChar). 'shortstring': a length byte and that many printable
    characters. The whole span must lie inside [start, end).
    """
    head = image.bytes_at(target - 8, 8)
    if target - 8 >= start and len(head) == 8 and head[:4] == b'\xff\xff\xff\xff':
        n = int.from_bytes(head[4:], 'little')
        if n < 0x10000 and target + n < end and image.bytes_at(target + n, 1) == b'\0':
            return target - 8, target + n + 1, 'string'
    data = image.bytes_at(target, min(0x1000, end - target))
    stop = data.find(b'\0')
    if stop > 0 and all(b in TEXT for b in data[:stop]):
        return target, target + stop + 1, 'text'
    if data and 0 < data[0] < len(data) and all(b in TEXT for b in data[1:1 + data[0]]):
        return target, target + 1 + data[0], 'shortstring'
    return None


def pointer_values(image):
    """Sorted values of every HIGHLOW word in the image, cached on its index;
    None when coverage is unknown."""
    index = match_fields.relocations(image)
    if not index.complete:
        return None
    cached = getattr(index, '_pointer_values', None)
    if cached is None:
        cached = sorted(v for v in (u32(image, r.va) for r in index.records if r.type == reloc_index.HIGHLOW)
                        if v is not None)
        index._pointer_values = cached
    return cached


def _local_pointers(result, image, start, end, decoded, owner, claim, attached):
    """Account for every relocated pointer into the function itself.

    RET, CALL r/m and JMP r/m take their targets from data, so a local
    address that leaves the code as data could be a transfer the closure
    never followed. Each relocated field into [start, end) must name a
    reached instruction start, claimed data, a read-only relocation-free
    constant at a direct load's width, or a recognized literal
    (literal_span). Constants and literals are claimed and their bytes
    follow the referencing row, so they are compared. Anything else, and a
    pointer into the middle of an instruction, is an incomplete extent.

    A relocated word anywhere else in the image that points strictly inside
    a reached instruction is the same gap. One that points into an
    unreached gap of the bound names another routine or data there, which
    is not this function's code and is not compared.
    """
    values = pointer_values(image)
    if values:
        lo = bisect.bisect_right(values, start)
        hi = bisect.bisect_left(values, end)
        for target in dict.fromkeys(values[lo:hi]):
            if target not in decoded and target in owner and owner[target][2] == 'instruction':
                result.problems.append(issue('coverage_gap', pc=hex(owner[target][0]), offset=target - start,
                                             reason='pointer into an instruction'))
    for pc in sorted(decoded):
        ins = decoded[pc]
        for f in match_fields.fields(ins, image):
            if f.kind != 'address' or not start <= f.value < end or f.value in decoded:
                continue
            target = f.value
            op = ins.operands[f.position]
            used = match_fields.access(ins, f.position) if f.role == 'mem' else None
            if used is not None and used.mode != 'address' and not op.mem.base and not op.mem.index:
                if used.mode != 'read' or not used.fixed:
                    # A store, a transfer through the cell or a read whose
                    # reach is not proved: the bytes are not a constant.
                    result.problems.append(issue('unfollowed_local_pointer', pc=hex(pc), target=hex(target),
                                                 reason='%s through a local pointer' % (
                                                     used.mode if used.fixed else 'variable-reach ' + used.mode)))
                    continue
                span = (target, target + used.width, 'constant')
            else:
                span = literal_span(image, target, start, end)
            if target in owner:
                kind = owner[target][2]
                if kind == 'instruction':
                    result.problems.append(issue('coverage_gap', pc=hex(pc), offset=target - start,
                                                 reason='pointer into an instruction'))
                    continue
                if kind not in DATA_KINDS:
                    continue        # a table, an index or a descriptor: claimed and compared
                # A literal or constant another reference claimed: every
                # reference gets its own row, so sharing one copy or keeping
                # two compares the same, and a different span is an overlap.
            if span is None:
                result.problems.append(issue('unfollowed_local_pointer', pc=hex(pc), target=hex(target),
                                             reason='no direct load or recognized literal'))
                continue
            lo, hi, kind = span
            data, reason = match_fields.checked_read(image, lo, hi - lo, writable=False)
            if reason:
                result.problems.append(issue('unfollowed_local_pointer', pc=hex(pc), target=hex(target),
                                             reason=reason))
                continue
            fresh = sum(1 for b in range(lo, hi) if b not in owner)
            if claim(lo, hi, kind, pc):
                result.data_bytes += fresh
                attached.setdefault(pc, []).insert(0, (('.' + kind, data.hex()), None))


def _record_fields(result, image, descriptors):
    """Fill result.unclaimed and result.fields from the closure."""
    inside = sorted((c.start, c.end) for c in result.claims if result.start <= c.start < result.end)
    pos = result.start
    for lo, hi in inside:
        if lo > pos:
            result.unclaimed.append((pos, lo))
        pos = max(pos, hi)
    if pos < result.end:
        result.unclaimed.append((pos, result.end))
    out = result.fields
    for pc in sorted(result.decoded):
        for f in match_fields.fields(result.decoded[pc], image):
            out.append(FieldRecord(f.address, f.size, f.role, f.target, f.kind == 'address', f.kind,
                                   ('instruction', pc)))
    for table in result.tables:
        if table['error']:
            continue    # a rejected table owns no storage and gives no fields
        for j in range(len(table['entries'])):
            kind, value = match_fields.word(image, table['base'] + 4 * j)
            out.append(FieldRecord(table['base'] + 4 * j, 4, 'table_entry', value, kind == 'address', kind,
                                   ('table', table['pc'])))
        if table['index_base'] is not None and table['indices']:
            out.append(FieldRecord(table['index_base'], len(table['indices']), 'index', None, False, 'literal',
                                   ('index', table['pc'])))
    for c in result.claims:
        if c.kind in DATA_KINDS:
            out.append(FieldRecord(c.start, c.end - c.start, c.kind, None, False, 'literal', (c.kind, c.origin)))
    for pc, address, n in descriptors:
        kind, value = match_fields.word(image, address)
        out.append(FieldRecord(address, 4, 'handler_count', value, kind == 'address', kind, ('handler', pc)))
        for j in range(n):
            entry = address + 4 + 8 * j
            for offset, role in ((0, 'handler_class'), (4, 'handler_target')):
                kind, value = match_fields.word(image, entry + offset)
                out.append(FieldRecord(entry + offset, 4, role, value, kind == 'address', kind, ('handler', pc)))
    out.sort(key=lambda f: (f.va, f.origin))
    # Every data field lies in storage its own origin claimed.
    spans = collections.defaultdict(list)
    for c in result.claims:
        spans[c.origin].append((c.start, c.end))
    for f in out:
        if f.origin[0] == 'instruction':
            continue
        if not any(lo <= f.va and f.va + f.width <= hi for lo, hi in spans[f.origin[1]]):
            result.problems.append(issue('coverage_gap', pc=hex(f.origin[1]), offset=f.va - result.start,
                                         reason='unclaimed %s field' % f.role))


def _pushes_handler(rows, k, handlers, image, md, end):
    """handler_pointer on raw rows: descriptor and normal-finally PUSHes."""
    ins = rows[k][1]
    target = ins.operands[0].imm & 0xffffffff
    jump = next(md.disasm(image.bytes_at(target, min(16, end - target)), target), None)
    if (jump is not None and jump.mnemonic == 'jmp' and jump.operands
            and jump.operands[0].type == X.X86_OP_IMM and jump.operands[0].imm in handlers):
        return True
    following = [i for _, i in rows[k + 1:k + 3]]
    if (len(following) == 2 and following[0].mnemonic == 'push' and following[1].mnemonic == 'mov'
            and 'fs:' in following[1].op_str):
        return True
    previous = rows[k - 1][1] if k else None
    if (previous is not None and previous.mnemonic == 'mov' and len(previous.operands) == 2
            and previous.operands[0].type == X.X86_OP_MEM
            and previous.reg_name(previous.operands[0].mem.segment) == 'fs'
            and previous.operands[1].type == X.X86_OP_REG
            and previous.reg_name(previous.operands[1].reg) != 'esp'):
        return True
    return False


class Pair:
    """Both sides' analyses and the comparison of their reached rows."""

    def __init__(self, a, b, classes, details, reached):
        self.a, self.b = a, b
        self.classes, self.details = classes, details
        self.reached = reached


def original_analysis(md, image, va, size, sigs, helpers, extra_starts=()):
    starts = original_starts(sigs, extra_starts)
    end, problem = bound(image, va, starts)
    problems = [issue(problem, pc=hex(va))] if problem else []
    hint, hint_problem = hint_at(sigs, va, size)
    if hint_problem:
        problems.append(issue(hint_problem, pc=hex(va)))
    elif va + hint > end:
        pos = bisect.bisect_right(starts, va)
        kind = ('extent_truncated_by_next_signature' if pos < len(starts) and starts[pos] == end
                else 'extent_hint_crosses_section_end')
        problems.append(issue(kind, original_size=hint, extent=end - va))
    rules = match_slots.contract(image, va, end)
    return analyze(md, image, va, end, helpers, set(starts), problems, rules)


def compiled_analysis(md, image, va, size, helpers, starts=None, rules=None):
    """size is the distance to the next CODE map start (or None for the last).

    rules is the paired original's destination contract, never the host's own.
    """
    section = executable_end(image, va)
    if section is None:
        return analyze(md, image, va, va, helpers, starts, [issue('outside_code_section', pc=hex(va))])
    end = section if size is None else min(va + size, section)
    return analyze(md, image, va, end, helpers, starts, rules=rules)


def analyze_pair(md, old, new, ova, nva, osize, nsize, sigs, helpers, starts=(None, None)):
    """The shared per-function analysis and comparison every checker uses."""
    a = original_analysis(md, old, ova, osize, sigs, helpers[0], starts[0] or ())
    b = compiled_analysis(md, new, nva, nsize, helpers[1], starts[1], a.rules)
    reached = []
    classes, details = compare_cfg(a.rows, b.rows, ova, nva, a.size, b.size, old, new, helpers, reached)
    problems = [dict(side=side, **p) for side, x in enumerate((a, b)) for p in x.problems]
    classes = sorted(set(classes) | {p['classification'] for p in problems})
    return Pair(a, b, classes, (problems + details)[:40], reached)


def import_thunk(image, name):
    """The first import thunk (match_fields.thunk_cell) of the named import.

    The same six bytes without the relocation, outside an executable
    section or through another cell are not a thunk.
    """
    import match
    match.parse_imports_once(image)
    cells = {imp.address for entry in getattr(image.pe, 'DIRECTORY_ENTRY_IMPORT', None) or ()
             for imp in entry.imports
             if imp.name and imp.name.decode().split('@')[:2] == name.split('@')[:2]}
    data = bytes(image.data)
    for cell in sorted(cells):
        pattern = b'\xff\x25' + struct.pack('<I', cell)
        offset = data.find(pattern)
        while offset >= 0:
            if match_fields.thunk_cell(image, image.base + offset) == cell:
                return image.base + offset
            offset = data.find(pattern, offset + 1)
    return None


def helper_addresses(inp):
    import match
    names = ('@HandleFinally', '@HandleAnyException', '@HandleOnException', '@HandleAutoException')
    old, new = {}, {}
    for name in names:
        address = import_thunk(inp.old, 'System.' + name)
        if address is not None:
            old[address] = name
        loc = match.resolve(inp.syms, name)
        if loc and loc[0] == '0001':
            new[inp.text + loc[1]] = name
    return old, new


def primary_classification(classes):
    if 'unverified_constant' in classes:
        return 'incomplete_constant_data'
    if 'changed_constant' in classes:
        return 'changed_constant_data'
    if 'invalid_case_table' in classes:
        return 'invalid_case_table'
    if any(c in classes for c in ('coverage_gap', 'incomplete_exception_table', 'extent_truncated_by_next_signature',
                                  'unfollowed_local_pointer',
                                  'unverified_exception_entry', 'unexplained_external_target',
                                  'conflicting_extent_hints', 'invalid_extent_hint', 'outside_code_section',
                                  'extent_hint_crosses_section_end')):
        return 'incomplete_decode_or_extent'
    if 'unresolved_indirect_jump' in classes:
        return 'unresolved_indirect_flow'
    if 'invalid_target_boundary' in classes:
        return 'invalid_target_boundary'
    if any(c in classes for c in ('changed_edge', 'changed_target_locality', 'changed_successor_count',
                                  'changed_reachability', 'reachable_suffix_shape', 'control_operand_size', 'changed_exception_table', 'changed_case_index',
                                  'changed_local_reference')):
        return 'changed_control_flow'
    return 'layout_only' if classes else 'retained'

