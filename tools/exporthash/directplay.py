"""Candidate families for the DirectPlay headers. No original hash constants."""
from copy import deepcopy
from itertools import product
from math import prod

from . import MASK, SYMBOL, TYPE, member_hash, name_hash, signature
from .search import Dependencies, combinations, compatible, prepared_units

# Argument contributions relative to value passing. Delphi lowers a const
# record to the same mode as var. These are DCU types from System and Windows.
REF = SYMBOL[2] - SYMBOL[1]
UNKNOWN = 0x9810cd45
CHAR = 0x5e79c95e
UNTYPED = TYPE[0] + REF


def record(name, fields):
    value = 0
    for offset, field in fields:
        value = 5 * (value + SYMBOL[13] + 2 + offset + field) & MASK
    return (value + TYPE[17] + name_hash(name)) & MASK


def pointer(name, base):
    return (TYPE[6] + name_hash(name) + base) & MASK


def char_array(length):
    # array[0..length-1] of Char, with a byte-sized index subrange
    base = TYPE[5] + 4 - 23
    index = TYPE[5] + base + 1 + 23 * (length - 1)
    return (TYPE[16] + 41 * index + CHAR) & MASK


def callbacks(stems, result, args):
    options = {}
    for stem in stems:
        for prefix, spelling in product(('', 'T', 'P', 'LP'),
                                        (stem, stem.upper(), stem.replace('Callback', 'CallBack'))):
            name = prefix + spelling
            for label, params in args.items():
                value = signature(result, 3, [(1, x) for x in params])
                options[name + ' ' + label] = (TYPE[9] + name_hash(name) + value) & MASK
    return options


def record_forms(stem, fields):
    options = {}
    for name in (stem.upper(), 'T' + stem):
        value = record(name, fields)
        options['const/var ' + name] = value + REF
        options[name] = value
        options['P' + stem + ' -> ' + name] = pointer('P' + stem, value)
        options['LP' + stem.upper() + ' -> ' + name] = pointer('LP' + stem.upper(), value)
    return options


