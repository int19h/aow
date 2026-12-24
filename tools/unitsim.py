"""Simulate the unit orders dcc32 3.02 gives a module.

Two orders come from the compiler's walk over `uses` clauses:

* T, the unit table: a depth-first post-order from the roots in written
  order, through each unit's interface `uses` and then its implementation
  `uses` in written order.
* L, the layout order: the order in which units finish compiling. It equals
  T unless a cycle runs through an implementation `uses`; then a unit whose
  implementation needs a unit whose interface is still open is suspended
  and finishes later (simulate()).

That is a plain build. In a module linked with its units in memory (AoW.exe,
`warm_link_v1` in the manifest) no unit is compiled: L is then the order in
which the walk of each unit's lists ends (simulate_loaded()), and T reads
every list backwards. doc/unit-order.md explains both.

The graph is read from the sources the compiler was given: the build's
source snapshot, its unit search order and its defines (build.json).
Conditional directives around a clause are evaluated, include files are
expanded, comments and strings are removed. Units of required packages and
units without source are leaves; they are not modelled, and every report
lists them with their observed positions.

    python tools/unitsim.py BUILD MODULE              print the graph inputs and both orders
    python tools/unitsim.py BUILD check [MODULE ...]  compare with the build's own T and L
"""
import argparse
import json
import re
import sys
from pathlib import Path


class CycleError(Exception):
    pass


def simulate(uses, roots):
    """The earlier model (v7, kept for comparison): (layout order L, unit table order T)."""
    state = {}
    owner = {}
    stack = []
    waiting = {}
    layout = []

    def blocked(w):
        i = next(i for i, f in enumerate(stack) if f[0] == w)
        for f in stack[i + 1:]:
            if f[1] == 'impl':
                return (w, f[0])
        raise CycleError(w)

    def drive(head, g):
        for sig in g:
            if sig[1] == head:
                waiting.setdefault(sig[0], []).append((head, g))
                return
            yield sig

    def require(v):
        while True:
            st = state.get(v)
            if st is None:
                yield from drive(v, unit(v))
                return
            if st == 'intf':
                yield blocked(v)
                continue
            return

    def unit(u):
        me = object()
        owner[u] = me
        frame = [u, 'intf']
        state[u] = 'intf'
        stack.append(frame)
        dead = []

        def step(gen):
            for sig in gen:
                stack.remove(frame)
                if frame[1] == 'intf':
                    state[u] = None
                yield sig
                if frame[1] == 'intf':
                    if state.get(u) is None and owner[u] is me:
                        state[u] = 'intf'
                    else:
                        dead.append(1)
                stack.append(frame)
        for v in uses[u][0]:
            if v in uses:
                yield from step(require(v))
            if dead:
                stack.remove(frame)
                return
        frame[1] = 'impl'
        state[u] = 'impl'
        for v in uses[u][1]:
            if v in uses:
                yield from step(require(v))
        state[u] = 'done'
        layout.append(u)
        for head, g in reversed(waiting.pop(u, [])):
            yield from step(drive(head, g))
        stack.remove(frame)

    for r in roots:
        if r in uses and state.get(r) is None:
            for sig in drive(r, unit(r)):
                raise CycleError(sig)

    table, seen = [], set()

    def visit(u):
        if u in seen or u not in uses:
            return
        seen.add(u)
        for v in uses[u][0] + uses[u][1]:
            visit(v)
        table.append(u)
    for r in roots:
        visit(r)
    return layout, table


