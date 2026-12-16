"""Which unit and which group owns a symbol, a key, or an original address.

match, addrcheck, casecheck, callcheck and placeholders ask this module.
A second parser of the same key is a second rule, and the neighbours of a
one-case fix live in that gap. The claim registry is the only place that
decides a conflict or which group measures an address.

Key form              Rule
--------------------  ----------------------------------------------------------
Unit.Name             Unit is the first component, symbol the second.
                      (unit, unit) and (unit, Finalization) are not measurements.
Unit.Class.Method     Unit is the first component, symbol is Class.Method.
                      A group owns it when it owns that class and that unit.
                      A unit this group lists, and no sibling copies, is in
                      scope for every compiled symbol of that unit.
Class.Method          Two parts, and the first is a class rather than a unit.
                      The group that lists the class owns it.
Name<Owner            A unit token names that unit. A routine or a class names
                      the map unit of that symbol; several units are cut down
                      to the units this group owns.
FUN_xxx               The map unit of the value, cut down the same way.
addr:size             The same as FUN_. The key carries an address, not a unit.
Class.vmtNN           The prefix is a class, never a unit. The value's symbol
                      supplies the unit.
initializer           Unaliased (unit, unit) and (unit, Finalization) are out of
                      scope on the original and the compiled side. An alias of
                      that symbol still claims the owner's unit. Initialization
                      is an ordinary symbol.
program .pas          After initializers, a program owns each unit in its directory.
multi-map             A signature's identity is its key. The host map is not
                      required to contain the symbol. One identity is measured
                      by the group whose units own it, else the earliest group.
"""

import collections
import json
import re
from functools import lru_cache


_VMT = re.compile(r'vmt[0-9a-fA-F]+')
_FUN = re.compile(r'FUN_[0-9a-fA-F]+')
_SIZED = re.compile(r'[0-9a-fA-F]{8}:\d+')


def is_initializer(unit, name):
    """True for the unit's own name and for Finalization. Not Initialization."""
    if not unit or not name:
        return False
    folded = str(name).split('<', 1)[0].casefold()
    return folded in (str(unit).casefold(), 'finalization')


def is_vmt_key(key):
    if not key or '.' not in key:
        return False
    return bool(_VMT.fullmatch(key.split('.')[-1]))


def describe_signature(name):
    """(unit or None, symbol, kind) for a signature name, or None for FUN_.

    kind is 'method', 'unit', 'class', 'vmt' or 'bare'. Placeholders and the
    checkers share this split.
    """
    parts = [part for part in str(name).split('.') if part]
    if not parts or parts[0].casefold().startswith('fun_'):
        return None
    if is_vmt_key(name):
        return None, name.casefold(), 'vmt'
    if len(parts) >= 3:
        return parts[0].casefold(), '.'.join(parts[1:]).casefold(), 'method'
    if len(parts) == 2:
        return parts[0].casefold(), parts[1].casefold(), 'unit'
    return None, parts[0].casefold(), 'bare'


def routine_identity(symbol, unit):
    """One routine is (unit, symbol). Without a unit it is the symbol alone."""
    bare = str(symbol).split('<', 1)[0].casefold()
    if unit:
        return ('routine', str(unit).casefold(), bare)
    return ('name', bare)


def clear_caches():
    _selection.cache_clear()
    _alias_map.cache_clear()
    _shared_copy_units.cache_clear()


@lru_cache(maxsize=None)
def _selection(group_name):
    import modules
    item = modules.group(group_name)
    units = frozenset(unit.casefold() for unit in modules.units_of(group_name))
    classes = frozenset(name.casefold() for name in modules.classes_of(group_name))
    owned = frozenset(modules.copy_units(item))
    return units, classes, owned


@lru_cache(maxsize=None)
def _alias_map(group_name):
    import modules
    try:
        paths = modules.alias_paths(group_name)
    except (FileNotFoundError, ValueError, KeyError, OSError):
        return ()
    rows = []
    for path in paths:
        data = json.loads(path.read_text(encoding='utf-8'))
        rows.append((str(path), tuple(data.items())))
    return tuple(rows)


