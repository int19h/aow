"""Fit the hash of a declaration that is not recovered yet by a computed name.

A fit is a stopgap, not a recovery (README.md, "Fits"). Its name always holds HashFit_h and eight characters:

* class: `private FHashFit_hXXXXXXXX: THashFit; public property HashFit: THashFit read FHashFit_hXXXXXXXX;` before
  the `end` of the class. THashFit is an empty record of size zero, so the class keeps its layout, code and records.
* record without an export: a last field `HashFit: THashFit_hXXXXXXXX`.
* any other place: a type name with the suffix that somebody put there by hand, such as `P: PHashFit_hXXXXXXXX`
  instead of `P: Pointer`. This module only computes its characters.

plan DIR    list the wrong declarations of a capture (tools/exporthash.py capture)
place DIR   add the fits that are needed to the source, with a provisional name, and remove those that are not
solve DIR   write the final names; DIR is a capture of the source with every fit in place
"""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import re

from . import MASK, Model, SYMBOL, name_hash, predict, signature

ALPHABET = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ'
LENGTH = 8
MARK = re.compile(r'HashFit_h([0-9A-Z]{8})\b')
FIELD = re.compile(r'FHashFit_h[0-9A-Z]{8}$')
NOTE = '{ Name suffix fitted to the export hash: the original declaration is not known. }'
CLASS_FIT = re.compile(r'private FHashFit_h([0-9A-Z]{8}): THashFit; public property HashFit: THashFit '
                       r'read FHashFit_h\1; (end;) ' + re.escape(NOTE))
RECORD_FIT = re.compile(r'(?:; )?HashFit: THashFit_h[0-9A-Z]{8}(?:; |(?=\)))')
BASE = re.compile(r'_HashFit_h[0-9A-Z]{8}$')      # a renamed type: its own name stays in front


def suffix(target, prefix):
    """Eight characters such that name_hash(prefix + characters) is target."""
    low = [ord(c) for c in ALPHABET]
    rest = (target - name_hash(prefix) * pow(17, LENGTH, 1 << 32)) & MASK
    span = lambda n, c: c * (17 ** n - 1) // 16
    while rest <= span(LENGTH, max(low)):
        found = _digits(rest, LENGTH, low, span)
        if found is not None:
            assert name_hash(prefix + found) == target
            return found
        rest += 1 << 32
    raise ValueError('no suffix for %08X' % target)


def _digits(value, n, low, span):
    if n == 0:
        return '' if value == 0 else None
    weight = 17 ** (n - 1)
    for c in low:
        rest = value - c * weight
        if span(n - 1, min(low)) <= rest <= span(n - 1, max(low)):
            tail = _digits(rest, n - 1, low, span)
            if tail is not None:
                return chr(c) + tail
    return None


class Evaluator(Model):
    """Evaluate a unit with the original's fingerprint for every type whose original fingerprint is known."""

    def __init__(self, unit, targets=(), imports=()):
        super().__init__(unit)
        self.targets, self.imports = dict(targets), dict(imports)
        self.residual, self.group = {}, {}

    def type(self, i):
        if 'import' in self.types[i]:
            return self.imports.get(i, self.types[i]['import'])
        return super().type(i)

    def complete(self, group):
        delta = {(self.targets[i] - self.values[i]) & MASK for i in group if i in self.targets}
        for i in group:
            self.group[i] = group
            if i in self.targets:
                self.residual[i] = (self.targets[i] - self.values[i]) & MASK
        for i in group:
            if i in self.targets:
                self.values[i] = self.targets[i]
            elif len(delta) == 1:
                self.values[i] = (self.values[i] + next(iter(delta))) & MASK

    def all(self):
        for i, t in enumerate(self.types):
            if t['name'] and 'import' not in t:
                self.type(i)
        return self


def bare(unit):
    """The unit without its class and record fits."""
    types = []
    for t in unit['types']:
        members = t.get('members')
        if members:
            keep = [m for m in members if not (FIELD.match(str(m.get('name', ''))) or m.get('name') == 'HashFit')]
            t = dict(t, members=keep)
        types.append(t)
    return dict(unit, types=types)


def is_fit(t):
    return bool(MARK.search(t.get('name') or ''))