def simulate_v8(uses, roots, pre=(), started=None, starts=None):
    """The reference model of compile order: (layout traversal L, diagnostic postorder of the L graph).

    uses: {unit: (interface list, implementation list)} in the L direction. pre: the external units (of
    required packages and linked library units), each emitted to L once when it is first required, before its
    own requirements are followed. Suspended segments form one last-in, first-out stack. A frame resumes only
    segments above its entry depth and stops when the top segment is blocked."""
    state = {}
    owner = {}
    stack = []
    pending = []
    layout = []

    def drive(head, gen):
        for sig in gen:
            if sig[1] == head:
                pending.append((sig[0], head, gen))
                return
            yield sig

    def require(v):
        while state.get(v) == 'intf':
            i = next(i for i, frame in enumerate(stack) if frame[0] == v)
            for unit_name, phase in stack[i + 1:]:
                if phase == 'impl':
                    yield v, unit_name
                    break
            else:
                raise CycleError(v)
        if state.get(v) is None:
            yield from drive(v, unit(v))

    def unit(u):
        mark = len(pending)
        me = object()
        owner[u] = me
        if starts is not None:
            starts.append(u)
        if u in pre and u not in layout:
            layout.append(u)
            if started is not None:
                started.append(u)
        frame = [u, 'intf']
        state[u] = 'intf'
        stack.append(frame)
        dead = False

        def step(gen):
            nonlocal dead
            for sig in gen:
                popped = stack.pop()
                assert popped is frame
                if frame[1] == 'intf':
                    state[u] = None
                yield sig
                if frame[1] == 'intf':
                    if state.get(u) is None and owner[u] is me:
                        state[u] = 'intf'
                    else:
                        dead = True
                stack.append(frame)

        for v in uses[u][0]:
            if v in uses:
                yield from step(require(v))
            if dead:
                break
        if not dead:
            frame[1] = 'impl'
            state[u] = 'impl'
            for v in uses[u][1]:
                if v in uses:
                    yield from step(require(v))
            state[u] = 'done'
            if u not in pre:
                layout.append(u)
        while len(pending) > mark and state.get(pending[-1][0]) == 'done':
            target, head, gen = pending.pop()
            yield from step(drive(head, gen))
        popped = stack.pop()
        assert popped is frame

    for r in roots:
        if r in uses and state.get(r) is None:
            for sig in drive(r, unit(r)):
                raise CycleError(sig)
    assert not pending and not stack

    table, seen = [], set()

    def visit(u):
        if u in seen or u not in uses:
            return
        seen.add(u)
        for v in uses[u][0] + uses[u][1]:
            visit(v)
        table.append(u)
    for r in roots:
        visit(r)
    return layout, table


def simulate_loaded(uses, roots):
    """The unit orders of a link that finds every unit in the compiler's memory: (layout order L, unit table order T).

    uses: {unit: (interface list, implementation list)} in the order of the lists in memory, which is the written
    order for a unit that was read from its DCU or package. L: a unit is moved to the end when the walk of its
    lists ends. It counts as checked from the start of its implementation part on, so a unit that is asked for
    again while its interface part is walked is walked a second time, inside the first, and keeps the place of the
    outer walk. T: a depth-first post-order that reads each list from its end."""
    checked, layout = set(), []

    def place(u):
        intf, impl = uses[u]
        for v in intf:
            if v in uses and v not in checked:
                place(v)
        checked.add(u)
        for v in impl:
            if v in uses and v not in checked:
                place(v)
        if u in layout:
            layout.remove(u)
        layout.append(u)
    for r in roots:
        if r in uses and r not in checked:
            place(r)
    return layout, predict_table({u: (a[::-1], c[::-1]) for u, (a, c) in uses.items()}, {}, roots)[2:]


# ---------------------------------------------------------------- source reading

PREDEFINED = {'VER100', 'WIN32', 'CPU386'}
SWITCH_DEFAULTS = {'A': True, 'B': False, 'C': True, 'D': True, 'H': True, 'I': True, 'J': True, 'L': True,
                   'M': False, 'O': True, 'P': True, 'Q': False, 'R': False, 'T': False, 'U': False, 'V': True,
                   'W': False, 'X': True, 'Y': True, 'Z': False}
TOKEN = re.compile(r"""
    (?P<dir>\{\$[^}]*\}|\(\*\$.*?\*\))
  | (?P<comment>\{[^}]*\}|\(\*.*?\*\)|//[^\n]*)
  | (?P<string>(?:'[^'\n]*'|\#\d+|\#\$[0-9A-Fa-f]+)+)
  | (?P<ident>[A-Za-z_][A-Za-z0-9_]*)
  | (?P<punct>[;,.])
  | (?P<other>[^\sA-Za-z_;,.'{(/]+|[(/])
  | (?P<space>\s+)
""", re.S | re.X)


