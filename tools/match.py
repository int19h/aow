"""Compare the machine code of methods compiled with Delphi 3 against the originals in a game module.

Usage: match.py [--show Method] [--alias aliases.json] [--quiet] <compiled.exe> <compiled.map>
                <original module> <signatures.json> <OrigClass>[=NewClass] ...

Example:
  match.py src/delphi3/matchtest.exe src/delphi3/matchtest.map "D:\\Games\\GOG\\Age of Wonders\\Enginep.dpl" \
           data/signatures/Enginep.dpl.json TPropertyTable TIntegerList

For every method of each class found in the .map file, the original function with the same short name is
looked up in the Ghidra signature export, both byte ranges are disassembled with capstone, and the
instruction streams are compared with address-like operands masked (external calls/jumps, absolute memory
references, immediates inside either image). The result per method: identical, or the first differing
instruction.

An alias file maps original function names that are not class methods (unit procedures, nested functions
that Ghidra named FUN_xxxxxxxx) to the symbol name the .map file gives them, for example
{"FUN_555140bc": "QuickSort", "Engine.FillInteger": "FillInteger"}. A value "Name<Owner" picks the occurrence of a
repeated name (nested functions) that the compiler emitted right before Owner. A key "address:size" names a
function that Ghidra did not create (for example the tiny sort comparison functions).

--show Method prints the two instruction streams side by side for that method.
--quiet prints only the methods that differ and the totals.
A case jump table after 'jmp dword ptr [reg*4 + table]' is compared as function-relative
targets plus the exact sparse byte-index table, using the selector bound. Direct reads of
read-only, relocation-free constant cells compare the loaded bytes. Local transfers and typed exception tables
are checked as relative offsets on decoded instruction boundaries; incomplete flow differs.
External address identity remains a separate address-checking obligation.
--units Unit1,Unit2 also compares every unit-level function of those units (original name "Unit.Name")
whose bare name is a symbol of the map file, so only nested and unnamed functions need aliases.
"""
import json, os, re, struct, sys
try:
    import pefile
except ImportError:  # the Codex sandbox cannot see the user's site-packages
    import sys as _s; _s.path.append(r'C:\Tools\pylib'); import pefile
import capstone


class Image:
    def __init__(self, path):
        self.path = str(path)
        self.pe = pefile.PE(path, fast_load=True)
        self.base = self.pe.OPTIONAL_HEADER.ImageBase
        self.data = self.pe.get_memory_mapped_image()
        self.lo = self.base
        self.hi = self.base + len(self.data)

    def bytes_at(self, va, n):
        return bytes(self.data[va - self.base: va - self.base + n])

    def contains(self, v):
        return self.lo <= v < self.hi


def parse_imports_once(img):
    # pefile's cumulative import-symbol counter is not reset by reparsing.
    if not getattr(img.pe, '_cx_imports_parsed', False):
        if not hasattr(img.pe, 'DIRECTORY_ENTRY_IMPORT'):
            img.pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_IMPORT']])
        img.pe._cx_imports_parsed = True


def find_import_thunk(img, name):
    """Address of the 'jmp [iat]' thunk for an imported symbol (the name without its @hash suffix)."""
    parse_imports_once(img)
    iat = None
    for e in getattr(img.pe, 'DIRECTORY_ENTRY_IMPORT', []):
        for imp in e.imports:
            if imp.name and imp.name.decode().split('@')[:2] == name.split('@')[:2]:
                iat = imp.address
    if iat is None:
        return None
    pat = bytes([0xFF, 0x25]) + struct.pack('<I', iat)
    off = bytes(img.data).find(pat)
    return img.base + off if off >= 0 else None