class Analysis:
    """The declarations of all units, each measured with the original's fingerprints for the types that it names.

    shipped maps 'Unit.Name' to the export hash of the original, known maps types without an export to fingerprints
    that were measured through their users. A name that carries a fit counts as unknown.
    """

    def __init__(self, units, shipped, known=()):
        self.units, self.shipped, self.known = units, shipped, dict(known)
        self.plain, self.bare, self.full = {}, {}, {}
        self.defined = {}
        for name, unit in units.items():
            plain = Evaluator(unit).all()
            self.plain[name] = plain
            targets = self._targets(name, unit)
            for store, graph in ((self.bare, bare(unit)), (self.full, unit)):
                store[name] = Evaluator(graph, targets, self._imports(unit, store)).all()
            for i, t in enumerate(unit['types']):
                if t.get('name') and 'import' not in t:
                    self.defined.setdefault((t['name'], plain.values[i]), (name, i))

    def _targets(self, name, unit):
        targets = {}
        for s in unit['symbols']:
            key = name + '.' + s['name']
            if s['kind'] == 18 and not s['name'].startswith('.') and key in self.shipped:
                if 'import' not in unit['types'][s['type']]:
                    targets[s['type']] = (self.shipped[key] - SYMBOL[18]) & MASK
        for i, t in enumerate(unit['types']):
            if 'import' not in t:
                key = name + '.' + (t.get('name') or '')
                value = self.known.get(key, self.known.get(BASE.sub('', key)))
                if value is not None:
                    targets[i] = value
        return targets

    def _imports(self, unit, store):
        found = {}
        for i, t in enumerate(unit['types']):
            source = self.defined.get((t.get('name'), t.get('import'))) if 'import' in t else None
            if source:
                found[i] = store[source[0]].values[source[1]]
        return found

    def wrong_groups(self, evaluators):
        """(unit, [type indices]) of every recursive group that has another fingerprint than the original."""
        for name, e in evaluators.items():
            seen = set()
            for i, value in sorted(e.residual.items()):
                group = tuple(e.group[i])
                if value and group not in seen:
                    seen.add(group)
                    if len({e.residual[j] for j in group if j in e.residual}) > 1:
                        raise ValueError('%s: %s are separate groups in the original' % (
                            name, ', '.join(e.types[j]['name'] for j in group if j in e.residual)))
                    yield name, list(group)

    def symbol(self, name, s, evaluator=None):
        """The export hash of a routine or variable."""
        e = evaluator or self.full[name]
        t, value = e.types[s['type']], SYMBOL[s['kind']]
        if s['kind'] in (9, 10, 11):
            return (value + e.routine(t)) & MASK
        return (value + e.type(s['type'])) & MASK

    def wrong_symbols(self):
        for name, unit in self.units.items():
            for s in unit['symbols']:
                key = name + '.' + s['name']
                if s['kind'] in (0, 9) and s['name'].casefold() != name.casefold() and key in self.shipped and not (
                        s['kind'] == 9 and unit['types'][s['type']].get('method')):
                    value = self.symbol(name, s)
                    if value != self.shipped[key]:
                        yield key, name, s, (self.shipped[key] - value) & MASK


def fit_types(evaluator, i):
    """The fit types without a known fingerprint that a type names, directly or through types of unknown fingerprint."""
    found, seen, todo = set(), {i}, [i]
    while todo:
        j = todo.pop()
        t = evaluator.types[j]
        if j != i and is_fit(t) and j not in evaluator.targets:
            found.add(j)
            continue
        refs = [t[k] for k in ('base', 'result', 'index', 'element') if k in t]
        refs += [p[2] for p in t.get('params', ())] + [m['type'] for m in t.get('members', ()) if 'access' not in m]
        for k in refs:
            if k not in seen and 'import' not in evaluator.types[k] and k not in evaluator.targets:
                seen.add(k)
                todo.append(k)
    return found


def evaluate_with(evaluator, i, group, unknown, value):
    """The fingerprint of type i when the fit type unknown has the fingerprint value."""
    e = Evaluator.__new__(Evaluator)
    e.__dict__.update(evaluator.__dict__)
    stale = set(group) | {j for j in evaluator.values if j not in evaluator.targets
                          and unknown in fit_types(evaluator, j)}
    e.values = {j: v for j, v in evaluator.values.items() if j not in stale}
    e.values[unknown] = value
    e.targets, e.residual, e.group = {}, {}, {}
    e.pending, e.depth, e.low, e.total = [], {}, 0, 0
    return e.type(i)


