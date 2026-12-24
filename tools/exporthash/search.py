"""Search declaration alternatives. Keep collisions, including synonymous edits."""
from collections import defaultdict
from copy import deepcopy
from itertools import product, permutations
from math import prod

from . import MASK, Model, SYMBOL, name_hash


def combinations(groups, target):
    """All matches for one option per group. Deltas must be additive."""
    halves = [[], []]
    sizes = [1, 1]
    for options in sorted(groups, key=len, reverse=True):
        side = int(sizes[0] > sizes[1])
        halves[side].append(options)
        sizes[side] *= len(options)

    def sums(groups):
        for row in product(*groups):
            yield sum(x for x, _ in row) & MASK, tuple(s for _, s in row if s)

    small, large = sorted(halves, key=lambda h: prod(map(len, h)))
    if prod(map(len, small)) > 1000000:
        raise ValueError('split the search into smaller runs')
    table = defaultdict(list)
    for x, row in sums(small):
        table[x].append(row)
    for y, row in sums(large):
        for left in table.get((target - y) & MASK, ()):
            yield left + row


class Dependencies(Model):
    """Evaluate each recursive group with preceding groups set to their targets."""

    def __init__(self, graph, targets):
        super().__init__(graph)
        # A present index with value None has incompatible exported aliases.
        self.targets = targets
        self.exact = {}
        self.projected = {}
        self.original_imports = {}
        self.before = {}
        self.groups = {}
        self.terms = {}
        self.arguments = {}

    def routine(self, t):
        value = super().routine(t)
        # Self can still be a back edge here. Preserve the value actually
        # used in the signature, before the enclosing group is closed.
        self.arguments[id(t)] = [self.type(j) for _, _, j in t.get('params', ())]
        return value

    def member(self, m):
        self.terms[id(m)] = super().member(m)
        return self.terms[id(m)]

    def complete(self, group):
        delta = set()
        for i in group:
            self.before[i] = self.values[i]
            self.groups[i] = group
            if self.targets.get(i) is not None:
                delta.add((self.targets[i] - self.values[i]) & MASK)
        # A cycle has a single body sum. Incompatible targets imply a
        # change to the cycle itself, so do not choose between them.
        if len(delta) == 1 and not any(i in self.targets and self.targets[i] is None for i in group):
            change = delta.pop()
            for i in group:
                self.values[i] = (self.values[i] + change) & MASK


VISIBILITY = {0: 'private', 2: 'public', 4: 'protected', 10: 'published'}


def names(name):
    """Case and prefix variants of a type, field or accessor spelling."""
    if not name:
        return
    stem = name[1:] if name.startswith(('F', 'P', 'T')) else name
    for s in {name, stem, stem.upper(), name.upper(), 'T' + stem, 'P' + stem,
              'LP' + stem.upper(), 'F' + stem, 'Get' + stem, 'Set' + stem}:
        if s and s != name:
            yield s


def argument_edits(model, proc):
    """Single argument replacements using types in scope in this unit."""
    params = proc.get('params', [])
    for pos, (name, mode, ref) in enumerate(params):
        if name == 'Self':
            continue
        old = model.arguments[id(proc)][pos]
        ty = model.types[ref]
        factor = pow(5, len(params) - pos, MASK + 1)
        other = SYMBOL[3-mode] - SYMBOL[mode]
        yield (other * factor & MASK, name + (' var/out' if mode == 1 else ' value'),
               ('param', pos, 3-mode, ref))
        if ty['kind'] in (6, 9, 17) and ty['name'] and 'import' not in ty:
            for spelling in names(ty['name']):
                change = name_hash(spelling) - name_hash(ty['name'])
                yield (change * factor & MASK, f"{name} type spelling {spelling}",
                       ('rename', ref, spelling))
        for j, alt in enumerate(model.types):
            if not alt['name'] or j == ref:
                continue
            if ty['kind'] == 6 and ty['name'] == 'Pointer' and alt['kind'] == 9:
                new_mode = 1
            elif ty['kind'] == 9 and alt['name'] == 'Pointer':
                new_mode = 1
            elif ty['kind'] == 6 and ty.get('base') == j:
                new_mode = 2
            elif mode == 2 and alt['kind'] == 6 and alt.get('base') == ref:
                new_mode = 1
            else:
                continue
            value = alt.get('import', model.values.get(j))
            if value is not None:
                change = value - old + SYMBOL[new_mode] - SYMBOL[mode]
                label = ('var ' if new_mode == 2 else '') + alt['name']
                yield change * factor & MASK, f'{name} -> {label}', ('param', pos, new_mode, j)