def map_symbols(map_path):
    """Delphi .map: 'Address  Publics by Value' lines like '0001:000099FC  TPropertyTable.Add'."""
    syms = {}
    seg_base = {}
    for line in open(map_path, encoding='latin1'):
        m = re.match(r'\s*(\d{4}):([0-9A-F]{8})\s+([0-9A-F]{8})H\s+(\S+)\s+(CODE|ICODE|DATA|BSS)', line)
        if m:
            seg_base[m.group(1)] = (int(m.group(2), 16), int(m.group(3), 16))
        m = re.match(r'\s*(\d{4}):([0-9A-F]{8})\s+(\S+)\s*$', line)
        if m:
            # nested functions and helpers may repeat a name (DefaultRun, ReturnAddr): keep every address
            loc = (m.group(1), int(m.group(2), 16))
            if loc not in syms.setdefault(m.group(3), []):   # the map lists each symbol by name and by value
                syms[m.group(3)].append(loc)
    return syms, seg_base


def map_units(map_path):
    """CODE/DATA ranges from the map's M= lines: (segment, start, end, unit)."""
    ranges = []
    for line in open(map_path, encoding='latin1'):
        m = re.match(r'\s*(\d{4}):([\da-fA-F]{8})\s+([\da-fA-F]{8})\s+C=\S+\s+S=\S+\s+G=\S+\s+M=(\S+)', line)
        if m:
            seg, off, size, unit = m.groups()
            start = int(off, 16)
            ranges.append((seg, start, start + int(size, 16), unit))
    ranges.sort()
    return ranges


def unit_at(ranges, seg, off):
    """Owning unit of a map offset, or None when the map has no range for it."""
    for item_seg, start, end, unit in ranges or ():
        if item_seg == seg and start <= off < end:
            return unit
    return None


def resolve(syms, name, unit=None, ranges=None):
    """A map symbol in a unit.

    'Name' is the occurrence in `unit` when a unit is given, and the first
    occurrence otherwise. 'Name<Owner' is the occurrence of Name with the
    highest address below Owner, and both must belong to the same unit. A
    repeated class or Register in another unit is not a stand-in.
    """
    if '<' in name:
        nested, owner = name.split('<', 1)
        if nested not in syms or owner not in syms:
            return None
        for oseg, ooff in syms[owner]:
            owner_unit = unit_at(ranges, oseg, ooff) if ranges is not None else None
            if unit and owner_unit and owner_unit.casefold() != unit.casefold():
                continue
            candidates = []
            for seg, off in syms[nested]:
                if seg != oseg or off >= ooff:
                    continue
                if ranges is not None and unit_at(ranges, seg, off) != owner_unit:
                    continue
                candidates.append(off)
            if candidates:
                return oseg, max(candidates)
        return None
    locations = syms.get(name)
    if not locations:
        return None
    if unit and ranges is not None:
        for seg, off in locations:
            found = unit_at(ranges, seg, off)
            if found and found.casefold() == unit.casefold():
                return seg, off
        return None
    return locations[0]


def apply_alias_sizes(sigs, aliases):
    """An address:size alias names a function the signature export missed."""
    for key in aliases:
        if re.fullmatch(r'[0-9a-fA-F]{8}:\d+', key):
            address, size = key.split(':')
            sigs[key] = (int(address, 16), int(size))


def alias_address(sigs, key):
    """The original address an alias key binds, or None."""
    if key in sigs:
        return sigs[key][0]
    if re.fullmatch(r'[0-9a-fA-F]{8}:\d+', key):
        return int(key.split(':')[0], 16)
    return None


def locate_alias(syms, name, original, ranges):
    """The map occurrence an alias names, by the rule the pairs use."""
    owner = None
    if '<' not in name and '.' not in name and original.count('.') == 1:
        owner = original.split('.')[0]
    return resolve(syms, name, unit=owner, ranges=ranges)


def alias_label(path):
    import modules
    from pathlib import Path
    try:
        return Path(path).resolve().relative_to(modules.SOURCE.resolve()).as_posix()
    except ValueError:
        return Path(path).name


