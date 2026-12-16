"""Inventory stubbed-out routines and original routines with no source counterpart.

A stub is a paired routine whose source body is empty, a constant result, a bare
inherited, or sitting under a placeholder / stub / "declaration required" comment,
while the original at that address is a real body. An empty or constant-only
original is not a stub: its size and instructions are checked. A pair that matches
is not a stub either: the original body is that same body. Match totals are not
changed. A source stub that names an unpaired original address in the comment
next to it is recorded too; that link is not a match pair. A routine the
linker dropped, whose name still matches a stub body, is recorded the same way.

Usage, from the repository root, after tools/checkall.py has built the hosts:

    python tools/placeholders.py --build D:/Build/tmp/gk_cov/after --out data/placeholders.json

--parse-only classifies source bodies and does not read the game.
"""
import argparse
import collections
import json
import os
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import modules

ROOT = modules.ROOT


def source_root(build=None):
    """The Delphi tree whose bodies this inventory parses.

    checkall copies the tree it compiled to DIR/src/src/delphi3. A standalone
    inventory of that build reads the copy. The live worktree is the fallback
    when the build has no copy. modules.SOURCE is fixed at import; inventory()
    points it at this tree for the call.
    """
    if build is not None:
        copied = Path(build) / 'src' / 'src' / 'delphi3'
        if copied.is_dir():
            return copied
    env = os.environ.get('AOW_COVERAGE_SOURCE')
    if env:
        return Path(env)
    return ROOT / 'src' / 'delphi3'
ROUTINE_WORDS = {'procedure', 'function', 'constructor', 'destructor'}
TYPE_WORDS = {'class', 'record', 'object', 'interface', 'dispinterface'}
SECTION_WORDS = {'var', 'const', 'type', 'label', 'threadvar', 'resourcestring'}
NO_BODY = {'forward', 'external', 'abstract'}
DIRECTIVES = NO_BODY | {
    'virtual', 'override', 'dynamic', 'message', 'reintroduce', 'overload',
    'stdcall', 'cdecl', 'pascal', 'register', 'safecall', 'far', 'near', 'export',
    'assembler', 'static', 'inline', 'deprecated', 'platform', 'varargs', 'dispid',
    'readonly', 'writeonly', 'stored', 'default', 'nodefault', 'implements',
}
OPENERS = {'begin', 'asm', 'case', 'try', 'record', 'class', 'object', 'interface'}
MARKER = re.compile(
    r'placeholder|\bstubs?\b|declaration required|not recovered|not implemented|\bblocked\b',
    re.I)
ADDRESS_COMMENT = re.compile(r'\$([0-9A-Fa-f]{6,8})\b')
# Enum constants in this source are a short lowercase prefix plus a capital:
# alNone, msAir, gbHunt. FAbilityID is a field and TFoo is a type, not a constant.
ENUM_CONST = re.compile(r'[a-z]{1,4}[A-Z][A-Za-z0-9_]*$')
EDITOR_MODULES = {'AoWEd', 'ILToolsP'}
# v1.36 does not load AbilityP. A caller there is not the game and not the editor.
UNLOADED_MODULES = {'AbilityP'}
TRIVIAL_MNEMONICS = {'push', 'pop', 'mov', 'xor', 'sub', 'add', 'leave', 'ret', 'nop', 'int3', 'movzx'}


class Token:
    def __init__(self, kind, text, path, line):
        self.kind = kind
        self.text = text
        self.path = path
        self.line = line

    def low(self):
        return self.text.lower() if self.kind == 'id' else ''


class Routine:
    def __init__(self, unit, qual, name, path, line, kind, marker, enclosing, address_notes):
        self.unit = unit
        self.qual = qual
        self.name = name
        self.path = path
        self.line = line
        self.kind = kind
        self.marker = marker
        self.enclosing = enclosing
        self.address_notes = address_notes


def _tokenize_file(path, stack):
    path = path.resolve()
    if path in stack:
        return []
    stack.append(path)
    try:
        return _tokenize_text(path.read_text(encoding='latin1'), path, stack)
    finally:
        stack.pop()


