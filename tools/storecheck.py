"""The stored-data check: rebuilt runtime modules against the shipped files.

    python tools/storecheck.py check BUILD [--register FILE] [--out DIR] [--original DIR] [module ...]
    python tools/storecheck.py repro BUILD_A BUILD_B [--out DIR] [module ...]
    python tools/storecheck.py status BUILD [--list FILE] [--update] [module ...]

`check` gives the strict result per module. Its raw layer compares the two
files by file offset over the whole file (headers, header slack, sections,
raw padding, holes and overlay) and the geometry each file's headers
declare. It reads no map and no checker output. A module is
VERIFIED when the files are equal at every offset outside the register's
valid residual spans and each residual span holds its rebuilt value;
DIFFERENT otherwise; INCOMPLETE when an input is invalid. Each differing
byte then gets the name of its place in the rebuilt file: the routine or the
variable by the module's map and the exports, a resource by its path, else the section. The
names never change a verdict.

`repro` compares two builds of one snapshot: raw link outputs, maps and
delivered files, separating the resource directory stamp fields from every
other difference. Per module: unstable, provisional or stable.

`status` holds a build against data/strict-status.json, which names the files
that are identical to the shipped ones and the number of differing bytes of
each other file. The result comes from the two files and nothing else: no
register, no residual span and no manifest can excuse a difference. The map
only names the first places that differ. A file that was
identical and is not any more, or a larger difference, is a REGRESSION. A
smaller one is reported too, so that the list can follow; --update writes the
new numbers, and only when nothing has become worse.

Exit status: 0 when every selected module is VERIFIED (check) or stable
(repro) or not worse than the list (status), 1 otherwise, 2 on an input error.
"""
import argparse
import bisect
import json
import re
import sys
from pathlib import Path

import layout_register
import config
import modules
import peraw
import stamps

GAME = modules.GAME
STATUS = Path(__file__).resolve().parents[1] / 'data' / 'strict-status.json'
ALL = modules.PACKAGES + modules.PROGRAMS
VALID_STAMP_MODES = ('none', 'clock', 'copy', 'blocked')


def module_file(name):
    return name + ('.exe' if name in modules.PROGRAMS else '.dpl')


def read_manifest(build):
    try:
        return json.loads((Path(build) / 'build.json').read_text())
    except (OSError, ValueError):
        return None


def manifest_problems(build, name, manifest):
    """Problems of the build's manifest for one module: hashes of raw, map and delivered file."""
    if manifest is None:
        return ['manifest unreadable']
    if not manifest.get('complete'):
        return ['build not complete']
    info = manifest.get('build', {}).get(name)
    if info is None:
        return ['no manifest entry for %s' % name]
    build, file, problems = Path(build), module_file(name), []
    for label, path, key in (('raw', build / 'raw' / file, 'raw_sha256'), ('map', build / (name + '.map'), 'map_sha256'),
                             ('delivered', build / file, 'delivered_sha256')):
        if not path.is_file():
            problems.append('%s file missing' % label)
        elif layout_register.digest(path) != info.get(key):
            problems.append('%s file hash differs from the manifest' % label)
    return problems


def region_of(regions, offset):
    for kind, start, end, section in regions:
        if start <= offset < end:
            return kind, section
    return 'past_end', None


def geometry_differences(old, new):
    a, b = old.geometry(), new.geometry()
    out = []
    for key in sorted(set(a) | set(b)):
        if key == 'sections':
            for i in range(max(len(a[key]), len(b[key]))):
                x = a[key][i] if i < len(a[key]) else None
                y = b[key][i] if i < len(b[key]) else None
                if x != y:
                    out.append({'field': 'sections[%d]' % i, 'shipped': x, 'rebuilt': y})
        elif a.get(key) != b.get(key):
            out.append({'field': key, 'shipped': a.get(key), 'rebuilt': b.get(key)})
    return out


