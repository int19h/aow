"""Compare the machine code of methods compiled with Delphi 3 against the originals in a game module.

Usage: match.py [--show Method] [--alias aliases.json] [--quiet] <compiled.exe> <compiled.map>
                <original module> <signatures.json> <OrigClass>[=NewClass] ...

Example:
  match.py --alias src/delphi3/match-aliases.json BUILD/Enginep.dpl BUILD/Enginep.map \
           "D:\\Games\\GOG\\Age of Wonders\\Enginep.dpl" data/signatures/Enginep.dpl.json TPropertyTable TIntegerList

For every method of each class found in the .map file, the original function with the same short name is
looked up in the Ghidra signature export, both byte ranges are disassembled with capstone, and the
instruction streams are compared with relocated address fields masked and direct transfer targets
replaced by TARGET. The result per method: identical, or the first differing instruction.

An alias file maps original function names that are not class methods (unit procedures, nested functions
that Ghidra named FUN_xxxxxxxx) to the symbol name the .map file gives them, for example
{"FUN_555140bc": "QuickSort", "Engine.FillInteger": "FillInteger"}. A value "Name<Owner" picks the occurrence of a
repeated name (nested functions) that the compiler emitted right before Owner. A key "address:size" names a
function that Ghidra did not create (for example the tiny sort comparison functions).

--show Method prints the two instruction streams side by side for that method.
--quiet prints only the methods that differ and the totals.
An operand field is masked only when a base relocation covers exactly its four bytes
(tools/match_fields.py): a constant that merely lies inside an image is compared as a
literal, and a field whose relocation coverage is unknown never compares equal.
A case jump table after 'jmp dword ptr [reg*4 + table]' is compared as function-relative
targets plus the exact sparse byte-index table, using the selector bound. Direct reads of
read-only, relocation-free constant cells compare the loaded bytes. Local transfers and typed exception tables
are checked as relative offsets on decoded instruction boundaries; incomplete flow differs.
External address identity remains a separate address-checking obligation.
--units Unit1,Unit2 also compares every unit-level function of those units (original name "Unit.Name")
whose bare name is a symbol of the map file, so only nested and unnamed functions need aliases.
"""
import collections, json, mmap, os, re, struct, sys
import pefile
import capstone

for _cap in ('MAX_IMPORT_SYMBOLS', 'MAX_RESOURCE_ENTRIES', 'MAX_RESOURCE_DEPTH',
             'MAX_ALLOWED_ENTRIES', 'MAX_SECTIONS', 'MAX_SYMBOL_NAME_LENGTH',
             'MAX_IMPORT_NAME_LENGTH', 'MAX_DLL_LENGTH'):
    if hasattr(pefile, _cap):
        setattr(pefile, _cap, sys.maxsize)


class Image:
    def __init__(self, path, data=None):
        self.path = str(path)
        self.pe = pefile.PE(None if data is not None else path, data=data, fast_load=True,
                            max_symbol_exports=sys.maxsize, max_repeated_symbol=sys.maxsize)
        self.base = self.pe.OPTIONAL_HEADER.ImageBase
        self.data = self.pe.get_memory_mapped_image()
        self.lo = self.base
        self.hi = self.base + len(self.data)

    def bytes_at(self, va, n):
        return bytes(self.data[va - self.base: va - self.base + n])

    def contains(self, v):
        return self.lo <= v < self.hi


_ImportEntry = collections.namedtuple('_ImportEntry', 'dll imports')
_ImportSymbol = collections.namedtuple('_ImportSymbol', 'address name ordinal')


def parse_imports_once(img):
    # Parse every real PE image (whether path/mmap-backed or buffer-backed) through peraw without pefile fallback.
    if not getattr(img.pe, '_aow_imports_parsed', False):
        if isinstance(img.pe, pefile.PE):
            import peraw
            raw = getattr(img.pe, '__data__', None)
            if not isinstance(raw, (bytes, bytearray, memoryview, mmap.mmap)):
                raise peraw.PEError('PE image lacks raw backing bytes')
            parsed = peraw.imports(peraw.Image(memoryview(raw)))
            img.pe.DIRECTORY_ENTRY_IMPORT = [
                _ImportEntry(d.dll.encode('latin1'),
                             [_ImportSymbol(i.address,
                                            i.name.encode('latin1') if i.name is not None else None,
                                            i.ordinal)
                              for i in d.imports])
                for d in parsed]
        img.pe._aow_imports_parsed = True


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
    """A map symbol in a unit, by ownership.locate's rule, or None.

    'Name' is the one CODE occurrence in `unit` when a unit is given. 'Name<Owner'
    is the occurrence of Name with the highest address below Owner, and both
    must belong to the same unit. A repeated class or Register in another unit
    is not a stand-in, and a missing or repeated occurrence is None rather
    than another copy. Without map ranges the first CODE occurrence is used.
    """
    import ownership
    return ownership.locate(syms, ranges, name, unit=unit)[0]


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