def sibling_alias_entries(original, own_paths):
    """Alias entries of the module's other coverage groups.

    One original address names one routine of ours across the whole module,
    not only within the files one group loads. A bare invocation with alias
    files outside the module's groups reads no siblings.
    """
    import modules
    from pathlib import Path
    own = {str(Path(p).resolve()).casefold() for p in own_paths}
    paths = modules.module_alias_paths(Path(original).name)
    keys = {str(p.resolve()).casefold() for p in paths}
    if not own or not own <= keys:
        return []
    entries = []
    for path in paths:
        if str(path.resolve()).casefold() in own:
            continue
        with open(path, encoding='utf-8') as f:
            entries.extend((str(path), key, value) for key, value in json.load(f).items())
    return entries


def alias_conflicts(entries, sigs, syms, ranges, signature_pairs=(), siblings=(), sibling_signatures=()):
    """Original addresses claimed twice.

    Two alias entries for one address are a conflict even when both name the
    same routine. One alias and the signature of that same routine are the
    normal measurement, not a conflict. Two different routines at one address
    are a conflict too. entries and siblings are (file, key, routine) rows,
    one per alias file entry, so a later file cannot silently replace an
    earlier one. signature_pairs are (original name, map name, map location)
    pairs made from names rather than aliases. A routine is its map location;
    an alias whose routine is not in the map is its name. Only conflicts that
    involve this invocation's own entries or pairs are returned.
    """
    import collections
    claims = collections.defaultdict(list)
    for own, rows in ((True, entries), (False, siblings)):
        for path, key, routine in rows:
            address = alias_address(sigs, key)
            if address is None:
                continue
            loc = locate_alias(syms, routine, key, ranges)
            identity = ('code',) + tuple(loc) if loc else ('name', routine.casefold())
            claims[address].append((identity, dict(file=alias_label(path), key=key, routine=routine), own))
    for original, name, loc in signature_pairs:
        if original in sigs and loc:
            claims[sigs[original][0]].append((('code',) + tuple(loc), dict(signature=original, routine=name), True))
    for group, original, name, loc in sibling_signatures:
        if original in sigs and loc:
            claims[sigs[original][0]].append((
                _pair_identity(name, original, loc, syms, ranges),
                dict(file=group, signature=original, routine=name), False))
    out = []
    for address, rows in sorted(claims.items()):
        # The same file entry can be loaded twice (the call audit reads the
        # group's alias files again). That is one claim. Two keys, or the same
        # key in two files, are two claims even when the routine is the same.
        alias_rows = []
        seen_alias = set()
        for identity, source, own in rows:
            if 'key' not in source:
                continue
            marker = (source.get('file'), source.get('key'), source.get('routine'))
            if marker in seen_alias:
                continue
            seen_alias.add(marker)
            alias_rows.append((identity, source, own))
        if ((len({identity for identity, _, _ in rows}) < 2 and len(alias_rows) < 2)
                or not any(own for _, _, own in rows)):
            continue
        sources = []
        for _, source, _ in rows:
            if source not in sources:
                sources.append(source)
        out.append(dict(address=address, claims=sources))
    return out


def signature_pairs(pairs, entries, syms, ranges):
    """The select_pairs pairs that names made, not alias entries."""
    aliased = {(key, value) for _, key, value in entries}
    out = []
    for name, original, occurrence in pairs:
        if original is None or occurrence is None and (original, name) in aliased:
            continue
        out.append((original, name, occurrence or locate_alias(syms, name, original, ranges)))
    return out


def format_alias_conflict(conflict):
    return 'alias conflict %08X: %s' % (conflict['address'], '; '.join(
        '%s %s -> %s' % (c.get('file', 'signature'), c.get('key', c.get('signature')), c['routine'])
        for c in conflict['claims']))