def strict(name, shipped_path, build, register, manifest=None):
    """The strict result of one module: raw stored bytes against the shipped file."""
    import buildgame
    file = module_file(name)
    build = Path(build)
    rebuilt_path = build / file
    result = {'module': file, 'verdict': None, 'reasons': [], 'register_ids': [],
              'shipped_content': 0, 'copied_stamp': 0, 'residual': 0}
    try:
        shipped = Path(shipped_path).read_bytes()
        rebuilt = rebuilt_path.read_bytes()
    except OSError as error:
        result.update(verdict='INCOMPLETE', reasons=['input invalid: %s' % error])
        return result
    try:
        old, new = peraw.Image(shipped), peraw.Image(rebuilt)
    except peraw.PEError as error:
        result.update(verdict='INCOMPLETE', reasons=['input invalid: %s' % error])
        return result
    invalid = []
    delivery = layout_register.validate_module_delivery(
        build, name, file, manifest, register, original_bytes=shipped)
    result['stamp_mode'] = delivery['stamp_mode']
    invalid += ['input invalid: ' + p for p in delivery['manifest_problems']]
    invalid += ['post-link patch invalid: ' + p for p in delivery['patch_problems']]
    for p in delivery['stamp_problems']:
        invalid.append(p if p == 'stamp step wrote other bytes' else ('stamp validation failed: ' + p))
    if isinstance(manifest, dict) and isinstance((manifest.get('build') or {}).get(name), dict):
        invalid += ['input invalid: ' + p for p in buildgame.validate_recipe(build, name, manifest)]
    reg_valid = True
    try:
        layout_register.validate_register(register)
    except layout_register.RegisterError:
        reg_valid = False
    entries = layout_register.for_module(register, file) if reg_valid else []
    stamp_offsets = delivery['stamp_offsets']
    patch_valid = delivery['patch_valid']
    span_entries = [e for e in entries if e['kind'] in ('shipped_content', 'residual')]
    for entry in span_entries:
        p = layout_register.validate_span_entry(entry, shipped)
        if p:
            invalid += ['stale register entry: ' + x for x in p]
    result['register_ids'] = sorted(e['id'] for e in entries)
    runs = peraw.differing_runs(shipped, rebuilt)
    geometry = geometry_differences(old, new)
    regions = new.regions() if len(rebuilt) >= len(shipped) else old.regions()
    differing = {at for start, length in runs for at in range(start, start + length)}
    # Register statuses.
    residual_ok, residual_offsets = True, set()
    for entry in span_entries:
        if entry.get('delivery') == 'post_link_patch' and not patch_valid:
            continue
        for span in entry['spans']:
            at, length = span['file_offset'], span['length']
            got = rebuilt[at:at + length]
            if entry['kind'] == 'shipped_content':
                if got == bytes.fromhex(span['shipped_hex']):
                    result['shipped_content'] += length
                continue
            # residual
            if 'rebuilt_hex' not in span:
                residual_ok = False
                if got == bytes.fromhex(span['shipped_hex']):
                    invalid.append('stale register entry: %s: the rebuilt span equals the shipped one' % entry['id'])
                continue
            want = bytes.fromhex(span['rebuilt_hex'])
            ship = bytes.fromhex(span['shipped_hex'])
            if got == ship:
                invalid.append('stale register entry: %s: the rebuilt span equals the shipped one' % entry['id'])
            elif got == want:
                result['residual'] += length
                residual_offsets |= {at + i for i in range(length) if want[i] != ship[i]}
            else:
                residual_ok = False
    if stamp_offsets:
        result['copied_stamp'] = sum(1 for at in stamp_offsets if at < len(shipped) and shipped[at] == rebuilt[at])
    unexcused = differing - residual_offsets
    total = max(len(shipped), len(rebuilt))
    result.update({
        'lengths': {'shipped': len(shipped), 'rebuilt': len(rebuilt)},
        'raw_identical': shipped == rebuilt,
        'geometry': geometry,
        'total_bytes': total,
        'equal_bytes': total - len(differing),
        'differing_bytes': len(differing),
        'runs': [{'file_offset': start, 'length': length,
                  'region': region_of(regions, start)[0], 'section': region_of(regions, start)[1],
                  'shipped_hex': shipped[start:start + min(length, 16)].hex(),
                  'rebuilt_hex': rebuilt[start:start + min(length, 16)].hex()}
                 for start, length in runs],
    })
    if invalid:
        result['verdict'], result['reasons'] = 'INCOMPLETE', invalid
    elif len(shipped) == len(rebuilt) and not geometry and not unexcused and residual_ok:
        result['verdict'] = 'VERIFIED'
    else:
        result['verdict'] = 'DIFFERENT'
    if runs:
        places = Places(rebuilt, build / (name + '.map'))
        result.update(places=places.summary(runs), map_problem=places.problem)
        for run in result['runs']:
            run['place'] = places.at(run['file_offset'])
    result['summary'] = summary_line(result)
    return result