def _tokenize_text(text, path, stack):
    tokens = []
    i, n, line = 0, len(text), 1
    while i < n:
        ch = text[i]
        if ch == '\n':
            line += 1
            i += 1
            continue
        if ch in ' \t\r':
            i += 1
            continue
        if ch == '{':
            end = text.find('}', i + 1)
            if end < 0:
                end = n - 1
            body = text[i:end + 1]
            line += body.count('\n')
            i = end + 1
            if re.match(r'\{\s*\$', body):
                include = re.match(r'\{\s*\$I\s+([^}]+)\}', body, re.I)
                if include:
                    spec = include.group(1).strip().strip('"')
                    child = path.parent / spec
                    if child.is_file():
                        tokens.extend(_tokenize_file(child, stack))
                continue
            tokens.append(Token('comment', body, path, line))
            continue
        if ch == '(' and i + 1 < n and text[i + 1] == '*':
            end = text.find('*)', i + 2)
            if end < 0:
                end = n - 2
            body = text[i:end + 2]
            line += body.count('\n')
            i = end + 2
            tokens.append(Token('comment', body, path, line))
            continue
        if ch == '/' and i + 1 < n and text[i + 1] == '/':
            end = text.find('\n', i)
            if end < 0:
                end = n
            tokens.append(Token('comment', text[i:end], path, line))
            i = end
            continue
        if ch == "'":
            j = i + 1
            while j < n:
                if text[j] == "'" and j + 1 < n and text[j + 1] == "'":
                    j += 2
                    continue
                if text[j] == "'":
                    j += 1
                    break
                if text[j] == '\n':
                    line += 1
                j += 1
            tokens.append(Token('str', text[i:j], path, line))
            i = j
            continue
        if ch == '#':
            j = i + 1
            while j < n and text[j].isdigit():
                j += 1
            tokens.append(Token('str', text[i:j], path, line))
            i = j
            continue
        if ch == '$' or ch.isdigit():
            j = i + 1
            while j < n and (text[j].isalnum() or text[j] == '.'):
                j += 1
            tokens.append(Token('num', text[i:j], path, line))
            i = j
            continue
        if ch.isalpha() or ch == '_':
            j = i + 1
            while j < n and (text[j].isalnum() or text[j] == '_'):
                j += 1
            tokens.append(Token('id', text[i:j], path, line))
            i = j
            continue
        if ch == ':' and i + 1 < n and text[i + 1] == '=':
            tokens.append(Token('punct', ':=', path, line))
            i += 2
            continue
        tokens.append(Token('punct', ch, path, line))
        i += 1
    return tokens


def _id(tokens, i):
    if 0 <= i < len(tokens) and tokens[i].kind == 'id':
        return tokens[i].low()
    return ''


def _skip_signature(tokens, i):
    """Consume a routine keyword through the semicolon that ends its heading."""
    if _id(tokens, i) == 'class' and _id(tokens, i + 1) in ROUTINE_WORDS:
        i += 1
    i += 1
    paren = 0
    while i < len(tokens):
        token = tokens[i]
        if token.kind == 'punct' and token.text == '(':
            paren += 1
        elif token.kind == 'punct' and token.text == ')':
            paren -= 1
        elif token.kind == 'punct' and token.text == ';' and paren <= 0:
            return i + 1
        i += 1
    return i


def _skip_declaration(tokens, i):
    i = _skip_signature(tokens, i)
    while i < len(tokens):
        low = _id(tokens, i)
        if low not in DIRECTIVES:
            break
        while i < len(tokens) and not (tokens[i].kind == 'punct' and tokens[i].text == ';'):
            i += 1
        if i < len(tokens):
            i += 1
    return i


def _starts_type(tokens, i):
    """A record, or a class / object / interface body.

    `= class(Ancestor);` and `= class;` are forward declarations, not bodies.
    `= class of` is a class reference.
    """
    low = _id(tokens, i)
    if low == 'record':
        return True
    if low not in ('class', 'object', 'interface', 'dispinterface'):
        return False
    prev = i - 1
    while prev >= 0 and tokens[prev].kind == 'comment':
        prev -= 1
    if prev >= 0 and _id(tokens, prev) == 'packed':
        prev -= 1
    if prev < 0 or tokens[prev].text != '=':
        return False
    nxt = i + 1
    if _id(tokens, nxt) == 'of':
        return False
    if nxt < len(tokens) and tokens[nxt].kind == 'punct' and tokens[nxt].text == '(':
        depth = 0
        while nxt < len(tokens):
            text = tokens[nxt].text
            if text == '(':
                depth += 1
            elif text == ')':
                depth -= 1
                if depth == 0:
                    nxt += 1
                    break
            nxt += 1
    if nxt < len(tokens) and tokens[nxt].kind == 'punct' and tokens[nxt].text == ';':
        return False
    return True


def _read_block(tokens, i):
    """Consume begin/asm ... end, returning the interior tokens.

    `case`, `try` and `record` inside the body have their own `end`. A `class of`
    reference does not.
    """
    depth = 0
    i += 1
    start = i
    while i < len(tokens):
        low = _id(tokens, i)
        if low in ('begin', 'asm', 'case', 'try') or _starts_type(tokens, i):
            depth += 1
        elif low == 'end':
            if depth == 0:
                return tokens[start:i], i + 1
            depth -= 1
        i += 1
    return tokens[start:], i


def _comments_before(tokens, i):
    texts = []
    j = i - 1
    while j >= 0 and tokens[j].kind == 'comment':
        texts.append(tokens[j].text)
        j -= 1
    texts.reverse()
    if not texts:
        return ''
    if tokens[i].line - tokens[j + 1].line > 8:
        return ''
    return '\n'.join(texts)


def _statements(body):
    statements, current, depth = [], [], 0
    for token in body:
        if token.kind == 'comment':
            continue
        if token.kind == 'punct' and token.text in ('(', '['):
            depth += 1
        elif token.kind == 'punct' and token.text in (')', ']'):
            depth -= 1
        if token.kind == 'punct' and token.text == ';' and depth == 0:
            if current:
                statements.append(current)
            current = []
            continue
        current.append(token)
    if current:
        statements.append(current)
    return statements


