"""PE base relocations and checked reads of initialized image data.

Standalone: needs neither capstone nor match.py, so any checker can import it.

relocations(image) builds one index per image and caches it. The index holds
every base relocation record of the directory as (va, size, type), except
ABSOLUTE padding. Only a complete index licenses a conclusion: `complete` is
False for a missing, stripped, truncated or malformed directory and for
duplicate, overlapping, out-of-range or unsupported records, and `problems`
says why. Checked queries on an incomplete index raise RelocationsIncomplete;
they never answer with an empty success.

read(image, va, n) returns a Span: the status of [va, va+n) (OK, BAD_LENGTH,
UNMAPPED, CROSS_SECTION, SHORT_RAW, ZERO_FILL), the section, exactly n data
bytes when the status is OK (else None), and every relocation record that
intersects the span, including one that starts before va (None when the
index is incomplete). The caller decides what to accept.

An index is opaque when the directory is present but could not be read to
its end (truncated, malformed or outside initialized data): the loader may
then patch bytes no record here names, so no byte of the image is known to
be unpatched. A missing or stripped directory is incomplete but not opaque:
the loader patches nothing.
"""
import bisect
import struct
from collections import namedtuple

ABSOLUTE = 0
HIGH = 1
LOW = 2
HIGHLOW = 3
HIGHADJ = 4
DIR64 = 10
RELOCS_STRIPPED = 0x0001
# Bytes a record of each type patches. Only HIGHLOW is supported.
SIZES = {HIGH: 2, LOW: 2, HIGHLOW: 4, HIGHADJ: 2, DIR64: 8}

Record = namedtuple('Record', 'va size type')

OK = 'ok'
BAD_LENGTH = 'bad_length'       # n <= 0, or the span wraps
UNMAPPED = 'unmapped'           # va lies in no section
CROSS_SECTION = 'cross_section' # the span leaves the section holding va
SHORT_RAW = 'short_raw'         # file bytes are missing: the span straddles the end of the
                                # declared raw data, or the file ends before the declared data
ZERO_FILL = 'zero_fill'         # wholly past the declared raw data, inside the virtual size


class RelocationsIncomplete(Exception):
    """A checked query on an index that licenses nothing."""


class Relocations:
    """The relocation records of one image.

    `records` is sorted by va. `starts` lists the HIGHLOW starts (sorted)
    and `set` holds them, for the field checks. `opaque` means the loader
    may patch bytes that no record names (see the module comment).
    """

    def __init__(self, records=(), complete=False, problems=(), opaque=False):
        self.records = sorted(records)
        self.starts = [r.va for r in self.records if r.type == HIGHLOW]
        self.set = set(self.starts)
        self.complete = complete and not opaque
        self.opaque = opaque
        self.problems = list(problems)
        self._vas = [r.va for r in self.records]
        self._longest = max((r.size for r in self.records), default=0)

    def at(self, address):
        return address in self.set

    def intersecting(self, va, n):
        """Every record r with r.va < va+n and va < r.va+r.size, sorted.

        Raises RelocationsIncomplete on an incomplete index and ValueError
        for n <= 0.
        """
        if not self.complete:
            raise RelocationsIncomplete('; '.join(self.problems) or 'incomplete relocation index')
        if n <= 0:
            raise ValueError('non-positive length %d' % n)
        i = bisect.bisect_left(self._vas, va - self._longest + 1)
        out = []
        while i < len(self.records) and self.records[i].va < va + n:
            r = self.records[i]
            if va < r.va + r.size:
                out.append(r)
            i += 1
        return out

    def overlapping(self, address, width):
        """Every known record of any type whose patched bytes meet
        [address, address+width), sorted (unchecked: an incomplete index
        answers with the records it knows)."""
        if width <= 0:
            return []
        i = bisect.bisect_left(self._vas, address - self._longest + 1)
        out = []
        while i < len(self.records) and self.records[i].va < address + width:
            r = self.records[i]
            if address < r.va + r.size:
                out.append(r)
            i += 1
        return out


UNKNOWN = Relocations(complete=False, problems=['no relocation directory'])


def _opaque(problems):
    return Relocations(complete=False, problems=problems, opaque=True)