MAP_LENGTH = re.compile(r'^ (000[12]):00000000 ([0-9A-F]{8})H \.(?:text|data) ', re.M)
MAP_UNIT = re.compile(r'^ (000[12]):([0-9A-F]{8}) [0-9A-F]{8} C=(?:CODE|DATA) .*? M=(\S+)', re.M)
MAP_PUBLIC = re.compile(r'^ (000[12]):([0-9A-F]{8})       (\S+)\s*$', re.M)
MAP_SECTIONS = {'0001': ('CODE', '.text'), '0002': ('DATA', '.data')}


class Places:
    """The name of every place in a rebuilt file.

    CODE and DATA are divided at the units and the public names of the map that the linker wrote with the
    file and at the file's exports, and .rsrc at its resources. The bytes between two names belong to the
    earlier one: a routine without a name of its own counts with the named one before it. A map whose section
    lengths are not the file's belongs to another link. It is not used, and `problem` says so."""

    def __init__(self, data, map_path):
        image = peraw.Image(data)
        self.size, self.problem, names = len(data), None, {}
        for kind, start, end, section in image.regions():
            names[start] = section if kind == 'section' else ' '.join(filter(None, (section, kind.replace('_', ' '))))
        units, publics = {}, {}
        try:
            units, publics = self.map_names(image, Path(map_path).read_text(encoding='latin1'))
        except (OSError, ValueError) as error:
            self.problem = str(error)
        names.update(units)
        names.update(self.export_names(image))      # also type information and VMTs, which the map does not name
        names.update(publics)
        try:
            for leaf in peraw.resource_tree(image, strict=False)['leaves']:
                names[image.rva_to_offset(leaf['data_rva'], leaf['size'])] = 'resource ' + peraw.path_text(leaf['path'])
        except peraw.PEError:
            pass            # the section's name stays
        self.starts = sorted(names)
        self.names = [names[start] for start in self.starts]

    @staticmethod
    def export_names(image):
        found = {}
        try:
            for entry in peraw.exports(image):
                try:
                    if entry.name:
                        found[image.rva_to_offset(entry.rva)] = re.sub('@[0-9A-F]{8}$', '', entry.name)
                except peraw.PEError:
                    pass        # a variable in BSS has no bytes in the file
        except peraw.PEError:
            pass                # an unreadable directory names nothing
        return found

    @staticmethod
    def map_names(image, text):
        """Two maps {file offset: name}: where the units start, and the public names."""
        sections = {segment: next((s for s in image.sections if s['name'] in names), None)
                    for segment, names in MAP_SECTIONS.items()}
        lengths = {segment: int(length, 16) for segment, length in MAP_LENGTH.findall(text)}
        for segment, section in sections.items():
            if lengths.get(segment, 0) != (section['virtual_size'] if section else 0):
                raise ValueError('the map is not of this file: the length of %s differs' % MAP_SECTIONS[segment][0])
        starts, publics, units = {}, {}, {segment: [] for segment in sections}

        def offset(segment, start):
            """The file offset of an address, or None for BSS and for the addresses of other modules."""
            section = sections[segment]
            stored = min(section['virtual_size'], section['raw_size']) if section else 0
            return section['file_offset'] + start if start < stored else None
        for segment, start, unit in MAP_UNIT.findall(text):
            units[segment].append((int(start, 16), unit))
            if offset(segment, int(start, 16)) is not None:
                starts[offset(segment, int(start, 16))] = unit
        for segment in units:
            units[segment].sort()
        for segment, start, public in MAP_PUBLIC.findall(text.partition('Publics by Value')[2]):
            at = offset(segment, int(start, 16))
            if at is not None:
                unit = bisect.bisect_right(units[segment], (int(start, 16), '\uffff')) - 1
                publics[at] = '%s.%s' % (units[segment][unit][1], public) if unit >= 0 else public
        return starts, publics

    def at(self, offset):
        """The place of one byte: its name and the distance from the name's start."""
        if offset >= self.size:
            return 'past the end'
        i = bisect.bisect_right(self.starts, offset) - 1
        return self.names[i] + ('+%#x' % (offset - self.starts[i]) if offset > self.starts[i] else '')

    def summary(self, runs):
        """[{name, file_offset of its first differing byte, differing_bytes}] in file order."""
        out = {}
        for start, length in runs:
            end = start + length
            while start < end:
                if start >= self.size:
                    key, name, stop = None, 'past the end', end
                else:
                    key = bisect.bisect_right(self.starts, start) - 1
                    name, stop = self.names[key], min(end, *self.starts[key + 1:key + 2] or [self.size])
                entry = out.setdefault(key, {'name': name, 'file_offset': start, 'differing_bytes': 0})
                entry['differing_bytes'] += stop - start
                start = stop
        return list(out.values())


