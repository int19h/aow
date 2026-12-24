"""Read Delphi 3's resolved declarations at entry to the unit fingerprint pass.

Only the 32-bit dcc32 shipped with this toolchain, on 64-bit Windows.
A hardware execution breakpoint stops the compiler before it hashes the
unit. No compiler code, declaration data or package is patched.
"""
import ctypes as c
import hashlib
import json
from pathlib import Path
import struct
from types import SimpleNamespace
import subprocess
import tempfile

import linkclock
import original_paths as op
from . import PARAM_MODES, type_name

DCC_SHA256 = '2eefe2c33c88e0bd466000c57f6b198088343d8e37dba5042f0c3f2f824e8cef'
UNIT_PASS = 0x42df00
kernel = c.WinDLL('kernel32', use_last_error=True)


def check(value):
    if not value:
        raise c.WinError(c.get_last_error())


def debug(process, visit):
    # DEBUG_EVENT on the 64-bit host, WOW64_CONTEXT for the compiler.
    event = (c.c_uint32 * 64)()
    thread = None
    while True:
        check(kernel.WaitForDebugEvent(c.byref(event), 60000))
        kind, pid, tid = event[:3]
        status = 0x10002  # DBG_CONTINUE
        try:
            if kind in (3, 6) and event[4]:  # CREATE_PROCESS / LOAD_DLL hFile
                op._kernel32.CloseHandle(event[4])
            if kind == 3:
                thread = c.c_void_p(event[8])
                if event[10] != 0x400000:
                    raise RuntimeError('unexpected dcc32 image base')
            if kind == 1:
                code = event[4]
                if code in (0x80000003, 0x4000001f, 0x4000001e):
                    ctx = (c.c_uint32 * 179)()
                    ctx[0] = 0x10013  # control, integer and debug registers
                    check(kernel.Wow64GetThreadContext(thread, c.byref(ctx)))
                    if ctx[46] == UNIT_PASS:  # EIP, EDI
                        visit(Reader(process), ctx[39])
                        ctx[48] |= 0x10000  # resume past the breakpoint
                    ctx[1], ctx[6] = UNIT_PASS, 1  # DR0, DR7
                    check(kernel.Wow64SetThreadContext(thread, c.byref(ctx)))
                else:
                    status = 0x80010001  # DBG_EXCEPTION_NOT_HANDLED
        finally:
            check(kernel.ContinueDebugEvent(pid, tid, status))
        if kind == 5:
            return


def compile_unit(holder, command, cwd, visit):
    if Path(command[0]).resolve() != linkclock.DCC32.resolve() or (
            hashlib.sha256(linkclock.DCC32.read_bytes()).hexdigest() != DCC_SHA256):
        raise ValueError('expected the supported Delphi 3.02 compiler')
    # As in Holder.run, keep the lock until the child exits. Spool the
    # output so that a full pipe cannot block the debug event loop.
    with tempfile.TemporaryFile() as log:
        child = subprocess.Popen(command, cwd=cwd, stdin=subprocess.DEVNULL, stdout=log,
                                 stderr=subprocess.STDOUT, creationflags=op.CREATE_SUSPENDED | 2)
        process = int(child._handle)
        try:
            check(op._kernel32.AssignProcessToJobObject(holder.job, process))
            duplicate = op._HANDLE()
            check(op._kernel32.DuplicateHandle(op._kernel32.GetCurrentProcess(), holder.handle,
                                              process, c.byref(duplicate), 0, False,
                                              op.DUPLICATE_SAME_ACCESS))
            op._resume(child.pid)
            debug(process, visit)
        except BaseException:
            child.kill()
            event = (c.c_uint32 * 64)()
            while kernel.WaitForDebugEvent(c.byref(event), 1000):
                kernel.ContinueDebugEvent(event[1], event[2], 0x10002)
                if event[0] == 5:
                    break
            raise
        log.seek(0)
        return child.wait(), log.read()