def select_pairs(syms, sigs, classes, units, aliases, ranges):
    """(map name, original name or None, occurrence or None) in match order.

    A package signature is Unit.Class.Method. The map occurrence compared with
    it is the one that unit owns. Another unit's copy of the same class is not
    a second measurement of that signature. An executable signature is
    Class.Method and has no unit; only the first map occurrence is compared,
    which is the occurrence resolve() used to return for every copy.
    """
    pairs = []
    aliased = set(aliases.values())
    # An address:size alias hides a signature only when it names that same map
    # symbol. A different routine at the address stays, and is a conflict.
    values_at = {}
    for key, value in aliases.items():
        if re.fullmatch(r'[0-9a-fA-F]{8}:\d+', key):
            values_at.setdefault(int(key.split(':')[0], 16), set()).add(value)
    code_syms = sorted((off, name) for name, locs in syms.items() for seg, off in locs if seg == '0001')
    for spec in classes:
        oc, _, nc = spec.partition('=')
        nc = nc or oc
        prefix = nc + '.'
        for off, name in code_syms:
            if not name.startswith(prefix) or name in aliased:
                continue
            method = name[len(prefix):]
            qualified, bare = [], []
            for key in sigs:
                if key == oc + '.' + method or key.endswith('.' + oc + '.' + method):
                    (qualified if key.count('.') >= 2 else bare).append(key)
            orig_name = None
            if qualified:
                owner = unit_at(ranges, '0001', off)
                for key in qualified:
                    if owner and key.split('.')[0].casefold() == owner.casefold():
                        orig_name = key
            elif bare:
                first = next((loc for loc in syms[name] if loc[0] == '0001'), None)
                if first != ('0001', off):
                    continue
                orig_name = bare[-1]
            if orig_name is not None and name in values_at.get(sigs[orig_name][0], ()):
                continue
            pairs.append((name, orig_name, ('0001', off)))
    for unit in units:
        for key in sorted(sigs, key=lambda item: sigs[item][0]):
            parts = key.split('.')
            if (len(parts) == 2 and parts[0] == unit and parts[1] in syms
                    and parts[1] not in aliased
                    and not _alias_is_this_symbol(aliases, key, parts[1], syms, ranges)
                    and parts[1] not in (unit, 'Finalization')):
                pairs.append((parts[1], key, None))
    # Two keys for one address and one routine are one pair. Prefer a key the
    # signature export knows, so the measurement keeps that size.
    seen_alias = {}
    for orig_name, name in aliases.items():
        address = alias_address(sigs, orig_name)
        loc = locate_alias(syms, name, orig_name, ranges)
        identity = ('code',) + tuple(loc) if loc else ('name', name.casefold())
        kept_orig = orig_name if orig_name in sigs else None
        pair = (name, kept_orig, None)
        if address is None:
            pairs.append(pair)
            continue
        marker = (address, identity)
        previous = seen_alias.get(marker)
        if previous is None:
            seen_alias[marker] = len(pairs)
            pairs.append(pair)
        elif pairs[previous][1] is None and kept_orig is not None:
            pairs[previous] = pair
    return pairs


def _alias_is_this_symbol(aliases, key, bare, syms, ranges):
    """True when the alias for this signature key names that same symbol.

    A key that is also a unit signature still leaves the signature in the
    measurement when the alias names a different routine. Both are then a
    conflict. The same symbol is one measurement.
    """
    if key not in aliases:
        return False
    value = aliases[key]
    if value.split('<', 1)[0].casefold() == bare.casefold():
        return True
    left = locate_alias(syms, value, key, ranges)
    right = locate_alias(syms, bare, key, ranges)
    return bool(left and right and left == right)


def _pair_address(orig, sigs):
    if not orig:
        return None
    if orig in sigs:
        return sigs[orig][0]
    if re.fullmatch(r'[0-9a-fA-F]{8}:\d+', orig):
        return int(orig.split(':')[0], 16)
    return None


def _pair_identity(name, orig, occurrence, syms, ranges):
    loc = occurrence or locate_alias(syms, name, orig or '', ranges)
    if loc:
        return ('code',) + tuple(loc)
    return ('name', name.casefold())