def place_lines(places, limit):
    """The first places as text, and how many more there are."""
    lines = ['%s: %d bytes, from %#x' % (p['name'], p['differing_bytes'], p['file_offset']) for p in places[:limit]]
    return lines + (['and %d more places' % (len(places) - limit)] if len(places) > limit else [])


def summary_line(r):
    return ('storage: %s; %d of %d file bytes equal; %d differing in %d runs and %d places; '
            '%d shipped-content, %d copied-stamp, %d residual bytes' % (
                r['verdict'], r.get('equal_bytes', 0), r.get('total_bytes', 0), r.get('differing_bytes', 0),
                len(r.get('runs', [])), len(r.get('places', [])), r['shipped_content'], r['copied_stamp'],
                r['residual']))


def check(build, names, register_path=None, out=None, original=None):
    build = Path(build)
    register = layout_register.load(register_path)
    manifest = read_manifest(build)
    results = []
    for name in names:
        shipped = Path(original or GAME) / module_file(name)
        r = strict(name, shipped, build, register, manifest)
        results.append(r)
        print('%-10s %s' % (name, r['summary']), flush=True)
        for line in r['reasons'] + ([r['map_problem']] if r.get('map_problem') else []) + place_lines(
                r.get('places', []), 20):
            print('           ' + line, flush=True)
    if out:
        target = Path(out)
        target.mkdir(parents=True, exist_ok=True)
        (target / 'storecheck.json').write_text(json.dumps({'build': str(build), 'modules': results}, indent=2),
                                                encoding='utf-8')
    if any(r['verdict'] == 'INCOMPLETE' for r in results):
        return 2 if any(any(x.startswith('input invalid') for x in r['reasons']) for r in results) else 1
    return 0 if all(r['verdict'] == 'VERIFIED' for r in results) else 1


def differing_bytes(shipped, rebuilt):
    """Offsets with another byte, and every offset that only one of the files has."""
    common = min(len(shipped), len(rebuilt))
    if shipped[:common] == rebuilt[:common]:
        return max(len(shipped), len(rebuilt)) - common
    return sum(a != b for a, b in zip(shipped, rebuilt)) + max(len(shipped), len(rebuilt)) - common


def first_places(shipped, rebuilt, map_path, limit=5):
    """Text lines that name the first places where two files differ."""
    try:
        places = Places(rebuilt, map_path)
    except peraw.PEError as error:
        return ['no names: %s' % error]
    return ([places.problem] if places.problem else []) + place_lines(
        places.summary(peraw.differing_runs(shipped, rebuilt)), limit)