def _validate(records, problems, image_end=None, spans=None):
    records = sorted(records)
    for a, b in zip(records, records[1:]):
        if b.va < a.va + a.size:
            problems.append('%s relocations at %x and %x' % ('duplicate' if a.va == b.va else 'overlapping',
                                                             a.va, b.va))
    for r in records:
        if r.type not in SIZES or r.type != HIGHLOW:
            problems.append('unsupported relocation type %d at %x' % (r.type, r.va))
            break
    if spans is not None:
        for r in records:
            if not any(lo <= r.va and r.va + r.size <= hi for lo, hi in spans):
                problems.append('relocation outside initialized data at %x' % r.va)
                break
    return Relocations(records, not problems, problems)


def explicit(addresses):
    """An index of exactly these HIGHLOW addresses (fixtures)."""
    return _validate([Record(a, 4, HIGHLOW) for a in addresses], [])


def _parse_pe(image):
    pe = image.pe
    problems = []
    if pe.FILE_HEADER.Characteristics & RELOCS_STRIPPED:
        return Relocations(problems=['relocations stripped'])
    directory = pe.OPTIONAL_HEADER.DATA_DIRECTORY[5]
    rva, size = directory.VirtualAddress, directory.Size
    if rva == 0 and size == 0:
        return Relocations(problems=['no relocation directory'])
    if rva == 0 or size == 0:
        return _opaque(['malformed relocation directory entry'])
    image_size = pe.OPTIONAL_HEADER.SizeOfImage
    section = next((s for s in pe.sections if s.VirtualAddress <= rva
                    and rva + size <= s.VirtualAddress + min(s.Misc_VirtualSize, s.SizeOfRawData)), None)
    if section is None:
        return _opaque(['relocation directory outside initialized data'])
    data = bytes(image.data[rva:rva + size])
    if len(data) != size:
        return _opaque(['truncated relocation directory'])
    records = []
    pos = 0
    unread = False
    while pos < size:
        if size - pos < 8:
            if any(data[pos:]):
                problems.append('truncated block header at +%x' % pos)
                unread = True
            break
        page, block = struct.unpack_from('<II', data, pos)
        if block == 0 and page == 0 and not any(data[pos:]):
            break
        if block < 8 or (block - 8) % 2 or pos + block > size:
            problems.append('invalid block size %x at +%x' % (block, pos))
            unread = True
            break
        for (entry,) in struct.iter_unpack('<H', data[pos + 8:pos + block]):
            kind, offset = entry >> 12, entry & 0xfff
            if kind == ABSOLUTE:
                continue
            width = SIZES.get(kind, 4)
            if page + offset + width > image_size:
                problems.append('relocation outside the image at %x' % (page + offset))
                continue
            records.append(Record(image.base + page + offset, width, kind))
        pos += block
    spans = [(image.base + s.VirtualAddress,
              image.base + s.VirtualAddress + min(s.Misc_VirtualSize, s.SizeOfRawData)) for s in pe.sections]
    index = _validate(records, problems, spans=spans)
    if unread:
        # The rest of the directory is unread: unknown bytes may be patched.
        return Relocations(index.records, False, index.problems, opaque=True)
    return index


def _parse_peraw(image):
    problems = []
    if image.characteristics & RELOCS_STRIPPED:
        return Relocations(problems=['relocations stripped'])
    if len(image.directories) <= 5 or image.directories[5] == (0, 0):
        return Relocations(problems=['no relocation directory'])
    rva, size = image.directories[5]
    if rva == 0 or size == 0:
        return _opaque(['malformed relocation directory entry'])
    try:
        at = image.rva_to_offset(rva, size, initialized=True)
    except Exception:
        return _opaque(['relocation directory outside initialized data'])
    data = image.data[at:at + size]
    if len(data) != size:
        return _opaque(['truncated relocation directory'])
    records = []
    pos = 0
    unread = False
    while pos < size:
        if size - pos < 8:
            if any(data[pos:]):
                problems.append('truncated block header at +%x' % pos)
                unread = True
            break
        page, block = struct.unpack_from('<II', data, pos)
        if block == 0 and page == 0 and not any(data[pos:]):
            break
        if block < 8 or (block - 8) % 2 or pos + block > size:
            problems.append('invalid block size %x at +%x' % (block, pos))
            unread = True
            break
        for (entry,) in struct.iter_unpack('<H', data[pos + 8:pos + block]):
            kind, offset = entry >> 12, entry & 0xfff
            if kind == ABSOLUTE:
                continue
            width = SIZES.get(kind, 4)
            if page + offset + width > image.size_of_image:
                problems.append('relocation outside the image at %x' % (page + offset))
                continue
            records.append(Record(image.image_base + page + offset, width, kind))
        pos += block
    spans = [(image.image_base + s['rva'],
              image.image_base + s['rva'] + min(s['virtual_size'], s['raw_size'])) for s in image.sections]
    index = _validate(records, problems, spans=spans)
    if unread:
        return Relocations(index.records, False, index.problems, opaque=True)
    return index