def owned_units_of(group_name):
    if not group_name:
        return frozenset()
    try:
        return _selection(group_name)[2]
    except KeyError:
        return frozenset()


def group_owns_signature(group_name, original):
    """Whether this group's selection includes the signature key.

    A class method also has to sit in a unit the group owns. A unit routine
    has to name one of the group's units. FUN_ and address keys are not
    signature selections. Initializers are not either.
    """
    try:
        units, classes, owned = _selection(group_name)
    except KeyError:
        return False
    parts = original.split('.')
    if len(parts) == 3:
        return parts[1].casefold() in classes and parts[0].casefold() in owned
    if len(parts) == 2 and not is_vmt_key(original) and not is_initializer(parts[0], parts[1]):
        if parts[0].casefold() in units:
            return True
        if parts[0].casefold() in classes:
            return True
    return False


def signature_map_name(group_name, original):
    """The map symbol a signature key selects for this group."""
    parts = original.split('.')
    if len(parts) == 3:
        return parts[1] + '.' + parts[2]
    if len(parts) == 2:
        try:
            units, classes, _owned = _selection(group_name)
        except KeyError:
            units, classes = frozenset(), frozenset()
        if parts[0].casefold() in units and parts[0].casefold() not in classes:
            return parts[1]
        if parts[0].casefold() in units and '.' not in parts[1]:
            # Unit.Name. A class that is also a unit still exposes the bare name
            # only when the second component is the bare identifier.
            return parts[1]
        return original
    return original


def _symbol_units(symbol, syms, ranges):
    import match
    found = {}
    if not syms or not ranges:
        return found
    for seg, off in syms.get(symbol, ()):
        if seg != '0001':
            continue
        unit = match.unit_at(ranges, seg, off)
        if unit:
            found.setdefault(unit.casefold(), unit)
    return found


def _class_method_units(class_name, syms, ranges):
    import match
    found = {}
    if not syms or not ranges or not class_name:
        return found
    prefix = class_name + '.'
    for name, locs in syms.items():
        if not name.startswith(prefix):
            continue
        for seg, off in locs:
            if seg != '0001':
                continue
            unit = match.unit_at(ranges, seg, off)
            if unit:
                found.setdefault(unit.casefold(), unit)
    return found


def _disambiguate(found, owned):
    if len(found) == 1:
        return next(iter(found.values()))
    if len(found) > 1 and owned:
        allowed = {unit.casefold() for unit in owned}
        chosen = [unit for key, unit in found.items() if key in allowed]
        if len(chosen) == 1:
            return chosen[0]
    return None


def _is_unit_token(token, ranges, owned):
    if ranges:
        if token.casefold() in {unit.casefold() for *_, unit in ranges}:
            return True
    if owned and token.casefold() in {unit.casefold() for unit in owned}:
        return True
    return False


def _owner_token_unit(owner, syms, ranges, owned):
    """The unit an <Owner token names."""
    if '.' in owner:
        unit = _disambiguate(_symbol_units(owner, syms, ranges), owned)
        if unit:
            return unit
        return _disambiguate(_class_method_units(owner.split('.', 1)[0], syms, ranges), owned)
    if _is_unit_token(owner, ranges, owned):
        return owner
    unit = _disambiguate(_symbol_units(owner, syms, ranges), owned)
    if unit:
        return unit
    unit = _disambiguate(_class_method_units(owner, syms, ranges), owned)
    if unit:
        return unit
    # No map: the token is the unit name the alias wrote down.
    if not ranges:
        return owner
    return None


def alias_owner_unit(key, syms, ranges):
    """The unit a bare alias value is resolved in, or None for no constraint.

    Unit.Name names that unit, including when this map has no range for it,
    so a missing unit does not bind another unit's homonym. Class.Method and
    Class.vmtNN do not name a unit.
    """
    if not key or key.count('.') != 1 or _FUN.fullmatch(key) or _SIZED.fullmatch(key):
        return None
    head, rest = key.split('.', 1)
    if _VMT.fullmatch(rest):
        return None
    prefix = _key_prefix_unit(key, syms, ranges)
    if prefix:
        return prefix
    if _class_method_units(head, syms, ranges):
        return None
    if ranges:
        return head
    return None