def _is_const(tokens, k):
    if k >= len(tokens):
        return k
    token = tokens[k]
    if token.kind == 'punct' and token.text in ('+', '-'):
        # Result := -1. A sign in front of a name is an expression, not a literal.
        if k + 1 < len(tokens) and tokens[k + 1].kind == 'num':
            return k + 2
        return None
    if token.kind in ('num', 'str'):
        return k + 1
    if token.kind == 'id':
        if token.low() in ('nil', 'true', 'false'):
            return k + 1
        # A call or a typecast has '('. A field, a bare method or a constructor
        # is not a constant either. Enum names (alNone) and dotted enum names are.
        if token.low() == 'inherited' or not ENUM_CONST.match(token.text):
            return None
        end = k + 1
        while end + 1 < len(tokens) and tokens[end].text == '.' and ENUM_CONST.match(tokens[end + 1].text or ''):
            end += 2
        if end < len(tokens) and tokens[end].text == '.':
            return None
        if end < len(tokens) and tokens[end].kind == 'punct' and tokens[end].text == '(':
            return None
        return end
    if token.kind == 'punct' and token.text == '[':
        k += 1
        while k < len(tokens) and not (tokens[k].kind == 'punct' and tokens[k].text == ']'):
            nxt = _is_const(tokens, k)
            if nxt is None or nxt == k:
                return None
            k = nxt
            if k + 1 < len(tokens) and tokens[k].text == '.' and tokens[k + 1].text == '.':
                nxt = _is_const(tokens, k + 2)
                if nxt is None:
                    return None
                k = nxt
            if k < len(tokens) and tokens[k].kind == 'punct' and tokens[k].text == ',':
                k += 1
        return k + 1 if k < len(tokens) else None
    return None


def _skip_paren(tokens, k):
    """Index just past the parenthesis group that starts at k, or None."""
    if k >= len(tokens) or tokens[k].text != '(':
        return None
    depth = 0
    while k < len(tokens):
        if tokens[k].text == '(':
            depth += 1
        elif tokens[k].text == ')':
            depth -= 1
            if depth == 0:
                return k + 1
        k += 1
    return None


def _inherited_tail(tokens):
    """tokens start at inherited and contain nothing else but the call."""
    if not tokens or tokens[0].low() != 'inherited':
        return False
    k = 1
    if k < len(tokens) and tokens[k].kind == 'id':
        k += 1
        while k + 1 < len(tokens) and tokens[k].text == '.' and tokens[k + 1].kind == 'id':
            k += 2
    if k < len(tokens) and tokens[k].text == '(':
        end = _skip_paren(tokens, k)
        if end is None:
            return False
        k = end
    return k == len(tokens)


def _is_inherited(tokens):
    if not tokens:
        return False
    if tokens[0].low() == 'inherited':
        return _inherited_tail(tokens)
    # Result := TClass(inherited Create(...))
    if tokens[0].kind == 'id' and len(tokens) >= 4 and tokens[1].text == '(':
        end = _skip_paren(tokens, 1)
        if end != len(tokens):
            return False
        return _inherited_tail(tokens[2:end - 1])
    return False


def _is_constant_statement(tokens, routine_name):
    if len(tokens) < 3 or tokens[1].text != ':=':
        return False
    target = tokens[0].low()
    if target != 'result' and target != routine_name.lower():
        return False
    return _is_const(tokens, 2) == len(tokens)


def _is_inherited_statement(tokens, routine_name):
    if tokens and tokens[0].low() == 'inherited':
        return _is_inherited(tokens)
    if len(tokens) >= 3 and tokens[1].text == ':=' and tokens[0].low() in ('result', routine_name.lower()):
        return _is_inherited(tokens[2:])
    return False


def _is_exit(tokens):
    return len(tokens) == 1 and tokens[0].low() == 'exit'


def _classify(body, preceding, routine_name):
    marker_text = preceding
    leading = []
    for token in body:
        if token.kind == 'comment':
            leading.append(token.text)
            continue
        break
    if leading:
        marker_text = marker_text + '\n' + '\n'.join(leading)
    marker = bool(MARKER.search(marker_text))
    notes = [int(value, 16) for value in ADDRESS_COMMENT.findall(marker_text)]
    statements = _statements(body)
    stubby = (_is_constant_statement, _is_inherited_statement)
    if not statements or all(_is_exit(item) for item in statements):
        kind = 'empty'
    elif all(_is_exit(item) or any(check(item, routine_name) for check in stubby) for item in statements):
        # Every statement is a constant result, an inherited call, or Exit.
        # One real statement keeps the routine real. A constant wins over inherited.
        if any(_is_constant_statement(item, routine_name) for item in statements):
            kind = 'constant'
        else:
            kind = 'inherited'
    elif marker:
        kind = 'marked'
    else:
        kind = None
    return kind, marker, notes


def _parse_header(tokens, i):
    if _id(tokens, i) == 'class':
        i += 1
    i += 1
    parts = []
    if i < len(tokens) and tokens[i].kind == 'id':
        parts.append(tokens[i].text)
        i += 1
        while i + 1 < len(tokens) and tokens[i].text == '.' and tokens[i + 1].kind == 'id':
            parts.append(tokens[i + 1].text)
            i += 2
    paren = 0
    while i < len(tokens):
        token = tokens[i]
        if token.kind == 'punct' and token.text == '(':
            paren += 1
        elif token.kind == 'punct' and token.text == ')':
            paren -= 1
        elif token.kind == 'punct' and token.text == ';' and paren <= 0:
            i += 1
            break
        i += 1
    qual = '.'.join(parts)
    name = parts[-1] if parts else ''
    return qual, name, i


