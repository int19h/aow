"""Bounded reads of a PE32 file by file offset: headers, sections, exports, imports and the resource tree.

The layout tools need facts that pefile hides or repairs: the exact bytes of
header slack, raw padding, holes and overlay, and a resource directory walk
that rejects what a loader would tolerate. Every read is bounded by the file
and by the structure that contains it; a malformed input raises PEError and
nothing is guessed.
"""
from collections import OrderedDict, namedtuple
import hashlib
from pathlib import Path
import re
import struct


class PEError(Exception):
    """The file is not a well-formed PE32 image for these purposes."""


def u16(data, offset):
    if offset < 0 or offset + 2 > len(data):
        raise PEError('read of 2 bytes at %#x outside the file' % offset)
    return struct.unpack_from('<H', data, offset)[0]


def u32(data, offset):
    if offset < 0 or offset + 4 > len(data):
        raise PEError('read of 4 bytes at %#x outside the file' % offset)
    return struct.unpack_from('<I', data, offset)[0]


class Image:
    """The parsed headers of one PE32 file, and a reader of its bytes by offset."""

    def __init__(self, data):
        self.data = bytes(data)
        data = self.data
        if data[:2] != b'MZ':
            raise PEError('no MZ signature')
        self.pe_offset = u32(data, 0x3c)
        if data[self.pe_offset:self.pe_offset + 4] != b'PE\0\0':
            raise PEError('no PE signature at %#x' % self.pe_offset)
        coff = self.pe_offset + 4
        self.machine = u16(data, coff)
        count = u16(data, coff + 2)
        self.timestamp_offset = coff + 4
        self.timestamp = u32(data, coff + 4)
        optional_size = u16(data, coff + 16)
        self.characteristics = u16(data, coff + 18)
        optional = coff + 20
        if u16(data, optional) != 0x10b:
            raise PEError('not a PE32 optional header')
        self.entry_point = u32(data, optional + 16)
        self.image_base = u32(data, optional + 28)
        self.section_alignment = u32(data, optional + 32)
        self.file_alignment = u32(data, optional + 36)
        self.size_of_image = u32(data, optional + 56)
        self.size_of_headers = u32(data, optional + 60)
        self.checksum = u32(data, optional + 64)
        self.subsystem = u16(data, optional + 68)
        directories = u32(data, optional + 92)
        if directories > 16 or 96 + directories * 8 > optional_size:
            raise PEError('bad data directory count %d' % directories)
        self.directories = [(u32(data, optional + 96 + 8 * i), u32(data, optional + 100 + 8 * i))
                            for i in range(directories)]
        table = optional + optional_size
        self.section_table = (table, table + 40 * count)
        if table + 40 * count > len(data):
            raise PEError('section table outside the file')
        self.sections = []
        for i in range(count):
            at = table + 40 * i
            name = data[at:at + 8].rstrip(b'\0').decode('latin1')
            virtual_size, rva, raw_size, raw_offset = struct.unpack_from('<IIII', data, at + 8)
            self.sections.append({'name': name, 'rva': rva, 'virtual_size': virtual_size,
                                  'raw_size': raw_size, 'file_offset': raw_offset,
                                  'characteristics': u32(data, at + 36), 'header_offset': at})
        if self.size_of_image > 0x40000000:
            raise PEError('SizeOfImage %#x exceeds supported limit' % self.size_of_image)
        prev_end = 0
        for s in self.sections:
            if s['raw_size'] and s['file_offset'] + s['raw_size'] > len(data):
                raise PEError('section %s raw data outside the file' % s['name'])
            if not s['virtual_size'] and not s['raw_size']:
                continue
            if s['rva'] < prev_end:
                raise PEError('section %s at rva %#x overlaps or precedes %#x' % (s['name'], s['rva'], prev_end))
            if s['rva'] + s['virtual_size'] > self.size_of_image:
                raise PEError('section %s virtual extent outside SizeOfImage (%#x)' % (s['name'], self.size_of_image))
            prev_end = s['rva'] + (s['virtual_size'] or s['raw_size'])
        self._mapped = None

    def geometry(self):
        """The virtual and file geometry the headers declare, for an exact comparison."""
        return {'machine': self.machine, 'characteristics': self.characteristics,
                'subsystem': self.subsystem, 'image_base': self.image_base,
                'section_alignment': self.section_alignment, 'file_alignment': self.file_alignment,
                'entry_point': self.entry_point, 'size_of_image': self.size_of_image,
                'size_of_headers': self.size_of_headers, 'timestamp': self.timestamp,
                'checksum': self.checksum, 'directories': [list(d) for d in self.directories],
                'sections': [{k: s[k] for k in ('name', 'rva', 'virtual_size', 'raw_size',
                                                'file_offset', 'characteristics')}
                             for s in self.sections],
                'file_size': len(self.data)}

    def rva_to_offset(self, rva, length=1, initialized=False):
        """File offset of [rva, rva+length) when it lies wholly in one section's raw data."""
        if length < 0:
            raise PEError('negative read length %d at rva %#x' % (length, rva))
        for s in self.sections:
            limit = min(s['virtual_size'], s['raw_size']) if initialized else s['raw_size']
            if initialized and limit == 0:
                continue
            if s['rva'] <= rva and rva + length <= s['rva'] + limit:
                return s['file_offset'] + rva - s['rva']
        raise PEError('rva %#x+%d is not file-backed in one section' % (rva, length))

    def cstring(self, rva, initialized=False):
        """(latin1 text, file offset) of a null-terminated byte string inside one section's raw data."""
        for s in self.sections:
            limit = min(s['virtual_size'], s['raw_size']) if initialized else s['raw_size']
            if s['rva'] <= rva < s['rva'] + limit:
                at = s['file_offset'] + rva - s['rva']
                end = self.data.find(b'\0', at, s['file_offset'] + limit)
                if end < 0:
                    raise PEError('unterminated string at rva %#x' % rva)
                return self.data[at:end].decode('latin1'), at
        raise PEError('rva %#x is not file-backed in one section' % rva)

    def mapped(self):
        """Virtual memory image from 0 to the highest section end."""
        if self._mapped is not None:
            return self._mapped
        first = min([self.size_of_headers, len(self.data)] +
                    [s['file_offset'] for s in self.sections if s['raw_size']])
        out = bytearray(self.data[:first])
        for s in self.sections:
            if not s['virtual_size'] and not s['raw_size']:
                continue
            rva = s['rva']
            if rva > len(out):
                out += b'\0' * (rva - len(out))
            elif rva < len(out):
                raise PEError('section %s at rva %#x overlaps earlier mapped section end %#x' % (
                    s['name'], rva, len(out)))
            span = max(s['virtual_size'], s['raw_size'])
            raw = self.data[s['file_offset']:s['file_offset'] + s['raw_size']]
            out += raw
            if len(raw) < span:
                out += b'\0' * (span - len(raw))
        self._mapped = bytes(out)
        return self._mapped

    def contains(self, va):
        return self.image_base <= va < self.image_base + len(self.mapped())

    def bytes_at(self, va, n):
        if va < self.image_base or n <= 0:
            return b''
        start = va - self.image_base
        return self.mapped()[start:start + n]

    def regions(self):
        """Disjoint file regions covering the whole file: kind, start, end, section.

        Kinds: header (headers and section table), header_slack, section
        (raw data within the virtual size), raw_pad (raw data past the
        virtual size), hole (between sections) and overlay.
        """
        out = [('header', 0, self.section_table[1], None)]
        backed = sorted((s for s in self.sections if s['raw_size']), key=lambda s: s['file_offset'])
        cursor = self.section_table[1]
        first = True
        for s in backed:
            start, end = s['file_offset'], s['file_offset'] + s['raw_size']
            if start < cursor:
                raise PEError('section %s overlaps earlier file data' % s['name'])
            if start > cursor:
                out.append(('header_slack' if first else 'hole', cursor, start, None))
            first = False
            used = min(s['raw_size'], s['virtual_size']) if s['virtual_size'] else s['raw_size']
            out.append(('section', start, start + used, s['name']))
            if used < s['raw_size']:
                out.append(('raw_pad', start + used, end, s['name']))
            cursor = end
        if cursor < len(self.data):
            out.append(('overlay', cursor, len(self.data), None))
        return out