class SourceError(Exception):
    pass


class Reader:
    """Tokens of one Pascal file after directives: conditionals evaluated, includes expanded."""

    def __init__(self, defines, find_include):
        self.defines = set(d.upper() for d in defines)
        self.find_include = find_include
        self.notes = []

    def tokens(self, path, depth=0):
        if depth > 16:
            raise SourceError('include nesting too deep at %s' % path)
        text = Path(path).read_text(encoding='latin1')
        skip = []           # stack of (active, taken) for conditional blocks
        for m in TOKEN.finditer(text):
            kind = m.lastgroup
            if kind in ('space', 'comment'):
                continue
            active = all(a for a, t in skip)
            if kind == 'dir':
                body = m.group()[2:-1] if m.group().startswith('{') else m.group()[3:-2]
                word = re.match(r'\s*(\w+)\s*(.*)', body, re.S)
                if not word:
                    continue
                name, arg = word[1].upper(), word[2].strip()
                arg1 = arg.split()[0] if arg.split() else ''
                if name in ('IFDEF', 'IFNDEF'):
                    value = arg1.upper() in self.defines
                    skip.append([value if name == 'IFDEF' else not value, None])
                    skip[-1][1] = skip[-1][0]
                elif name == 'IFOPT':
                    switch = re.match(r'([A-Z])([+-])', arg1.upper())
                    if not switch or switch[1] not in SWITCH_DEFAULTS:
                        raise SourceError('unsupported $IFOPT %s in %s' % (arg1, path))
                    value = SWITCH_DEFAULTS[switch[1]] == (switch[2] == '+')
                    self.notes.append('$IFOPT %s taken as %s by default switches in %s' % (arg1, value, Path(path).name))
                    skip.append([value, value])
                elif name == 'ELSE':
                    if not skip:
                        raise SourceError('$ELSE without $IF in %s' % path)
                    skip[-1][0] = not skip[-1][1]
                elif name == 'ENDIF':
                    if not skip:
                        raise SourceError('$ENDIF without $IF in %s' % path)
                    skip.pop()
                elif not active:
                    continue
                elif name == 'DEFINE':
                    self.defines.add(arg1.upper())
                elif name == 'UNDEF':
                    self.defines.discard(arg1.upper())
                elif name in ('I', 'INCLUDE') and arg1 and arg1[0] not in '+-':
                    target = self.find_include(arg.strip().strip("'"), Path(path))
                    if target is None:
                        raise SourceError('include %s not found from %s' % (arg, path))
                    yield from self.tokens(target, depth + 1)
                continue
            if not active:
                continue
            yield kind, m.group()
        if skip:
            raise SourceError('unterminated conditional in %s' % path)


def clause(tokens, i):
    """Names of a uses/contains clause starting after its keyword at tokens[i]; (names, next index)."""
    names = []
    while i < len(tokens):
        kind, text = tokens[i]
        if kind == 'ident':
            name = text
            i += 1
            while i < len(tokens) and tokens[i][1] == '.' and tokens[i + 1][0] == 'ident':
                name += '.' + tokens[i + 1][1]
                i += 2
            location = None
            if i < len(tokens) and tokens[i][0] == 'ident' and tokens[i][1].lower() == 'in':
                location = tokens[i + 1][1].strip("'")
                i += 2
            names.append((name, location))
            continue
        if text == ',':
            i += 1
            continue
        if text == ';':
            return names, i + 1
        raise SourceError('unexpected %r in a uses clause' % text)
    raise SourceError('unterminated uses clause')


