"""The layout register (data/layout/register.json) and its validation.

Entries of kind `shipped_content` and `residual` name byte spans of the
pinned shipped files. The register never changes what is compared: it labels
results and is itself checked against the shipped file and the source.
"""
import bisect
import hashlib
import json
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
DEFAULT = REPO / 'data' / 'layout' / 'register.json'
KINDS = ('shipped_content', 'residual')
DELIVERIES = ('source', 'post_link_patch')
VALID_STAMP_MODES = ('none', 'clock', 'copy', 'blocked')
MAP_CODE_PUBLIC = re.compile(r'^\s+0001:([0-9A-Fa-f]{8})\s+(\S+)\s*$', re.M)
MAP_CODE_SEGMENT = re.compile(r'^\s+0001:([0-9A-Fa-f]{8})\s+([0-9A-Fa-f]{8})\s+C=(?:CODE|ICODE)\s+', re.M)


class RegisterError(Exception):
    pass


def _parse_hex(value, label):
    if not isinstance(value, str) or not value:
        raise RegisterError('%s must be a non-empty hex string' % label)
    try:
        out = bytes.fromhex(value)
    except ValueError as error:
        raise RegisterError('%s invalid hex: %s' % (label, error))
    if not out:
        raise RegisterError('%s must not be empty' % label)
    return out


def patch_span(entry):
    """(file_offset, va, payload_bytes) of a contiguous post_link_patch entry."""
    spans = entry.get('spans')
    if not isinstance(spans, list) or not spans:
        raise RegisterError('%s: post_link_patch requires non-empty spans' % entry.get('id'))
    parts = []
    prev_off, prev_va = None, None
    for span in spans:
        off, va, length = span.get('file_offset'), span.get('va'), span.get('length')
        if not all(isinstance(v, int) and not isinstance(v, bool) for v in (off, va, length)) or length <= 0:
            raise RegisterError('%s: invalid span geometry' % entry.get('id'))
        chunk = _parse_hex(span.get('shipped_hex'), '%s shipped_hex' % entry.get('id'))
        if len(chunk) != length:
            raise RegisterError('%s: shipped_hex length differs from span length at %#x' % (entry.get('id'), off))
        if prev_off is not None and (off != prev_off or va != prev_va):
            raise RegisterError('%s: post_link_patch spans must be contiguous' % entry.get('id'))
        parts.append(chunk)
        prev_off, prev_va = off + length, va + length
    return spans[0]['file_offset'], spans[0]['va'], b''.join(parts)


def resource_string_span(image, resource_id, expected_bytes):
    import peraw
    block, slot = resource_id // 16 + 1, resource_id % 16
    matches = []
    for leaf in peraw.resource_tree(image, strict=False)['leaves']:
        if len(leaf['path']) != 3:
            continue
        (_, kind), (_, name), (_, language) = leaf['path']
        if kind != 6 or name != block:
            continue
        leaf_at = image.rva_to_offset(leaf['data_rva'], leaf['size'], initialized=True)
        pos = 0
        for index in range(slot + 1):
            if pos + 2 > leaf['size']:
                raise RegisterError('resource string %d has a truncated block' % resource_id)
            length = int.from_bytes(image.data[leaf_at + pos:leaf_at + pos + 2], 'little')
            if index == slot:
                if length * 2 != expected_bytes:
                    raise RegisterError('resource string %d length %d != %d bytes' % (
                        resource_id, length * 2, expected_bytes))
                matches.append((leaf_at + pos + 2, image.image_base + leaf['data_rva'] + pos + 2))
                break
            pos += 2 + length * 2
    if len(matches) != 1:
        raise RegisterError('resource string %d %s' % (
            resource_id, 'not found' if not matches else 'is ambiguous'))
    return matches[0]


