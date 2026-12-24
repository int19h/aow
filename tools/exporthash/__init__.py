"""Delphi 3.02 package declaration hashes, modulo 2**32.

Input is a unit's resolved declaration graph (see frontend.py). Type indices
are local to the unit. An imported DCU type carries its defining unit's
fingerprint. No linker names or hash suffixes are needed to evaluate a unit.
"""

MASK = 0xffffffff
PARAM_MODES = (1, 2)


def _salts():
    n = 1
    for _ in range(44):
        n = (1664525 * n + 1) & MASK
        yield n


_s = list(_salts())
SYMBOL, TYPE = _s[:22], _s[22:]
SYMBOL[18] = 0
SYMBOL[10] = SYMBOL[11] = SYMBOL[9]


def name_hash(name):
    """Identifiers use the declaration's original bytes, including case."""
    if isinstance(name, int):
        return name
    h = 0
    for c in name:
        h = (17 * h + ord(c)) & MASK
    return h


def signature(result, convention, params):
    h = result + 59 * convention
    for mode, value in params:
        if mode not in PARAM_MODES:
            break
        h = 5 * (h + SYMBOL[mode] + value) & MASK
    return h & MASK


def member_hash(member, value):
    if 'access' in member:
        read, write, stored = map(name_hash, member['access'])
        term = read + 3 * write + 5 * stored
    else:
        term = value + (member['offset'] if member['kind'] == 13 else member['slot'])
    return 5 * (SYMBOL[member['kind']] + member['flags'] + term) & MASK


def type_name(name):
    return '' if name.startswith('.') else name


def require(node, *fields):
    for field in fields:
        if field not in node:
            raise ValueError(f'missing {field} on declaration {node.get("name", "")!r}')


def normalized_type(index, node):
    """Canonicalize compiler sentinels before evaluation or search."""
    t = dict(node, name=type_name(node.get('name', '')))
    if 'import' in t:
        t.setdefault('kind', None)
        return t
    kind = t.get('kind')
    if kind is None:
        raise ValueError(f'type {index} has no kind or imported fingerprint')
    if 1 <= kind <= 5:
        require(t, 'bounds', 'size')
        if t.get('base') == index:
            del t['base']
    if kind == 10:
        require(t, 'format')
    if kind == 12:
        require(t, 'size')
    if kind == 16:
        require(t, 'index', 'element')
    if kind == 9:
        require(t, 'result', 'convention')
        t['params'] = []
        for param in node.get('params', ()):
            if param[1] not in PARAM_MODES:
                break
            t['params'].append(list(param))
    if kind in (7, 15, 17, 18):
        t['members'] = [m if 'name' in m else dict(m, name='') for m in t.get('members', ())]
        for member in t['members']:
            require(member, 'kind', 'flags')
            if 'access' not in member:
                require(member, 'type', 'offset' if member['kind'] == 13 else 'slot')
        if kind != 7:
            t.pop('implements', None)
    return t


class Model:
    def __init__(self, unit):
        require(unit, 'types')
        self.types = [normalized_type(i, t) for i, t in enumerate(unit['types'])]
        self.symbols = unit.get('symbols', [])
        for s in self.symbols:
            require(s, 'kind', 'name')
            if s['kind'] in (0, 4, 6, 7, 8, 9, 10, 11, 18):
                require(s, 'type')
            if s['kind'] == 21:
                require(s, 'referenced')
        self.values = {}
        self.pending = []
        self.depth = {}
        self.low = 0
        self.total = 0

    def routine(self, t):
        if t['kind'] == 0:
            return 0
        require(t, 'result', 'convention', 'params')
        return signature(self.type(t['result']), t['convention'],
                         ((mode, self.type(i)) for _, mode, i in t['params']))

    def member(self, m):
        return member_hash(m, 0 if 'access' in m else self.type(m['type']))

    def body(self, t):
        kind = t['kind']
        h = TYPE[kind]
        if 1 <= kind <= 5:
            lo, hi = t['bounds']
            h += t['size'] + 23 * (17 * lo + hi)
        if kind in (1, 2, 3, 4, 5, 6, 8, 11, 20) and 'base' in t:
            h += self.type(t['base'])
        if kind == 16:
            h += 41 * self.type(t['index']) + self.type(t['element'])
        elif kind == 10:
            h += sum(t['format'])
        elif kind == 12:
            h += t['size']
        elif kind == 9:
            h += self.routine(t)
        elif kind in (7, 15, 17, 18):
            impl = members = 0
            for i, offset in t.get('implements', ()):
                impl = 43 * (impl + self.type(i) + offset) & MASK
            for m in t['members']:
                members = (5 * members + self.member(m)) & MASK
            h += impl + members
        return h & MASK

    def type(self, i):
        t = self.types[i]
        if 'import' in t:
            return t['import']
        if not t['name']:
            return self.body(t)
        if i in self.values:
            if i in self.depth:
                self.low = min(self.low, self.depth[i])
            return self.values[i]

        # A back edge sees only the spelling of the unfinished type.
        # At the root of a recursive group, each pending name receives
        # the sum of the group's bodies. Declaration order matters.
        self.values[i] = name_hash(t['name'])
        low, total = self.low, self.total
        self.depth[i] = self.low = len(self.pending)
        self.pending.append(i)
        self.total = 0
        body = self.body(t)
        if self.depth[i] > self.low:
            self.low = min(low, self.low)
            self.total += total + body
        else:
            group = self.pending[self.depth[i]:]
            while True:
                j = self.pending.pop()
                del self.depth[j]
                self.values[j] = (self.values[j] + body + self.total) & MASK
                if j == i:
                    break
            self.complete(group)
            self.low, self.total = low, total
        return self.values[i]

    def complete(self, group):
        """Hook for observing or substituting a completed recursive group."""

    def exports(self, unit_name):
        for s in self.symbols:
            kind = s['kind']
            value = SYMBOL[kind]
            label = 'constant'
            if kind == 12:
                # This dispatch arm skips even the common symbol salt.
                value, label = 0, 'unit'
            elif kind in (9, 10, 11):
                t = self.types[s['type']]
                label = 'method' if t.get('method') else 'routine'
                if not t.get('method'):
                    value += self.routine(t)
            elif kind in (0, 4, 6, 7, 8, 18):
                t = self.types[s['type']]
                value += self.type(s['type'])
                if kind in (4, 6):
                    value += name_hash(s.get('constant', 0))
                label = {0: 'variable', 7: 'metaclass', 8: 'typed constant'}.get(kind, label)
                if kind == 18:
                    label = {7: 'class', 9: 'procedural type', 15: 'interface',
                             17: 'record'}.get(t['kind'], 'type')
            if kind == 21:
                value += 0x7e60 if s['referenced'] else SYMBOL[kind] - 1
                label = 'resourcestring'
            if kind == 18 and s['name'].startswith('.'):
                value, label = MASK, 'anonymous type'
            if s['name'].casefold() == unit_name.casefold():
                value, label = 0, 'unit'
            yield unit_name + '.' + s['name'], (label, value & MASK)


def predict(units):
    return {name: pair for unit, graph in units.items()
            for name, pair in Model(graph).exports(unit)}