def unit_clauses(tokens):
    """(interface uses, implementation uses) of a unit's tokens, each [(name, in-path)]."""
    words = [(k, t.lower() if k == 'ident' else t) for k, t in tokens]
    try:
        start = next(i for i, (k, t) in enumerate(words) if k == 'ident' and t == 'interface')
        middle = next(i for i, (k, t) in enumerate(words) if i > start and k == 'ident' and t == 'implementation')
    except StopIteration:
        raise SourceError('no interface or implementation section')
    intf = clause(tokens, start + 2)[0] if words[start + 1] == ('ident', 'uses') else []
    impl = clause(tokens, middle + 2)[0] if middle + 1 < len(words) and words[middle + 1] == ('ident', 'uses') else []
    return intf, impl


def project_clauses(tokens):
    """{'kind', 'name', 'roots', 'requires'} of a .dpr or .dpk."""
    words = [(k, t.lower() if k == 'ident' else t) for k, t in tokens]
    kind = words[0][1]
    result = {'kind': kind, 'name': tokens[1][1], 'roots': [], 'requires': []}
    for i, (k, t) in enumerate(words):
        if k != 'ident':
            continue
        if kind == 'program' and t == 'uses' and not result['roots']:
            result['roots'] = clause(tokens, i + 1)[0]
        elif kind == 'package' and t == 'contains':
            result['roots'] = clause(tokens, i + 1)[0]
        elif kind == 'package' and t == 'requires':
            result['requires'] = [n for n, _ in clause(tokens, i + 1)[0]]
    return result


class Graph:
    """The unit graph of one module as dcc32 saw it."""

    def __init__(self, src, project, search, defines, provider_units=(), lookup_note=None, loaded=False):
        self.src = Path(src)
        self.loaded = loaded        # linked with every unit in the compiler's memory
        self.project = Path(project)
        self.search = [Path(p) for p in search]
        self.defines = set(defines) | PREDEFINED
        self.provider_units = {u.lower() for u in provider_units}
        self.reader = Reader(self.defines, self.find_include)
        self.files, self.ambiguous, self.leaves, self.notes = {}, {}, {}, []
        tokens = list(self.reader.tokens(self.project))
        self.info = project_clauses(tokens)
        self.located = {n.lower(): (self.project.parent / loc) for n, loc in self.info['roots'] if loc}
        self.roots = [n.lower() for n, _ in self.info['roots']]
        self.uses = {}
        self.names = {}
        pending = list(self.roots)
        while pending:
            u = pending.pop(0)
            if u in self.uses or u in self.leaves:
                continue
            path = self.resolve(u)
            if path is None:
                continue
            unit_reader = Reader(self.defines, self.find_include)
            intf, impl = unit_clauses(list(unit_reader.tokens(path)))
            self.notes += unit_reader.notes
            self.files[u] = path
            self.uses[u] = ([n.lower() for n, _ in intf], [n.lower() for n, _ in impl])
            for n, loc in intf + impl:
                self.names.setdefault(n.lower(), n)
                if loc:
                    self.located.setdefault(n.lower(), path.parent / loc)
                pending.append(n.lower())

    def find_include(self, name, including):
        for base in [including.parent, self.project.parent] + self.search:
            candidate = base / name
            if candidate.is_file():
                return candidate
            if not candidate.suffix and candidate.with_suffix('.pas').is_file():
                return candidate.with_suffix('.pas')
        return None

    def resolve(self, unit):
        """Source file of a unit, or None for a leaf (required package, no source)."""
        if unit in ('system', 'sysinit'):
            self.leaves[unit] = 'implicit'
            return None
        if unit in self.provider_units:
            self.leaves[unit] = 'imported'
            return None
        if unit in self.located:
            path = self.located[unit]
            if not path.is_file():
                raise SourceError('%s not found at %s' % (unit, path))
            return path
        found = []
        for base in [self.project.parent] + self.search:
            for candidate in base.glob('*'):
                if candidate.suffix.lower() == '.pas' and candidate.stem.lower() == unit and candidate.is_file():
                    found.append(candidate)
        unique = list(dict.fromkeys(p.resolve() for p in found))
        if not unique:
            self.leaves[unit] = 'no-source'
            return None
        if len(unique) > 1:
            self.ambiguous[unit] = [str(p) for p in unique]
        return found[0]

    def orders(self):
        return (simulate_loaded if self.loaded else simulate)(self.uses, self.roots)