def _key_prefix_unit(key, syms, ranges):
    """A dotted key's prefix, when that prefix is a unit and not a class or a vmt slot."""
    if not key or '.' not in key or _SIZED.fullmatch(key) or _FUN.fullmatch(key):
        return None
    head, rest = key.split('.', 1)
    if _FUN.fullmatch(head) or _VMT.fullmatch(rest) or _VMT.fullmatch(rest.split('.')[-1]):
        return None
    if not ranges:
        if _class_method_units(head, syms, ranges):
            return None
        return head
    if head.casefold() in {unit.casefold() for *_, unit in ranges}:
        return head
    return None


def owner_unit(key, value, syms, ranges, owned=()):
    """The unit this alias key and value claim. None when they claim none."""
    if value and '<' in value:
        return _owner_token_unit(value.split('<', 1)[1], syms, ranges, owned)
    prefix = _key_prefix_unit(key, syms, ranges)
    if prefix:
        return prefix
    bare = (value or '').split('<', 1)[0]
    if not bare:
        return None
    if '.' in bare:
        unit = _disambiguate(_symbol_units(bare, syms, ranges), owned)
        if unit:
            return unit
        return _disambiguate(_class_method_units(bare.split('.', 1)[0], syms, ranges), owned)
    return _disambiguate(_symbol_units(bare, syms, ranges), owned)


def _key_symbol(key, syms, ranges):
    """The routine a unit-qualified key names.

    Unit.Class.Method and Unit.Name reduce to the routine. Class.Method does
    not: the class is not a unit, and reducing it made the signature a
    different identity from the alias of that same method.
    """
    if not key or _FUN.fullmatch(key) or _SIZED.fullmatch(key) or is_vmt_key(key):
        return None
    parts = str(key).split('.')
    if len(parts) == 3:
        return parts[1] + '.' + parts[2]
    if len(parts) == 2 and _key_prefix_unit(key, syms, ranges):
        return parts[1]
    return None


def _matching_unit(key, bare):
    """The signature key's unit when `bare` is that key's symbol."""
    if not key or _FUN.fullmatch(key) or _SIZED.fullmatch(key):
        return None
    parts = key.split('.')
    if len(parts) == 3:
        symbol = parts[1] + '.' + parts[2]
        if bare.casefold() == symbol.casefold():
            return parts[0]
        return None
    if len(parts) == 2 and not _VMT.fullmatch(parts[1]) and '.' not in bare:
        if bare.casefold() == parts[1].casefold():
            return parts[0]
    return None


def _adopt_unit(bare, signatures):
    """The unit of the one signature at this address whose symbol is `bare`."""
    found = {}
    for key in signatures or ():
        unit = _matching_unit(key, bare)
        if unit:
            found.setdefault(unit.casefold(), unit)
    if len(found) == 1:
        return next(iter(found.values()))
    return None


def identity_of(symbol, key, syms, ranges, owned=(), signatures_at=()):
    """Identity of one measured routine.

    The signature key supplies the unit when the measured symbol is that
    key's symbol. An explicit <Owner that resolved is that unit, and is not
    replaced by a same-named signature. An unplaced bare symbol takes the
    unit of the one signature at this address that has the same symbol.
    """
    bare = str(symbol or '').split('<', 1)[0]
    # complete_inputs measures a unit signature under its key. That is the
    # same routine as the key's symbol, not a different dotted name.
    if key and bare.casefold() == str(key).casefold():
        reduced = _key_symbol(key, syms, ranges)
        if reduced:
            bare = reduced
    if not bare:
        return ('name', '')
    # An explicit owner is that unit, even when the key's symbol matches.
    if symbol and '<' in symbol:
        placed = _owner_token_unit(symbol.split('<', 1)[1], syms, ranges, owned)
        if placed:
            return routine_identity(bare, placed)
        return routine_identity(bare, None)
    matched = _matching_unit(key, bare)
    if matched:
        return routine_identity(bare, matched)
    parts = str(key or '').split('.')
    prefix = _key_prefix_unit(key, syms, ranges)
    if prefix and len(parts) == 2 and bare.casefold() == parts[1].casefold():
        return routine_identity(bare, prefix)
    placed = owner_unit('', bare, syms, ranges, owned)
    if placed:
        return routine_identity(bare, placed)
    adopted = _adopt_unit(bare, signatures_at)
    if adopted:
        return routine_identity(bare, adopted)
    return routine_identity(bare, None)