def load_status(path=None):
    """{file: allowed differing bytes} from the list, which must name every module once."""
    path = Path(path or STATUS)
    try:
        listed = json.loads(path.read_text(encoding='utf-8'))['modules']
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise ValueError('%s: %s' % (path, error))
    files = [module_file(name) for name in ALL]
    if not isinstance(listed, dict) or sorted(listed) != sorted(files):
        raise ValueError('%s does not list the %d modules' % (path, len(files)))
    allowed = {}
    for file, entry in listed.items():
        status, count = entry.get('status'), entry.get('differing_bytes', 0)
        if status not in ('identical', 'open') or type(count) is not int or (status == 'identical') != (count == 0):
            raise ValueError('%s: bad entry for %s' % (path, file))
        allowed[file] = count
    return allowed


def status(build, names, list_path=None, update=False, original=None):
    """Hold a build against the list; 0 when no selected file is worse, 1 when one is, 2 when an input is missing."""
    try:
        allowed = load_status(list_path)
        found, where = {}, {}
        for name in names:
            file = module_file(name)
            shipped, rebuilt = (Path(original or GAME) / file).read_bytes(), (Path(build) / file).read_bytes()
            found[file] = differing_bytes(shipped, rebuilt)
            if found[file]:
                where[file] = first_places(shipped, rebuilt, Path(build) / (name + '.map'))
    except (OSError, ValueError) as error:
        print('status: %s' % error, file=sys.stderr)
        return 2
    worse = [file for file, count in found.items() if count > allowed[file]]
    for file, count in found.items():
        text = 'identical' if count == 0 else '%d bytes differ' % count
        if count != allowed[file]:
            text += ' (%s: the list says %s)' % (
                'REGRESSION' if count > allowed[file] else 'better', allowed[file] or 'identical')
        print('%-13s %s' % (file, text), flush=True)
        for line in where.get(file, []):
            print('              ' + line, flush=True)
    print('%d of %d files identical, %d bytes differ%s' % (
        sum(not c for c in found.values()), len(found), sum(found.values()),
        '; REGRESSION in ' + ', '.join(worse) if worse else ''), flush=True)
    if update and not worse:
        allowed.update(found)
        data = {'modules': {file: {'status': 'open', 'differing_bytes': count} if count else {'status': 'identical'}
                            for file, count in allowed.items()}}
        Path(list_path or STATUS).write_text(json.dumps(data, indent=1, sort_keys=True) + '\n', encoding='utf-8')
    return 1 if worse else 0


def _stamp_offsets(data):
    try:
        return {o + i for o in peraw.stamp_fields(peraw.Image(data), strict=False).values() for i in range(4)}, None
    except peraw.PEError as error:
        return set(), str(error)


def compare_pair(a, b, stamp_fields):
    runs = peraw.differing_runs(a, b)
    stamp, other = 0, []
    for start, length in runs:
        for at in range(start, start + length):
            if at in stamp_fields:
                stamp += 1
            else:
                other.append(at)
    return {'equal': a == b, 'runs': len(runs), 'differing_bytes': sum(n for s, n in runs),
            'stamp_bytes': stamp, 'other_bytes': len(other), 'first_other': other[0] if other else None,
            'first': runs[0][0] if runs else None}


PUBLIC_LINE = re.compile(rb'^( 0002:)([0-9A-F]{8})(       \S+\r?)$')
SEGMENT_LINE = re.compile(rb'^ 0002:([0-9A-F]{8}) ([0-9A-F]{8})H \.(data|bss) ')


def data_extent(image):
    """The end, relative to DATA, of the address range that segment 0002 of the map can name (DATA and BSS)."""
    sections = {s['name']: s for s in image.sections}
    data = sections.get('DATA')
    if data is None:
        return None
    return max(s['rva'] + s['virtual_size'] for n, s in sections.items() if n in ('DATA', 'BSS')) - data['rva']