def locate_alias(syms, name, original, ranges, owned=(), unit_of=None):
    """The map occurrence an alias names, by the rule the pairs use."""
    import ownership
    return ownership.place_alias(syms, ranges, original, name, owned, unit_of)[0]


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
        entries.extend((str(path), key, value) for key, value in modules.load_aliases(path).items())
    return entries


def alias_conflicts(entries, sigs, syms, ranges, signature_pairs=(), siblings=(), sibling_signatures=(),
                    binary='', group_name=None, copies=()):
    """Original addresses claimed twice.

    The claim registry decides. Two alias entries for one address are a
    conflict even when both name the same routine. One alias and the signature
    of that same routine are one identity, not a conflict. Two different
    routines at one address are a conflict, including a signature the host map
    does not locate. Only conflicts that involve this invocation are returned.
    """
    import ownership
    registry = ownership.build_registry(
        entries, sigs, syms, ranges, signature_pairs, siblings, sibling_signatures,
        copies, binary, group_name)
    return registry.conflict_rows()


def signature_pairs(pairs, entries, syms, ranges):
    """The select_pairs pairs that names made, not alias entries."""
    aliased = {(key, value) for _, key, value in entries}
    out = []
    for pair in pairs:
        name, original, occurrence = pair
        origin = getattr(pair, 'origin', None)
        if original is None or origin == 'alias':
            continue
        if origin is None:
            # A bare tuple (no placement): the old adapter.
            if occurrence is None and (original, name) in aliased:
                continue
            occurrence = occurrence or locate_alias(syms, name, original, ranges)
        out.append((original, name, occurrence))
    return out


def format_alias_conflict(conflict):
    return 'alias conflict %08X: %s' % (conflict['address'], '; '.join(
        '%s %s -> %s' % (c.get('file', 'signature'), c.get('key', c.get('signature')), c['routine'])
        for c in conflict['claims']))