def keeps_measurement(binary, group_name, address, identity, siblings, sibling_signatures, sigs, syms, ranges):
    """Whether this group is the one measurement of an address and a routine.

    Claims are alias entries and signature selections, in this group and in
    every other group of the binary. The same routine is measured by the
    group whose units own it, or by the earliest group. A different routine
    at the address is a separate claim. Without a coverage group, nothing is
    dropped.
    """
    if not group_name or address is None:
        return True
    import modules
    claimants = {group_name}
    for path, key, routine in siblings or ():
        if alias_address(sigs, key) != address:
            continue
        loc = locate_alias(syms, routine, key, ranges)
        sib = ('code',) + tuple(loc) if loc else ('name', routine.casefold())
        if sib != identity:
            continue
        owner = modules.group_of_alias_file(binary, path)
        if owner:
            claimants.add(owner)
    for group, original, name, loc in sibling_signatures or ():
        if original not in sigs or sigs[original][0] != address:
            continue
        if _pair_identity(name, original, loc, syms, ranges) == identity:
            claimants.add(group)
    if len(claimants) == 1:
        return True
    unit = unit_at(ranges, identity[1], identity[2]) if identity[0] == 'code' else None
    return modules.counting_group(binary, claimants, unit) == group_name


def sibling_signature_claims(syms, sigs, ranges, binary, group_name):
    """Signature pairs the binary's other groups select.

    An alias in this group and a class or unit signature in another group are
    two claims on one address. The pairs are (group, original, map name, location).
    The signature table decides which names a group owns. select_pairs walks the
    map once per class; doing that for every sibling of every group repeats the
    same walk, so this looks each signature up in the map instead.
    """
    if not group_name:
        return []
    import modules
    claims = []
    for item in modules.GROUPS:
        if item['binary'].casefold() != binary.casefold() or item['name'] == group_name:
            continue
        try:
            paths = modules.alias_paths(item['name'])
        except (FileNotFoundError, ValueError, KeyError):
            continue
        aliases = {}
        aliased = set()
        for path in paths:
            data = json.loads(path.read_text(encoding='utf-8'))
            aliases.update(data)
            aliased.update(data.items())
        values = set(aliases.values())
        values_at = {}
        for key, value in aliases.items():
            if re.fullmatch(r'[0-9a-fA-F]{8}:\d+', key):
                values_at.setdefault(int(key.split(':')[0], 16), set()).add(value)
        classes = {name.casefold() for name in modules.classes_of(item['name'])}
        units = {unit.casefold() for unit in modules.units_of(item['name'])}
        for original, (address, _size) in sigs.items():
            parts = original.split('.')
            if len(parts) == 3 and parts[1].casefold() in classes:
                map_name = parts[1] + '.' + parts[2]
                if map_name in values or map_name in values_at.get(address, ()):
                    continue
                loc = resolve(syms, map_name, unit=parts[0], ranges=ranges)
                if not loc or (original, map_name) in aliased:
                    continue
                claims.append((item['name'], original, map_name, loc))
            elif (len(parts) == 2 and parts[0].casefold() in units and parts[1] in syms
                    and parts[1] not in values
                    and not _alias_is_this_symbol(aliases, original, parts[1], syms, ranges)
                    and parts[1].casefold() not in (parts[0].casefold(), 'finalization')
                    and (original, parts[1]) not in aliased):
                # locate_alias is None when this map has the name in another
                # unit. The signature is still a claim: an unlocated
                # measurement of that address has the same name identity.
                loc = locate_alias(syms, parts[1], original, ranges)
                claims.append((item['name'], original, parts[1], loc))
    return claims


def unique_measurements(pairs, sigs, syms, ranges, siblings, binary, group_name, sibling_signatures=()):
    """One measurement per original address and routine.

    Two keys for one routine, here or in a sibling group, count once. A
    sibling may claim the address with an alias or with a signature. The
    group whose units own the routine measures it; otherwise the earliest
    group does. A different routine at that address is kept, so the conflict
    stays visible. Without a coverage group, sibling claims are not dropped.
    """
    collapsed = []
    seen = set()
    for name, orig, occurrence in pairs:
        address = _pair_address(orig, sigs)
        identity = _pair_identity(name, orig, occurrence, syms, ranges)
        if address is not None:
            marker = (address, identity)
            if marker in seen:
                continue
            seen.add(marker)
        collapsed.append((name, orig, occurrence, address, identity))
    out = []
    for name, orig, occurrence, address, identity in collapsed:
        if keeps_measurement(binary, group_name, address, identity, siblings, sibling_signatures,
                             sigs, syms, ranges):
            out.append((name, orig, occurrence))
    return out