def package_sources(src):
    """{package name lowercased: its .dpk} for the packages of the snapshot, import packages included."""
    found = {}
    for path in sorted(Path(src).rglob('*.dpk')):
        if 'obj' in path.relative_to(src).parts[:1]:
            continue
        tokens = list(Reader(set(), lambda n, i: None).tokens(path))
        found.setdefault(project_clauses(tokens)['name'].lower(), path)
    return found


def provider_units(requires, sources, defines=()):
    """Units contained in the required packages, and in the packages they require in turn: their
    compiled interfaces come with the package, so for this module they are leaves."""
    units, seen, pending = set(), set(), [r.lower() for r in requires]
    while pending:
        package = pending.pop(0)
        if package in seen or package not in sources:
            seen.add(package)
            continue
        seen.add(package)
        path = sources[package]
        info = project_clauses(list(Reader(set(defines) | PREDEFINED, lambda n, i: None).tokens(path)))
        units |= {n.lower() for n, _ in info['roots']}
        pending += [r.lower() for r in info['requires']]
    return units


def linked_loaded(info):
    """Whether a module's manifest entry says that it was linked with its units in the compiler's memory."""
    import buildgame
    return info.get('compile_recipe') == buildgame.WARM_LINK_RECIPE


def module_graph(build, module):
    """The graph of one module from a build directory's snapshot and manifest."""
    import modules
    build = Path(build)
    manifest = json.loads((build / 'build.json').read_text())
    info = manifest['build'][module]
    src = build / 'src'
    search = []
    for entry in info['search']:
        tree = entry['tree']
        # Paths are relative to the workspace's src parent (src/delphi3/...) or its out parent (out/...).
        if tree.startswith('delphi3'):
            search.append(src / tree[len('delphi3/'):] if tree != 'delphi3' else src)
        elif tree.startswith('out'):
            search.append(build / tree[len('out/'):] if tree != 'out' else build)
        else:
            search.append(src / tree)
    project = src / info['project']
    defines = set(info.get('defines', []))
    def local_include(name, including):
        candidate = including.parent / name
        return candidate if candidate.is_file() else None
    tokens = list(Reader(defines | PREDEFINED, local_include).tokens(project))
    head = project_clauses(tokens)
    if head['kind'] == 'package':
        required = head['requires']
    else:
        lu = next((a for a in info['arguments'] if a.startswith('-LU')), '-LU')
        required = [p for p in lu[3:].split(';') if p]
    sources = package_sources(src)
    sources.pop(head['name'].lower(), None)
    providers = provider_units(required, sources)
    return Graph(src, project, search, defines, providers, loaded=linked_loaded(info))


def table_names(rows):
    """Unit names of unit-table rows: `imported:Unit` for a row whose routine is an imported thunk,
    None for a row that nothing names."""
    table = []
    for row in rows:
        symbol = row['init_symbol']
        if symbol is None:
            table.append(None)
        elif '!' in symbol:
            table.append('imported:' + symbol.split('!', 1)[1].split('.', 1)[0])
        else:
            # an own unit's initialization: `Unit` from the map, or the export `Unit.Unit@hash`
            name = re.sub(r'@[0-9A-Fa-f]{8}$', '', symbol)
            parts = name.split('.')
            table.append(parts[0] if len(parts) == 2 and parts[0].lower() == parts[1].lower() else name)
    return table


def observed_orders(image, map_path):
    """T and L of a built module: unit-table rows by name, CODE segments by unit, in order."""
    import buildgame
    table = table_names(buildgame.initialization_table(Path(image)))
    layout = []
    text = Path(map_path).read_text(encoding='latin1')
    for m in re.finditer(r'^ 0001:[0-9A-F]{8} [0-9A-F]{8} C=CODE\s+S=\S+\s+G=\S+\s+M=(\S+)', text, re.M):
        if m[1] not in layout:
            layout.append(m[1])
    return table, layout


# ---------------------------------------------------------------- compiled uses lists