def signatures_at(sigs, address):
    if not sigs or address is None:
        return ()
    return tuple(key for key, (addr, _size) in sigs.items() if addr == address)


def same_symbol(aliases, key, bare, syms, ranges):
    """True when the alias at `key` names `bare`, not a different routine."""
    import match
    if key not in aliases:
        return False
    value = aliases[key]
    if value.split('<', 1)[0].casefold() == bare.casefold():
        return True
    left = match.locate_alias(syms, value, key, ranges)
    right = match.locate_alias(syms, bare, key, ranges)
    return bool(left and right and left == right)


def claim_location(syms, ranges, original, map_name):
    """Where this map places the signature, or None when it does not."""
    import match
    if not syms or not map_name:
        return None
    parts = original.split('.')
    if len(parts) >= 2 and '.' not in map_name.split('<', 1)[0]:
        return match.resolve(syms, map_name, unit=parts[0], ranges=ranges)
    if len(parts) == 3:
        return match.resolve(syms, map_name, unit=parts[0], ranges=ranges)
    return match.resolve(syms, map_name, ranges=ranges)


def sibling_signature_claims(syms, sigs, ranges, binary, group_name):
    """Signature selections of the binary's other groups.

    The signature table decides the claim. This host's map may not contain
    the symbol; the claim is still that signature's unit and symbol.
    """
    if not group_name:
        return []
    import modules
    claims = []
    for item in modules.GROUPS:
        if item['binary'].casefold() != binary.casefold() or item['name'] == group_name:
            continue
        if not _group_known(item['name']):
            continue
        aliases = {}
        values_at = {}
        for _path, items in _alias_map(item['name']):
            for key, value in items:
                aliases[key] = value
                if _SIZED.fullmatch(key):
                    values_at.setdefault(int(key.split(':')[0], 16), set()).add(value)
        values = set(aliases.values())
        for original, (address, _size) in sigs.items():
            if not group_owns_signature(item['name'], original):
                continue
            map_name = signature_map_name(item['name'], original)
            if map_name in values or map_name in values_at.get(address, ()):
                continue
            if same_symbol(aliases, original, map_name, syms, ranges):
                continue
            loc = claim_location(syms, ranges, original, map_name)
            claims.append((item['name'], original, map_name, loc))
    return claims


def _group_known(name):
    try:
        _selection(name)
    except KeyError:
        return False
    return True


class Claim:
    __slots__ = ('address', 'identity', 'group', 'kind', 'source', 'own', 'compiled')

    def __init__(self, address, identity, group, kind, source, own, compiled=None):
        self.address = address
        self.identity = identity
        self.group = group
        self.kind = kind
        self.source = source
        self.own = own
        # Map offset of the compiled body this claim pairs, or None when this
        # map does not contain it. An original address is not a compiled one.
        self.compiled = compiled