def equation(evaluate, want, value):
    """Solve want = evaluate(x), which is linear in the fingerprint x. value is any fingerprint."""
    at = evaluate(value)
    slope = (evaluate((value + 1) & MASK) - at) & MASK
    if not slope & 1:
        raise ValueError('the name has an even weight')
    return (value + (want - at) * pow(slope, -1, 1 << 32)) & MASK


def type_fits(analysis):
    """{(unit, type name): fingerprint} that each fit type must have, as far as one equation holds it alone."""
    found = {}

    def add(name, e, j, x, why):
        key = (name, e.types[j]['name'])
        if found.setdefault(key, x) != x:
            raise ValueError('%s.%s cannot satisfy %s and another user' % (key + (why,)))
    for name, e in analysis.full.items():
        for i, value in e.residual.items():
            if is_fit(e.types[i]):
                add(name, e, i, e.targets[i], 'its known hash')
            elif value:
                group = e.group[i]
                unknown = {j for k in group for j in fit_types(e, k)}
                if len(unknown) == 1:
                    j, = unknown
                    add(name, e, j, equation(lambda x: evaluate_with(e, i, group, j, x), e.targets[i], e.values[j]),
                        e.types[i]['name'])
    for key, name, s, _ in analysis.wrong_symbols():
        e, i = analysis.full[name], s['type']
        unknown = {i} if is_fit(e.types[i]) and i not in e.targets else fit_types(e, i)
        if len(unknown) != 1:
            continue
        j, = unknown
        t = e.types[i]
        if s['kind'] == 9:
            def value(x):
                return (SYMBOL[9] + signature(
                    evaluate_with(e, t['result'], (), j, x), t['convention'],
                    ((mode, evaluate_with(e, p, (), j, x)) for _, mode, p in t['params']))) & MASK
        else:
            def value(x):
                return (SYMBOL[0] + evaluate_with(e, i, (), j, x)) & MASK
        add(name, e, j, equation(value, analysis.shipped[key], e.values[j]), key)
    return found


def settle(units, shipped, known):
    """Analyse until every fit type has its fingerprint; returns the analysis and those fingerprints."""
    known, fits = dict(known), {}
    while True:
        analysis = Analysis(units, shipped, known)
        new = {k: v for k, v in type_fits(analysis).items() if k not in fits}
        if not new:
            return analysis, fits
        fits.update(new)
        known.update((unit + '.' + name, v) for (unit, name), v in new.items())


def solve_names(units, shipped, known=()):
    """{old name: final name} of every fit in the capture."""
    analysis, fits = settle(units, shipped, known)
    names = {}

    def record(old, target):
        prefix = old[:-LENGTH]
        new = prefix + suffix(target & MASK, prefix)
        if names.setdefault(old, new) != new:
            raise ValueError('%s needs two names: %s and %s' % (old, names[old], new))
    for (unit, name), x in fits.items():
        e = analysis.plain[unit]
        i = next(i for i, t in enumerate(e.types) if t['name'] == name and 'import' not in t)
        group = analysis.full[unit].group.get(i, [i])
        if len(group) > 1:
            raise ValueError('%s.%s is part of a recursive group' % (unit, name))
        body = Evaluator(dict(units[unit]), analysis.full[unit].targets, analysis.full[unit].imports)
        body.targets.pop(i, None)
        record(name, x - (body.type(i) - name_hash(name)))
    for unit, group in analysis.wrong_groups(analysis.full):
        e = analysis.full[unit]
        fits_here = [(k, n) for k in group for n, m in enumerate(e.types[k].get('members', ()))
                     if m['kind'] == 17 and FIELD.match(str(m['access'][0]))]
        if len(fits_here) != 1:
            continue
        (k, n), = fits_here
        old = e.types[k]['members'][n]['access'][0]
        weight = pow(5, len(e.types[k]['members']) - n, 1 << 32)
        delta = next(e.residual[i] for i in group if i in e.residual) * pow(weight, -1, 1 << 32)
        record(old, name_hash(old) + delta)
    return {old: new for old, new in names.items() if old != new}