class Reader:
    """Translate addresses to local type indices. Imported DCU types are leaves."""

    def __init__(self, process):
        self.process = process
        self.pages = {}
        self.index = {}
        self.types = []

    def read(self, address, size):
        page = address & ~4095
        if page not in self.pages:
            self.pages[page] = linkclock._read(self.process, page, 4096)
        data = self.pages[page][address - page:address - page + size]
        if len(data) < size:
            data += self.read(page + 4096, size - len(data))
        return data

    def word(self, address):
        return int.from_bytes(self.read(address, 4), 'little')

    def name(self, sym):
        if not sym:
            return ''
        start = sym + 24
        data = self.read(start, min(256, 4096 - start % 4096))
        if b'\0' not in data:
            data = self.read(start, 256)
        return data.split(b'\0')[0].decode('latin1')

    def chain(self, address, offset=16):
        while address:
            yield address
            address = self.word(address + offset)

    def accessor(self, address):
        if not address:
            return ''
        name = self.name(address)
        if name:
            return name
        if self.read(address, 1)[0] == 14:
            return 97 * struct.unpack('<h', self.read(address + 4, 2))[0]
        return 101 * self.word(address + 12)

    def member(self, address, disp=False):
        kind, flags, slot, ref, value = struct.unpack('<BB2xh2xII', self.read(address, 16))
        item = dict(name=self.name(address), kind=kind, flags=flags, slot=slot)
        if kind == 17 and not disp:
            item['access'] = [self.accessor(self.word(value + i)) for i in (8, 12, 16)]
        else:
            item['type'] = self.type(ref)
            if kind == 13:
                item['offset'] = value
        return item

    def type(self, address):
        if address in self.index:
            return self.index[address]
        kind, size, sym = struct.unpack('<B7xII', self.read(address, 16))
        name = type_name(self.name(sym))
        # Multiple compiler nodes can refer to the same named definition.
        key = ('symbol', sym) if name else address
        if key in self.index:
            return self.index[key]
        i = self.index[key] = len(self.types)
        t = dict(kind=kind, name=name, size=size)
        self.types.append(t)
        if name and self.read(sym + 1, 1)[0] & 4:
            t['import'] = self.word(sym + 4)
            return i
        a = address + 16
        ref = self.word(a)
        if 1 <= kind <= 5:
            if ref != address:
                t['base'] = self.type(ref)
            t['bounds'] = list(struct.unpack('<II', self.read(a + 4, 8)))
        elif kind in (6, 8, 11, 20) and ref:
            t['base'] = self.type(ref)
        elif kind == 16:
            t.update(index=self.type(ref), element=self.type(self.word(a + 4)))
        elif kind == 10:
            t['format'] = list(struct.unpack('<bxh', self.read(a, 4)))
        elif kind == 9:
            t.update(result=self.type(ref), convention=struct.unpack('<b', self.read(a + 8, 1))[0],
                     method=bool(self.read(a + 10, 1)[0] & 4), params=[])
            for p in self.chain(self.word(a + 4)):
                mode = self.read(p, 1)[0]
                if mode not in PARAM_MODES:
                    break
                t['params'].append([self.name(p), mode, self.type(self.word(p + 8))])
        elif kind in (7, 15, 17, 18):
            if kind == 7:
                t['implements'] = [[self.type(self.word(p + 4)), self.word(p + 8)]
                                   for p in self.chain(self.word(address + 60), 0)]
            disp = kind == 15 and self.read(address + 38, 1)[0] & 2
            t['members'] = [self.member(p, disp) for p in self.chain(ref)]
        return i

    def symbol(self, p):
        kind, flags, address, value = struct.unpack('<BB6xII', self.read(p, 16))
        item = dict(name=self.name(p), kind=kind)
        if kind in (0, 4, 6, 7, 8, 9, 10, 11, 18):
            item['type'] = self.type(address)
        if kind == 21:
            # Referencing a resource string during implementation replaces
            # its first-pass accumulator with the resource marker.
            item['referenced'] = self.word(p + 4) == 0x7e60
        if kind == 4:
            item['constant'] = value if flags & 1 else self.name(value)
        if kind == 6:
            t = self.types[item['type']]
            if t['kind'] <= 9:
                item['constant'] = value
            else:
                if t['kind'] == 13:
                    data = self.read(value + 8, self.word(value + 4))
                elif t['kind'] == 14:
                    data = self.read(value + 4, 2 * self.word(value))
                else:
                    data = self.read(value, t['size'])
                item['constant'] = data.decode('latin1')
        return item

    def unit(self, address):
        symbols = [self.symbol(p) for p in self.chain(self.word(address + 96))
                   if self.read(p + 1, 1)[0] & 64]
        return dict(symbols=symbols, types=self.types)


def capture(units):
    """Return a compiler callback for a single package."""
    def visit(reader, address):
        name = reader.name(reader.word(address + 100))
        units[name] = reader.unit(address)

    return visit


def packages(destination):
    """Compile the source snapshot just as buildgame does, stopping at packages."""
    import buildgame as game
    import shutil

    destination = destination.resolve()
    op.refuse_overlap(destination)
    destination.mkdir(parents=True, exist_ok=False)
    with op.workspace(game.SOURCE, avoid=(destination,)) as (holder, stage, out):
        limits = op._ExtendedLimits()
        limits.BasicLimitInformation.LimitFlags = op.JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE | 0x100
        limits.ProcessMemoryLimit = 4 << 30
        check(op._kernel32.SetInformationJobObject(holder.job, op.JOB_EXTENDED_LIMITS,
                                                   c.byref(limits), c.sizeof(limits)))
        tree = game.Tree(stage, out)
        for name in game.IMPORTS:
            game.compile_module(name, tree, True, holder)
            game.bind_import_package(name, tree)
        for name in game.PACKAGES:
            print(name, flush=True)
            game.prepare_resources(name, tree, holder.run)
            units = {}
            visit = capture(units)
            runner = SimpleNamespace(run=lambda cmd, cwd: compile_unit(holder, cmd, cwd, visit),
                                     stop=holder.stop)
            try:
                game.compile_module(name, tree, False, runner)
            finally:
                log = tree.logs / (name + '.log')
                if log.exists():
                    shutil.copy(log, destination)
            if not units:
                raise RuntimeError('dcc32 did not reach the fingerprint pass')
            (destination / (name + '.json')).write_text(json.dumps(units), encoding='utf8')
            shutil.copy(out / (name + '.dpl'), destination)
