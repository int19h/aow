"""Audit call identities independently of MATCH, including differing functions.

Usage: callcheck.py [--json FILE] [--all] <match.py arguments>
       callcheck.py --build DIRECTORY [--json FILE]

The group path always pairs duplicate copies of a uniquely aliased routine
(complete_inputs). --all also reports functions that stay unpaired, scoped to
the group's units, classes and aliases. --build audits every
module in a game build (tools/modules.py PACKAGES and PROGRAMS, plus the
link-only IMPORTS), using the existing signature/alias inventories. --group
NAME exe map reads that coverage group's units, aliases and classes from
tools/modules.py. Missing pairs, unknown targets,
incomplete decoding and ambiguous call order are diagnostics, never passes.
Only a corresponding instruction shape or an isolated sequence substitution
identifies a changed target; reordered/inserted calls remain unsettled.
This checks dispatch selectors, not receiver types or call arguments.
Computed/indexed indirect dispatches remain unresolved rather than verified.
A target that an alias or a name pairing binds to another routine (in this
group, or by another group's alias of the same module) is a changed target
whether or not both sides have names. One original address that two alias
files give to two routines is an alias_conflict; neither routine pairs a call
to that address.
"""
import bisect
import collections
import dataclasses
import difflib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import addrcheck
import match
import match_fields
from match_flow import compiled_analysis, graph, helper_addresses, original_analysis

X = match.capstone.x86_const
ROOT = Path(__file__).resolve().parents[1]


def owned_copy_units(inp):
    """Map units in which a second copy of a bare name is the same routine.

    A linked unit of another module (SysUtils.Format, Engine.ReturnAddr) is a
    homonym, not a copy. None means this invocation did not name a module, so
    every copy stays. A program's --units list is signature prefixes, which are
    class names, so the program's own units come from its source directory.
    """
    path = getattr(inp, 'original_path', None)
    if path is None:
        return None
    import modules
    binary = Path(path).name
    groups = [item for item in modules.GROUPS if item['binary'].casefold() == binary.casefold()]
    if len(groups) == 1:
        return modules.copy_units(groups[0]) or None
    # A slice group names no units. Identify it by the alias files it loaded,
    # and own AoWE rather than every linked unit. An unidentified build audit
    # owns the union of the binary's groups, still not SysUtils.
    identified = None
    alias_paths = getattr(inp, 'alias_paths', None)
    if alias_paths:
        found = modules.group_for_alias_paths(binary, alias_paths)
        if found:
            identified = modules.group(found)
    if identified is not None:
        names = modules.copy_units(identified)
        if names:
            return names
    if len(groups) > 1 and identified is None:
        names = set()
        for item in groups:
            names |= modules.copy_units(item)
        if names:
            return names
    names = {unit.casefold() for unit in getattr(inp, 'units', ())}
    return names or None