def select_pairs(syms, sigs, classes, units, aliases, ranges, owned=()):
    """Placed pairs (map name, original name or None, occurrence) in match order.

    Each item is an ownership.Placement. A package signature is
    Unit.Class.Method. The map occurrence compared with it is the one that
    unit owns. Another unit's copy of the same class is not a second
    measurement of that signature. An executable signature is Class.Method
    and has no unit; only the first map occurrence is compared.

    Signatures and aliases are placed independently. An alias replaces a
    signature pair only when both are the same original address placed at
    the same occurrence, which is one routine: then the signature,
    with its real size, is the one measurement. An alias for B never hides A
    because both spell the same map name. A pair whose placement failed is
    kept with its reason, and gives no address.
    """
    import ownership
    place = ownership.Placement

    def identity(name, key, address):
        return ownership.identity_of(name, key, syms, ranges, owned, ownership.signatures_at(sigs, address))

    pairs = []
    code_syms = sorted((off, name) for name, locs in syms.items() for seg, off in locs if seg == '0001')
    for spec in classes:
        oc, _, nc = spec.partition('=')
        nc = nc or oc
        prefix = nc + '.'
        for off, name in code_syms:
            if not name.startswith(prefix):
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
            address = sigs[orig_name][0] if orig_name is not None else None
            pairs.append(place(name, orig_name, ('0001', off), 'signature', None, address,
                               unit_at(ranges, '0001', off)))
    for unit in units:
        for key in sorted(sigs, key=lambda item: sigs[item][0]):
            parts = key.split('.')
            if (len(parts) == 2 and parts[0] == unit and parts[1] in syms
                    and not ownership.is_initializer(parts[0], parts[1])):
                occurrence, reason = ownership.place_signature(syms, ranges, key, parts[1], owned)
                pairs.append(place(parts[1], key, occurrence, 'signature', reason, sigs[key][0], unit))
    # One original address placed at one occurrence is one routine on this
    # map, whatever the alias spells it as: the signature measures it.
    # The identity is part of the key: a different routine at the same
    # address and occurrence is a conflict for the registry, never dropped.
    # The same routine is the same identity, or, when one of the two keys is
    # an address key (FUN_, address:size) that spells no routine, the same
    # map symbol at the same occurrence: identity_of spells one routine
    # differently by key kind. Two named keys that spell different routines
    # stay apart here and are a conflict in the registry.
    def routine(name, key, address):
        return (identity(name, key, address), name.split('<', 1)[0].casefold(),
                ownership.is_anonymous_key(key))

    def same(left, right):
        return left[0] == right[0] or (left[1] == right[1] and (left[2] or right[2]))

    measured = collections.defaultdict(list)
    for pair in pairs:
        if pair[1] is not None and pair[2] is not None:
            measured[pair.address, pair[2]].append(routine(pair[0], pair[1], pair.address))
    # Two keys for one address, one routine and one occurrence are one pair.
    # Prefer a key the signature export knows, so the measurement keeps that size.
    seen_alias = collections.defaultdict(list)
    for orig_name, name in aliases.items():
        address = alias_address(sigs, orig_name)
        occurrence, reason = ownership.place_alias(syms, ranges, orig_name, name, owned)
        kept_orig = orig_name if orig_name in sigs else None
        pair = place(name, kept_orig, occurrence, 'alias', reason, address)
        if address is None or occurrence is None:
            pairs.append(pair)
            continue
        this = routine(name, orig_name, address)
        if any(same(this, other) for other in measured[address, occurrence]):
            continue
        previous = next((k for other, k in seen_alias[address, occurrence] if same(this, other)), None)
        if previous is None:
            seen_alias[address, occurrence].append((this, len(pairs)))
            pairs.append(pair)
        elif pairs[previous][1] is None and kept_orig is not None:
            pairs[previous] = pair
    # A class symbol without a signature is "no original" only when no alias
    # gives that same occurrence an original.
    named = {pair[2] for pair in pairs if pair[1] is not None and pair[2] is not None}
    return [pair for pair in pairs if pair[1] is not None or pair[2] is None or pair[2] not in named]


def _alias_is_this_symbol(aliases, key, bare, syms, ranges):
    """True when the alias for this signature key names that same symbol.

    A key that is also a unit signature still leaves the signature in the
    measurement when the alias names a different routine. Both are then a
    conflict. The same symbol is one measurement.
    """
    import ownership
    return ownership.same_symbol(aliases, key, bare, syms, ranges)


def _pair_address(orig, sigs):
    if not orig:
        return None
    if orig in sigs:
        return sigs[orig][0]
    if re.fullmatch(r'[0-9a-fA-F]{8}:\d+', orig):
        return int(orig.split(':')[0], 16)
    return None


def _pair_identity(name, orig, occurrence, syms, ranges, sigs=None, group_name=None):
    """Identity of one pair. The occurrence is not part of the identity."""
    import ownership
    del occurrence
    return ownership.pair_identity(name, orig, syms, ranges, sigs, group_name)


def keeps_measurement(binary, group_name, address, identity, siblings, sibling_signatures, sigs, syms, ranges):
    """Whether this group is the one measurement of an address and a routine."""
    import ownership
    registry = ownership.build_registry(
        (), sigs, syms, ranges, (), siblings, sibling_signatures, (), binary, group_name)
    return registry.keeps(group_name, address, identity)


def sibling_signature_claims(syms, sigs, ranges, binary, group_name):
    """Signature pairs the binary's other groups select.

    The pairs are (group, original, map name, location). Location is None
    when this host's map does not contain the symbol. The claim still stands.
    """
    import ownership
    return ownership.sibling_signature_claims(syms, sigs, ranges, binary, group_name)