def variant_name(units, shipped, known, symbol, target):
    """(old, new): the name of the fit type that the type of a variable, or the result type of a function without
    parameters, uses, and the name that gives the variable or function the export hash target. Its type is not the
    original's then, so this is for a separate compile of the unit."""
    unit, short = symbol.split('.')
    analysis, _ = settle(units, shipped, known)
    e, types = analysis.full[unit], units[unit]['types']
    entry = next(s for s in units[unit]['symbols'] if s['name'] == short and s['kind'] in (0, 9))
    i, salt = entry['type'], SYMBOL[entry['kind']]
    if entry['kind'] == 9:
        if types[i]['params']:
            raise ValueError(symbol + ' has parameters')
        salt += 59 * types[i]['convention']
        i = types[i]['result']
    inner = Evaluator(units[unit], e.targets, e.imports).all()
    del inner.targets[i]
    group = inner.group[i]
    marked = {j for j, t in enumerate(types) if 'import' not in t and is_fit(t)}
    used = {k for j in group for k in _references(inner, j)} & marked
    if len(used) != 1:
        raise ValueError('%s uses %d fit types' % (types[i]['name'], len(used)))
    j, = used
    inner.targets.pop(j, None)
    x = equation(lambda x: (salt + evaluate_with(inner, i, group, j, x)) & MASK, target, inner.values[j])
    old = types[j]['name']
    prefix = old[:-LENGTH]
    return old, prefix + suffix((name_hash(old) + x - inner.values[j]) & MASK, prefix)


def _references(evaluator, i):
    """The named types that a type mentions, directly or through types without a name."""
    found, todo = set(), [i]
    while todo:
        t = evaluator.types[todo.pop()]
        refs = [t[k] for k in ('base', 'result', 'index', 'element') if k in t]
        refs += [p[2] for p in t.get('params', ())] + [m['type'] for m in t.get('members', ()) if 'access' not in m]
        for k in refs:
            if evaluator.types[k]['name']:
                found.add(k)
            else:
                todo.append(k)
    return found


# The source: declarations keep their lines, because Assert records line numbers.

TOKEN = re.compile(r"\{[^}]*\}|\(\*.*?\*\)|//[^\n]*|'[^'\n]*'", re.S)
SHARED = ' THashFit = record end;'
EMPTY = re.compile(r'(\s*=\s*class\s*\([^)]*\))\s*;', re.I)


def blank(text):
    """The text with comments and strings replaced by spaces."""
    return TOKEN.sub(lambda m: re.sub(r'[^\n]', ' ', m[0]), text)


