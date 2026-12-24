"""The resource directory stamp step of a build.

dcc32 writes the time of the link, as an MS-DOS date and time, into the
TimeDateStamp of every resource directory it emits. The shipped modules hold
the time of their own link. A build reproduces it in one of two ways:

* clock: the compiler runs with its GetLocalTime answering the pinned
  shipped time (linkclock.py), so the linker writes the stamp itself and the
  delivered file is the raw link output;
* copy: after an ordinary link, the TimeDateStamp of each resource directory
  node is replaced by the shipped one, and nothing else.

Copying needs both resource trees to parse completely and their directory
nodes to match one to one by full path. If anything is unmatched or
ambiguous no stamp is copied for the module: mode `blocked`, the raw file
is delivered unchanged, and no record is written. The PE header stamp and
every other byte are never written.
"""
import datetime
import hashlib
import json
import shutil
import struct
from pathlib import Path

import peraw

TOOL_VERSION = 'stamps 1'


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def dos_to_systemtime(stamp):
    """The SYSTEMTIME fields (year, month, day of week, day, hour, minute, second, ms) of a DOS stamp."""
    date, time = stamp >> 16, stamp & 0xffff
    year, month, day = 1980 + (date >> 9), (date >> 5) & 15, date & 31
    hour, minute, second = time >> 11, (time >> 5) & 63, (time & 31) * 2
    weekday = (datetime.date(year, month, day).weekday() + 1) % 7   # Sunday is 0
    return (year, month, weekday, day, hour, minute, second, 0)


def module_stamp(image):
    """The one TimeDateStamp that all resource directory nodes of the image share."""
    values = {node['stamp'] for node in peraw.resource_tree(image)['nodes']}
    if len(values) != 1:
        raise peraw.PEError('resource directory stamps are not one value: %s' % sorted(map(hex, values)))
    return values.pop()


def pinned_clock(original):
    return dos_to_systemtime(module_stamp(peraw.Image(Path(original).read_bytes())))


def match_nodes(original, raw):
    """Pair the resource directory nodes of two images by full path.

    Returns (pairs, reason): pairs is [(path, original offset, raw offset)]
    when the two trees parse and their node paths are equal sets, otherwise
    None with the reason.
    """
    try:
        old = peraw.resource_tree(original)['nodes']
    except peraw.PEError as error:
        return None, 'original resource tree: %s' % error
    try:
        new = peraw.resource_tree(raw)['nodes']
    except peraw.PEError as error:
        return None, 'raw resource tree: %s' % error
    old_paths = {n['path']: n for n in old}
    new_paths = {n['path']: n for n in new}
    if len(old_paths) != len(old) or len(new_paths) != len(new):
        return None, 'duplicate directory path'
    missing = sorted(set(old_paths) - set(new_paths))
    extra = sorted(set(new_paths) - set(old_paths))
    if missing or extra:
        return None, 'unmatched directory nodes: %d only in the original (first %s), %d only in the raw file (first %s)' % (
            len(missing), peraw.path_text(missing[0]) if missing else '-',
            len(extra), peraw.path_text(extra[0]) if extra else '-')
    if not old:
        return None, 'no resource directory'
    pairs = [(path, old_paths[path]['offset'], new_paths[path]['offset']) for path in sorted(old_paths)]
    return pairs, None


def substitute(raw_image, original_image, pairs):
    """The raw bytes with each matched node's stamp replaced; and the node records."""
    out = bytearray(raw_image.data)
    nodes, targets = [], set()
    protected = []
    for path, original_offset, raw_offset in pairs:
        at = raw_offset + 4
        if at in targets:
            raise peraw.PEError('two nodes share the stamp field at %#x' % at)
        targets.add(at)
        before = raw_image.data[at:at + 4]
        after = original_image.data[original_offset + 4:original_offset + 8]
        out[at:at + 4] = after
        nodes.append({'path': peraw.path_text(path), 'original_offset': original_offset + 4,
                      'raw_offset': at, 'before': before.hex(), 'after': after.hex()})
    # The fields must be disjoint from every other structure: the PE header stamp,
    # the section table and every entry array, name and data entry of the tree.
    if any(raw_image.timestamp_offset <= t + 3 and t < raw_image.timestamp_offset + 4 for t in targets):
        raise peraw.PEError('a stamp field overlaps the PE header stamp')
    return bytes(out), nodes