def _parse_implementation(tokens, i, unit, enclosing, found):
    """Parse one implementation routine and any routines nested inside it.

    Local var/const/type sections are skipped, including records nested in them.
    A following routine is nested only when it appears before this routine's begin.
    """
    header = tokens[i]
    preceding = _comments_before(tokens, i)
    qual, name, i = _parse_header(tokens, i)
    depth = 0
    while i < len(tokens):
        low = _id(tokens, i)
        if low in ('initialization', 'finalization') and depth == 0:
            return i
        if low in NO_BODY and depth == 0:
            while i < len(tokens) and not (tokens[i].kind == 'punct' and tokens[i].text == ';'):
                i += 1
            return (i + 1) if i < len(tokens) else i
        if depth == 0 and (low in ROUTINE_WORDS or (low == 'class' and _id(tokens, i + 1) in ROUTINE_WORDS)):
            i = _parse_implementation(tokens, i, unit, qual, found)
            continue
        if _starts_type(tokens, i):
            depth += 1
            i += 1
            continue
        if low == 'end' and depth > 0:
            depth -= 1
            i += 1
            continue
        if low in ('begin', 'asm') and depth == 0:
            body, i = _read_block(tokens, i)
            kind, marker, notes = _classify(body, preceding, name)
            found.append(Routine(unit, qual, name, header.path, header.line, kind, marker, enclosing, notes))
            return i
        i += 1
    return i


def _parse_unit(tokens, unit, program=False):
    found = []
    i, n = 0, len(tokens)
    # A program has no implementation keyword. Its routines are the body.
    in_impl = program
    while i < n:
        low = _id(tokens, i)
        if low == 'implementation' and not _starts_type(tokens, i):
            in_impl = True
            i += 1
            continue
        if _starts_type(tokens, i):
            depth = 1
            i += 1
            while i < n and depth:
                if _starts_type(tokens, i):
                    depth += 1
                elif _id(tokens, i) == 'end':
                    depth -= 1
                i += 1
            continue
        if low in ROUTINE_WORDS or (low == 'class' and _id(tokens, i + 1) in ROUTINE_WORDS):
            if not in_impl:
                i = _skip_declaration(tokens, i)
                continue
            i = _parse_implementation(tokens, i, unit, None, found)
            continue
        i += 1
    return found


def parse_source(root=None):
    """Every implementation routine in the recovered units, keyed by unit and name."""
    root = Path(root) if root is not None else source_root()
    by_key = collections.defaultdict(list)
    by_address = collections.defaultdict(list)
    unit_names = set()
    for path in sorted(root.rglob('*')):
        suffix = path.suffix.lower()
        if suffix not in ('.pas', '.dpr') or 'imports' in path.parts:
            continue
        text = path.read_text(encoding='latin1')
        if suffix == '.dpr':
            match = re.search(r'(?im)^\s*program\s+(\w+)\s*;', text)
            program = True
        else:
            match = re.search(r'(?im)^\s*unit\s+(\w+)\s*;', text)
            program = False
        if not match:
            continue
        unit_names.add(match.group(1).lower())
        for routine in _parse_unit(_tokenize_file(path, []), match.group(1), program=program):
            by_key[(routine.unit.lower(), routine.qual.lower())].append(routine)
            for address in routine.address_notes:
                by_address[address].append(routine)
    return by_key, by_address, unit_names


def _choose(candidates, line_hint, hint_file):
    if not candidates:
        return None
    if line_hint is None or hint_file is None:
        return candidates[0] if len(candidates) == 1 else None
    hint_name = Path(hint_file).name.lower()
    same = [item for item in candidates if item.path.name.lower() == hint_name]
    pool = same or candidates
    before = [item for item in pool if item.line <= line_hint]
    if before:
        return max(before, key=lambda item: item.line)
    return min(pool, key=lambda item: abs(item.line - line_hint))


def _line_hints(map_path):
    """Code offset -> (source file as written in the map, line)."""
    hints = {}
    current = None
    text = Path(map_path).read_text(encoding='latin1', errors='replace')
    for line in text.splitlines():
        header = re.match(r'Line numbers for \w+\(([^)]+)\) segment \.text', line)
        if header:
            current = header.group(1)
            continue
        if current is None:
            continue
        for number, offset in re.findall(r'(\d+)\s+0001:([0-9A-Fa-f]+)', line):
            hints.setdefault(int(offset, 16), (current, int(number)))
    return hints


def _hint_for(hints, offset, size):
    if offset in hints:
        return hints[offset]
    best = None
    for cursor in range(offset, offset + max(size, 1)):
        if cursor in hints:
            best = hints[cursor]
            break
    return best