class Source:
    """The Pascal files of the packages, by unit."""

    def __init__(self, root):
        self.root, self.text, self.units = Path(root), {}, {}
        for path in sorted(self.root.rglob('*')):
            parts = path.relative_to(self.root).parts
            if path.suffix.lower() == '.pas' and parts[0] not in ('imports', 'AbilityP') \
                    and 'inc' not in [p.lower() for p in parts[:-1]]:
                self.units.setdefault(path.stem.lower(), path)

    def read(self, path):
        if path not in self.text:
            with open(path, encoding='latin1', newline='') as stream:
                self.text[path] = stream.read()
        return self.text[path]

    def provisional(self):
        """Suffixes that no name in the source has yet."""
        used = set()
        for path in self.root.rglob('*'):
            if path.suffix.lower() in ('.pas', '.inc'):
                used.update(MARK.findall(self.read(path)))
        for n in range(1, 10 ** LENGTH):
            if '%08d' % n not in used:
                yield '%08d' % n

    def interface(self, unit):
        """The files of a unit's interface in the order in which the compiler reads them."""
        path = self.units[unit.lower()]
        text = self.read(path)
        end = re.search(r'(?im)^[ \t]*implementation\b', blank(text))
        files = [path]
        for m in re.finditer(r'\{\$I\s+([^}\s]+)\s*\}', text[:end.start() if end else None], re.I):
            files.append(path.parent / m[1].replace('\\', '/'))
        return files

    def declaration(self, unit, name):
        """(path, start, position of the final end) of a class or record; end is None for `class(X);`."""
        for path in self.interface(unit):
            text = self.read(path)
            plain = blank(text)
            for m in re.finditer(r'(?im)\b%s\s*=\s*(packed\s+)?(class|record)\b(?!\s*;|\s+of\b)' % re.escape(name),
                                 plain):
                if EMPTY.match(plain, m.start() + len(name)):
                    return path, m.start(), None
                depth = 1
                for word in re.finditer(r'(?i)\b(record|end)\b', plain[m.end():]):
                    depth += 1 if word[1].lower() == 'record' else -1
                    if not depth:
                        return path, m.start(), m.end() + word.start()
        raise ValueError('no declaration of %s.%s' % (unit, name))

    def remove(self, unit, name):
        path, start, end = self.declaration(unit, name)
        text = self.read(path)
        stop = text.index('\n', end) if '\n' in text[end:] else len(text)
        begin = max(start, text.rfind('\n', 0, end) + 1)
        line = text[begin:stop]
        new = CLASS_FIT.sub(lambda m: m[2], line, 1)
        if new == line:
            new = line.replace(' ' + NOTE, '', 1)
        head = re.sub(r'THashFit_h[0-9A-Z]{8} = record end; $', '', text[:start])
        self.text[path] = head + RECORD_FIT.sub('', text[start:begin] + new, 1) + text[stop:]

    def add(self, unit, name, fit):
        path, start, end = self.declaration(unit, name)
        text = self.read(path)
        members = 'private FHashFit_h%s: THashFit; public property HashFit: THashFit read FHashFit_h%s; ' % (fit, fit)
        if end is None:
            head = EMPTY.match(blank(text), start + len(name))
            self.text[path] = text[:head.end(1)] + ' ' + members + 'end; ' + NOTE + text[head.end():]
            return
        close = re.compile(r'end\s*;', re.I).match(text, end)
        self.text[path] = text[:end] + members + 'end; ' + NOTE + text[close.end():]

    def add_to_record(self, unit, name, fit):
        """A record gets a last field; its type is declared on the line of the record."""
        path, start, end = self.declaration(unit, name)
        text = self.read(path)
        kind = 'THashFit_h%s' % fit
        plain = blank(text)
        field = 'HashFit: ' + kind
        close = re.compile(r'end\s*;', re.I).match(text, end)
        tail = 'end; ' + NOTE + text[close.end():]
        if re.search(r'(?i)\bcase\b', plain[start:end]):
            last = plain.rindex(')', start, end)         # nothing can follow a variant part
            body = text[start:last] + '; ' + field + text[last:end]
        else:
            body = text[start:end] + ('' if plain[:end].rstrip().endswith((';', 'record')) else '; ') + field + '; '
        self.text[path] = text[:start] + kind + ' = record end; ' + body + tail

    def share(self, unit):
        """Declare THashFit behind the first `type` of the interface, or drop it when no class needs it."""
        files = self.interface(unit)
        used = any(re.search(r'\bFHashFit_h', self.read(p)) for p in files)
        for path in files:
            text = self.read(path)
            if SHARED in text:
                if not used:
                    self.text[path] = text.replace(SHARED, '', 1)
                return
        if used:
            for path in files:
                m = re.search(r'(?i)\btype\b', blank(self.read(path)))
                if m:
                    self.text[path] = self.text[path][:m.end()] + SHARED + self.text[path][m.end():]
                    return
            raise ValueError('no type section in ' + unit)

    def rename(self, names):
        """Put the final names in place, wherever they are used."""
        if not names:
            return
        pattern = re.compile(r'\b(%s)\b' % '|'.join(sorted(map(re.escape, names), key=len, reverse=True)))
        for path in sorted(self.root.rglob('*')):
            if path.suffix.lower() in ('.pas', '.inc', '.dpr', '.dpk'):
                text = self.read(path)
                self.text[path] = pattern.sub(lambda m: names[m[1]], text)

    def write(self):
        changed = []
        for path, text in self.text.items():
            with open(path, encoding='latin1', newline='') as stream:
                if stream.read() == text:
                    continue
            with open(path, 'w', encoding='latin1', newline='') as stream:
                stream.write(text)
            changed.append(path)
        return changed


LIST = Path(__file__).resolve().parents[2] / 'data' / 'hash-fits.json'
VARIANTS = LIST.with_name('link-variants.json')


def load(directory, originals):
    """The declarations of a capture and the export hashes of the original."""
    from modules import PACKAGES
    import peraw
    units, shipped = {}, {}
    for package in PACKAGES:
        units.update(json.loads((directory / (package + '.json')).read_text(encoding='utf8')))
        for symbol in peraw.file_exports(originals / (package + '.dpl')):
            m = re.fullmatch(r'(.+)@([0-9a-fA-F]{8})', symbol.name or '')
            if m:
                shipped[m[1]] = int(m[2], 16)
    return units, shipped