UNIT_MAGIC = b'\x41\x86\x51\x44'


def _parse_unit(b, i):
    """From a source record at i: (unit name, interface list, implementation list) as stored."""
    name, intf, impl = None, [], []
    while i < len(b):
        t = b[i]
        if t in (0x70, 0x71):
            n = b[i + 1]
            src = b[i + 2:i + 2 + n].decode('latin1')
            flag = b[i + 2 + n + 4]
            i += 2 + n + 4 + 1
            if flag == 0 and name is None:     # the main source; include files carry other flags
                name = re.split(r'[\\/]', src)[-1].rsplit('.', 1)[0]
        elif t in (0x64, 0x65):
            n = b[i + 1]
            (intf if t == 0x64 else impl).append(b[i + 2:i + 2 + n].decode('latin1'))
            i += 2 + n + 4
        elif t == 0x6e:
            i += 2 + b[i + 1] + 5
        elif 0x66 <= t <= 0x6f:
            i += 2 + b[i + 1] + 4
        elif t in (0x63, 0x00):
            i += 1
        else:
            break
    return name, intf, impl


def stored_lists(path):
    """{unit: (interface list, implementation list)} as stored in a Delphi 3 .dcu or .dcp: no direction is
    assumed (dcc32 3.02 stores each list reversed; Borland's vcl30.dcp holds written order)."""
    b = Path(path).read_bytes()
    out = {}
    for m in re.finditer(re.escape(UNIT_MAGIC), b):
        j = b.find(b'\x70', m.start() + 8, m.start() + 40)
        if j < 0:
            continue
        name, intf, impl = _parse_unit(b, j)
        if name and name.lower() not in out:
            out[name.lower()] = ([u.lower() for u in intf], [u.lower() for u in impl])
    return out


class Compiled:
    """The graph of a built module from the lists the compiler stored: its own units (the build's DCUs, each list
    reversed to logical order), the units of its required packages (their DCPs) and the library units linked into
    it (the compiler's LIB DCUs), with the roots of its project file."""

    def __init__(self, build, module):
        import modules
        build = Path(build)
        self.module = module
        graph = module_graph(build, module)
        self.roots = graph.roots
        self.program = module in modules.PROGRAMS
        self.own = {}
        for f in sorted((build / 'dcu' / module).glob('*.dcu')):
            for u, lists in stored_lists(f).items():
                if u != module.lower():
                    self.own.setdefault(u, lists)
        self.provided, self.problems = {}, []
        self.precompiled_table_units = set()
        manifest = json.loads((build / 'build.json').read_text())
        info = manifest['build'][module]
        self.loaded = linked_loaded(info)
        import buildgame
        seed_problems, valid_seeds = buildgame.validate_two_stage_seeds(
            build, module, manifest, require_logs=bool(info.get('log_sha256')))
        self.problems.extend(seed_problems)
        for unit_low in sorted(valid_seeds):
            if unit_low not in self.own:
                self.problems.append('precompiled seed %s missing from compiled units' % unit_low)
                continue
            if self.own[unit_low][1]:
                self.problems.append('precompiled seed %s has non-empty implementation uses' % unit_low)
                continue
            self.precompiled_table_units.add(unit_low)
        project = build / 'src' / info['project']

        def local_include(name, including):
            candidate = including.parent / name
            return candidate if candidate.is_file() else None
        head = project_clauses(list(Reader(set(info.get('defines', [])) | PREDEFINED, local_include).tokens(project)))
        sources = package_sources(build / 'src')
        required = head['requires'] if head['kind'] == 'package' else [
            p for p in next((a for a in info['arguments'] if a.startswith('-LU')), '-LU')[3:].split(';') if p]
        lib = modules.DELPHI / 'LIB'
        seen, pending = set(), [r.lower() for r in required]
        while pending:
            package = pending.pop(0)
            if package in seen:
                continue
            seen.add(package)
            path = next((p for p in (build / (package + '.dcp'), build / 'imports' / (package + '.dcp'))
                         if p.is_file()), None) or next((p for p in lib.glob('*') if p.name.lower() == package + '.dcp'), None)
            if path is None:
                self.problems.append('no DCP for %s' % package)
                continue
            for u, lists in stored_lists(path).items():
                self.provided.setdefault(u, lists)
            if package in sources:
                # the packages a provider requires in turn
                info_p = project_clauses(list(Reader(PREDEFINED, lambda n, i: None).tokens(sources[package])))
                pending += [r.lower() for r in info_p['requires']]
        self.library = {}
        lib_files = {p.stem.lower(): p for p in lib.glob('*') if p.suffix.lower() == '.dcu'}
        pending = [u for lists in self.own.values() for u in lists[0] + lists[1]]
        while pending:
            u = pending.pop()
            if u in self.own or u in self.provided or u in self.library or u in ('system', 'sysinit'):
                continue
            if u not in lib_files:
                self.problems.append('no compiled file for %s' % u)
                continue
            lists = stored_lists(lib_files[u]).get(u)
            if lists is None:
                self.problems.append('no lists in %s' % lib_files[u])
                continue
            self.library[u] = lists
            pending += lists[0] + lists[1]

    def external(self):
        return {**self.library, **self.provided}

    def logical(self):
        """Own units' lists in logical (written) order."""
        return {u: (a[::-1], c[::-1]) for u, (a, c) in self.own.items()}

    def table_own(self):
        """Own units' T-walk lists: stored DCU order for the units that the link read from a DCU (all of them in a link
        with the units in memory, else the verified precompiled standalone seeds), logical order otherwise."""
        if self.loaded:
            return dict(self.own)
        out = self.logical()
        for u in self.precompiled_table_units:
            if u in self.own:
                out[u] = self.own[u]
        return out

    def table(self):
        return predict_table(self.table_own(), self.external(), self.roots, self.program)

    def layout(self, started=None):
        project = None if self.program else self.module
        if self.loaded:
            return predict_loaded_layout(self.logical(), self.external(), self.roots, project)
        return predict_layout(self.logical(), self.external(), self.roots, project, started)

    def packageinfo(self):
        return predict_packageinfo(self.own, self.roots, self.table(), self.module, self.loaded)


