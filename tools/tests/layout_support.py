"""Synthetic PE32 files and build fixtures for the layout and stored-data tests."""
import hashlib
import json
import struct
from pathlib import Path


def align(value, to):
    return (value + to - 1) // to * to


def resource_section(tree, rva, stamp=0x282C9F6E, order=None):
    """Bytes of a .rsrc section for a nested dict tree; leaves are bytes.

    Keys are ('id', n) or ('name', text). Directories first, then data
    entries, names and payloads, like the linker. order(keys) may reorder
    the sibling entries of a directory (named first, then ids, by default).
    """
    directories, entries, names, payloads = [], [], [], []

    def sort(keys):
        keys = list(keys)
        if order:
            return order(keys)
        return [k for k in keys if k[0] == 'name'] + sorted(k for k in keys if k[0] == 'id')

    def layout_dirs(node):
        index = len(directories)
        directories.append([node, sort(node.keys()), None])
        for key in directories[index][1]:
            if isinstance(node[key], dict):
                layout_dirs(node[key])
        return index
    layout_dirs(tree)
    offset = 0
    for d in directories:
        d[2] = offset
        offset += 16 + 8 * len(d[1])
    leaf_at, name_at, data_at = {}, {}, {}
    for d in directories:
        for key in d[1]:
            if not isinstance(d[0][key], dict):
                leaf_at[id(d[0][key]), id(d), key] = offset
                offset += 16
    for d in directories:
        for key in d[1]:
            if key[0] == 'name' and key[1] not in name_at:
                name_at[key[1]] = offset
                offset += 2 + 2 * len(key[1])
    offset = align(offset, 4)
    for d in directories:
        for key in d[1]:
            if not isinstance(d[0][key], dict):
                data_at[id(d), key] = offset
                offset = align(offset + len(d[0][key]), 4)
    out = bytearray(offset)
    index_of = {id(d[0]): d[2] for d in directories}
    for d in directories:
        node, keys, at = d
        named = sum(1 for k in keys if k[0] == 'name')
        struct.pack_into('<IIHHHH', out, at, 0, stamp, 0, 0, named, len(keys) - named)
        for i, key in enumerate(keys):
            entry = at + 16 + 8 * i
            name = (0x80000000 | name_at[key[1]]) if key[0] == 'name' else key[1]
            child = node[key]
            target = (0x80000000 | index_of[id(child)]) if isinstance(child, dict) else leaf_at[id(child), id(d), key]
            struct.pack_into('<II', out, entry, name, target)
            if not isinstance(child, dict):
                leaf = leaf_at[id(child), id(d), key]
                struct.pack_into('<IIII', out, leaf, rva + data_at[id(d), key], len(child), 0, 0)
                out[data_at[id(d), key]:data_at[id(d), key] + len(child)] = child
    for text, at in name_at.items():
        struct.pack_into('<H', out, at, len(text))
        out[at + 2:at + 2 + 2 * len(text)] = text.encode('utf-16le')
    return bytes(out)


def pe32(sections, image_base=0x400000, timestamp=0x2A425E19, overlay=b'', holes=None, resource=None,
         slack=b''):
    """A PE32 file. sections: [(name, virtual_size, data, characteristics)].

    holes maps a section index to extra file bytes placed before that
    section's raw data; resource is a tree for a final .rsrc section.
    """
    file_alignment, section_alignment = 0x200, 0x1000
    count = len(sections) + (1 if resource is not None else 0)
    header_size = align(0x80 + 4 + 20 + 224 + 40 * count, file_alignment)
    rva = section_alignment
    table, raw_parts, offset = [], [], header_size
    holes = holes or {}
    specs = list(sections)
    if resource is not None:
        specs.append(('.rsrc', None, None, 0x40000040))
    directories = [(0, 0)] * 16
    for i, (name, vsize, data, characteristics) in enumerate(specs):
        if name == '.rsrc' and resource is not None:
            data = resource_section(resource, rva)
            vsize = len(data)
            directories[2] = (rva, len(data))
        if i in holes:
            raw_parts.append(holes[i])
            offset += len(holes[i])
        raw = data + b'\0' * (align(len(data), file_alignment) - len(data))
        table.append((name, vsize, rva, len(raw), offset, characteristics))
        raw_parts.append(raw)
        offset += len(raw)
        rva += align(max(vsize, len(raw)), section_alignment)
    out = bytearray(header_size)
    out[0:2] = b'MZ'
    struct.pack_into('<I', out, 0x3c, 0x80)
    out[0x80:0x84] = b'PE\0\0'
    struct.pack_into('<HHIIIHH', out, 0x84, 0x14c, count, timestamp, 0, 0, 224, 0x210e)
    opt = 0x98
    struct.pack_into('<HBBIIIIIIIIIHHHHHHIIIIHHIIIIII', out, opt, 0x10b, 2, 25, 0, 0, 0, 0x1000, 0x1000, 0x2000,
                     image_base, section_alignment, file_alignment, 4, 0, 0, 0, 4, 0, 0, rva, header_size, 0, 2, 0,
                     0x100000, 0x2000, 0x100000, 0x1000, 0, 16)
    for i, (r, size) in enumerate(directories):
        struct.pack_into('<II', out, opt + 96 + 8 * i, r, size)
    at = opt + 224
    for name, vsize, r, raw_size, raw_offset, characteristics in table:
        struct.pack_into('<8sIIIIIIHHI', out, at, name.encode(), vsize, r, raw_size, raw_offset, 0, 0, 0, 0,
                         characteristics)
        at += 40
    out[at:at + len(slack)] = slack
    return bytes(out) + b''.join(raw_parts) + overlay


def sha(data):
    return hashlib.sha256(data).hexdigest()


def fixture(directory, name, delivered, raw=None, mode='none', record=None, snapshot=None, map_bytes=b'', patches=()):
    """A build directory holding one module, bound by its own test manifest."""
    directory = Path(directory)
    file = name + ('.exe' if name in ('AoW', 'AoWEd') else '.dpl')
    (directory / 'raw').mkdir(parents=True, exist_ok=True)
    (directory / 'src').mkdir(exist_ok=True)       # a source snapshot without pad markers
    raw = delivered if raw is None else raw
    (directory / 'raw' / file).write_bytes(raw)
    (directory / (name + '.map')).write_bytes(map_bytes)
    (directory / file).write_bytes(delivered)
    info = {'raw_sha256': sha(raw), 'delivered_sha256': sha(delivered), 'map_sha256': sha(map_bytes),
            'post_link_patches': list(patches), 'stamp_mode': mode}
    if record is not None:
        (directory / 'stamps').mkdir(exist_ok=True)
        (directory / 'stamps' / (name + '.json')).write_text(json.dumps(record, indent=2, sort_keys=True))
        info['stamp_record_sha256'] = sha((directory / 'stamps' / (name + '.json')).read_bytes())
    manifest = {'schema': 2, 'complete': True, 'build': {name: info}, 'snapshot': {'sha256': snapshot or 'fixture'}}
    (directory / 'build.json').write_text(json.dumps(manifest, indent=2))
    return directory / file