def validate_register(register):
    if not isinstance(register, dict) or register.get('schema') != 1 or not isinstance(register.get('entries'), list):
        raise RegisterError('register schema is not 1')
    ids = [e.get('id') if isinstance(e, dict) else None for e in register['entries']]
    if any(not isinstance(i, str) or not i for i in ids):
        raise RegisterError('register entry missing id')
    if len(ids) != len(set(ids)):
        raise RegisterError('duplicate register id')
    for entry in register['entries']:
        if entry.get('kind') not in KINDS:
            raise RegisterError('%s: unknown kind %r' % (entry.get('id'), entry.get('kind')))
        delivery = entry.get('delivery', 'source')
        if delivery not in DELIVERIES:
            raise RegisterError('%s: unknown delivery %r' % (entry.get('id'), delivery))
        if delivery == 'post_link_patch':
            if entry.get('kind') != 'shipped_content':
                raise RegisterError('%s: post_link_patch requires kind shipped_content' % entry.get('id'))
            patch_span(entry)
            symbol = entry.get('symbol')
            sym_offset = entry.get('symbol_offset')
            if not isinstance(symbol, str) or not symbol.strip():
                raise RegisterError('%s: post_link_patch requires a non-empty symbol' % entry.get('id'))
            if not isinstance(sym_offset, int) or isinstance(sym_offset, bool) or sym_offset < 0:
                raise RegisterError('%s: post_link_patch requires a non-negative symbol_offset' % entry.get('id'))
            resource_id = entry.get('resource_id')
            if resource_id is not None and (not isinstance(resource_id, int) or isinstance(resource_id, bool) or resource_id < 0):
                raise RegisterError('%s: resource_id must be a non-negative integer' % entry.get('id'))
            if resource_id is not None:
                compiled = _parse_hex(entry.get('unpatched_hex'), '%s unpatched_hex' % entry.get('id'))
                if len(compiled) != len(patch_span(entry)[2]):
                    raise RegisterError('%s: unpatched_hex length differs from resource text length' % entry.get('id'))
            _parse_hex(entry.get('before_hex'), '%s before_hex' % entry.get('id'))
            _parse_hex(entry.get('after_hex'), '%s after_hex' % entry.get('id'))
    # A span belongs to one entry only.
    seen = {}
    for entry in register['entries']:
        for span in entry.get('spans', []):
            for at in range(span['file_offset'], span['file_offset'] + span['length']):
                key = (entry['module'].lower(), at)
                if key in seen and seen[key] != entry['id']:
                    raise RegisterError('offset %#x of %s is in %s and %s' % (at, entry['module'], seen[key], entry['id']))
                seen[key] = entry['id']
    return register


def load(path=None):
    path = Path(path or DEFAULT)
    try:
        register = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError) as error:
        raise RegisterError('register unreadable: %s' % error)
    return validate_register(register)


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def digest(path):
    return sha256_bytes(Path(path).read_bytes())


def for_module(register, file):
    return [e for e in register['entries'] if e['module'].lower() == file.lower()]


def post_link_entries(register, file):
    return [e for e in for_module(register, file) if e.get('delivery') == 'post_link_patch']


def validate_span_entry(entry, shipped):
    """Problems of a shipped_content or residual entry against the shipped bytes."""
    problems = []
    if sha256_bytes(shipped) != entry.get('original_sha256'):
        problems.append('%s: shipped file hash differs' % entry['id'])
        return problems
    for span in entry['spans']:
        at, length = span['file_offset'], span['length']
        want = bytes.fromhex(span['shipped_hex'])
        if len(want) != length or shipped[at:at + length] != want:
            problems.append('%s: shipped bytes at %#x differ from shipped_hex' % (entry['id'], at))
        if 'rebuilt_hex' in span and len(bytes.fromhex(span['rebuilt_hex'])) != length:
            problems.append('%s: rebuilt_hex at %#x has the wrong length' % (entry['id'], at))
    if entry.get('delivery') == 'post_link_patch':
        at, _, payload = patch_span(entry)
        before = bytes.fromhex(entry['before_hex'])
        after = bytes.fromhex(entry['after_hex'])
        if at < len(before) or shipped[at - len(before):at] != before:
            problems.append('%s: shipped bytes before %#x differ from before_hex' % (entry['id'], at))
        end = at + len(payload)
        if shipped[end:end + len(after)] != after:
            problems.append('%s: shipped bytes after %#x differ from after_hex' % (entry['id'], end))
    return problems