def normalize(ins, img):
    """Operand text with addresses masked, so that relocated code compares equal."""
    op = ins.op_str

    def mask(m):
        v = int(m.group(0), 16)
        return 'ADDR' if img.contains(v) else m.group(0)
    op = re.sub(r'0x[0-9a-fA-F]+', mask, op)
    if ins.mnemonic in ('call', 'jmp') or ins.mnemonic.startswith('j'):
        op = 'TARGET' if re.fullmatch(r'(0x[0-9a-f]+|ADDR)', op) else op
    return ins.mnemonic, op


def disasm_skipping_tables(md, img, va, size, on_exception):
    """Use the shared decoder so case data cannot differ between check layers."""
    return [norm for norm, _ in decode_stream(md, img, va, size, on_exception)
            if norm[0] != '.handlers']


def decode_stream(md, img, va, size, on_exception):
    from match_flow import decode
    return decode(md, img, va, size, on_exception, normalize)


def control_flow(md, old, new, ova, nva, osize, nsize, sigs, helpers, include_reached=False):
    from match_flow import original_extent, compare_cfg
    extent = original_extent(sigs, ova, osize)
    a = decode_stream(md, old, ova, extent, next((p for p, n in helpers[0].items() if n == '@HandleOnException'), None))
    b = decode_stream(md, new, nva, nsize, next((p for p, n in helpers[1].items() if n == '@HandleOnException'), None))
    reached = []
    classes, details = compare_cfg(a, b, ova, nva, extent, nsize, old, new, helpers, reached)
    if extent < osize:
        reason = 'extent_truncated_by_next_signature'
        classes = sorted(set(classes + [reason]))
        details.append(dict(classification=reason, original_size=osize, extent=extent))
    result = a, b, classes, details
    return result + tuple(reached) if include_reached else result


def compare(a, b):
    n = min(len(a), len(b))
    for i in range(n):
        if a[i][0] != b[i][0] or a[i][1] != b[i][1]:
            return i
    return -1 if len(a) == len(b) else n