def parameters(types, version):
    """Return alternatives indexed by parameter or by a shared spelling rule."""
    i, p, g = (types[n] for n in ('Integer', 'Pointer', 'TGUID'))
    a, w, result = (types[n] for n in ('PChar', 'PWideChar', 'LongBool'))
    guid = {'TGUID': g, 'const/var TGUID': g + REF, 'PGUID': types['PGUID']}
    words = {'var DWORD': i + REF, 'PDWORD': types['PDWORD']}
    ids = {'var DPID': i + REF, 'PDPID': types['PDPID']}
    data = {'var/const untyped': UNTYPED, 'var Pointer': p + REF}
    player = {'const/var DPNAME': types['DPNAME'] + REF, 'PDPName': types['PDPName']}
    session = {'const/var DPSESSIONDESC2': types['DPSESSIONDESC2'] + REF,
               'PDPSessionDesc2': types['PDPSessionDesc2']}
    params = {}
    if version == 'IDirectPlay':
        fields = [(0, i), (4, g), (20, i), (24, i), (28, i), (32, i),
                  (36, char_array(32)), (68, char_array(16)), (84, i), (88, char_array(16))]
        fields.extend((offset, i) for offset in range(104, 124, 4))
        old = record_forms('DPSessionDesc', fields)
        params['lpSDesc'] = old
        params['lpEvent'] = {'var THandle': i + REF, 'THandle': i, 'Pointer': p}
        params['lpEnumPlayersCallback'] = callbacks(['DPEnumPlayersCallback'], result,
                                                    {'ANSI': (i, a, a, i, p), 'wide': (i, w, w, i, p)})
        params['lpEnumSessionsCallback'] = callbacks(
            ['DPEnumSessionsCallback'], result,
            {k + ', ' + l: (h, p, z, i) for k, h in old.items() for l, z in words.items()})
    elif version == 'IDirectPlay2':
        params['lpEnumPlayersCallback2'] = callbacks(
            ['DPEnumPlayersCallback2'], result, {k: (i, i, h, i, p) for k, h in player.items()})
        params['lpEnumSessionsCallback2'] = callbacks(
            ['DPEnumSessionsCallback2'], result,
            {k + ', ' + l: (h, z, i, p) for k, h in session.items() for l, z in words.items()})
    elif version == 'IDirectPlay3':
        params['EnumConnections.lpEnumCallback'] = callbacks(
            ['DPEnumConnectionsCallback'], result,
            {k + ', ' + l: (x, p, i, y, i, p) for k, x in guid.items() for l, y in player.items()})
        params['EnumGroupsInGroup.lpEnumCallback'] = callbacks(
            ['DPEnumPlayersCallback2'], result, {k: (i, i, h, i, p) for k, h in player.items()})
        for param, stem, count in [('lpSecurity', 'DPSecurityDesc', 2),
                                   ('lpCredentials', 'DPCredentials', 3),
                                   ('lpChatMessage', 'DPChat', 1)]:
            opts = {}
            for suffix, text in [('A', a), ('W', w)]:
                fields = [(0, i), (4, i)] + [(8 + 4*j, text) for j in range(count)]
                if param == 'lpSecurity':
                    fields.extend([(16, i), (20, i)])
                opts.update({k + ' ' + suffix: x for k, x in record_forms(stem, fields).items()})
            params[param] = opts
        params['SetGroupConnectionSettings.lpConnection'] = {
            'const/var DPLCONNECTION': types['DPLCONNECTION'] + REF,
            'PDPLConnection': types['PDPLConnection']}
    elif version == 'IDirectPlayLobby':
        params['lpEnumAddressCallback'] = callbacks(
            ['DPEnumAddressCallback'], result, {k: (x, i, p, p) for k, x in guid.items()})
        params['lpEnumAddressTypeCallback'] = callbacks(
            ['DPLEnumAddressTypesCallback', 'DPEnumAddressTypesCallback'], result,
            {k: (x, p, i) for k, x in guid.items()})
        apps = record_forms('DPLAppInfo', [(0, i), (4, g), (20, w), (20, a)])
        params['lpEnumLocalAppCallback'] = callbacks(
            ['DPLEnumLocalApplicationsCallback'], result, {k: (x, p, i) for k, x in apps.items()})
    elif version == 'IDirectPlayLobby2':
        params['lpElements'] = record_forms('DPCompoundAddressElement', [(0, g), (16, i), (20, p)])
    elif version == 'IDirectPlayLobby3':
        params['lplpDP'] = {'Pointer': p, 'IUnknown': UNKNOWN, 'var IUnknown': UNKNOWN + REF,
                            'untyped var': UNTYPED}
        params['lpAppDesc'] = {}
        for label, text in [('ANSI', a), ('wide', w)]:
            for desc, tail in [('none', []), ('A', [a]), ('W', [w]), ('AW', [a, w])]:
                fields = [(0, i), (4, i), (8, text), (12, g)]
                fields += [(28 + j*4, x) for j, x in enumerate([text]*4 + tail)]
                for k, x in record_forms('DPApplicationDesc', fields).items():
                    params['lpAppDesc'][f'{k} {label} description={desc}'] = x
    params['pUnk'] = {'IUnknown': UNKNOWN, 'var IUnknown': UNKNOWN + REF, 'var Pointer': p + REF}
    return params, dict(PDPID=ids, PDPName=player, PDPSessionDesc2=session, PGUID=guid,
                        PDPCaps={'var DPCAPS': types['DPCAPS'] + REF}, PDWORD=words,
                        PDPLConnection={'Pointer': p, 'var DPLCONNECTION': types['DPLCONNECTION'] + REF},
                        PChar={'PWideChar': w}, Pointer=data, TGUID=guid, Integer=words)