class ClaimRegistry:
    """Every claim on an original address.

    A signature, an alias, a sibling group's signature or alias, and a copy
    are recorded here. Copies do not conflict and do not drop a measurement.
    Two identities, or two alias rows, are a conflict when one of them is
    this invocation's. One identity is measured by the owning group.
    """

    def __init__(self, rows, binary, group_name):
        self.rows = list(rows)
        self.binary = binary
        self.group_name = group_name

    def at(self, address):
        return [row for row in self.rows if row.address == address]

    def claim_count(self, address):
        return len(self._deduped(address))

    def _deduped(self, address):
        alias_seen = set()
        kept = []
        for row in self.at(address):
            if row.kind == 'copy':
                continue
            if row.kind == 'alias':
                marker = (row.source.get('file'), row.source.get('key'), row.source.get('routine'))
                if marker in alias_seen:
                    continue
                alias_seen.add(marker)
            kept.append(row)
        return kept

    def conflict_rows(self):
        by_address = collections.defaultdict(list)
        for row in self.rows:
            if row.kind == 'copy' or row.address is None:
                continue
            by_address[row.address].append(row)
        out = []
        for address, rows in sorted(by_address.items()):
            deduped = []
            alias_seen = set()
            alias_count = 0
            for row in rows:
                if row.kind == 'alias':
                    marker = (row.source.get('file'), row.source.get('key'), row.source.get('routine'))
                    if marker in alias_seen:
                        continue
                    alias_seen.add(marker)
                    alias_count += 1
                deduped.append(row)
            identities = {row.identity for row in deduped}
            if (len(identities) < 2 and alias_count < 2) or not any(row.own for row in deduped):
                continue
            sources = []
            for row in deduped:
                if row.source not in sources:
                    sources.append(row.source)
            out.append(dict(address=address, claims=sources))
        return out

    def keeps(self, group_name, address, identity):
        """Whether `group_name` is the one measurement of this identity."""
        if not group_name or address is None:
            return True
        import modules
        claimants = {group_name}
        for row in self._deduped(address):
            if row.identity != identity or not row.group or row.group == group_name:
                continue
            claimants.add(row.group)
        if len(claimants) == 1:
            return True
        unit = identity[1] if identity and identity[0] == 'routine' else None
        return modules.counting_group(self.binary, claimants, unit) == group_name

    def sibling_compiled(self, text):
        """Compiled addresses a sibling group pairs and keeps.

        A claim that does not resolve on this map does not hide a different
        body. A copy is not a sibling pairing. The address is `text` plus the
        claim's map offset, so an original VA cannot match a compiled PC.
        """
        found = set()
        for row in self.rows:
            if row.own or row.kind == 'copy' or row.compiled is None or not row.group:
                continue
            if row.address is None or not self.keeps(row.group, row.address, row.identity):
                continue
            found.add(text + row.compiled)
        return found

    def owner_group(self, address, identity):
        """The group that measures this identity, among the claims on the address."""
        import modules
        claimants = {row.group for row in self._deduped(address)
                     if row.identity == identity and row.group}
        if not claimants:
            return None
        if len(claimants) == 1:
            return next(iter(claimants))
        unit = identity[1] if identity and identity[0] == 'routine' else None
        return modules.counting_group(self.binary, claimants, unit)


def _alias_group(binary, path, fallback):
    if not binary or not path:
        return fallback
    import modules
    return modules.group_of_alias_file(binary, path) or fallback


def _map_offset(syms, ranges, routine, key):
    import match
    loc = match.locate_alias(syms, routine, key, ranges)
    if loc and loc[0] == '0001':
        return loc[1]
    return None


def _add_alias(rows, sigs, syms, ranges, path, key, routine, binary, group, own, compiled=None):
    import match
    address = match.alias_address(sigs, key)
    if address is None:
        return
    owned = owned_units_of(group) if group else ()
    identity = identity_of(routine, key, syms, ranges, owned, signatures_at(sigs, address))
    source = dict(file=match.alias_label(path), key=key, routine=routine)
    rows.append(Claim(address, identity, group, 'alias', source, own, compiled))


def _add_signature(rows, sigs, syms, ranges, group, original, name, own, binary, compiled=None):
    import match
    if original not in sigs:
        return
    address = sigs[original][0]
    owned = owned_units_of(group) if group else ()
    identity = identity_of(name, original, syms, ranges, owned, signatures_at(sigs, address))
    source = dict(file=group, signature=original, routine=name) if not own else dict(
        signature=original, routine=name)
    if own and group:
        source = dict(signature=original, routine=name)
    rows.append(Claim(address, identity, group, 'signature', source, own, compiled))