def apply_post_link_patches(raw_bytes, map_bytes, entries):
    """Apply registered post-link byte patches to a raw linked PE32 image.

    Checks PE headers, zero OptionalHeader CheckSum, complete base relocations,
    surrounding bytes, and zero relocations intersecting the patched span.
    Code entries require a unique .map symbol with the registered VA/file
    offset and compiled span length. Resource entries locate an RT_STRING
    entry by resource_id and require its length, expected compiled text and
    registered VA. Resource file offsets may move with the section layout.
    """
    import peraw
    import reloc_index
    raw_bytes = bytes(raw_bytes)
    if not entries:
        return raw_bytes, []
    try:
        image = peraw.Image(raw_bytes)
    except peraw.PEError as error:
        raise RegisterError('post-link patch image invalid: %s' % error)
    if image.checksum != 0:
        raise RegisterError('post-link patch image has non-zero PE checksum %#x' % image.checksum)
    code_sections = [s for s in image.sections if s['name'] in ('CODE', '.text')]
    if len(code_sections) != 1:
        raise RegisterError('post-link patch image must have exactly one CODE/.text section')
    code_rva = code_sections[0]['rva']
    relocs = reloc_index.relocations(image)
    if not relocs.complete:
        raise RegisterError('post-link patch relocation table incomplete: %s' % '; '.join(relocs.problems))
    map_text = bytes(map_bytes).decode('latin1')
    by_name = {}
    offset_set = set()
    for match in MAP_CODE_PUBLIC.finditer(map_text):
        off = int(match.group(1), 16)
        by_name.setdefault(match.group(2), set()).add(off)
        offset_set.add(off)
    all_offsets = sorted(offset_set)
    code_segments = sorted((int(m.group(1), 16), int(m.group(1), 16) + int(m.group(2), 16))
                           for m in MAP_CODE_SEGMENT.finditer(map_text) if int(m.group(2), 16) > 0)
    out = bytearray(raw_bytes)
    raw_hash = sha256_bytes(raw_bytes)
    records, claimed = [], []
    for entry in entries:
        key = entry['id']
        reg_offset, reg_va, payload = patch_span(entry)
        length = len(payload)
        before = _parse_hex(entry.get('before_hex'), '%s before_hex' % key)
        after = _parse_hex(entry.get('after_hex'), '%s after_hex' % key)
        symbol = entry['symbol']
        sym_delta = entry['symbol_offset']
        if entry.get('resource_id') is not None:
            at, va = resource_string_span(image, entry['resource_id'], length)
        else:
            matches = {off for name, offs in by_name.items()
                       if name == symbol or name.endswith('.' + symbol) for off in offs}
            if len(matches) != 1:
                raise RegisterError('%s: map symbol %s %s' % (key, symbol, 'missing' if not matches else 'ambiguous'))
            sym_off = next(iter(matches))
            next_idx = bisect.bisect_right(all_offsets, sym_off)
            if next_idx < len(all_offsets):
                end_off = all_offsets[next_idx]
            else:
                enclosing = [end for start, end in code_segments if start <= sym_off < end]
                later = [start for start, _ in code_segments if start > sym_off]
                if len(enclosing) != 1 or later:
                    raise RegisterError('%s: map lacks a proved end boundary for %s' % (key, symbol))
                end_off = enclosing[0]
            actual_tail = end_off - (sym_off + sym_delta)
            if actual_tail != length + len(after):
                raise RegisterError('%s: %s body+tail length in map is %d, expected %d' % (
                    key, symbol, actual_tail, length + len(after)))
            va = image.image_base + code_rva + sym_off + sym_delta
            try:
                full_offset = image.rva_to_offset(
                    va - image.image_base - len(before), len(before) + length + len(after), initialized=True)
            except peraw.PEError as error:
                raise RegisterError('%s: patch span not in initialized section data: %s' % (key, error))
            at = full_offset + len(before)
        if va != reg_va:
            raise RegisterError('%s: %s+%d is at %#x, registered span is at %#x' % (
                key, symbol, sym_delta, va, reg_va))
        if va - image.image_base < len(before):
            raise RegisterError('%s: patch span at %#x precedes section start' % (key, va))
        if at != reg_offset and entry.get('resource_id') is None:
            raise RegisterError('%s: registered VA %#x maps to %#x, expected %#x' % (key, reg_va, at, reg_offset))
        if entry.get('resource_id') is not None and raw_bytes[at:at + length] != bytes.fromhex(entry['unpatched_hex']):
            raise RegisterError('%s: resource string %d compiled text differs from unpatched_hex' % (
                key, entry['resource_id']))
        for lo, hi, other in claimed:
            if at < hi and lo < at + length:
                raise RegisterError('%s: patch span overlaps %s' % (key, other))
        if raw_bytes[at - len(before):at] != before:
            raise RegisterError('%s: prologue bytes before %#x differ from before_hex' % (key, at))
        if raw_bytes[at + length:at + length + len(after)] != after:
            raise RegisterError('%s: epilogue bytes after %#x differ from after_hex' % (key, at + length))
        hits = relocs.intersecting(va, length)
        if hits:
            raise RegisterError('%s: %d relocation(s) intersect patch span at %#x' % (key, len(hits), hits[0].va))
        unpatched = raw_bytes[at:at + length]
        out[at:at + length] = payload
        claimed.append((at, at + length, key))
        records.append({
            'id': key,
            'symbol': symbol,
            'symbol_offset': sym_delta,
            'va': va,
            'file_offset': at,
            'length': length,
            'before_hex': entry['before_hex'],
            'after_hex': entry['after_hex'],
            'unpatched_hex': unpatched.hex(),
            'patched_hex': payload.hex(),
            'raw_sha256': raw_hash,
        })
    patched = bytes(out)
    out_hash = sha256_bytes(patched)
    for record in records:
        record['output_sha256'] = out_hash
    return patched, records