def data_mapping_valid(lines, image):
    """The map's segment 0002 header agrees with the image: .data at offset 0 with DATA's virtual size, and .bss
    with BSS's virtual size, each present in the map exactly when present in the image."""
    sections = {s['name']: s for s in image.sections}
    found = {}
    for line in lines:
        if line.strip().startswith((b'Detailed map', b'Address         Publics')):
            break
        m = SEGMENT_LINE.match(line)
        if m:
            found[m.group(3).decode()] = (int(m.group(1), 16), int(m.group(2), 16))
    if 'DATA' not in sections or found.get('data') != (0, sections['DATA']['virtual_size']):
        return False
    if ('BSS' in sections) != ('bss' in found):
        return False
    return 'BSS' not in sections or found['bss'][1] == sections['BSS']['virtual_size']


def public_listings(lines):
    """For each line, the public listing it belongs to: 'name', 'value' or None."""
    out, state = [], None
    for line in lines:
        text = line.strip()
        if text.endswith(b'Publics by Name'):
            state = 'name'
        elif text.endswith(b'Publics by Value'):
            state = 'value'
        elif text.startswith((b'Line numbers', b'Bound resource', b'Program entry point', b'Detailed map')):
            state = None
        out.append(state)
    return out


def listed_values(lines, listings):
    """{listing: {name: sorted offsets}} of the segment 0002 publics of one map."""
    out = {'name': {}, 'value': {}}
    for line, listing in zip(lines, listings):
        m = PUBLIC_LINE.match(line)
        if m and listing:
            out[listing].setdefault(m.group(3).strip(), []).append(m.group(2))
    return {k: {n: sorted(v) for n, v in d.items()} for k, d in out.items()}


def map_noise(map_a, map_b, image_a, image_b):
    """Split the differing lines of two maps, compared as bytes with their line endings, into noise and other
    differences.

    dcc32 writes publics of imported data (segment 0002) with offsets that are not addresses: they lie beyond
    DATA and BSS and differ from link to link. A differing line pair is noise only when both lines are such
    publics at the same line of the same public listing, differing only in the eight offset digits, with both
    offsets at or beyond the DATA and BSS extent of their own image, where each map's segment 0002 header agrees
    with its image and each map lists the name with the same offsets by name and by value. Everything else is a
    difference, a reordered listing included.
    """
    lines_a, lines_b = map_a.split(b'\n'), map_b.split(b'\n')
    result = {'noise': 0, 'other': 0, 'first_other': None, 'records': [],
              'validated': [data_mapping_valid(lines_a, image_a), data_mapping_valid(lines_b, image_b)]}
    if len(lines_a) != len(lines_b):
        result['other'] = max(len(lines_a), len(lines_b))
        return result
    limits = [data_extent(image) if ok else None for image, ok in zip((image_a, image_b), result['validated'])]
    listings_a, listings_b = public_listings(lines_a), public_listings(lines_b)
    candidates = []
    for number, (x, y) in enumerate(zip(lines_a, lines_b), 1):
        if x == y:
            continue
        mx, my = PUBLIC_LINE.match(x), PUBLIC_LINE.match(y)
        listing = listings_a[number - 1]
        if (mx and my and None not in limits and listing and listing == listings_b[number - 1]
                and mx.group(3) == my.group(3)
                and int(mx.group(2), 16) >= limits[0] and int(my.group(2), 16) >= limits[1]):
            candidates.append((number, listing, mx, my))
        else:
            result['other'] += 1
            result['first_other'] = result['first_other'] or number
    values = listed_values(lines_a, listings_a), listed_values(lines_b, listings_b)
    for number, listing, mx, my in candidates:
        name = mx.group(3).strip()
        if any(v['name'].get(name) != v['value'].get(name) for v in values):
            # the name listing and the value listing of one map disagree about the name
            result['other'] += 1
            result['first_other'] = min(result['first_other'] or number, number)
            continue
        result['noise'] += 1
        result['records'].append({'line': number, 'listing': listing, 'name': name.decode('latin1'),
                                  'a': mx.group(2).decode(), 'b': my.group(2).decode()})
    return result