def unique_measurements(pairs, sigs, syms, ranges, siblings, binary, group_name, sibling_signatures=()):
    """One measurement per original address and routine.

    The claim registry keeps the group whose units own the routine, or the
    earliest group. A different routine at that address is kept.
    """
    import ownership
    registry = ownership.build_registry(
        (), sigs, syms, ranges, (), siblings, sibling_signatures, (), binary, group_name)
    return ownership.filter_measurements(pairs, registry, sigs, syms, ranges, group_name)


def disasm_skipping_tables(md, img, va, size, on_exception):
    """Use the shared decoder so case data cannot differ between check layers."""
    return [norm for norm, _ in decode_stream(md, img, va, size, on_exception)
            if norm[0] != '.handlers']


def decode_stream(md, img, va, size, on_exception):
    """Decoded rows (normalized, instruction); fields are masked by relocation."""
    import match_fields
    from match_flow import decode
    return decode(md, img, va, size, on_exception,
                  lambda ins, image: match_fields.normalize(ins, image, md=md))


def control_flow(md, old, new, ova, nva, osize, nsize, sigs, helpers, include_reached=False,
                 starts=(None, None), out=None):
    """Both sides' reached rows and the comparison classes (match_flow.analyze_pair).

    osize is the signature's size hint; nsize the distance to the next CODE
    map start (None for the last). starts are the original's extra starts
    (sibling address:size claims) and the compiled CODE starts. out, a dict,
    receives the Pair.
    """
    from match_flow import analyze_pair
    pair = analyze_pair(md, old, new, ova, nva, osize, nsize, sigs, helpers, starts)
    if out is not None:
        out['pair'] = pair
    result = pair.a.rows, pair.b.rows, pair.classes, pair.details
    return result + tuple(pair.reached) if include_reached else result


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
    register_path = None
    alias_paths, alias_entries = [], []
    import modules
    argv = modules.expand_group(sys.argv[1:])
    while argv and argv[0].startswith('--'):
        opt = argv.pop(0)
        if opt == '--show':
            show = argv.pop(0)
        elif opt == '--alias':
            path = argv.pop(0)
            data = modules.load_aliases(path)
            alias_paths.append(path)
            alias_entries.extend((path, key, value) for key, value in data.items())
            aliases.update(data)
        elif opt == '--quiet':
            quiet = True
        elif opt == '--units':
            units += argv.pop(0).split(',')
        elif opt == '--register':
            register_path = argv.pop(0)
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
    from match_flow import import_thunk
    old_on_exc = import_thunk(old, 'System.@HandleOnException')
    new_on_exc = None
    if '@HandleOnException' in syms:
        new_on_exc = text_va + syms['@HandleOnException'][0][1]
    code_syms = sorted((off, name) for name, locs in syms.items() for seg, off in locs if seg == '0001')

    import ownership
    binary = os.path.basename(orig)
    group_name = modules.group_for_alias_paths(binary, alias_paths)
    pairs = select_pairs(syms, sigs, classes, units, aliases, ranges, ownership.owned_units_of(group_name))
    siblings = sibling_alias_entries(orig, alias_paths)
    # Both routines of a conflict are still compared; the conflict is reported.
    # The same routine claimed by two groups, by alias or by signature, is
    # measured in only one of them.
    sibling_signatures = sibling_signature_claims(syms, sigs, ranges, binary, group_name)
    pairs = unique_measurements(pairs, sigs, syms, ranges, siblings, binary, group_name,
                                sibling_signatures)
    for conflict in alias_conflicts(alias_entries, sigs, syms, ranges,
                                    signature_pairs(pairs, alias_entries, syms, ranges),
                                    siblings, sibling_signatures, binary, group_name):
        print(format_alias_conflict(conflict))

    from types import SimpleNamespace
    from match_flow import helper_addresses
    import layout_register
    helpers = helper_addresses(SimpleNamespace(old=old, syms=syms, text=text_va))
    code_starts = {text_va + off for off, _ in code_syms}
    extra_starts = tuple(alias_address(sigs, key) for _, key, _ in siblings
                         if re.fullmatch(r'[0-9a-fA-F]{8}:\d+', key))
    patched_by_symbol = {}
    try:
        reg_data = layout_register.load(register_path)
    except layout_register.RegisterError as error:
        sys.exit('register invalid: %s' % error)
    for p_entry in layout_register.post_link_entries(reg_data, binary):
        patched_by_symbol[p_entry['symbol']] = p_entry

    def find_patch_entry(sym_name, orig_sym):
        for candidate in (sym_name, orig_sym):
            if not candidate:
                continue
            short = candidate.rsplit('.', 1)[-1]
            if candidate in patched_by_symbol:
                return patched_by_symbol[candidate]
            if short in patched_by_symbol:
                return patched_by_symbol[short]
        return None

    total = ident = 0
    total_bytes = ident_bytes = 0
    patched_total = patched_agreed = 0
    patched_total_bytes = patched_agreed_bytes = 0
    compared = [0, 0]
    info = {}
    for pair in pairs:
        name, orig_name, loc = pair
        if orig_name is None:
            print('%-40s no original' % name)
            continue
        if loc is None:
            # select_pairs placed every pair, or recorded why it could not.
            print('%-40s not in map (%s)' % (name, getattr(pair, 'reason', None) or 'not placed'))
            continue
        ova, osize = sigs[orig_name]
        seg, off = loc
        nva = text_va + off
        # The compiled bound: the next CODE map start, or the section end.
        nxt = min((o for (o, n) in code_syms if o > off), default=None)
        nsize = None if nxt is None else nxt - off
        # Both sides are the reached rows of one closure from the entry,
        # bounded by the next start; the declared size is only a hint.
        a, b, flow_classes, flow_details = control_flow(md, old, new, ova, nva, osize, nsize, sigs, helpers,
                                                        starts=(extra_starts, code_starts), out=info)
        a, b = [norm for norm, _ in a], [norm for norm, _ in b]
        d = compare(a, b)
        patch_entry = find_patch_entry(name, orig_name)
        if patch_entry is not None:
            patched_total += 1
            patched_total_bytes += osize
            _, _, payload = layout_register.patch_span(patch_entry)
            expected_window = (bytes.fromhex(patch_entry['before_hex']) + payload
                               + bytes.fromhex(patch_entry['after_hex']))
            win_start = patch_entry['symbol_offset'] - len(bytes.fromhex(patch_entry['before_hex']))
            old_win = old.bytes_at(ova + win_start, len(expected_window)) if win_start >= 0 else b''
            new_win = new.bytes_at(nva + win_start, len(expected_window)) if win_start >= 0 else b''
            bytes_agree = (win_start >= 0 and old_win == expected_window and new_win == expected_window
                           and d == -1 and not flow_classes)
            if show and name.endswith(show):
                print('==== %s: original (%s) | compiled [post-link patch %s]' % (
                    name, orig_name, patch_entry['id']))
                for i in range(max(len(a), len(b))):
                    l = '%-8s %-34s' % a[i] if i < len(a) else ' ' * 43
                    r = '%-8s %s' % b[i] if i < len(b) else ''
                    print('  %3d  %s | %s' % (i, l, r))
            if bytes_agree:
                patched_agreed += 1
                patched_agreed_bytes += osize
                if not quiet:
                    print('%-40s PATCHED  %d instructions, %d bytes (excluded from MATCH: %s)' % (
                        name, len(a), osize, patch_entry['id']))
            else:
                print('%-40s patched differs (%s)' % (name, patch_entry['id']))
            continue
        compared[0] += info['pair'].a.code_bytes
        compared[1] += info['pair'].a.data_bytes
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
        elif d != -1:
            print('%-40s differs at instruction %d of %d/%d' % (name, d, len(a), len(b)))
            for i in range(max(0, d - 2), min(len(a), len(b), d + 3)):
                print('    %3d  old: %-8s %-30s new: %-8s %s' % (i, a[i][0], a[i][1], b[i][0], b[i][1]))
        else:
            print('%-40s differs (control flow: %s)' % (name, ', '.join(flow_classes)))
    # Byte totals are the signatures' nominal sizes; the compared spans are
    # what the closures reached in the originals.
    print('compared spans: %d instruction bytes and %d data bytes reached in the originals' % tuple(compared))
    if patched_total:
        print('post-link patched (excluded from MATCH): %d of %d agree, %d of %d bytes' % (
            patched_agreed, patched_total, patched_agreed_bytes, patched_total_bytes))
    print('%d of %d functions match, %d of %d bytes' % (ident, total, ident_bytes, total_bytes))


if __name__ == '__main__':
    main()