def build_registry(entries, sigs, syms, ranges, signature_pairs=(), siblings=(),
                   sibling_signatures=(), copies=(), binary='', group_name=None):
    rows = []
    for path, key, routine in entries or ():
        _add_alias(rows, sigs, syms, ranges, path, key, routine, binary, group_name, True)
    for path, key, routine in siblings or ():
        group = _alias_group(binary, path, None)
        _add_alias(rows, sigs, syms, ranges, path, key, routine, binary, group, False,
                   _map_offset(syms, ranges, routine, key))
    for original, name, _loc in signature_pairs or ():
        _add_signature(rows, sigs, syms, ranges, group_name, original, name, True, binary)
    for group, original, name, loc in sibling_signatures or ():
        offset = loc[1] if loc and loc[0] == '0001' else None
        _add_signature(rows, sigs, syms, ranges, group, original, name, False, binary, offset)
    for ova, nva in copies or ():
        rows.append(Claim(ova, ('copy', nva), group_name, 'copy',
                          dict(copy=nva), True))
    return ClaimRegistry(rows, binary, group_name)


def pair_identity(name, original, syms, ranges, sigs, group_name):
    import match
    address = match._pair_address(original, sigs or {})
    owned = owned_units_of(group_name) if group_name else ()
    return identity_of(name, original or '', syms, ranges, owned, signatures_at(sigs, address))


def filter_measurements(pairs, registry, sigs, syms, ranges, group_name):
    """One pair per address and identity, kept by the owning group."""
    collapsed = []
    seen = set()
    for name, orig, occurrence in pairs:
        import match
        address = match._pair_address(orig, sigs)
        identity = pair_identity(name, orig, syms, ranges, sigs, group_name)
        if address is not None:
            marker = (address, identity)
            if marker in seen:
                continue
            seen.add(marker)
        collapsed.append((name, orig, occurrence, address, identity))
    out = []
    for name, orig, occurrence, address, identity in collapsed:
        if registry.keeps(group_name, address, identity):
            out.append((name, orig, occurrence))
    return out


def program_units(inp):
    """Pascal units of the program groups that share this binary."""
    cached = getattr(inp, '_program_unit_cache', None)
    if cached is not None:
        return cached
    import modules
    found = set()
    path = getattr(inp, 'original_path', None)
    if path is not None:
        binary = path.name.casefold()
        for item in modules.GROUPS:
            if item['classes'] == 'program' and item['binary'].casefold() == binary:
                found |= modules.copy_units(item)
    try:
        inp._program_unit_cache = found
    except AttributeError:
        pass
    return found


def owned_names(inp):
    """Units whose symbols this invocation may claim, including copy units."""
    names = set(getattr(inp, 'unit_fold', ()) or ())
    names |= program_units(inp)
    group_name = getattr(inp, 'group_name', None)
    path = getattr(inp, 'original_path', None)
    if group_name and path is not None:
        import modules
        try:
            item = modules.group(group_name)
        except KeyError:
            item = None
        if item is not None and item['binary'].casefold() == path.name.casefold():
            names |= modules.copy_units(item)
    return names


def alias_claims(inp, unit, name):
    """True when an alias of this invocation claims this unit's symbol."""
    if not unit or not name:
        return False
    wanted = name.split('<', 1)[0].casefold()
    folded = unit.casefold()
    owned = owned_names(inp)
    syms = getattr(inp, 'syms', None)
    ranges = getattr(inp, 'ranges', None)
    for key, value in getattr(inp, 'aliases', {}).items():
        if value.split('<', 1)[0].casefold() != wanted:
            continue
        claimed = owner_unit(key, value, syms, ranges, owned)
        if claimed and claimed.casefold() == folded:
            return True
    return False