def verify_substitution(raw, delivered, record):
    """Problems with a delivered file against its raw file and stamp record."""
    problems = []
    if sha256(raw) != record['raw_sha256']:
        problems.append('raw file differs from the stamp record')
    if sha256(delivered) != record['output_sha256']:
        problems.append('delivered file differs from the stamp record')
    if len(raw) != len(delivered):
        problems.append('stamp step wrote other bytes')
        return problems
    allowed = {}
    for node in record['nodes']:
        for i in range(4):
            allowed[node['raw_offset'] + i] = (bytes.fromhex(node['before'])[i], bytes.fromhex(node['after'])[i])
    for offset, length in peraw.differing_runs(raw, delivered):
        for at in range(offset, offset + length):
            if at not in allowed:
                problems.append('stamp step wrote other bytes')
                return problems
    for at, (before, after) in allowed.items():
        if raw[at] != before or delivered[at] != after:
            problems.append('stamp field at %#x does not hold the recorded values' % at)
            break
    try:
        image = peraw.Image(delivered)
        fields = {peraw.path_text(p): o for p, o in peraw.stamp_fields(image).items()}
    except peraw.PEError as error:
        problems.append('delivered resource tree: %s' % error)
        return problems
    for node in record['nodes']:
        if fields.get(node['path']) != node['raw_offset']:
            problems.append('stamp node %s is not at its recorded offset' % node['path'])
    return problems


def deliver(name, raw_path, delivered_path, original_path, records, mode):
    """Write the delivered file for one module; returns {'mode', 'reason', 'record_sha256'}."""
    raw_path, delivered_path = Path(raw_path), Path(delivered_path)
    if mode in ('none', 'clock'):
        shutil.copy2(raw_path, delivered_path)
        return {'mode': mode}
    if mode != 'copy':
        raise ValueError('unknown stamp mode ' + mode)
    raw = raw_path.read_bytes()
    original = Path(original_path).read_bytes()
    try:
        raw_image, original_image = peraw.Image(raw), peraw.Image(original)
    except peraw.PEError as error:
        shutil.copy2(raw_path, delivered_path)
        return {'mode': 'blocked', 'reason': 'unreadable image: %s' % error}
    pairs, reason = match_nodes(original_image, raw_image)
    if pairs is None:
        shutil.copy2(raw_path, delivered_path)
        return {'mode': 'blocked', 'reason': reason}
    try:
        output, nodes = substitute(raw_image, original_image, pairs)
    except peraw.PEError as error:
        shutil.copy2(raw_path, delivered_path)
        return {'mode': 'blocked', 'reason': str(error)}
    record = {'module': raw_path.name, 'mode': 'copy', 'original_sha256': sha256(original),
              'raw_sha256': sha256(raw), 'output_sha256': sha256(output),
              'tool_version': TOOL_VERSION, 'nodes': nodes}
    problems = verify_substitution(raw, output, record)
    if problems:
        raise RuntimeError('%s: stamp step failed its own check: %s' % (name, problems[0]))
    delivered_path.write_bytes(output)
    records = Path(records)
    records.mkdir(parents=True, exist_ok=True)
    path = records / (name + '.json')
    path.write_text(json.dumps(record, indent=2, sort_keys=True), encoding='utf-8')
    return {'mode': 'copy', 'record_sha256': sha256(path.read_bytes())}


def check_record(raw_path, delivered_path, record_path):
    """Validate a delivered file against its raw file and record; problems as strings."""
    try:
        record = json.loads(Path(record_path).read_text(encoding='utf-8'))
    except (OSError, ValueError) as error:
        return ['stamp record unreadable: %s' % error]
    return verify_substitution(Path(raw_path).read_bytes(), Path(delivered_path).read_bytes(), record)