def groups_for(model, t, types, start, replacements):
    params, forms = parameters(types, t['name'])
    groups = {}
    members = t['members']
    for j, m in enumerate(members[start:], start):
        method = m['name']
        args = model.types[m['type']]['params']
        for pos, (name, mode, ref) in enumerate(args[1:], 1):
            ty = model.types[ref]['name']
            key = method + '.' + name
            if key in params:
                opts = params[key]
            elif name in params:
                key, opts = name, params[name]
            elif (ty == 'Integer' and mode == 1) or name == 'lpContext':
                continue
            elif ty == 'Integer' and name.startswith('lpid'):
                key, opts = 'output DPID', forms['PDPID']
            elif ty in forms:
                opts = forms[ty]
                if ty in ('PDPName', 'PDPSessionDesc2', 'PGUID'):
                    key = ty + ' ' + ('Set' if method.startswith('Set') else
                                      'Enum' if method.startswith('Enum') else 'other')
                elif ty == 'Pointer':
                    key = 'output data' if method.startswith(('Get', 'Receive')) else 'input data'
                elif ty not in ('PDWORD', 'TGUID'):
                    key = ty
            else:
                continue
            old = model.type(ref) + SYMBOL[mode] - SYMBOL[1]
            weight = pow(5, len(members) - j + len(args) - pos, MASK + 1)
            group = groups.setdefault(key, {})
            for spelling, value in opts.items():
                label = key + ' -> ' + spelling
                replacements.setdefault(label, []).append((m['type'], pos, value))
                group[spelling] = (group.get(spelling, 0) + (value - old) * weight) & MASK
    return {k: [(0, '')] + [(delta, k + ' -> ' + label) for label, delta in opts.items() if delta]
            for k, opts in groups.items()}


def prefix_delta(graph, model, t, start):
    """Change in hash if the first start methods come from a parent instead.

    The vtable slots stay put. The hidden Self is a back edge, so only the
    interface's name participates here, even after the graph is evaluated.
    """
    total = 0
    for m in t['members'][:start]:
        proc = model.types[m['type']]
        params = [(mode, name_hash(t['name']) if pos == 0 else model.type(i))
                  for pos, (_, mode, i) in enumerate(proc['params'])]
        sig = signature(model.type(proc['result']), proc['convention'], params)
        total = (5*total + member_hash(m, TYPE[9] + sig)) & MASK
    return -total * pow(5, len(t['members']) - start, MASK + 1) & MASK


def replay_matches(model, unit, index, replacements, matches, target, omit=0, prefix=0):
    """Re-evaluate the whole declaration, including repeated argument sites.

    The option tables encode mode differences relative to a value argument.
    Use each effective argument as a leaf to replay without the search weights.
    """
    for match in matches:
        types = deepcopy(model.types)
        if omit:
            del types[index]['members'][:omit]
        for label in match:
            for proc, pos, value in replacements[label]:
                types[proc]['params'][pos][1:] = [1, len(types)]
                types.append({'name': '', 'import': value & MASK})
        trial = Dependencies(dict(types=types, symbols=model.symbols), model.targets)
        exports = dict(trial.exports(unit))
        if trial.before[index] == target and compatible(
                model, trial, [index], exports, prefix={index: prefix}):
            yield ', '.join(match)


def directplay(units, results, built, shipped):
    """Report repeated prefixes conditionally on the parent's shipped hash."""
    types = {}
    declarations = {}
    for unit, model, _ in prepared_units(units, built, shipped):
        if unit not in ('DPlay', 'DPLobby'):
            continue
        for j, t in enumerate(model.types):
            if t['name']:
                types[t['name']] = model.type(j)
            if 'members' in t and t['kind'] == 15:
                declarations[unit + '.' + t['name']] = unit, model, j

    for key, (unit, model, index) in declarations.items():
        if key not in results:
            continue
        row = results[key]
        t = model.types[index]
        start = 0
        target = shipped[key]
        parent = {'DPlay.IDirectPlay3': 'DPlay.IDirectPlay2',
                  'DPlay.IDirectPlay4': 'DPlay.IDirectPlay3'}.get(key)
        if parent:
            _, base, i = declarations[parent]
            start = len(base.types[i]['members'])
            # Replay this tail against the required prefix contribution.
            target -= results.get(parent, {}).get('residual', 0) * 5**(len(t['members']) - start)
            target &= MASK
            row['requires_prefix'] = parent
        replacements = {}
        groups = groups_for(model, t, types, start, replacements)
        row['space'] = {k: [label or 'unchanged' for _, label in v] for k, v in groups.items()}
        row['combinations'] = prod(map(len, groups.values()))
        matches = combinations(groups.values(), target - model.before[index])
        row['parameter_matches'] = sorted(replay_matches(
            model, unit, index, replacements, matches, target, prefix=shipped[key]-target))
        if parent:
            inherited = row['residual'] - prefix_delta(units[unit], model, t, start)
            matches = combinations(groups.values(), inherited)
            row['inherited_matches'] = sorted(replay_matches(
                model, unit, index, replacements, matches, shipped[key], start))