def complete_inputs(inp, alias_files=()):
    """Pair by qualified symbols/explicit aliases, never by observed calls."""
    import modules
    layout = addrcheck.MapLayout(inp)
    short = collections.defaultdict(set)
    offsets = sorted({off for locs in inp.syms.values() for seg, off in locs if seg == '0001'})
    for name, locs in inp.syms.items():
        for seg, off in locs:
            if seg == '0001':
                short[name.casefold()].add(off)
    aliases = list(inp.aliases.items())
    entries = []
    for path in alias_files:
        data = modules.load_aliases(path)
        aliases.extend(data.items())
        entries.extend((str(path), key, value) for key, value in data.items())
    inp.call_aliases = aliases
    named_pairs, explicit, copies = [], set(), set()
    alias_targets = collections.defaultdict(set)
    for old, new in aliases:
        if old not in inp.sigs and addrcheck.re.fullmatch(r'[0-9a-fA-F]{8}:\d+', old):
            address, size = old.split(':')
            inp.sigs[old] = int(address, 16), int(size)
        if old in inp.sigs:
            alias_targets[new.split('<')[0].casefold()].add(inp.sigs[old][0])
    pairs = {(f.ova, f.nva): f for f in inp.functions}
    # One registry for every symbol this pass considers. Rebuilding it per
    # symbol repeats the sibling claim set, and a package has thousands.
    path = getattr(inp, 'original_path', None)
    group_name = getattr(inp, 'group_name', None)
    import ownership
    measure = ownership.build_registry(
        (), inp.sigs, inp.syms, getattr(inp, 'ranges', None), (),
        getattr(inp, 'sibling_entries', ()), getattr(inp, 'sibling_signatures', ()),
        (), path.name if path is not None else '', group_name)
    # The unpaired scan reads this once. known_pairs keeps using inp.claims.
    inp.measure = measure

    def add(name, on, off):
        ova, size = inp.sigs[on]
        # unique_measurements already dropped a routine another group claims.
        # Reading the alias again must not measure it a second time.
        identity = match._pair_identity(
            name, on, ('0001', off), inp.syms, getattr(inp, 'ranges', None), inp.sigs, group_name)
        if not measure.keeps(group_name, ova, identity):
            return
        end = bisect.bisect_right(offsets, off)
        nsize = offsets[end] - off if end < len(offsets) else None
        pairs.setdefault((ova, inp.text + off), addrcheck.Function(name, on, ova, size, inp.text + off, nsize))

    ranges = getattr(inp, 'ranges', None)
    owned = tuple(owned_copy_units(inp) or ())
    unit_of = lambda loc: layout.owner(loc[0], loc[1])
    for on in list(inp.sigs):
        if not addrcheck.known(on):
            continue
        # A coverage group must not pull in every uniquely named routine of a
        # host it shares. The alias loop below still keeps every copy of a
        # routine that one alias names.
        if getattr(inp, 'scoped', False) and not inp.in_scope(on):
            continue
        # The placement select_pairs uses: Unit.Name and Unit.Class.Method in
        # their unit, an executable's Class.Method at its first occurrence.
        loc = ownership.place_signature(inp.syms, ranges, addrcheck.unhash(on), owned=owned, unit_of=unit_of)[0]
        if loc is not None:
            off = loc[1]
            add(on, on, off)
            named_pairs.append((on, on, ('0001', off)))
            explicit.add((inp.sigs[on][0], inp.text + off))
    for on, name in aliases:
        if on not in inp.sigs:
            if addrcheck.re.fullmatch(r'[0-9a-fA-F]{8}:\d+', on):
                address, size = on.split(':')
                inp.sigs[on] = int(address, 16), int(size)
            else:
                continue
        loc = match.locate_alias(inp.syms, name, on, ranges, owned, unit_of)
        if loc and loc[0] == '0001':
            add(name, on, loc[1])
            explicit.add((inp.sigs[on][0], inp.text + loc[1]))
        bare = name.split('<')[0]
        # A bare name with one original (StartGame, kept in two units of this
        # module) is audited at every copy in those units. A dotted method is
        # one occurrence, already chosen by Name<Owner. Finalization and
        # Initialization are a different routine in every unit. A unit-qualified
        # original (AoWE.Format, GFXE.FillWord) names one unit; another unit's
        # homonym is not a copy, and neither is a linked module's ReturnAddr.
        per_unit = '.' in bare or bare.casefold() in ('finalization', 'initialization')
        # Unit.Name constrains the copy. Class.Method and Class.vmtNN do not.
        owner = None if '.' in bare else ownership.alias_owner_unit(
            on, inp.syms, getattr(inp, 'ranges', None), name)
        owned = None if owner or per_unit else owned_copy_units(inp)
        if len(alias_targets[bare.casefold()]) == 1 and not per_unit:
            for off in short.get(bare.casefold(), ()):
                unit = layout.owner('0001', off)
                if owner and (not unit or unit.casefold() != owner.casefold()):
                    continue
                if owned is not None and (not unit or unit.casefold() not in owned):
                    continue
                add((unit + '.' if unit else '') + bare, on, off)
                copies.add((inp.sigs[on][0], inp.text + off))
    # A copy inside this module is audited, but it does not bind a compiled
    # routine to the original. A linked homonym was not added above.
    inp.copy_pairs = copies - {(f.ova, f.nva) for f in inp.functions} - explicit
    inp.functions = sorted(pairs.values(), key=lambda f: (f.ova, f.nva))
    addrcheck.find_alias_conflicts(inp, entries, named_pairs)
    return inp


@dataclasses.dataclass
class Call:
    pc: int
    kind: str
    target: int | None = None
    selector: object = None
    names: tuple = ()
    instruction: object = dataclasses.field(default=None, repr=False)
    # (DLL, decorated name or ordinal) when the target is an import.
    supplier: tuple | None = None

    def token(self):
        if self.kind in ('direct', 'tail'):
            return self.kind, tuple(n.casefold() for n in self.names) or ('unknown', self.pc)
        if self.kind == 'dynamic':
            return self.kind, tuple(n.casefold() for n in self.names), self.selector
        return self.kind, self.selector

    def record(self):
        found = dict(pc=hex(self.pc), kind=self.kind, target=hex(self.target) if self.target is not None else None,
                     selector=self.selector, names=list(self.names))
        if self.supplier is not None:
            found['import'] = '!'.join(self.supplier)
        return found