def in_scope_symbol(inp, name):
    """Whether an original signature belongs to this invocation."""
    if not getattr(inp, 'scoped', False):
        return True
    if name in getattr(inp, 'aliases', {}):
        return True
    parts = name.split('.')
    unit_fold = getattr(inp, 'unit_fold', ()) or ()
    class_fold = getattr(inp, 'class_fold', ()) or ()
    if (len(parts) == 2 and parts[0].casefold() in unit_fold
            and not is_initializer(parts[0], parts[1])):
        return True
    if (len(parts) == 3 and parts[1].casefold() in class_fold
            and parts[0].casefold() in owned_names(inp)):
        return True
    if len(parts) == 2 and parts[0].casefold() in class_fold:
        return True
    if getattr(inp, 'whole_module', False) and '.' not in name:
        return True
    if '.' not in name:
        import modules
        path = getattr(inp, 'original_path', None)
        group_name = getattr(inp, 'group_name', None)
        binary_name = path.name if path is not None else None
        if binary_name and group_name and modules.orphan_owners(binary_name).get(name) == group_name:
            return True
    return False


@lru_cache(maxsize=None)
def _shared_copy_units(binary):
    """Units copied by more than one group of this binary.

    AoWE is one of them: P1 lists it and every interface slice copies it.
    BehaviorAG is not: only P7 lists it.
    """
    import modules
    counts = collections.Counter()
    folded = binary.casefold()
    for item in modules.GROUPS:
        if item['binary'].casefold() != folded:
            continue
        for unit in modules.copy_units(item):
            counts[unit.casefold()] += 1
    return frozenset(unit for unit, count in counts.items() if count > 1)


def outright_units(inp):
    """Units this group lists and no sibling group of the binary copies.

    With no binary, nothing is shared, so every listed unit is outright.
    """
    fold = {str(unit).casefold() for unit in (getattr(inp, 'unit_fold', ()) or ())}
    path = getattr(inp, 'original_path', None)
    name = getattr(path, 'name', None)
    if not name:
        return frozenset(fold)
    return frozenset(fold - _shared_copy_units(name))


def compiled_in_scope(inp, unit, name):
    """Whether a map symbol belongs to this invocation.

    The order is the original side's order. An alias claims its owner even
    when the symbol is an initializer. Unaliased (unit, unit) and
    (unit, Finalization) are out. A program unit is then in scope. A unit
    this group lists, and that no sibling group copies, is in scope for
    every remaining compiled symbol, including a method of a class the
    signature export does not name. AoWE is copied by every interface
    slice, so it is not outright: a method there still needs the class and
    the unit. Any other method needs both. A bare name needs the group's
    own units.
    """
    if not getattr(inp, 'scoped', False):
        return True
    if alias_claims(inp, unit, name):
        return True
    if is_initializer(unit, name):
        return False
    if unit and unit.casefold() in program_units(inp):
        return True
    if unit and unit.casefold() in outright_units(inp):
        return True
    bare = (name or '').split('<', 1)[0]
    owned = owned_names(inp)
    if '.' in bare:
        head = bare.split('.', 1)[0]
        class_fold = getattr(inp, 'class_fold', ()) or ()
        return bool(head.casefold() in class_fold and unit and unit.casefold() in owned)
    unit_fold = getattr(inp, 'unit_fold', ()) or ()
    return bool(unit and unit.casefold() in unit_fold)


def known_pairs(inp):
    """Sibling signature bindings that resolve on this map.

    A symbol this host does not contain is not given an address.
    """
    text = getattr(inp, 'text', 0)
    conflicted = getattr(inp, 'conflicted', ()) or ()
    found = set()
    claims = getattr(inp, 'claims', None)
    if claims is not None:
        rows = [(row.source.get('signature'), row.source.get('routine'))
                for row in claims.rows if row.kind == 'signature' and not row.own]
    else:
        rows = [(original, name) for _group, original, name, _loc in getattr(inp, 'sibling_signatures', ())]
    sigs = getattr(inp, 'sigs', {})
    syms = getattr(inp, 'syms', None)
    ranges = getattr(inp, 'ranges', None)
    for original, name in rows:
        if not original or original not in sigs:
            continue
        address = sigs[original][0]
        if address in conflicted:
            continue
        loc = claim_location(syms, ranges, original, name)
        if loc and loc[0] == '0001':
            found.add((address, text + loc[1]))
    return found