def repro_module(a, b, name, register=None, original=None):
    """The two-build repeat of one module from two builds of one snapshot."""
    import buildgame
    a, b = Path(a), Path(b)
    file = module_file(name)
    result = {'module': file}
    if register is None:
        try:
            register = layout_register.load()
        except layout_register.RegisterError as error:
            result.update(status='unstable', reasons=['register invalid: %s' % error])
            return result
    else:
        try:
            layout_register.validate_register(register)
        except layout_register.RegisterError as error:
            result.update(status='unstable', reasons=['register invalid: %s' % error])
            return result
    ma, mb = read_manifest(a), read_manifest(b)
    problems = [('A: ' + p) for p in manifest_problems(a, name, ma)] + [('B: ' + p) for p in manifest_problems(b, name, mb)]
    if problems:
        result.update(status='unstable', reasons=problems)
        return result
    ia, ib = ma['build'][name], mb['build'][name]
    if ma.get('snapshot', {}).get('sha256') != mb.get('snapshot', {}).get('sha256'):
        result.update(status='unstable', reasons=['the builds are of different snapshots'])
        return result
    map_a, map_b = (a / (name + '.map')).read_bytes(), (b / (name + '.map')).read_bytes()
    maps = compare_pair(map_a, map_b, set())
    raw_a, raw_b = (a / 'raw' / file).read_bytes(), (b / 'raw' / file).read_bytes()
    try:
        maps['lines'] = map_noise(map_a, map_b, peraw.Image(raw_a), peraw.Image(raw_b))
    except peraw.PEError as error:
        maps['lines'] = {'noise': 0, 'other': None, 'first_other': None, 'error': str(error)}
    fields_a, error_a = _stamp_offsets(raw_a)
    fields_b, error_b = _stamp_offsets(raw_b)
    fields = fields_a & fields_b if fields_a == fields_b else set()
    raw = compare_pair(raw_a, raw_b, fields)
    delivered = compare_pair((a / file).read_bytes(), (b / file).read_bytes(), fields)
    regions = peraw.Image(raw_a).regions() if not error_a else []
    for part in (raw, delivered):
        if part['first_other'] is not None:
            part['first_other_region'] = region_of(regions, part['first_other'])
    result.update(map=maps, raw=raw, delivered=delivered,
                  hashes={'raw': [ia['raw_sha256'], ib['raw_sha256']],
                          'delivered': [ia['delivered_sha256'], ib['delivered_sha256']],
                          'map': [ia['map_sha256'], ib['map_sha256']]},
                  stamp_modes=[ia.get('stamp_mode'), ib.get('stamp_mode')], reasons=[])
    if error_a or error_b or fields_a != fields_b:
        result['reasons'].append('stamp fields not identified alike in both raw files')
    for key in ('stamp_mode', 'alias_mode'):
        if ma.get(key) != mb.get(key):
            result['reasons'].append('the builds differ in %s (%s, %s)' % (key, ma.get(key), mb.get(key)))
    if (ia.get('arguments') != ib.get('arguments') or ia.get('input_emulation') != ib.get('input_emulation')
            or ia.get('compile_recipe') != ib.get('compile_recipe')):
        result['reasons'].append('the builds compiled the module with different arguments or input emulation')
    modes = {ia.get('stamp_mode'), ib.get('stamp_mode')}
    if [r.get('id') if isinstance(r, dict) else None for r in (ia.get('post_link_patches') or [])] != \
            [r.get('id') if isinstance(r, dict) else None for r in (ib.get('post_link_patches') or [])]:
        result['reasons'].append('the builds differ in post_link_patches')
    if (ia.get('precompiled_seeds') is None) != (ib.get('precompiled_seeds') is None):
        result['reasons'].append('the builds differ in precompiled_seeds')
    orig_dir = Path(original or GAME)
    orig_file = orig_dir / file
    orig_bytes = orig_file.read_bytes() if orig_file.is_file() else None
    for label, build, man, info in (('A', a, ma, ia), ('B', b, mb, ib)):
        if info.get('stamp_mode') == 'clock' and orig_bytes is None:
            result['reasons'].append('%s: shipped %s unavailable for clock-mode stamp check' % (label, file))
        delivery = layout_register.validate_module_delivery(
            build, name, file, man, register, original_bytes=orig_bytes)
        for p in delivery['problems']:
            result['reasons'].append('%s: %s' % (label, p))
        for p in buildgame.validate_recipe(build, name, man):
            result['reasons'].append('%s: %s' % (label, p))
    maps_stable = maps['equal'] or (maps['lines'].get('other') == 0)
    if not maps_stable or raw['other_bytes'] or delivered['other_bytes'] or result['reasons']:
        result['status'] = 'unstable'
    elif modes & {'clock', 'copy'} and not delivered['equal']:
        result['status'] = 'unstable'
        result['reasons'].append('stamp reproduction failed')
    elif 'blocked' in modes:
        result['status'] = 'provisional'
        result['reasons'] += [r for r in (ia.get('stamp_reason'), ib.get('stamp_reason')) if r][:1]
    elif modes - {'clock', 'copy'}:
        result['status'] = 'provisional'
        result['reasons'].append('no stamp step (mode %s)' % '/'.join(sorted(m or 'unknown' for m in modes)))
    else:
        result['status'] = 'stable'
    return result