def selector_before(instructions, register, image=None):
    """A selector must have a dominating, literal definition in this block.

    MOV reg, imm counts only when its immediate is a literal field
    (match_fields): a relocated or unverified immediate is no selector.
    """
    family = {'bx': ('bx', 'ebx', 'bl', 'bh'), 'eax': ('eax', 'ax', 'al', 'ah')}[register]
    for ins in reversed(instructions):
        if ins.mnemonic.startswith(('j', 'ret', 'loop')) or ins.mnemonic == 'call':
            break
        _, writes = ins.regs_access()
        if not any(ins.reg_name(r) in family for r in writes):
            continue
        ops = ins.operands
        if len(ops) == 2 and ops[0].type == X.X86_OP_REG and ins.reg_name(ops[0].reg) in family[:2]:
            if ins.mnemonic == 'mov' and ops[1].type == X.X86_OP_IMM:
                kinds = {f.kind for f in match_fields.fields(ins, image) if f.role == 'imm'} if image else set()
                if kinds != {'literal'}:
                    return None
                return ops[1].imm & (0xffff if register == 'bx' else 0xffffffff)
            if ins.mnemonic == 'xor' and ops[1].type == X.X86_OP_REG and ops[0].reg == ops[1].reg:
                return 0
        break
    return None


def memory_call(mem, image, names, side, previous=(), instruction=None):
    """Classify CALL [mem] (or the MOV that loaded the register).

    An absolute slot or table is an address only when the instruction's
    displacement has a base relocation (match_fields); a literal or an
    unverified displacement is an unresolved call, never a named one. A
    based slot (a VMT entry) is a selector only when its displacement is a
    literal field; a relocated or unverified one is a computed call.
    """
    if mem.base in (X.X86_REG_EBP, X.X86_REG_ESP):
        return 'indirect_frame', None, None, ()
    target = mem.disp & 0xffffffff
    kinds = ({f.kind for f in match_fields.fields(instruction, image) if f.role == 'mem'}
             if instruction is not None else None)
    if not mem.base and kinds != {'address'}:
        return 'indirect_literal', None, None, ()
    if mem.base and (kinds is None or not kinds <= {'literal'}):
        return 'indirect_computed', None, None, ()
    identities = tuple(sorted(names.get(side, target)))
    if not mem.base and not mem.index:
        return ('direct' if identities else 'indirect_absolute'), target, None, identities
    if not mem.base and image.contains(target):
        return 'indirect_table', target, (mem.scale, True), identities
    if mem.index:
        return 'indirect_computed', None, None, ()
    # A displacement is a literal selector only while the base has not itself
    # been adjusted. ADD/LEA can hide a changed VMT slot behind CALL [reg].
    for ins in reversed(previous):
        if ins.mnemonic == 'call' or ins.mnemonic.startswith(('j', 'ret', 'loop')):
            break
        _, writes = ins.regs_access()
        if not any(register_family(ins.reg_name(r)) == register_family(ins.reg_name(mem.base)) for r in writes):
            continue
        ops = ins.operands
        if (ins.mnemonic != 'mov' or len(ops) != 2 or ops[0].type != X.X86_OP_REG
                or ops[0].reg != mem.base or ops[1].type != X.X86_OP_MEM):
            return 'indirect_computed', None, None, ()
        break
    return 'indirect_memory', None, (mem.disp, mem.scale if mem.index else 0, bool(mem.index)), ()


def register_family(name):
    for family in ('eax ax al ah', 'ebx bx bl bh', 'ecx cx cl ch', 'edx dx dl dh',
                   'esi si', 'edi di', 'ebp bp', 'esp sp'):
        if name in family.split():
            return family.split()[0]
    return name


DYNAMIC_HELPERS = ('@calldynainst', '@calldynaclass', '@finddynainst', '@finddynaclass')