IMPLICIT = ('system', 'sysinit')


def predict_table(own, external, roots, program=False):
    """T: SysInit, System, then a post-order from the roots; own units through their logical lists, external units
    (required packages, linked library units) through their stored lists; a program ends with its unnamed row."""
    out, seen = ['sysinit', 'system'], set(IMPLICIT)

    def visit(u):
        if u in seen or (u not in own and u not in external):
            return
        seen.add(u)
        a, c = own[u] if u in own else external[u]
        for v in a + c:
            visit(v)
        out.append(u)
    for r in roots:
        visit(r)
    if program:
        out.append(None)
    return out


def predict_layout(own, external, roots, project, started=None):
    """L: System, SysInit, then the compile model (simulate_v8) over the own logical lists and the external stored
    lists reversed, each external unit emitted when it is first required; the project block last (None for a
    program, whose block belongs to its unnamed final row)."""
    ext = {u: (a[::-1], c[::-1]) for u, (a, c) in external.items()}
    uses = {u: ([v for v in a if v not in IMPLICIT], [v for v in c if v not in IMPLICIT])
            for u, (a, c) in {**ext, **own}.items()}
    layout, _ = simulate_v8(uses, [r for r in roots if r in uses], pre=set(ext), started=started)
    return ['system', 'sysinit'] + layout + [project.lower() if project else None]


def predict_loaded_layout(own, external, roots, project):
    """L of a link with every unit in memory: System, SysInit, then simulate_loaded over the written lists of all
    units (external: stored lists, as in predict_layout), the project block last."""
    uses = {u: ([v for v in a if v not in IMPLICIT], [v for v in c if v not in IMPLICIT])
            for u, (a, c) in {**{u: (a[::-1], c[::-1]) for u, (a, c) in external.items()}, **own}.items()}
    return ['system', 'sysinit'] + simulate_loaded(uses, roots)[0] + [project.lower() if project else None]