def _name(data, base, end, offset):
    at = base + offset
    length = u16(data, at)
    if at + 2 + 2 * length > end:
        raise PEError('resource name at %#x outside the directory' % at)
    return data[at + 2:at + 2 + 2 * length].decode('utf-16le', errors='surrogatepass'), (at, at + 2 + 2 * length)


def _directory_span(image, index, label):
    if len(image.directories) <= index:
        return None
    rva, size = image.directories[index]
    if rva == 0 and size == 0:
        return None
    if rva == 0 or size == 0:
        raise PEError('%s directory has inconsistent RVA/size (%#x, %d)' % (label, rva, size))
    return rva, size


def _directory_residuals(data, base_offset, size, claimed_offsets, internal_align=1, tail_align=0):
    clipped = []
    for lo, hi in claimed_offsets:
        a = max(0, lo - base_offset)
        b = min(size, hi - base_offset)
        if a < b:
            clipped.append((a, b))
    merged = []
    for a, b in sorted(clipped):
        if merged and a <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], b))
        else:
            merged.append((a, b))
    covered_end = merged[-1][1] if merged else 0
    canonical_zeros = 0
    residuals = []
    cursor = 0
    for a, b in merged + [(size, size)]:
        if a > cursor:
            u_lo, u_hi = cursor, a
            raw = data[base_offset + u_lo:base_offset + u_hi]
            ok = False
            if u_hi <= covered_end and internal_align > 1:
                aligned = ((u_lo + internal_align - 1) // internal_align) * internal_align
                if u_hi == aligned and raw == bytes(u_hi - u_lo):
                    ok = True
            elif u_lo == covered_end and u_hi == size and covered_end > 0 and tail_align > 1:
                want_end = ((covered_end + tail_align - 1) // tail_align) * tail_align
                if size == want_end and raw == bytes(u_hi - u_lo):
                    ok = True
            if ok:
                canonical_zeros += u_hi - u_lo
            else:
                residuals.append([u_lo, raw.hex()])
        cursor = max(cursor, b)
    return {'covered_end': covered_end, 'canonical_zero_bytes': canonical_zeros, 'residuals': residuals}


def resource_tree(image, strict=True):
    """Walk the resource directory independently of any library.

    Returns {'nodes': [...], 'leaves': [...]}. A node is one
    IMAGE_RESOURCE_DIRECTORY: its path from the root (a tuple of ('id', n) or
    ('name', text) keys), the file offset of its header and its
    TimeDateStamp. A leaf is one IMAGE_RESOURCE_DATA_ENTRY with its path,
    offset, data RVA, size and code page. Every header, entry array, name and
    data entry must lie in initialized file-backed storage inside the
    directory's extent; cycles, overlapping structures, duplicate paths and
    malformed counts raise PEError. With strict=False a duplicate path or
    key is listed in 'duplicates' instead, so that every directory header can
    still be located (the stamp fields of a tree with duplicate leaves).
    """
    data = image.data
    span = _directory_span(image, 2, 'resource')
    if span is None:
        return {'nodes': [], 'leaves': [], 'duplicates': []}
    rva, size = span
    base = image.rva_to_offset(rva, size, initialized=True)
    end = base + size
    used = []
    nodes, leaves, seen_paths, duplicates = [], [], set(), []

    def claim(start, stop, what):
        if start < base or stop > end or start >= stop:
            raise PEError('%s at %#x outside the resource directory' % (what, start))
        for a, b, other in used:
            if start < b and a < stop:
                raise PEError('%s at %#x overlaps %s at %#x' % (what, start, other, a))
        used.append((start, stop, what))

    def walk(offset, path, depth):
        if depth > 8:
            raise PEError('resource tree deeper than 8 levels')
        at = base + offset
        claim(at, at + 16, 'directory')
        stamp = u32(data, at + 4)
        named, ids = u16(data, at + 12), u16(data, at + 14)
        key = tuple(path)
        if key in seen_paths:
            if strict:
                raise PEError('duplicate resource directory path %r' % (key,))
            duplicates.append({'path': key, 'offset': at, 'what': 'directory'})
        seen_paths.add(key)
        nodes.append({'path': key, 'offset': at, 'stamp': stamp,
                      'characteristics': u32(data, at), 'version': (u16(data, at + 8), u16(data, at + 10)),
                      'named': named, 'ids': ids})
        count = named + ids
        if count:
            claim(at + 16, at + 16 + 8 * count, 'entry array')
        keys = set()
        for i in range(count):
            entry = at + 16 + 8 * i
            name_field, target = u32(data, entry), u32(data, entry + 4)
            if i < named:
                if not name_field & 0x80000000:
                    raise PEError('named entry without a name string at %#x' % entry)
                text, span = _name(data, base, end, name_field & 0x7fffffff)
                claim(span[0], span[1], 'name')
                k = ('name', text)
            else:
                if name_field & 0x80000000:
                    raise PEError('id entry with a name string at %#x' % entry)
                k = ('id', name_field)
            if k in keys:
                if strict:
                    raise PEError('duplicate key %r under %r' % (k, key))
                duplicates.append({'path': tuple(path + [k]), 'offset': entry, 'what': 'key'})
            keys.add(k)
            child = path + [k]
            if target & 0x80000000:
                walk(target & 0x7fffffff, child, depth + 1)
            else:
                leaf = base + target
                claim(leaf, leaf + 16, 'data entry')
                data_rva, length, codepage = u32(data, leaf), u32(data, leaf + 4), u32(data, leaf + 8)
                image.rva_to_offset(data_rva, length, initialized=True)
                leaves.append({'path': tuple(child), 'offset': leaf, 'data_rva': data_rva,
                               'size': length, 'codepage': codepage})
    walk(0, [], 0)
    return {'nodes': nodes, 'leaves': leaves, 'duplicates': duplicates, 'used': [(a, b) for a, b, _ in used]}


def stamp_fields(image, strict=True):
    """{path: file offset of the 4-byte TimeDateStamp} of every resource directory node.

    With strict=False a tree with duplicate paths is accepted and the result
    is {(path, offset): stamp offset}, one per directory header.
    """
    nodes = resource_tree(image, strict)['nodes']
    if strict:
        return {node['path']: node['offset'] + 4 for node in nodes}
    return {(node['path'], node['offset']): node['offset'] + 4 for node in nodes}


def differing_runs(a, b):
    """[(offset, length)] where a and b differ, from 0 to the longer length."""
    runs, start = [], None
    n, m = len(a), len(b)
    limit = max(n, m)
    common = min(n, m)
    # Fast path over equal 4 KiB blocks.
    i = 0
    while i < limit:
        if i < common:
            j = min(i + 4096, common)
            if start is None and a[i:j] == b[i:j]:
                i = j
                continue
            for k in range(i, j):
                if a[k] != b[k]:
                    if start is None:
                        start = k
                elif start is not None:
                    runs.append((start, k - start))
                    start = None
            i = j
        else:
            if start is None:
                start = i
            i = limit
    if start is not None:
        runs.append((start, limit - start))
    return runs


def path_text(path):
    return '/'.join(('#%d' % v) if k == 'id' else v for k, v in path) or '/'


Export = namedtuple('Export', 'rva name ordinal name_offset')
ImportSymbol = namedtuple('ImportSymbol', 'address name ordinal')
ImportDescriptor = namedtuple('ImportDescriptor', 'dll imports')


_FORWARDER_RE = re.compile(r'[\x21-\x7e]+\.(?:#[1-9]\d*|[\x21-\x7e]+)\Z')


def is_forwarded_export(image, rva):
    span = _directory_span(image, 0, 'export')
    if span is None:
        return False
    dir_rva, dir_size = span
    return dir_rva <= rva < dir_rva + dir_size


def _parse_exports(image):
    span = _directory_span(image, 0, 'export')
    if span is None:
        return None
    dir_rva, dir_size = span
    if dir_size < 40:
        raise PEError('export directory size %d below 40 bytes' % dir_size)
    base_off = image.rva_to_offset(dir_rva, dir_size, initialized=True)
    at = image.rva_to_offset(dir_rva, 40, initialized=True)
    chars, ts, maj_ver, min_ver = struct.unpack_from('<IIHH', image.data, at)
    dll_name_rva, base, n_funcs, n_names, rva_funcs, rva_names, rva_ords = struct.unpack_from(
        '<IIIIIII', image.data, at + 12)
    claimed = [(at, at + 40)]
    if n_funcs:
        fo_funcs = image.rva_to_offset(rva_funcs, 4 * n_funcs, initialized=True)
        funcs = struct.unpack_from('<%dI' % n_funcs, image.data, fo_funcs)
        claimed.append((fo_funcs, fo_funcs + 4 * n_funcs))
    else:
        funcs = ()
    if n_names:
        fo_names = image.rva_to_offset(rva_names, 4 * n_names, initialized=True)
        fo_ords = image.rva_to_offset(rva_ords, 2 * n_names, initialized=True)
        names = struct.unpack_from('<%dI' % n_names, image.data, fo_names)
        ords = struct.unpack_from('<%dH' % n_names, image.data, fo_ords)
        claimed.append((fo_names, fo_names + 4 * n_names))
        claimed.append((fo_ords, fo_ords + 2 * n_names))
    else:
        names, ords = (), ()
    protected = [(dir_rva, dir_rva + 40)]
    if n_funcs:
        protected.append((rva_funcs, rva_funcs + 4 * n_funcs))
    if n_names:
        protected.append((rva_names, rva_names + 4 * n_names))
        protected.append((rva_ords, rva_ords + 2 * n_names))
    dll_name = ''
    if dll_name_rva:
        dll_name, dll_off = image.cstring(dll_name_rva, initialized=True)
        if not dll_name:
            raise PEError('empty export directory DLL name at rva %#x' % dll_name_rva)
        dll_end_rva = dll_name_rva + len(dll_name) + 1
        if any(dll_name_rva < hi and lo < dll_end_rva for lo, hi in protected):
            raise PEError('export DLL name at %#x overlaps export metadata' % dll_name_rva)
        protected.append((dll_name_rva, dll_end_rva))
        claimed.append((dll_off, dll_off + len(dll_name) + 1))
    section_spans = [(s['rva'], s['rva'] + s['virtual_size'])
                     for s in image.sections if s['virtual_size']]

    def validate_target(func_rva):
        if dir_rva <= func_rva < dir_rva + dir_size:
            target, fwd_off = image.cstring(func_rva, initialized=True)
            end_rva = func_rva + len(target) + 1
            if end_rva > dir_rva + dir_size:
                raise PEError('forwarded export string at %#x extends outside export directory' % func_rva)
            if any(func_rva < hi and lo < end_rva for lo, hi in protected):
                raise PEError('forwarded export at %#x overlaps export metadata' % func_rva)
            if not _FORWARDER_RE.match(target):
                raise PEError('invalid export forwarder target %r at %#x' % (target, func_rva))
            claimed.append((fwd_off, fwd_off + len(target) + 1))
        elif not any(lo <= func_rva < hi for lo, hi in section_spans):
            raise PEError('export target rva %#x is not mapped in any section' % func_rva)

    out = []
    named_ords = set()
    seen_names = {}
    for name_rva, ord_idx in zip(names, ords):
        if ord_idx >= n_funcs:
            raise PEError('export ordinal index %d outside function table (%d)' % (ord_idx, n_funcs))
        func_rva = funcs[ord_idx]
        if not func_rva:
            raise PEError('named export ordinal index %d has null address' % ord_idx)
        validate_target(func_rva)
        name, str_at = image.cstring(name_rva, initialized=True)
        if not name:
            raise PEError('empty export name at rva %#x' % name_rva)
        claimed.append((str_at, str_at + len(name) + 1))
        ordinal = base + ord_idx
        if name in seen_names:
            prev_rva, prev_ord = seen_names[name]
            if (prev_rva, prev_ord) != (func_rva, ordinal):
                raise PEError('duplicate export name %r with conflicting target (%#x/#%d vs %#x/#%d)' % (
                    name, prev_rva, prev_ord, func_rva, ordinal))
            raise PEError('duplicate export name %r in export name table' % name)
        seen_names[name] = (func_rva, ordinal)
        named_ords.add(ordinal)
        out.append(Export(func_rva, name, ordinal, str_at))
    for idx, func_rva in enumerate(funcs):
        ordinal = base + idx
        if func_rva and ordinal not in named_ords:
            validate_target(func_rva)
            out.append(Export(func_rva, None, ordinal, None))
    if len(seen_names) != n_names or sum(1 for e in out if e.name is not None) != n_names:
        raise PEError('export name coverage mismatch (%d != %d)' % (len(seen_names), n_names))
    if {e.ordinal for e in out} != {base + idx for idx, rva in enumerate(funcs) if rva}:
        raise PEError('export ordinal coverage mismatch')
    cov = _directory_residuals(image.data, base_off, dir_size, claimed, internal_align=1, tail_align=0)
    info = {'rva': dir_rva, 'size': dir_size,
            'header': [chars, ts, maj_ver, min_ver, dll_name, base, n_funcs, n_names],
            'null_ordinals': [base + idx for idx, rva in enumerate(funcs) if not rva],
            'covered_end': cov['covered_end'], 'canonical_zero_bytes': cov['canonical_zero_bytes'],
            'residuals': cov['residuals']}
    return tuple(out), info


def exports(image):
    """Tuple of Export(rva, name, ordinal, name_offset) from the export directory."""
    parsed = _parse_exports(image)
    return () if parsed is None else parsed[0]


def export_directory_info(image):
    """Exact export directory header metadata and residual byte accounting."""
    parsed = _parse_exports(image)
    return None if parsed is None else parsed[1]


def _parse_imports(image):
    span = _directory_span(image, 1, 'import')
    if span is None:
        return None
    dir_rva, dir_size = span
    if dir_size < 20:
        raise PEError('import directory size %d below 20 bytes' % dir_size)
    base_off = image.rva_to_offset(dir_rva, dir_size, initialized=True)
    rva = dir_rva
    out = []
    desc_meta = []
    seen_addresses = set()
    claimed = []
    while True:
        if rva - dir_rva + 20 > dir_size:
            raise PEError('import descriptors exceed declared directory size %d' % dir_size)
        at = image.rva_to_offset(rva, 20, initialized=True)
        claimed.append((at, at + 20))
        oft, ts, fwd, name_rva, ft = struct.unpack_from('<IIIII', image.data, at)
        if not (oft or ts or fwd or name_rva or ft):
            break
        rva += 20
        if not name_rva:
            raise PEError('import descriptor at %#x missing DLL name RVA' % at)
        dll, dll_off = image.cstring(name_rva, initialized=True)
        if not dll:
            raise PEError('import descriptor at %#x has empty DLL name' % at)
        claimed.append((dll_off, dll_off + len(dll) + 1))
        if not ft:
            raise PEError('import descriptor at %#x missing FirstThunk table' % at)
        if not oft and ts:
            raise PEError('bound import descriptor at %#x lacks OriginalFirstThunk' % at)
        symbols = []
        sym_meta = []
        idx = 0
        while True:
            ft_off = image.rva_to_offset(ft + 4 * idx, 4, initialized=True)
            claimed.append((ft_off, ft_off + 4))
            ft_val = u32(image.data, ft_off)
            if oft:
                oft_off = image.rva_to_offset(oft + 4 * idx, 4, initialized=True)
                claimed.append((oft_off, oft_off + 4))
                oft_val = u32(image.data, oft_off)
                if (oft_val == 0) != (ft_val == 0):
                    raise PEError('import descriptor at %#x has inconsistent OriginalFirstThunk and FirstThunk '
                                  'termination at index %d' % (at, idx))
                if not ts and oft_val != ft_val:
                    raise PEError('unbound import descriptor at %#x has mismatched OriginalFirstThunk (%#x) and '
                                  'FirstThunk (%#x) at index %d' % (at, oft_val, ft_val, idx))
                thunk = oft_val
            else:
                thunk = ft_val
            if not thunk:
                break
            va = image.image_base + ft + 4 * idx
            if va in seen_addresses:
                raise PEError('duplicate import address %#x' % va)
            seen_addresses.add(va)
            if thunk & 0x80000000:
                if thunk & 0x7fff0000 or not (thunk & 0xffff):
                    raise PEError('invalid ordinal import thunk %#x at index %d' % (thunk, idx))
                ord_val = thunk & 0xffff
                symbols.append(ImportSymbol(va, None, ord_val))
                sym_meta.append([None, ord_val, None])
            else:
                hint_rva = thunk & 0x7fffffff
                hint_off = image.rva_to_offset(hint_rva, 3, initialized=True)
                hint_val = u16(image.data, hint_off)
                sym_name, str_off = image.cstring(hint_rva + 2, initialized=True)
                if not sym_name:
                    raise PEError('empty import symbol name at rva %#x' % hint_rva)
                claimed.append((hint_off, str_off + len(sym_name) + 1))
                symbols.append(ImportSymbol(va, sym_name, None))
                sym_meta.append([sym_name, None, hint_val])
            idx += 1
        if not symbols:
            raise PEError('import descriptor for %s at %#x has no symbols' % (dll, at))
        out.append(ImportDescriptor(dll, tuple(symbols)))
        desc_meta.append([dll, ts, fwd, bool(oft), sym_meta])
    cov = _directory_residuals(image.data, base_off, dir_size, claimed, internal_align=2, tail_align=2)
    info = {'rva': dir_rva, 'size': dir_size, 'descriptors': desc_meta,
            'covered_end': cov['covered_end'], 'canonical_zero_bytes': cov['canonical_zero_bytes'],
            'residuals': cov['residuals']}
    return tuple(out), info


def imports(image):
    """Tuple of ImportDescriptor(dll, tuple of ImportSymbol(address, name, ordinal))."""
    parsed = _parse_imports(image)
    return () if parsed is None else parsed[0]


def import_directory_info(image):
    """Exact import directory descriptor metadata and residual byte accounting."""
    parsed = _parse_imports(image)
    return None if parsed is None else parsed[1]


def relocation_directory(image):
    """Exact base relocation directory structure: block extents, entry types, offsets, and unused tail bytes."""
    if image.characteristics & 0x0001:
        raise PEError('relocations stripped')
    span = _directory_span(image, 5, 'relocation')
    if span is None:
        raise PEError('no relocation directory')
    rva, size = span
    spans = [(s['rva'], s['rva'] + min(s['virtual_size'], s['raw_size'])) for s in image.sections]
    if not any(lo <= rva and rva + size <= hi for lo, hi in spans):
        raise PEError('relocation directory %#x+%d outside initialized section data' % (rva, size))
    at = image.rva_to_offset(rva, size, initialized=True)
    data = image.data
    pos = 0
    vas = []
    blocks = []
    while pos < size:
        if size - pos < 8:
            if any(data[at + pos:at + size]):
                raise PEError('truncated relocation block header at +%#x' % pos)
            break
        page, block = struct.unpack_from('<II', data, at + pos)
        if block == 0 and page == 0 and not any(data[at + pos:at + size]):
            break
        if block < 8 or (block - 8) % 2 or pos + block > size:
            raise PEError('invalid relocation block size %#x at +%#x' % (block, pos))
        entries = []
        for (entry,) in struct.iter_unpack('<H', data[at + pos + 8:at + pos + block]):
            kind, offset = entry >> 12, entry & 0xfff
            entries.append([kind, offset])
            if kind == 0:
                continue
            target = page + offset
            if kind != 3:
                raise PEError('unsupported relocation type %d at %#x' % (kind, target))
            if target + 4 > image.size_of_image:
                raise PEError('relocation at %#x outside image' % target)
            if not any(lo <= target and target + 4 <= hi for lo, hi in spans):
                raise PEError('relocation at %#x outside initialized section data' % target)
            image.rva_to_offset(target, 4, initialized=True)
            vas.append(image.image_base + target)
        blocks.append({'offset': pos, 'page_rva': page, 'block_size': block, 'entries': entries})
        pos += block
    vas.sort()
    for a, b in zip(vas, vas[1:]):
        if b < a + 4:
            raise PEError('overlapping relocations at %#x and %#x' % (a, b))
    return {'rva': rva, 'size': size, 'blocks': blocks, 'unused_offset': pos,
            'unused_hex': data[at + pos:at + size].hex(), 'vas': tuple(vas)}


def relocations(image):
    """Sorted tuple of HIGHLOW relocated VAs from the base relocation directory."""
    return relocation_directory(image)['vas']


_CACHE_LIMIT = 256
_EXPORTS_CACHE = OrderedDict()
_EXPORT_SETS_CACHE = OrderedDict()
_IMPORTS_CACHE = OrderedDict()


def _cache_lookup(cache, key, loader):
    found = cache.get(key)
    if found is not None:
        cache.move_to_end(key)
        return found
    value = loader()
    cache[key] = value
    if len(cache) > _CACHE_LIMIT:
        cache.popitem(last=False)
    return value


def file_exports(path):
    """Cached tuple of Export records for the PE32 file at path."""
    data = Path(path).read_bytes()
    key = hashlib.sha256(data).digest()
    return _cache_lookup(_EXPORTS_CACHE, key, lambda: exports(Image(data)))


def data_export_sets(data, key=None):
    """Cached (frozenset of export names, frozenset of export ordinals) for raw PE32 bytes."""
    raw = bytes(data)
    digest = key if key is not None else hashlib.sha256(raw).digest()

    def load():
        parsed = _cache_lookup(_EXPORTS_CACHE, digest, lambda: exports(Image(raw)))
        return (frozenset(e.name for e in parsed if e.name is not None),
                frozenset(e.ordinal for e in parsed))
    return _cache_lookup(_EXPORT_SETS_CACHE, digest, load)


def file_export_sets(path):
    """Cached (frozenset of export names, frozenset of export ordinals) for path."""
    return data_export_sets(Path(path).read_bytes())


def file_imports(path):
    """Cached tuple of ImportDescriptor records for the PE32 file at path."""
    data = Path(path).read_bytes()
    key = hashlib.sha256(data).digest()
    return _cache_lookup(_IMPORTS_CACHE, key, lambda: imports(Image(data)))