def calls(inp, names, side, f, md, helpers):
    image = (inp.old, inp.new)[side]
    starts = addrcheck.function_starts(inp)
    if side == 0:
        analysis = original_analysis(md, image, f.ova, f.osize, inp.sigs, helpers, starts[0])
    else:
        # The compiled side uses the paired original's destination contract.
        rules = original_analysis(md, inp.old, f.ova, f.osize, inp.sigs, {}, starts[0]).rules
        analysis = compiled_analysis(md, image, f.nva, f.nsize, helpers, starts[1], rules)
    # The shared closure's reached rows and bound; its problems are coverage gaps.
    start, size, stream = analysis.start, analysis.size, analysis.rows
    reached, edges, problems, _, _ = graph(stream, start, size, image, helpers)
    problems = list(analysis.problems) + problems
    leaders = {target for k, targets in edges.items()
               if stream[k][1].mnemonic.startswith(('j', 'loop')) for target in targets}
    result, previous = [], []
    for _, ins in stream:
        if ins is None:
            continue
        if ins.address in leaders:
            previous = []
        op = ins.operands[0] if ins.operands else None
        is_tail = ins.mnemonic == 'jmp' and op is not None and op.type == X.X86_OP_IMM and not start <= op.imm < start + size
        if ins.address in reached and (ins.mnemonic == 'call' or is_tail):
            kind = 'tail' if is_tail else 'direct'
            target, selector, identities = None, None, ()
            if op.type == X.X86_OP_IMM:
                target = names.destination(side, image, op.imm & 0xffffffff)
                identities = tuple(sorted(names.get(side, target)))
            elif op.type == X.X86_OP_MEM:
                kind, target, selector, identities = memory_call(op.mem, image, names, side, previous, ins)
            else:
                kind = 'indirect_register'
                # A register can hold a loaded VMT entry. Retain that selector
                # when its nearest definition is an unambiguous memory load.
                for position in range(len(previous) - 1, -1, -1):
                    prior = previous[position]
                    if prior.mnemonic.startswith(('j', 'ret', 'loop')) or prior.mnemonic == 'call':
                        break
                    _, writes = prior.regs_access()
                    if not any(register_family(prior.reg_name(r)) == register_family(ins.reg_name(op.reg)) for r in writes):
                        continue
                    args = prior.operands
                    if prior.mnemonic == 'mov' and len(args) == 2 and args[0].type == X.X86_OP_REG and args[0].reg == op.reg and args[1].type == X.X86_OP_MEM:
                        kind, target, selector, identities = memory_call(args[1].mem, image, names, side,
                                                                         previous[:position], prior)
                    break
            # A dynamic call is its helper and the method number in BX, whether the helper is reached
            # directly, through its import cell or through a register.
            if kind in ('direct', 'tail') and any(n.casefold().split('.')[-1] in DYNAMIC_HELPERS for n in identities):
                kind, selector = 'dynamic', selector_before(previous, 'bx', image)
            supplier = names.supplier(side, target) if target is not None else None
            result.append(Call(ins.address, kind, target, selector, identities, ins, supplier))
        previous.append(ins)
    return result, problems, stream


class Bindings:
    """Original and compiled routine addresses that denote one routine.

    Only `pairs` makes two calls equal. `known` adds routines another
    coverage group of the module binds; with the pairs it proves that two
    calls differ when either target is bound to a routine the other is not.
    `copies` (same-named routines of other units) may stand for the
    original, but do not bind a compiled routine to it. `contested` maps an
    alias-conflict address to the routines that claim it; a call to one of
    them is neither equal nor a changed target.
    """

    def __init__(self, pairs, known=(), copies=(), contested=None):
        self.contested = contested or {}
        self.pairs = set(pairs)
        self.originals = collections.defaultdict(set)
        self.compiled = collections.defaultdict(set)
        copies = set(copies)
        # Copies stand for the original in a token, and a call that lands on
        # the copy is that original. They do not bind differ(): an unbound
        # address compared with the copy is not a changed target.
        bound = (self.pairs - copies) | (set(known) - copies)
        for ova, nva in bound:
            self.originals[nva].add(ova)
            self.compiled[ova].add(nva)
        for ova, nva in copies:
            self.compiled[ova].add(nva)
        # An original VA and a compiled VA are different nodes even when the
        # integers are equal. FillInt's original is FillTrippleByte's compiled
        # address; tagging the side keeps those two routines apart. A routine
        # that did not move is the edge ((0, va), (1, va)), still one token.
        edges = [((0, ova), (1, nva)) for ova, nva in (bound | copies)
                 if ova is not None and nva is not None]
        self._token_find, self._token_nodes = _token_components(edges)

    def call_token(self, call, side=0):
        """One token for calls of one routine, including many originals of it.

        `side` is 0 for an original call and 1 for a compiled call. Direct,
        tail, indirect-table and dynamic calls share a token when their
        targets are the same bound routine and, for the last two, the same
        selector. Distinct bound homonyms stay distinct. Two calls on one
        side never need a cross-side pair to be the same token.
        """
        selector = call.selector if call.kind in ('indirect_table', 'dynamic') else None
        node = (side, call.target)
        if (call.kind in ('direct', 'tail', 'indirect_table', 'dynamic')
                and call.target is not None and node in self._token_nodes):
            return ('bound', call.kind, self._token_find(node), selector)
        if call.kind in ('direct', 'tail') and call.target is not None:
            return ('target', call.kind, call.target, None)
        return ('target', call.kind, call.target, selector)

    def __contains__(self, pair):
        return pair in self.pairs

    def __iter__(self):
        return iter(self.pairs)

    def differ(self, a, b):
        if a.kind not in ('direct', 'tail') or b.kind not in ('direct', 'tail'):
            return False
        if a.target is None or b.target is None:
            return False
        bound = self.originals.get(b.target)
        if bound and a.target not in bound:
            return True
        bound = self.compiled.get(a.target)
        return bool(bound) and b.target not in bound