def verify_post_link_patches(raw_bytes, map_bytes, recorded, entries):
    """Validate recorded manifest patches in bijection with registered entries; returns (problems, patched_bytes)."""
    raw_bytes = bytes(raw_bytes)
    if recorded is not None and not isinstance(recorded, list):
        return ['post-link patch records must be a list'], None
    if not entries and not recorded:
        return [], raw_bytes
    if not isinstance(recorded, list):
        return ['post-link patch records missing from manifest'], None
    rec_ids = [r.get('id') if isinstance(r, dict) else None for r in recorded]
    ent_ids = [e['id'] for e in entries]
    if rec_ids != ent_ids:
        return ['post-link patch records %r do not match registered entries %r' % (rec_ids, ent_ids)], None
    try:
        patched, expected = apply_post_link_patches(raw_bytes, map_bytes, entries)
    except RegisterError as error:
        return [str(error)], None
    if recorded != expected:
        return ['post-link patch record differs from recomputed patch'], None
    return [], patched


def validate_module_delivery(build, name, file, manifest, register, *, original_bytes=None):
    """Register-backed validation of raw, map, post-link patches, stamp step and delivered bytes for one module."""
    import peraw
    import stamps
    build = Path(build)
    out = {
        'ok': False,
        'manifest_problems': [],
        'patch_problems': [],
        'stamp_problems': [],
        'problems': [],
        'post_patch_bytes': None,
        'patch_valid': False,
        'stamp_offsets': set(),
        'stamp_mode': None,
    }
    try:
        validate_register(register)
    except RegisterError as error:
        msg = 'register invalid: %s' % error
        out['manifest_problems'].append(msg)
        out['problems'].append(msg)
        return out
    if not isinstance(manifest, dict):
        out['manifest_problems'].append('manifest unreadable')
        out['problems'].append('manifest unreadable')
        return out
    if not manifest.get('complete'):
        out['manifest_problems'].append('build not complete')
    info = (manifest.get('build') or {}).get(name) if isinstance(manifest.get('build'), dict) else None
    if not isinstance(info, dict):
        out['manifest_problems'].append('no manifest entry for %s' % name)
        out['problems'] = list(out['manifest_problems'])
        return out
    files_ok = True
    for label, path, key in (('raw', build / 'raw' / file, 'raw_sha256'),
                             ('map', build / (name + '.map'), 'map_sha256'),
                             ('delivered', build / file, 'delivered_sha256')):
        if not path.is_file():
            out['manifest_problems'].append('%s file missing' % label)
            files_ok = False
        elif digest(path) != info.get(key):
            out['manifest_problems'].append('%s file hash differs from the manifest' % label)
            files_ok = False
    modules_map = manifest.get('modules')
    if isinstance(modules_map, dict) and file in modules_map and modules_map.get(file) != info.get('delivered_sha256'):
        out['manifest_problems'].append('delivered file hash in modules map differs from build entry')
        files_ok = False

    mode = info.get('stamp_mode')
    out['stamp_mode'] = mode
    mode_ok = mode in VALID_STAMP_MODES
    if not mode_ok:
        out['manifest_problems'].append('unsupported stamp_mode %r' % (mode,))

    stamp_record_ok = True
    record_path = build / 'stamps' / (name + '.json')
    if mode == 'copy':
        if not info.get('stamp_record_sha256') or not record_path.is_file() or digest(record_path) != info.get('stamp_record_sha256'):
            out['manifest_problems'].append('stamp record hash differs from the manifest')
            stamp_record_ok = False
    elif info.get('stamp_record_sha256') is not None:
        out['manifest_problems'].append('unexpected stamp record hash for stamp_mode %r' % (mode,))
        stamp_record_ok = False

    if files_ok and not out['manifest_problems']:
        raw_bytes = (build / 'raw' / file).read_bytes()
        map_bytes = (build / (name + '.map')).read_bytes()
        delivered_bytes = (build / file).read_bytes()
        patch_entries = post_link_entries(register, file)
        patch_problems, post_patch = verify_post_link_patches(
            raw_bytes, map_bytes, info.get('post_link_patches'), patch_entries)
        out['patch_problems'] = list(patch_problems)
        out['post_patch_bytes'] = post_patch
        if not patch_problems and post_patch is not None and mode_ok and stamp_record_ok:
            if mode == 'copy':
                try:
                    stamp_rec = json.loads(record_path.read_text(encoding='utf-8'))
                    stamp_probs = stamps.verify_substitution(post_patch, delivered_bytes, stamp_rec)
                except (OSError, ValueError) as error:
                    stamp_rec = None
                    stamp_probs = ['stamp record unreadable: %s' % error]
                if stamp_probs:
                    out['stamp_problems'] = list(stamp_probs)
                else:
                    out['stamp_offsets'] = {n['raw_offset'] + i for n in stamp_rec['nodes'] for i in range(4)}
                    out['patch_valid'] = True
            else:
                if delivered_bytes != post_patch:
                    out['patch_problems'].append('delivered file differs from post-link patched output')
                else:
                    if mode == 'clock' and original_bytes is not None:
                        try:
                            want = stamps.module_stamp(peraw.Image(original_bytes))
                            got = {n['stamp'] for n in peraw.resource_tree(peraw.Image(delivered_bytes), strict=False)['nodes']}
                        except peraw.PEError as error:
                            got, want = {str(error)}, None
                        if got != {want}:
                            out['stamp_problems'].append('clock mode did not reproduce the shipped stamp')
                    if not out['stamp_problems']:
                        out['patch_valid'] = True
    out['problems'] = list(out['manifest_problems']) + list(out['patch_problems']) + list(out['stamp_problems'])
    out['ok'] = not out['problems']
    return out