def main():
    show = None
    aliases = {}
    quiet = False
    units = []
    alias_paths, alias_entries = [], []
    import modules
    argv = modules.expand_group(sys.argv[1:])
    while argv and argv[0].startswith('--'):
        opt = argv.pop(0)
        if opt == '--show':
            show = argv.pop(0)
        elif opt == '--alias':
            path = argv.pop(0)
            data = json.load(open(path, encoding='utf-8'))
            alias_paths.append(path)
            alias_entries.extend((path, key, value) for key, value in data.items())
            aliases.update(data)
        elif opt == '--quiet':
            quiet = True
        elif opt == '--units':
            units += argv.pop(0).split(',')
        else:
            sys.exit('unknown option ' + opt)
    exe, mapf, orig, sigf = argv[:4]
    classes = argv[4:]
    new = Image(exe)
    old = Image(orig)
    syms, segs = map_symbols(mapf)
    sigs = {}
    for fn in json.load(open(sigf, encoding='utf-8')):
        n = modules.signature_name(fn['name'])
        sigs[n] = (int(fn['addr'], 16), fn['size'])
    apply_alias_sizes(sigs, aliases)
    ranges = map_units(mapf)
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    md.detail = True
    # code segment 0001 starts at the first section's VA
    text_va = new.base + new.pe.sections[0].VirtualAddress
    # the on-exception handler entry: an import thunk in the original module, a symbol in the map here
    old_on_exc = find_import_thunk(old, 'System.@HandleOnException')
    new_on_exc = None
    if '@HandleOnException' in syms:
        new_on_exc = text_va + syms['@HandleOnException'][0][1]
    code_syms = sorted((off, name) for name, locs in syms.items() for seg, off in locs if seg == '0001')

    pairs = select_pairs(syms, sigs, classes, units, aliases, ranges)
    siblings = sibling_alias_entries(orig, alias_paths)
    binary = os.path.basename(orig)
    # Both routines of a conflict are still compared; the conflict is reported.
    # The same routine claimed by two groups, by alias or by signature, is
    # measured in only one of them.
    group_name = modules.group_for_alias_paths(binary, alias_paths)
    sibling_signatures = sibling_signature_claims(syms, sigs, ranges, binary, group_name)
    pairs = unique_measurements(pairs, sigs, syms, ranges, siblings, binary, group_name,
                                sibling_signatures)
    for conflict in alias_conflicts(alias_entries, sigs, syms, ranges,
                                    signature_pairs(pairs, alias_entries, syms, ranges),
                                    siblings, sibling_signatures):
        print(format_alias_conflict(conflict))

    from types import SimpleNamespace
    from match_flow import helper_addresses
    helpers = helper_addresses(SimpleNamespace(old=old, syms=syms, text=text_va))
    total = ident = 0
    total_bytes = ident_bytes = 0
    for name, orig_name, occurrence in pairs:
        if orig_name is None:
            print('%-40s no original' % name)
            continue
        # A unit routine's map name is the bare identifier (Register) and its
        # signature is Unit.Name. An alias such as Class.vmt0C -> Class.Method
        # also has a one-dot original name, but the map name contains a dot;
        # scoping that to a unit called "Class" drops the pair.
        owner = None
        if (occurrence is None and '<' not in name and '.' not in name
                and orig_name.count('.') == 1):
            owner = orig_name.split('.')[0]
        loc = occurrence or resolve(syms, name, unit=owner, ranges=ranges)
        if loc is None:
            print('%-40s not in map (unreferenced, smart-linked out?)' % name)
            continue
        ova, osize = sigs[orig_name]
        seg, off = loc
        nva = text_va + off
        # the new function's size: up to the next symbol in the map
        nxt = min((o for (o, n) in code_syms if o > off), default=off + osize + 64)
        nsize = nxt - off
        a = disasm_skipping_tables(md, old, ova, osize, old_on_exc)
        b = disasm_skipping_tables(md, new, nva, min(nsize, osize + 32), new_on_exc)[:len(a)]
        while b and b[-1][0] in ('int3', 'nop') and len(b) > len(a):
            b.pop()
        d = compare(a, b)
        flow_classes = []
        if d == -1:
            _, _, flow_classes, flow_details = control_flow(md, old, new, ova, nva, osize, nsize, sigs, helpers)
        total += 1
        total_bytes += osize
        if show and name.endswith(show):
            print('==== %s: original (%s) | compiled' % (name, orig_name))
            for i in range(max(len(a), len(b))):
                l = '%-8s %-34s' % a[i] if i < len(a) else ' ' * 43
                r = '%-8s %s' % b[i] if i < len(b) else ''
                print('  %3d  %s | %s' % (i, l, r))
            if flow_classes:
                print('  control-flow details (function-relative offsets): ' + json.dumps(flow_details))
        if d == -1 and not flow_classes:
            ident += 1
            ident_bytes += osize
            if not quiet:
                print('%-40s MATCH  %d instructions, %d bytes' % (name, len(a), osize))
        elif flow_classes:
            print('%-40s differs (control flow: %s)' % (name, ', '.join(flow_classes)))
        else:
            print('%-40s differs at instruction %d of %d/%d' % (name, d, len(a), len(b)))
            for i in range(max(0, d - 2), min(len(a), len(b), d + 3)):
                print('    %3d  old: %-8s %-30s new: %-8s %s' % (i, a[i][0], a[i][1], b[i][0], b[i][1]))
    print('%d of %d functions match, %d of %d bytes' % (ident, total, ident_bytes, total_bytes))


if __name__ == '__main__':
    main()
