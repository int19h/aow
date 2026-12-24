"""Fixture images for the checker tests. All machine bytes here are hand-authored."""
import struct
from types import SimpleNamespace as NS


def p32(value):
    return struct.pack('<I', value & 0xffffffff)


class Image:
    """A two-section fixture image.

    relocs lists the RVAs of its HIGHLOW base relocations. Without it the
    checkers treat relocation coverage as unknown: no field is an address
    and no four-byte field compares equal.
    """

    def __init__(self, code, extras=(), readonly=False, relocs=None):
        self.rvas = None if relocs is None else list(relocs)
        self.base = self.lo = 0x400000
        self.hi = self.base + 0x4000
        self.data = bytearray(0x4000)
        self.data[0x1000:0x1000 + len(code)] = code
        for offset, data in extras:
            self.data[offset:offset + len(data)] = data
        self.pe = NS(sections=[
            NS(Name=b'CODE', VirtualAddress=0x1000, Misc_VirtualSize=0x1000,
               SizeOfRawData=0x1000, Characteristics=0x60000020),
            NS(Name=b'DATA', VirtualAddress=0x2000, Misc_VirtualSize=0x1000,
               SizeOfRawData=0x1000, Characteristics=0x40000040 if readonly else 0xc0000040),
        ], parse_data_directories=lambda **kwargs: None)

    @property
    def relocations(self):
        return None if self.rvas is None else [self.base + rva for rva in self.rvas]

    @relocations.setter
    def relocations(self, addresses):
        self.rvas = None if addresses is None else [va - self.base for va in addresses]
        self.__dict__.pop('_checker_relocations', None)

    def contains(self, address):
        return self.lo <= address < self.hi

    def bytes_at(self, address, size):
        if not self.contains(address):
            return b''
        return bytes(self.data[address - self.base:address - self.base + size])


class Assembler:
    def __init__(self):
        self.parts, self.labels, self.size = [], {}, 0

    def put(self, data):
        self.parts.append((self.size, data))
        self.size += len(data)

    def label(self, name):
        self.labels[name] = self.size

    def reference(self, opcode, label, relative=False):
        self.parts.append((self.size, (opcode, label, relative)))
        self.size += len(opcode) + 4

    def finish(self):
        out = b''
        for position, item in self.parts:
            if isinstance(item, tuple):
                op, label, relative = item
                target = self.labels[label]
                value = target - (position + len(op) + 4) if relative else 0x401000 + target
                item = op + p32(value)
            out += item
        return out


def on_exception_program(swapped):
    p = Assembler()
    p.put(bytes.fromhex('55 89e5 31c0 55'))
    p.reference(b'\x68', 'descriptor')
    p.put(bytes.fromhex('64ff30 648920 59 58 5a 64890d00000000 31c0 31d2 c9 c3'))
    p.label('descriptor')
    p.put(b'\xe9' + p32(0x401300 - (0x401000 + p.size + 5)))
    p.put(p32(2))
    for j, cls in enumerate(([0x402010, 0x402000] if swapped else [0x402000, 0x402010])):
        p.put(p32(cls))
        p.reference(b'', 'handler' + str(j))
    for j in range(2):
        p.label('handler' + str(j))
        p.put(bytes.fromhex('8b5d00 8b7504 8b7d08 b8') + p32(j + 1) + bytes.fromhex('31d2 c3'))
    return p.finish()