def interface_slot(t, member):
    """Only interface methods take a sequential vtable position."""
    return t['kind'] == 15 and member['kind'] in (14, 15, 16)


def edits(model, t):
    """Yield a hash delta, touched positions and a proposed source change."""
    ms = t.get('members', [])
    # Interface slots belong to positions. In a swap only the signature
    # and flags travel with the method. Class overrides retain their slots.
    terms = [model.terms[id(m)] - (5*m['slot'] if interface_slot(t, m) else 0) for m in ms]
    weight = [pow(5, len(ms) - 1 - j, MASK + 1) for j in range(len(ms))]
    for j, m in enumerate(ms):
        where = m['name']
        w = weight[j]
        # Contiguous visibility sections (including a single member).
        if t['kind'] == 7:
            for flag, visibility in VISIBILITY.items():
                delta = 0
                for k in range(j, len(ms)):
                    old = ms[k]['flags'] & 14
                    if old == flag or old not in VISIBILITY:
                        break
                    delta += (flag - old) * 5 * weight[k]
                    label = where if k == j else where + '..' + ms[k]['name']
                    yield delta & MASK, (j, k), label + ' ' + visibility, ('visibility', j, k, flag)
        if 'access' in m:
            change = -32 if m['flags'] & 32 else 32
            yield change * 5 * w & MASK, (j, j), where + (
                ' remove default' if change < 0 else ' add default'), ('default', j)
            # The property identifier itself is free. The identifiers
            # following read, write and stored are hashed independently.
            for k, mult in enumerate((1, 3, 5)):
                old = m['access'][k]
                if not isinstance(old, str):
                    continue
                for new in set(names(where)) | set(names(old)) | {''}:
                    if old != new:
                        label = ('read', 'write', 'stored')[k]
                        yield (5*w*mult*(name_hash(new)-name_hash(old))) & MASK, (j, j), (
                            f'{where} {label} {new or "(omit)"}'), ('access', j, k, new)
        if m['kind'] in (14, 15, 16):
            proc = model.types[m['type']]
            for change, text, op in argument_edits(model, proc):
                yield change * 5 * w & MASK, (j, j), f'{where}.{text}', ('method', j, op)
        # Single reorderings within a block of methods or properties.
        if m['kind'] not in (14, 15, 16, 17):
            continue
        for k in range(j + 1, len(ms)):
            if ms[k]['kind'] != m['kind']:
                break
            delta = (terms[k] - terms[j]) * (w - weight[k])
            if delta & MASK:
                yield (delta & MASK, (j, k), 'swap ' + where + ' and ' + ms[k]['name'],
                       ('swap', j, k))


def changes(model, t, target):
    """One or two disjoint edits, or one permutation of a short method block."""
    seen = defaultdict(list)
    for delta, span, text, op in edits(model, t):
        if not delta:
            continue
        if delta == target:
            yield text, [op]
        for (a, b), other, prev in seen.get((target - delta) & MASK, ()):
            if span[1] < a or span[0] > b:
                yield other + ', ' + text, [prev, op]
        seen[delta].append((span, text, op))

    ms = t.get('members', [])
    terms = [model.terms[id(m)] for m in ms]

    def fold(seq):
        h = 0
        for x in seq:
            h = (5*h + x) & MASK
        return h

    expected = (fold(terms) + target) & MASK
    # Non-published properties have no RTTI. Search all subsequences of
    # each short run, undoing the unchanged suffix just once.
    def optional(x):
        return x['kind'] == 17 and x['flags'] & 14 != 10

    for start, m in enumerate(ms):
        if not optional(m) or (start and optional(ms[start-1])):
            continue
        end = start
        while end < len(ms) and optional(ms[end]):
            end += 1
        if not 2 <= end - start <= 20:
            continue
        wanted = expected
        for x in reversed(terms[end:]):
            wanted = ((wanted - x) * pow(5, -1, MASK + 1)) & MASK

        def subsequences(j, value, omitted):
            if j == end:
                if value == wanted and len(omitted) > 1:
                    yield 'omit ' + ', '.join(ms[i]['name'] for i in omitted), [('omit', omitted)]
                return
            yield from subsequences(j+1, (5*value + terms[j]) & MASK, omitted)
            yield from subsequences(j+1, value, omitted + [j])

        yield from subsequences(start, fold(terms[:start]), [])
    for j, m in enumerate(ms):
        if m['kind'] not in (14, 15, 16, 17):
            continue
        rest = terms[:j] + terms[j+1:]
        if interface_slot(t, m):
            for k in range(j, len(rest)):
                if interface_slot(t, ms[k+1]):
                    rest[k] -= 5
        if fold(rest) == expected:
            yield 'omit ' + m['name'], [('omit', [j])]
        if t['kind'] == 7:
            for k in range(len(ms)):
                if k != j and fold(rest[:k] + [terms[j]] + rest[k:]) == expected:
                    yield f"move {m['name']} to position {k+1}", [('move', j, k)]
    if t['kind'] == 9:
        for delta, text, op in argument_edits(model, t):
            if delta == target:
                yield text, [op]
    if t['kind'] == 7 and 3 <= len(ms) <= 7 and all(m['kind'] == 14 for m in ms):
        def subtotal(order):
            return sum(model.terms[id(m)] * 5**j for j, m in enumerate(reversed(order)))
        old = subtotal(ms)
        for indices in permutations(range(len(ms))):
            order = [ms[j] for j in indices]
            if (subtotal(order) - old) & MASK == target:
                yield 'order ' + ', '.join(m['name'] for m in order), [('order', indices)]