def _token_components(edges):
    parent = {}

    def find(node):
        parent.setdefault(node, node)
        root = node
        while parent[root] != root:
            root = parent[root]
        while parent[node] != root:
            parent[node], node = root, parent[node]
        return root

    nodes = set()
    for left, right in edges:
        if left is None or right is None:
            continue
        nodes.add(left)
        nodes.add(right)
        ra, rb = find(left), find(right)
        if ra != rb:
            parent[rb] = ra
    return find, nodes


def equivalent(a, b, bindings):
    if a.kind != b.kind:
        return False
    if a.supplier is not None and b.supplier is not None and a.supplier != b.supplier:
        return False            # the same name from another DLL is another routine
    if a.kind in ('direct', 'tail', 'dynamic', 'indirect_table'):
        named = bool({n.casefold() for n in a.names} & {n.casefold() for n in b.names})
        # Independently conflicting names override an alias/address pairing.
        same = named if a.names and b.names else (a.target, b.target) in bindings
        return same and (a.kind not in ('dynamic', 'indirect_table') or a.selector is not None and a.selector == b.selector)
    return a.selector is not None and a.selector == b.selector


def compare_calls(a, b, bindings, aligned_pcs=()):
    """Compare all calls; don't turn a sequence edit into a guessed repair."""
    problems = []
    if not isinstance(bindings, Bindings):
        bindings = Bindings(bindings)
    # An original and a compiled call: a target bound to another routine
    # differs whatever the names say. Two original calls compare as before.
    same = lambda x, y: not bindings.differ(x, y) and equivalent(x, y, bindings)
    reported = set()

    def difference(x, y, pairing):
        bound = bindings.differ(x, y)
        identifiable = (bound
                        or x.kind in ('direct', 'tail') and y.kind in ('direct', 'tail') and bool(x.names and y.names)
                        or x.kind == y.kind == 'dynamic' and x.selector is not None and y.selector is not None
                        or x.kind == y.kind == 'indirect_table' and bool(x.names and y.names)
                        or x.kind == y.kind == 'indirect_memory' and x.selector is not None and y.selector is not None)
        classification = 'changed_call_target' if identifiable else 'unresolved_call_pair'
        if not identifiable and y.target in bindings.contested.get(x.target, ()):
            classification = 'alias_conflict_call'
        problem = dict(classification=classification, original=x.record(), compiled=y.record(), pairing=pairing)
        if bound:
            problem['bound'] = dict(original=[hex(v) for v in sorted(bindings.originals.get(y.target, ()))],
                                    compiled=[hex(v) for v in sorted(bindings.compiled.get(x.target, ()))])
        problems.append(problem)
        reported.add((x.pc, y.pc))

    # A changed call in one aligned block is still evidence when another block
    # has inserted/reordered calls. Do not require the entire edit run to pair.
    aligned_pcs = set(aligned_pcs)
    by_a, by_b = {c.pc: c for c in a}, {c.pc: c for c in b}
    # Canonical tokens use independently established pairs, not majority votes.
    tokens_a = list(range(len(a)))
    tokens_b = []

    def interchangeable(x, y, side_x, side_y):
        # Bound calls share a component. Two originals of one compiled routine
        # are one token, and that does not ask equivalent(): they are not a
        # pair with each other. A call in a component is not the same token as
        # a call outside it, so a copy is not paired with an unbound homonym.
        # The node is (side, address): an original VA that equals a compiled
        # VA is not the same routine. Unbound calls keep the selector and
        # name rule. Indirect memory calls are unbound and must not collapse
        # across different selectors.
        nodes = bindings._token_nodes
        x_bound = x.target is not None and (side_x, x.target) in nodes
        y_bound = y.target is not None and (side_y, y.target) in nodes
        if x_bound and y_bound and x.kind == y.kind and x.kind in (
                'direct', 'tail', 'indirect_table', 'dynamic'):
            return bindings.call_token(x, side_x) == bindings.call_token(y, side_y)
        if x_bound != y_bound:
            return False
        if (x.kind == y.kind and x.kind in ('direct', 'tail')
                and x.target is not None and x.target == y.target
                and side_x == side_y):
            return True
        if not equivalent(x, y, bindings):
            return False
        left = bindings.compiled.get(x.target, ())
        right = bindings.compiled.get(y.target, ())
        if not left and not right:
            return True
        return set(left) == set(right) and bool(left)

    for y in b:
        candidates = [i for i, x in enumerate(a) if same(x, y)]
        matched = [i for i in candidates if interchangeable(a[i], y, 0, 1)]
        chosen = matched or candidates
        tokens_b.append(chosen[0] if chosen else ('new', y.pc))

    for i, x in enumerate(a):
        prior = next((j for j in range(i) if interchangeable(a[j], x, 0, 0)), None)
        if prior is not None:
            tokens_a[i] = tokens_a[prior]
    edits = list(difflib.SequenceMatcher(None, tokens_a, tokens_b, autojunk=False).get_opcodes())
    unequal = [(tag, i, j, k, l) for tag, i, j, k, l in edits if tag != 'equal']
    index_a, index_b = {c.pc: i for i, c in enumerate(a)}, {c.pc: i for i, c in enumerate(b)}
    for xpc, ypc in sorted(aligned_pcs):
        if xpc not in by_a or ypc not in by_b or same(by_a[xpc], by_b[ypc]):
            continue
        # Repeated setup instructions can align with unrelated calls far away
        # in a rewritten initializer. Identity-preserving sequence anchors
        # take precedence; never cross them to manufacture a target mismatch.
        if any(tag == 'replace' and i <= index_a[xpc] < j and k <= index_b[ypc] < l
               for tag, i, j, k, l in unequal):
            difference(by_a[xpc], by_b[ypc], 'instruction_shapes')
    for tag, i, j, k, l in unequal:
        aa, bb = a[i:j], b[k:l]
        isolated = len(unequal) == 1 and len(aa) == len(bb) == 1 and (i > 0 or j < len(a))
        corresponding = len(aa) == len(bb) and all((x.pc, y.pc) in aligned_pcs for x, y in zip(aa, bb))
        if tag == 'replace' and (isolated or corresponding):
            for x, y in zip(aa, bb):
                if (x.pc, y.pc) not in reported and not same(x, y):
                    difference(x, y, 'instruction_shapes' if corresponding else 'isolated_sequence_substitution')
        else:
            problems.append(dict(classification='call_sequence_difference', original=[x.record() for x in aa],
                                 compiled=[y.record() for y in bb], reason='call order/count cannot be paired confidently'))
    # An equal token stands for a class of original calls that share a name
    # or a target. Each aligned pair must itself be equivalent.
    for tag, i, j, k, l in edits:
        if tag == 'equal':
            for x, y in zip(a[i:j], b[k:l]):
                if (x.pc, y.pc) not in reported and not same(x, y):
                    difference(x, y, 'sequence_alignment')
    # An opaque indirect call is not verified by coincidentally identical text.
    contested_pcs = {p['original']['pc'] for p in problems if p['classification'] == 'alias_conflict_call'}
    for side, seq in (('original', a), ('compiled', b)):
        for call in seq:
            if side == 'original' and hex(call.pc) in contested_pcs:
                continue
            if (call.kind in ('indirect_register', 'indirect_absolute', 'indirect_frame', 'indirect_computed', 'indirect_table',
                              'indirect_literal')
                    or call.kind == 'dynamic' and call.selector is None
                    or call.kind in ('direct', 'tail', 'indirect_table') and not call.names
                    and not any(call.target == pair[0 if side == 'original' else 1] for pair in bindings)):
                problems.append(dict(classification='unresolved_call', side=side, call=call.record()))
    return problems