def predict_packageinfo(own_stored, roots, table, project, loaded=False):
    """P: a pre-order walk. The project first; then its list of units from the end: the contained written roots,
    followed by the contained units that the project does not name in the order of T, because the walk that writes T
    adds them to the list. A unit's successors are its implementation list, then its interface list as they are in
    memory, contained units only. In memory a unit compiled in the run has the stored order with SysInit after the
    interface list; a unit read from its DCU (loaded) has the reverse, SysInit before it."""
    top = [r for r in roots if r in own_stored] + [u for u in table if u in own_stored and u not in roots]
    out, seen = [project.lower()], set()

    def visit(u):
        if u in seen:
            return
        out.append(u)
        seen.add(u)
        if u == 'sysinit':
            return
        a, c = own_stored[u]
        for x in c[::-1] + ['sysinit'] + a[::-1] if loaded else c + a + ['sysinit']:
            if x in own_stored or x == 'sysinit':
                visit(x)
    for r in reversed(top):
        visit(r)
    visit('sysinit')            # of the project itself: seen before unless it contains no unit
    return out


def first_difference(a, b):
    for i, (x, y) in enumerate(zip(a, b)):
        if x != y:
            return i
    return None if len(a) == len(b) else min(len(a), len(b))


def compare(graph, table, layout):
    """Simulated against observed orders, both reduced to the source rows the model predicts."""
    sim_layout, sim_table = graph.orders()
    modelled = set(graph.uses)
    result = {}
    for key, simulated, observed in (('T', sim_table, table), ('L', sim_layout, layout)):
        projected = [u.lower() for u in observed if u and u.lower() in modelled]
        others = [(i, u) for i, u in enumerate(observed) if not u or u.lower() not in modelled]
        first = first_difference(simulated, projected)
        result[key] = {'equal': first is None, 'source_rows': len(projected), 'not_modelled': len(others),
                       'first_difference': first,
                       'simulated_row': simulated[first] if first is not None and first < len(simulated) else None,
                       'observed_row': projected[first] if first is not None and first < len(projected) else None,
                       'missing': sorted(modelled - {u.lower() for u in observed if u})}
    return result


def check(build, names):
    """Simulated T and L against the build's own T and L, source rows only."""
    build = Path(build)
    out = {}
    for name in names:
        import modules
        image = build / (name + ('.exe' if name in modules.PROGRAMS else '.dpl'))
        try:
            graph = module_graph(build, name)
        except (SourceError, CycleError) as error:
            out[name] = {'error': '%s: %s' % (type(error).__name__, error)}
            continue
        table, layout = observed_orders(image, build / (name + '.map'))
        out[name] = compare(graph, table, layout)
        out[name]['ambiguous'] = graph.ambiguous
        out[name]['notes'] = sorted(set(graph.notes))
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('build', type=Path)
    parser.add_argument('module', nargs='+', help='a module, or `check` followed by modules (default all)')
    args = parser.parse_args(argv)
    if args.module[0] == 'check':
        import modules
        names = args.module[1:] or modules.PACKAGES + modules.PROGRAMS
        result = check(args.build, names)
        status = 0
        for name in names:
            r = result[name]
            if 'error' in r:
                print('%-9s %s' % (name, r['error']))
                status = 1
                continue
            line = []
            for key in ('T', 'L'):
                x = r[key]
                if x['equal']:
                    line.append('%s equal on %d source rows, %d rows not modelled' % (key, x['source_rows'], x['not_modelled']))
                else:
                    line.append('%s differs at source row %d (simulated %s, built %s)' % (
                        key, x['first_difference'], x['simulated_row'], x['observed_row']))
                    status = 1
            print('%-9s %s' % (name, '; '.join(line)))
        return status
    graph = module_graph(args.build, args.module[0])
    layout, table = graph.orders()
    print(json.dumps({'roots': graph.roots, 'leaves': graph.leaves, 'ambiguous': graph.ambiguous,
                      'notes': graph.notes, 'T': table, 'L': layout}, indent=2))


if __name__ == '__main__':
    sys.exit(main())