def replay(model, unit, index, ops):
    """Apply a candidate to private nodes, then run the complete unit in order."""
    types = model.types.copy()

    def edit(i, op):
        if types[i] is model.types[i]:
            types[i] = deepcopy(types[i])
        t = types[i]
        ms = t.get('members', [])
        action, j, *args = op
        if action == 'method':
            edit(ms[j]['type'], args[0])
        elif action == 'rename':
            types[j] = dict(types[j], name=args[0])
        elif action == 'param':
            t['params'][j][1:] = args
        elif action == 'visibility':
            end, flag = args
            for m in ms[j:end+1]:
                m['flags'] = m['flags'] & ~14 | flag
        elif action == 'default':
            ms[j]['flags'] ^= 32
        elif action == 'access':
            ms[j]['access'] = list(ms[j]['access'])
            ms[j]['access'][args[0]] = args[1]
        elif action == 'swap':
            k = args[0]
            ms[j], ms[k] = ms[k], ms[j]
            if interface_slot(t, ms[j]):
                ms[j]['slot'], ms[k]['slot'] = ms[k]['slot'], ms[j]['slot']
        elif action == 'omit':
            for k in reversed(j):
                removed = ms.pop(k)
                if interface_slot(t, removed):
                    for m in ms[k:]:
                        if interface_slot(t, m):
                            m['slot'] -= 1
        elif action == 'move':
            ms.insert(args[0], ms.pop(j))
        elif action == 'order':
            ms[:] = [ms[k] for k in j]
        elif action == 'field':
            ms[j]['type'] = args[0]
        else:
            raise ValueError('unknown declaration edit ' + action)

    for op in ops:
        edit(index, op)
    trial = Dependencies(dict(types=types, symbols=model.symbols), model.targets)
    exports = dict(trial.exports(unit))
    return trial, exports


def compatible(model, trial, indices, exports, *, prefix=None):
    """Preserve exact exports and check affected groups before substitution."""
    if any(exports[key][1] != value for key, value in model.projected.items()):
        return False
    affected = {j for i in indices for j in trial.groups.get(i, ())}
    # An edit can also change a shared signature or a named argument type.
    for i, target in trial.targets.items():
        if i not in affected and model.before.get(i) == trial.before.get(i):
            continue
        if target is None or i not in trial.before:
            return False
        # A repeated interface prefix can be conditional on a parent edit.
        credit = prefix.get(i, 0) if prefix else 0
        if (trial.before[i] + credit) & MASK != target:
            return False
    # Substitution can hide a regression, e.g. when a variable of a pinned
    # type was already exact in the build. Replay just the proposed edit
    # without local pins and with the original imported fingerprints.
    if model.exact:
        types = trial.types.copy()
        for i, node in model.original_imports.items():
            types[i] = node
        raw = Model(dict(types=types, symbols=trial.symbols))
        for key, (_, value) in raw.exports(model.unit):
            if key in model.exact and value != model.exact[key]:
                return False
    return True