def audit(inp, names=None, report_unpaired=False):
    names = names or addrcheck.Names(inp)
    # Aliases name original routines even when the corresponding implementation
    # was smart-linked out. Resolve an omitted method's unit from the class's
    # other map symbols; never invent a name from observed call correspondence.
    owners = collections.defaultdict(set)
    for values in getattr(names, 'names', [{}, {}])[1].values():
        for name in values:
            parts = name.split('.')
            if len(parts) == 3:
                owners[parts[1]].add(parts[0])
    conflicted = getattr(inp, 'conflicted', set())
    for on, symbol in getattr(inp, 'call_aliases', ()):
        if on not in inp.sigs or addrcheck.known(on) and '.vmt' not in on or inp.sigs[on][0] in conflicted:
            continue
        bare = symbol.split('<')[0]
        parts = bare.split('.')
        units = owners.get(parts[0], ()) if len(parts) == 2 else ()
        if len(units) == 1:
            names.add(0, inp.sigs[on][0], next(iter(units)) + '.' + bare)
    md = match.capstone.Cs(match.capstone.CS_ARCH_X86, match.capstone.CS_MODE_32)
    md.detail = True
    helpers = helper_addresses(inp)
    # A conflicting address has two routines of ours; neither pairing may
    # make a call equal. Sibling coverage groups' aliases do not pair calls,
    # but a routine they bind elsewhere is still a known different target.
    bindings = {(f.ova, f.nva) for f in inp.functions if f.ova not in conflicted}
    known = set(bindings)
    for path, key, routine in getattr(inp, 'sibling_entries', ()):
        address = match.alias_address(inp.sigs, key)
        loc = match.locate_alias(inp.syms, routine, key, inp.ranges)
        if address is not None and address not in conflicted and loc and loc[0] == '0001':
            known.add((address, inp.text + loc[1]))
    import ownership
    known |= ownership.known_pairs(inp)
    copies = getattr(inp, 'copy_pairs', set())
    contested = collections.defaultdict(set)
    for f in inp.functions:
        if f.ova in conflicted:
            contested[f.ova].add(f.nva)
    bindings = Bindings(bindings, known - copies, copies, contested)
    findings, inventory = [], []
    seen = set()
    for f in inp.functions:
        if (f.ova, f.nva) in seen:
            continue
        seen.add((f.ova, f.nva))
        a, ap, sa = calls(inp, names, 0, f, md, helpers[0])
        b, bp, sb = calls(inp, names, 1, f, md, helpers[1])
        aligned = [(x.address, y.address) for (_, x), (_, y) in addrcheck.aligned(sa, sb)
                   if x is not None and y is not None and x.mnemonic == y.mnemonic == 'call']
        ia, ib = [x for _, x in sa if x is not None], [x for _, x in sb if x is not None]
        if [x.mnemonic for x in ia] == [x.mnemonic for x in ib]:
            aligned.extend((x.address, y.address) for x, y in zip(ia, ib) if x.mnemonic == 'call')
        problems = compare_calls(a, b, bindings, aligned)
        for side, ps in (('original', ap), ('compiled', bp)):
            if ps:
                problems.append(dict(classification='incomplete_call_coverage', side=side, reasons=ps))
        row = dict(function=f.name, original_function=f.original_name, original_pc=hex(f.ova), compiled_pc=hex(f.nva))
        inventory.append(dict(**row, original_calls=[c.record() for c in a], compiled_calls=[c.record() for c in b],
                              status='unsettled' if problems else 'equal'))
        findings.extend(dict(**row, **problem) for problem in problems)
    for conflict in getattr(inp, 'alias_conflicts', ()):
        keys = sorted({c.get('key') or c.get('signature') for c in conflict['claims']})
        findings.append(dict(function='|'.join(keys), original_pc=hex(conflict['address']),
                             classification='alias_conflict', claims=conflict['claims']))
    if report_unpaired:
        paired = {f.ova for f in inp.functions}
        scope = getattr(inp, 'in_scope', None)
        compiled_scope = getattr(inp, 'compiled_in_scope', None)
        for name, (va, size) in inp.sigs.items():
            if va not in paired and (scope is None or scope(name)):
                findings.append(dict(function=name, original_pc=hex(va), classification='unpaired_function', side='original'))
        paired_new = {f.nva for f in inp.functions}
        # A sibling group that pairs this compiled address already measured
        # the routine. P1 must not call AoWE.CanConstructRoad unpaired when
        # P4's alias claims that body.
        measure = getattr(inp, 'measure', None)
        sibling_compiled = measure.sibling_compiled(inp.text) if measure is not None else set()
        layout = names.layout
        for name, locs in inp.syms.items():
            for seg, off in locs:
                if seg != '0001' or inp.text + off in paired_new or inp.text + off in sibling_compiled:
                    continue
                unit = layout.owner(seg, off)
                if compiled_scope is not None and not compiled_scope(unit, name):
                    continue
                findings.append(dict(function=(unit or '?') + '.' + name,
                                     compiled_pc=hex(inp.text + off), classification='unpaired_function', side='compiled'))
    counts = dict(functions=len(inventory), original_functions=len({va for va, _ in inp.sigs.values()}),
                  paired_original_functions=len({f.ova for f in inp.functions}),
                  calls=sum(len(r['original_calls']) for r in inventory),
                  classifications=dict(collections.Counter(r['classification'] for r in findings)))
    return dict(module=inp.original_path.name, counts=counts, findings=findings, inventory=inventory)