def carriers(units):
    """(unit, class) of every class with a fit."""
    return {(unit, t['name']) for unit, graph in units.items() for t in graph['types']
            if 'import' not in t and any(FIELD.match(str(m.get('name', ''))) for m in t.get('members', ()))}


def plan(units, shipped, known):
    """What needs a fit: ({(unit, class): group}, [(unit, record)], [what needs a name by hand])."""
    analysis, _ = settle(units, shipped, known)
    has = carriers(units)
    classes, records, others = {}, [], []
    for unit, group in analysis.wrong_groups(analysis.bare):
        types = analysis.bare[unit].types
        names = sorted(types[i]['name'] for i in group)
        choice = sorted(types[i]['name'] for i in group if types[i]['kind'] == 7)
        kept = [n for n in choice if (unit, n) in has]
        if choice:
            classes[unit, (kept or choice)[0]] = names
        elif len(group) == 1 and types[group[0]]['kind'] == 17 and names[0] and unit + '.' + names[0] in known:
            records.append((unit, names[0]))
        elif not any(is_fit(types[i]) or fit_types(analysis.plain[unit], i) for i in group):
            others.append(unit + '.' + ', '.join(names))
    return classes, records, others + [key for key, *_ in analysis.wrong_symbols()]


def solve_variants(path, units, shipped, known, names):
    """Bring the substitutions of data/link-variants.json up to date."""
    if not path.is_file():
        return
    data = json.loads(path.read_text(encoding='utf8'))
    for entry in data['modules'].values():
        old, new = variant_name(units, shipped, known, entry['symbol'], int(entry['hash'], 16))
        entry['old'], entry['new'] = names.get(old, old), new
    path.write_text(json.dumps(data, indent=1, sort_keys=True) + '\n', encoding='utf8')


def main(argv=None):
    parser = argparse.ArgumentParser(prog='exporthash.py fit', description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('command', choices=('plan', 'place', 'solve'))
    parser.add_argument('capture', type=Path)
    parser.add_argument('--source', type=Path)
    parser.add_argument('--originals', type=Path)
    parser.add_argument('--list', type=Path, default=LIST)
    parser.add_argument('--variants', type=Path, default=VARIANTS)
    args = parser.parse_args(argv)
    from modules import GAME, ROOT
    data = json.loads(args.list.read_text(encoding='utf8'))
    known = {k: int(v['hash'], 16) for k, v in data['types'].items()}
    units, shipped = load(args.capture, args.originals or GAME)
    source = Source(args.source or ROOT / 'src' / 'delphi3')
    if args.command == 'solve':
        names = solve_names(units, shipped, known)
        source.rename(names)
        source.write()
        for entry in data['fits'].values():
            entry['name'] = names.get(entry['name'], entry['name'])
        print('%d names computed' % len(names))
        solve_variants(args.variants, units, shipped, known, names)
    else:
        classes, records, others = plan(units, shipped, known)
        has = carriers(units)
        print('%d classes, %d records need a fit; %d classes have one' % (len(classes), len(records), len(has)))
        for key in others:
            print('no automatic fit:', key)
        if args.command == 'plan':
            return
        present = {(unit, t['name']) for unit, graph in units.items() for t in graph['types'] if 'import' not in t
                   and any(m.get('name') == 'HashFit' and m['kind'] == 13 for m in t.get('members', ()))}
        for unit, name in sorted(has - set(classes)) + sorted(present - set(records)):
            source.remove(unit, name)
        free = source.provisional()
        provisional = {key: next(free) for key in sorted(set(classes) - has)}
        for (unit, name), fit in provisional.items():
            source.add(unit, name, fit)
        for unit, name in sorted(set(records) - present):
            source.add_to_record(unit, name, next(free))
        for unit in sorted({unit for unit, _ in has | set(classes)}):
            source.share(unit)
        source.write()
        old = data['fits']
        data['fits'] = {}
        for (unit, name), group in sorted(classes.items()):
            key = unit + '.' + name
            entry = dict(old.get(key, {}))
            if (unit, name) in provisional:
                entry['name'] = 'FHashFit_h' + provisional[unit, name]
            entry.pop('group', None)
            if len(group) > 1:
                entry['group'] = group
            data['fits'][key] = entry
        data['open'] = sorted(others)
    args.list.write_text(json.dumps(data, indent=1, sort_keys=True) + '\n', encoding='utf8')


if __name__ == '__main__':
    main()