def repro(a, b, names, out=None, register_path=None, original=None):
    register = layout_register.load(register_path)
    results = [repro_module(a, b, name, register=register, original=original) for name in names]
    for r in results:
        detail = ''
        if 'raw' in r:
            lines = r['map'].get('lines', {})
            detail = 'map %s; raw %d differing (%d stamp, %d other); delivered %d differing (%d stamp, %d other)' % (
                'equal' if r['map']['equal'] else
                'noise only (%d lines)' % lines['noise'] if lines.get('other') == 0 else
                'DIFFERS (%s lines)' % lines.get('other'), r['raw']['differing_bytes'], r['raw']['stamp_bytes'],
                r['raw']['other_bytes'], r['delivered']['differing_bytes'], r['delivered']['stamp_bytes'],
                r['delivered']['other_bytes'])
        print('%-12s %-11s %s %s' % (r['module'], r['status'], detail, '; '.join(r.get('reasons', []))), flush=True)
    if out:
        Path(out).mkdir(parents=True, exist_ok=True)
        (Path(out) / 'repro.json').write_text(json.dumps({'a': str(a), 'b': str(b), 'modules': results}, indent=2),
                                              encoding='utf-8')
    return 0 if all(r['status'] == 'stable' for r in results) else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest='command', required=True)
    c = commands.add_parser('check')
    c.add_argument('build', type=Path)
    c.add_argument('--register', type=Path)
    c.add_argument('--out', type=Path)
    c.add_argument('--original', type=Path, help='directory of the shipped files (default: the install)')
    c.add_argument('modules', nargs='*')
    r = commands.add_parser('repro')
    r.add_argument('a', type=Path)
    r.add_argument('b', type=Path)
    r.add_argument('--register', type=Path)
    r.add_argument('--original', type=Path, help='directory of the shipped files (default: the install)')
    r.add_argument('--out', type=Path)
    r.add_argument('modules', nargs='*')
    s = commands.add_parser('status')
    s.add_argument('build', type=Path)
    s.add_argument('--list', type=Path, help='the list of files (default: data/strict-status.json)')
    s.add_argument('--update', action='store_true', help='write smaller numbers to the list')
    s.add_argument('--original', type=Path, help='directory of the shipped files (default: the install)')
    s.add_argument('modules', nargs='*')
    args = parser.parse_args(argv)
    names = args.modules or ALL
    unknown = [n for n in names if n not in ALL]
    if unknown:
        print('unknown module: ' + ', '.join(unknown), file=sys.stderr)
        return 2
    if args.original is None:
        try:
            config.require_game()
        except config.ConfigError as error:
            print(error, file=sys.stderr)
            return 2
    if args.command == 'status':
        return status(args.build, names, args.list, args.update, args.original)
    try:
        if args.command == 'check':
            return check(args.build, names, args.register, args.out, args.original)
        return repro(args.a, args.b, names, args.out, args.register, args.original)
    except layout_register.RegisterError as error:
        print('register: %s' % error, file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