def verified(model, unit, symbol, target, residual):
    i = symbol.get('type')
    key = unit + '.' + symbol['name']
    is_type = symbol['kind'] == 18
    routine = symbol['kind'] in (9, 10, 11)
    if routine:
        group = [i]
    elif i in model.groups and (is_type or model.targets.keys().isdisjoint(model.groups[i])):
        group = model.groups[i]
    else:
        return
    for j in group:
        t = model.types[j]
        for label, ops in changes(model, t, residual):
            trial, exports = replay(model, unit, j, ops)
            value = trial.before.get(i) if is_type else exports[key][1]
            if value == target and compatible(model, trial, group, exports):
                yield label if routine else t['name'] + '.' + label


def new_cycles(model, unit):
    """Test new references suggested by equal name-independent target sums."""
    buckets = defaultdict(list)
    for i in model.groups:
        if model.targets.get(i) is not None:
            buckets[(model.targets[i] - name_hash(model.types[i]['name'])) & MASK].append(i)
    answers = defaultdict(set)
    for ids in buckets.values():
        if len(ids) != 2:
            continue
        for src, dst in permutations(ids):
            t = model.types[src]
            other = model.types[dst]
            if other['kind'] != 7 or dst in model.groups[src]:
                continue
            sites = [(name, ('param', k, mode, dst))
                     for k, (name, mode, ref) in enumerate(t.get('params', []))
                     if model.types[ref]['kind'] == 7]
            sites += [(m['name'], ('field', k, dst)) for k, m in enumerate(t.get('members', []))
                      if m['kind'] == 13 and model.types[m['type']]['kind'] == 7]
            for name, op in sites:
                trial, exports = replay(model, unit, src, [op])
                if dst not in trial.groups[src]:
                    continue
                prefix = f"{t['name']}.{name} -> {other['name']}"
                residual = (model.targets[src] - trial.before[src]) & MASK
                proposals = set()
                if not residual and compatible(model, trial, ids, exports):
                    proposals.add(prefix)
                elif residual:
                    for j in ids:
                        node = trial.types[j]
                        for label, ops in changes(trial, node, residual):
                            final, exports = replay(trial, unit, j, ops)
                            if dst in final.groups[src] and compatible(model, final, ids, exports):
                                proposals.add(prefix + ', ' + node['name'] + '.' + label)
                for j in ids:
                    answers[j].update(proposals)
    return answers


def prepared_units(units, built, shipped):
    """Resolve imported targets and pin completed local types by index."""
    imports = defaultdict(set)
    targets = {}
    for unit, graph in units.items():
        by_index = defaultdict(set)
        exported = []
        for s in graph['symbols']:
            key = unit + '.' + s['name']
            if (s['kind'] == 18 and not s['name'].startswith('.')
                    and key in built and key in shipped):
                by_index[s['type']].add(shipped[key])
                exported.append((s, key))
        targets[unit] = {i: next(iter(values)) if len(values) == 1 else None
                         for i, values in by_index.items()}
        for s, key in exported:
            imports[s['name'], built[key]].update(by_index[s['type']])
    for unit, graph in units.items():
        types = [dict(t) for t in graph['types']]
        originals = {}
        for i, t in enumerate(types):
            key = t.get('name', ''), t.get('import')
            if key in imports and len(imports[key]) == 1:
                t['import'], = imports[key]
                if t['import'] != key[1]:
                    originals[i] = graph['types'][i]
        model = Dependencies(dict(graph, types=types), targets[unit])
        model.unit = unit
        model.original_imports = originals
        exports = dict(model.exports(unit))
        model.exact = {k: built[k] for k in exports if k in built and built[k] == shipped.get(k)}
        model.projected = {k: v for k, (_, v) in exports.items() if k in built and v == shipped.get(k)}
        yield unit, model, exports


def solve(units, built, shipped):
    """Return per-export results, preserving the class/metaclass relationship."""
    results = {}
    for unit, model, exports in prepared_units(units, built, shipped):
        cycles = new_cycles(model, unit)
        for s in model.symbols:
            key = unit + '.' + s['name']
            if key not in built or key not in shipped or built[key] == shipped[key]:
                continue
            kind, computed = exports[key]
            i = s.get('type')
            if s['kind'] == 18 and i in model.before:
                computed = model.before[i]
            residual = (shipped[key] - computed) & MASK
            matches = set()
            if residual and kind not in ('unit', 'method', 'anonymous type', 'resourcestring'):
                matches.update(verified(model, unit, s, shipped[key], residual))
                if s['kind'] == 18 and model.targets.get(i) == shipped[key]:
                    matches.update(cycles[i])
            results[key] = dict(kind=kind, residual=residual, candidates=sorted(matches))
    return results