def _rel(path):
    """A source path as src/delphi3/..., relative to the tree being read."""
    path = Path(path).resolve()
    try:
        return Path('src', 'delphi3', path.relative_to(modules.SOURCE.resolve())).as_posix()
    except ValueError:
        pass
    try:
        return path.relative_to(ROOT.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def trivial_body(image, address, size):
    """True when the original is only a frame and, at most, a constant result.

    A call, a branch or a memory operand is a real body. Size is the signature
    size; bytes past the returning instruction are padding and are ignored.
    """
    if size <= 0:
        return True
    md = modules.capstone if hasattr(modules, 'capstone') else None
    if md is None:
        import capstone
        md = capstone
    decoder = md.Cs(md.CS_ARCH_X86, md.CS_MODE_32)
    code = image.bytes_at(address, size)
    saw = False
    for ins in decoder.disasm(code, address):
        saw = True
        if '[' in ins.op_str or ins.mnemonic not in TRIVIAL_MNEMONICS:
            return False
        if ins.mnemonic in ('call', 'jmp', 'loop') or ins.mnemonic.startswith('j'):
            return False
        if ins.mnemonic in ('add', 'sub') and not ins.op_str.lower().startswith('esp'):
            return False
        if ins.mnemonic == 'xor':
            regs = [part.strip().lower() for part in ins.op_str.split(',')]
            if len(regs) != 2 or regs[0] != regs[1]:
                return False
    return saw


def _unmatched(log_path):
    names = set()
    if not log_path.is_file():
        raise FileNotFoundError(log_path)
    for line in log_path.read_text(encoding='utf-8', errors='replace').splitlines():
        if not line or line[0].isspace():
            continue
        for marker in (' differs', ' no original', ' not in map'):
            if marker in line:
                names.add(line.split(marker)[0].strip())
                break
    return names


def _load_signatures(binary):
    path = ROOT / 'data' / 'signatures' / (binary + '.json')
    rows = []
    for row in json.loads(path.read_text(encoding='utf-8')):
        rows.append({
            'name': modules.signature_name(row['name']),
            'address': int(row['addr'], 16),
            'size': row['size'],
        })
    return rows


def _import_thunks(image):
    import struct
    import match
    match.parse_imports_once(image)
    found = {}
    data = bytes(image.data)
    for entry in getattr(image.pe, 'DIRECTORY_ENTRY_IMPORT', []) or []:
        dll = entry.dll.decode('latin1', errors='replace') if entry.dll else ''
        for imp in entry.imports:
            if not imp.name or imp.address is None:
                continue
            name = imp.name.decode('latin1', errors='replace').split('@')[0]
            pattern = b'\xff\x25' + struct.pack('<I', imp.address)
            start = 0
            while True:
                off = data.find(pattern, start)
                if off < 0:
                    break
                found[image.base + off] = (dll, name)
                start = off + 1
    return found


def _host_files(build, item):
    owner = modules.group(item['links']) if item['links'] else item
    directory = Path(build) / 'hosts' / owner['name']
    return directory / (owner['host'] + '.exe'), directory / (owner['host'] + '.map')


def _routine_for_signature(by_key, name):
    """The source routine a signature names in its own unit.

    Another unit's copy of the same qual is not this routine. A one-part name
    matches only when a single source routine has that qual.
    """
    import ownership
    described = ownership.describe_signature(name)
    if described is None:
        return None
    unit, symbol, kind = described
    if kind == 'vmt':
        return None
    if kind == 'method':
        chosen = list(by_key.get((unit, symbol), []))
    elif kind in ('unit', 'class'):
        chosen = list(by_key.get((unit, symbol), []))
    else:
        chosen = [item for items in by_key.values() for item in items if item.qual.casefold() == symbol]
    if len(chosen) == 1:
        return chosen[0]
    return None


def _linked_name(by_key, name):
    """True when some source routine already accounts for this signature name."""
    import ownership
    described = ownership.describe_signature(name)
    if described is None:
        return False
    _unit, symbol, kind = described
    quals = {qual for (_, qual) in by_key}
    unit_quals = {item_unit + '.' + qual for item_unit, qual in by_key}
    lowered = '.'.join(part.casefold() for part in name.split('.'))
    if lowered in unit_quals or lowered in quals:
        return True
    return kind == 'method' and symbol in quals


def _reach(callers, stubs, matched):
    """callers are (module, address) pairs."""
    game = [item for item in callers if item[0] not in EDITOR_MODULES and item[0] not in UNLOADED_MODULES]
    editor = [item for item in callers if item[0] in EDITOR_MODULES]
    if any(item in matched for item in game):
        return 'matching'
    if any(item not in stubs for item in game):
        return 'unmatched'
    if game:
        return 'stubs'
    if editor:
        return 'editor'
    return 'none'


def inventory(build):
    build = Path(build)
    with modules.using_source(source_root(build)):
        return _inventory(build)


def _inventory(build):
    import addrcheck
    import match

    build = Path(build)
    by_key, by_address, unit_names = parse_source(source_root(build))
    print('parsed %d units' % len(unit_names), flush=True)
    images = {}
    layouts = {}
    hints_by_map = {}
    paired = collections.defaultdict(set)  # binary -> original addresses
    matched = set()  # (module, address)
    pair_rows = []
    for item in modules.GROUPS:
        exe, map_path = _host_files(build, item)
        if not exe.is_file() or not map_path.is_file():
            raise FileNotFoundError('missing host for %s: %s' % (item['name'], exe))
        inp = addrcheck.Inputs(modules.match_argv(item['name'], exe, map_path))
        key = str(map_path)
        if key not in layouts:
            layouts[key] = addrcheck.MapLayout(inp)
            hints_by_map[key] = _line_hints(map_path)
        layout, hints = layouts[key], hints_by_map[key]
        failed = _unmatched(build / 'logs' / item['name'] / 'match.txt')
        binary = item['binary']
        if binary not in images:
            images[binary] = match.Image(str(modules.GAME / binary))
        for function in inp.functions:
            if any(row[1].ova == function.ova and row[0]['module'] == item['module'] for row in pair_rows):
                continue
            paired[binary].add(function.ova)
            if function.name not in failed:
                matched.add((item['module'], function.ova))
            hint = _hint_for(hints, function.nva - inp.text, function.nsize)
            pair_rows.append((item, function, hint, layout.owner_at(function.nva)))
        print('paired %s %d' % (item['name'], len(inp.functions)), flush=True)

    def find_routine(unit, map_name, hint):
        keys = []
        if unit:
            keys.append((unit.lower(), map_name.lower()))
            if '<' in map_name:
                nested, owner = map_name.split('<', 1)
                keys.append((unit.lower(), nested.lower()))
        keys.append((None, map_name.lower()))
        chosen = []
        for key in keys:
            if key[0] is None:
                chosen = [item for items in by_key.values() for item in items if item.qual.lower() == key[1]]
                # A unit-scoped miss may fall through to every unit. Take that only
                # when one routine has the name; a shared nested name is ambiguous.
                if unit and len(chosen) != 1:
                    chosen = []
            else:
                chosen = list(by_key.get(key, []))
            if '<' in map_name and chosen:
                nested, owner = map_name.split('<', 1)
                owned = [item for item in chosen if item.enclosing and owner.lower() in item.enclosing.lower()]
                chosen = owned or chosen
            if chosen:
                break
        line_hint = hint[1] if hint else None
        hint_file = hint[0] if hint else None
        return _choose(chosen, line_hint, hint_file)

    stubs = []
    used_addresses = collections.defaultdict(set)
    skipped = collections.Counter()
    for item, function, hint, unit in pair_rows:
        routine = find_routine(unit, function.name, hint)
        is_match = (item['module'], function.ova) in matched
        if routine is None:
            skipped['unresolved'] += 1
            continue
        if routine.kind is None:
            skipped['real_source'] += 1
            continue
        if is_match:
            skipped['matches'] += 1
            continue
        image = images[item['binary']]
        if trivial_body(image, function.ova, function.osize):
            skipped['trivial_original'] += 1
            continue
        skipped['kept'] += 1
        used_addresses[item['binary']].add(function.ova)
        stubs.append({
            'module': item['module'],
            'binary': item['binary'],
            'routine': routine.qual,
            'original': function.original_name,
            'address': function.ova,
            'size': function.osize,
            'source': _rel(routine.path),
            'line': routine.line,
            'kind': routine.kind,
            'pairing': 'match',
            'matched': False,
        })
    print('stub filter %s' % dict(skipped), flush=True)

    cited = {}
    for address, routines in by_address.items():
        stubs_at = [item for item in routines if item.kind]
        if len(stubs_at) == 1:
            cited[address] = stubs_at[0]

    sigs_by_binary = {}
    for item in modules.GROUPS:
        if item['binary'] not in sigs_by_binary:
            sigs_by_binary[item['binary']] = _load_signatures(item['binary'])

    for binary, rows in sigs_by_binary.items():
        module = next(item['module'] for item in modules.GROUPS if item['binary'] == binary)
        image = images[binary]
        for row in rows:
            if row['address'] in paired[binary]:
                continue
            routine = cited.get(row['address'])
            if routine is None or routine.kind is None:
                continue
            if trivial_body(image, row['address'], row['size']):
                continue
            if any(item['address'] == row['address'] and item['binary'] == binary for item in stubs):
                continue
            used_addresses[binary].add(row['address'])
            stubs.append({
                'module': module,
                'binary': binary,
                'routine': routine.qual,
                'original': row['name'],
                'address': row['address'],
                'size': row['size'],
                'source': _rel(routine.path),
                'line': routine.line,
                'kind': routine.kind,
                'pairing': 'address_comment',
                'matched': False,
            })

    for binary, rows in sigs_by_binary.items():
        module = next(item['module'] for item in modules.GROUPS if item['binary'] == binary)
        image = images[binary]
        for row in rows:
            if row['address'] in paired[binary] or row['address'] in used_addresses[binary]:
                continue
            routine = _routine_for_signature(by_key, row['name'])
            if routine is None or not routine.kind:
                continue
            if trivial_body(image, row['address'], row['size']):
                continue
            used_addresses[binary].add(row['address'])
            stubs.append({
                'module': module,
                'binary': binary,
                'routine': routine.qual,
                'original': row['name'],
                'address': row['address'],
                'size': row['size'],
                'source': _rel(routine.path),
                'line': routine.line,
                'kind': routine.kind,
                'pairing': 'name',
                'matched': False,
            })

    print('stub candidates %d' % len(stubs), flush=True)
    callers = collections.defaultdict(set)
    nodes = {}
    for binary, rows in sigs_by_binary.items():
        for row in rows:
            module = next(item['module'] for item in modules.GROUPS if item['binary'] == binary)
            nodes[(binary, row['address'])] = (module, row['address'])
    thunk_by_binary = {binary: _import_thunks(image) for binary, image in images.items()}
    name_to_node = {}
    for binary, rows in sigs_by_binary.items():
        stem = Path(binary).stem.lower()
        module = next(item['module'] for item in modules.GROUPS if item['binary'] == binary)
        for row in rows:
            name_to_node[(stem, row['name'].lower())] = (module, row['address'])
            short = row['name'].split('.')[-1].lower()
            name_to_node.setdefault((stem, short), (module, row['address']))

    decoder = match.capstone.Cs(match.capstone.CS_ARCH_X86, match.capstone.CS_MODE_32)
    decoder.detail = True
    for binary, rows in sigs_by_binary.items():
        image = images[binary]
        thunks = thunk_by_binary[binary]
        module = next(item['module'] for item in modules.GROUPS if item['binary'] == binary)
        known = {row['address']: row['size'] for row in rows}
        for row in rows:
            code = image.bytes_at(row['address'], row['size'])
            for ins in decoder.disasm(code, row['address']):
                if ins.mnemonic not in ('call', 'jmp') or not ins.operands:
                    continue
                op = ins.operands[0]
                if op.type != match.capstone.x86_const.X86_OP_IMM:
                    continue
                target = op.imm & 0xffffffff
                if row['address'] <= target < row['address'] + row['size']:
                    continue
                if ins.mnemonic == 'jmp' and ins.address + ins.size != row['address'] + row['size'] and target in known:
                    # an internal tail is already excluded; a jump into another
                    # function counts. A jump into the import thunk also counts.
                    pass
                callee = None
                if (binary, target) in nodes:
                    callee = nodes[(binary, target)]
                elif target in thunks:
                    dll, name = thunks[target]
                    stem = Path(dll).stem.lower()
                    callee = name_to_node.get((stem, name.lower()))
                    if callee is None:
                        callee = name_to_node.get((stem, name.split('.')[-1].lower()))
                if callee is not None:
                    callers[callee].add((module, row['address']))
        print('calls %s' % binary, flush=True)

    stub_nodes = {(item['module'], item['address']) for item in stubs}
    for item in stubs:
        node = (item['module'], item['address'])
        item['reach'] = _reach(callers.get(node, ()), stub_nodes, matched)
        item['address'] = '0x%08x' % item['address']
        item.pop('binary', None)
        item.pop('matched', None)

    missing = []
    # A Ghidra FUN_ name is a counterpart only through a match pair or an
    # address comment. A source routine of the same name was linked out: a
    # real body is not missing, and a stub body was recorded above.
    units_present = unit_names
    for binary, rows in sigs_by_binary.items():
        module = next(item['module'] for item in modules.GROUPS if item['binary'] == binary)
        for row in rows:
            if row['address'] in paired[binary] or row['address'] in used_addresses[binary]:
                continue
            lowered = row['name'].lower()
            parts = lowered.split('.')
            # Unit.Unit and Unit.Finalization are the unit's own initialization
            # sections, present whenever the unit source is.
            import ownership
            if (len(parts) == 2 and parts[0] in units_present
                    and ownership.is_initializer(parts[0], parts[1])):
                continue
            if row['address'] in cited or _linked_name(by_key, row['name']):
                continue
            missing.append({
                'module': module,
                'routine': row['name'],
                'address': '0x%08x' % row['address'],
                'size': row['size'],
            })
    return stubs, missing


def _module_order():
    seen = []
    for item in modules.GROUPS:
        if item['module'] not in seen:
            seen.append(item['module'])
    return seen


def write_inventory(build, out_path):
    stubs, missing = inventory(build)
    by_module = collections.OrderedDict((name, {'stubs': [], 'missing': []}) for name in _module_order())
    for item in stubs:
        by_module[item['module']]['stubs'].append(item)
    for item in missing:
        by_module[item['module']]['missing'].append(item)
    modules_out = []
    for name, bucket in by_module.items():
        bucket['stubs'].sort(key=lambda item: (-item['size'], item['routine']))
        bucket['missing'].sort(key=lambda item: item['address'])
        reached = sum(item['reach'] == 'matching' for item in bucket['stubs'])
        counts = collections.Counter(item['reach'] for item in bucket['stubs'])
        modules_out.append({
            'module': name,
            'stubs': len(bucket['stubs']),
            'reached': reached,
            'unreached': len(bucket['stubs']) - reached,
            'reach_counts': {key: counts[key] for key in ('matching', 'stubs', 'unmatched', 'editor', 'none')},
            'missing': len(bucket['missing']),
            'stub_list': bucket['stubs'],
            'missing_list': bucket['missing'],
        })
    payload = {
        'reach': {
            'matching': 'a direct call or tail jump from a matched routine in a module AoW.exe loads',
            'stubs': 'every game caller is itself a stub',
            'unmatched': 'a game caller that neither matches nor is a stub',
            'editor': 'callers only in AoWEd or ILToolsP',
            'none': 'no direct caller in a recovered module',
        },
        'note': 'Indirect and virtual calls are not followed. address_comment marks a source stub '
                'whose adjacent comment names an original address the match selection does not pair.',
        'modules': modules_out,
    }
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, indent=2), encoding='utf-8')
    print('wrote %s' % out_path, flush=True)
    for row in modules_out:
        detail = ' '.join('%s=%d' % item for item in row['reach_counts'].items() if item[1])
        print('%-12s stubs %4d reached %4d unreached %4d missing %4d  %s' % (
            row['module'], row['stubs'], row['reached'], row['unreached'], row['missing'], detail), flush=True)
    reached_rows = [item for row in modules_out for item in row['stub_list'] if item['reach'] == 'matching']
    reached_rows.sort(key=lambda item: -item['size'])
    print('largest reached:', flush=True)
    for item in reached_rows[:10]:
        print('  %s %s %s %d %s:%d' % (
            item['module'], item['routine'], item['address'], item['size'], item['source'], item['line']), flush=True)
    return payload