def _group_alias_files(stem):
    """Alias files the coverage groups of one binary load, in group order.

    A package split into parts (AoWEPACK, Enginep) has several groups. The
    union is the module's alias set. A later group's file is not a second copy
    when the path was already named.
    """
    import modules
    found, seen = [], set()
    for item in modules.GROUPS:
        if Path(item['binary']).stem.casefold() != stem.casefold():
            continue
        for path in modules.alias_paths(item['name']):
            key = str(path.resolve()).casefold()
            if key not in seen:
                seen.add(key)
                found.append(path)
    return found


def _fallback_alias_files(stem, link_only):
    """Link-only imports are not coverage groups. Read the files on disk."""
    import modules
    roots = [modules.SOURCE / 'imports' / stem] if link_only else []
    roots.append(modules.SOURCE / stem)
    found, seen = [], set()
    for source in roots:
        for path in sorted((source / 'aliases').glob('*.json')):
            key = str(path.resolve()).casefold()
            if key not in seen:
                seen.add(key)
                found.append(path)
        shared = source / 'match-aliases.json'
        if shared.is_file():
            key = str(shared.resolve()).casefold()
            if key not in seen:
                seen.add(key)
                found.append(shared)
    return found


def build_audit(build):
    import buildgame
    import modules
    manifest = json.loads((build / 'build.json').read_text())
    if not manifest.get('complete'):
        raise ValueError('build.json is incomplete')
    results = []
    link_only = set(modules.IMPORTS)
    for module in list(manifest['modules']) + [n + '.dpl' for n in modules.IMPORTS]:
        stem = Path(module).stem
        directory = build / 'imports' if stem in link_only else build
        sig = ROOT / 'data' / 'signatures' / (module + '.json')
        if not sig.is_file():
            results.append(dict(module=module, counts={}, findings=[dict(classification='missing_signature_inventory')], inventory=[]))
            continue
        alias_files = _group_alias_files(stem) or _fallback_alias_files(stem, stem in link_only)
        argv = [str(directory / module), str(directory / (stem + '.map')), str(buildgame.GAME / module), str(sig)]
        inp = complete_inputs(addrcheck.Inputs(argv), alias_files)
        result = audit(inp, report_unpaired=True)
        result['link_only'] = stem in link_only
        results.append(result)
        print(module, json.dumps(result['counts']), flush=True)
    return results


def main(argv=None):
    import modules
    argv = list(sys.argv[1:] if argv is None else argv)
    output, whole, build = None, False, None
    for flag in ('--json', '--build'):
        if flag in argv:
            i = argv.index(flag)
            value = argv[i + 1]
            del argv[i:i + 2]
            if flag == '--json':
                output = Path(value)
            else:
                build = Path(value)
    if '--all' in argv:
        argv.remove('--all')
        whole = True
    if build:
        results = build_audit(build)
    else:
        argv = modules.expand_group(argv)
        inp = addrcheck.Inputs(argv)
        aliases = [argv[i + 1] for i, value in enumerate(argv) if value == '--alias']
        complete_inputs(inp, aliases)
        results = [audit(inp, report_unpaired=whole)]
        for row in results[0]['findings']:
            print(json.dumps(row))
    if output:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(results, indent=2), encoding='utf-8')
    counts = collections.Counter(r['classification'] for result in results for r in result['findings'])
    print('Call audit:', json.dumps(dict(counts)), flush=True)
    return int(bool(counts))


if __name__ == '__main__':
    sys.exit(main())