def _parse_entries(image):
    """A fixture's DIRECTORY_ENTRY_BASERELOC list: explicit, hence complete."""
    records = [Record(image.base + e.rva, SIZES.get(e.type, 4), e.type)
               for block in image.pe.DIRECTORY_ENTRY_BASERELOC for e in block.entries if e.type != ABSOLUTE]
    return _validate(records, [])


def relocations(image):
    """The image's relocation index, built once.

    A fixture states its relocations explicitly (image.relocations, a list
    of VAs, or DIRECTORY_ENTRY_BASERELOC). An image with neither has unknown
    coverage, never an empty one.
    """
    cached = getattr(image, '_checker_relocations', None)
    if cached is not None:
        return cached
    stated = getattr(image, 'relocations', None)
    pe = getattr(image, 'pe', None)
    if isinstance(stated, Relocations):
        index = stated
    elif stated is not None:
        index = explicit(stated)
    elif pe is not None and hasattr(pe, 'OPTIONAL_HEADER') and hasattr(pe, 'FILE_HEADER'):
        index = _parse_pe(image)
    elif pe is not None and hasattr(pe, 'DIRECTORY_ENTRY_BASERELOC'):
        index = _parse_entries(image)
    elif hasattr(image, 'directories') and hasattr(image, 'rva_to_offset'):
        index = _parse_peraw(image)
    else:
        index = UNKNOWN
    try:
        image._checker_relocations = index
    except AttributeError:
        pass
    return index


def forget(image):
    """Drop the cached index (a fixture changed its relocations)."""
    if hasattr(image, '_checker_relocations'):
        del image._checker_relocations


Span = namedtuple('Span', 'status va size section data relocations')


def file_end(image, section):
    """The VA where the file's bytes for this section end (the declared raw
    data, cut short by a truncated file)."""
    lo = image.base + section.VirtualAddress
    end = lo + (getattr(section, 'SizeOfRawData', 0) or 0)
    file_data = getattr(getattr(image, 'pe', None), '__data__', None)
    pointer = getattr(section, 'PointerToRawData', None)
    if file_data is not None and pointer is not None:
        end = min(end, lo + max(len(file_data) - pointer, 0))
    return end


def read(image, va, n):
    """The Span of [va, va+n): status, section, data (only when OK) and the
    intersecting relocation records (None when the index is incomplete)."""
    if n <= 0 or va < 0 or va + n > 1 << 32:
        return Span(BAD_LENGTH, va, n, None, None, None)
    section = None
    for s in getattr(getattr(image, 'pe', None), 'sections', None) or ():
        lo = image.base + s.VirtualAddress
        if lo <= va < lo + max(s.Misc_VirtualSize, 0):
            section = s
            break
    if section is None:
        return Span(UNMAPPED, va, n, None, None, None)
    lo = image.base + section.VirtualAddress
    index = relocations(image)
    found = index.intersecting(va, n) if index.complete else None
    if va + n > lo + section.Misc_VirtualSize:
        return Span(CROSS_SECTION, va, n, section, None, found)
    declared = lo + min(section.Misc_VirtualSize, getattr(section, 'SizeOfRawData', 0) or 0)
    if va >= declared:
        return Span(ZERO_FILL, va, n, section, None, found)
    if va + n > min(declared, file_end(image, section)):
        # Past the declared raw data, or a file that ends before it: the
        # bytes are missing, which is not the loader's zero fill.
        return Span(SHORT_RAW, va, n, section, None, found)
    data = bytes(image.bytes_at(va, n))
    if len(data) != n:
        return Span(SHORT_RAW, va, n, section, None, found)
    return Span(OK, va, n, section, data, found)