def _self_test():
    by_key, by_address, unit_names = parse_source()
    print('units %d routines %d' % (len(unit_names), sum(len(v) for v in by_key.values())), flush=True)
    kinds = collections.Counter(item.kind or 'real' for items in by_key.values() for item in items)
    print('kinds', dict(kinds), flush=True)
    found = [item for items in by_key.values() for item in items if item.qual.lower() == 'constructroad']
    if len(found) != 1 or found[0].kind is not None or found[0].line != 5490:
        raise SystemExit('ConstructRoad parse failed: %s' % [(item.kind, item.line, item.path) for item in found])
    strike = [item for items in by_key.values() for item in items if item.qual.lower() == 'registerstrikeabilities']
    if len(strike) != 1 or strike[0].kind != 'empty':
        raise SystemExit('RegisterStrikeAbilities parse failed: %s' % [(item.kind, item.line) for item in strike])
    if 0x55771068 not in by_address:
        raise SystemExit('ConstructRoad address comment was not recorded')
    built = [item for items in by_key.values() for item in items
             if item.qual.lower() == 'tbuildroadscontrol.construct']
    if len(built) != 1 or built[0].kind is not None:
        raise SystemExit('TBuildRoadsControl.Construct parse failed: %s' %
                         [(item.kind, item.line, str(item.path)) for item in built])
    # A forward `= class(Ancestor);` must not swallow the implementation.
    bit = [item for items in by_key.values() for item in items if item.qual.lower() == 'tbitlist.add']
    if len(bit) != 1 or bit[0].line != 4590:
        raise SystemExit('TBitList.Add parse failed: %s' % [(item.kind, item.line) for item in bit])
    can = [item for items in by_key.values() for item in items if item.qual.lower() == 'canstartgame']
    if len(can) != 1 or can[0].kind is not None:
        raise SystemExit('CanStartGame parse failed: %s' % [(item.kind, item.line, item.path) for item in can])

    def kind_of(body, name='Foo'):
        text = 'function %s: Integer;\nbegin\n%s\nend;\n' % (name, body)
        found_body = _parse_unit(_tokenize_text(text, Path('synthetic.pas'), []), 'Synthetic', program=True)
        if len(found_body) != 1:
            raise SystemExit('synthetic parse failed for %r: %s' % (body, len(found_body)))
        return found_body[0].kind

    expected = {
        'Result := -1;': 'constant',
        'Result := alNone;': 'constant',
        'Result := msAir.alNone;': 'constant',
        'Result := FAbilityID;': None,
        'Result := Foo();': None,
        'Result := Integer(x);': None,
        'Result := TFoo.Create;': None,
        'Result := TClass(inherited Create(AOwner));': 'inherited',
        'inherited TParent.Create(AOwner);': 'inherited',
        'Result := -1;\nExit;': 'constant',
        'inherited Create(AOwner);\nExit;': 'inherited',
        'Result := -1;\nBar();': None,
        'Exit;': 'empty',
    }
    for body, kind in expected.items():
        got = kind_of(body)
        if got != kind:
            raise SystemExit('synthetic %r classified %s, expected %s' % (body, got, kind))
    print('parse-only ok', flush=True)
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        copied = Path(tmp) / 'src' / 'src' / 'delphi3'
        copied.mkdir(parents=True)
        if source_root(tmp) != copied:
            raise SystemExit('build source root is %s, expected %s' % (source_root(tmp), copied))
        if source_root(tmp + '-missing') == Path(tmp + '-missing') / 'src' / 'src' / 'delphi3':
            raise SystemExit('a build without a source copy was used as the source tree')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build', type=Path)
    parser.add_argument('--out', type=Path)
    parser.add_argument('--parse-only', action='store_true')
    args = parser.parse_args(argv)
    if args.parse_only:
        _self_test()
        return 0
    if args.build is None or args.out is None:
        raise SystemExit('need --build DIR --out FILE, or --parse-only')
    write_inventory(args.build, args.out)
    return 0


if __name__ == '__main__':
    sys.exit(main())
