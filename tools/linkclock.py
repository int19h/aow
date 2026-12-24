"""Run dcc32 with the time it gives its output, and its default unit aliases, fixed.

The linker of dcc32 3.02 writes an MS-DOS date and time into every resource
directory it emits. It obtains it through FileTimeToDosDateTime, the one
function by which dcc32 turns any time (the current time from GetLocalTime,
or a file's time) into DOS form. To link at a pinned time without touching
the machine's clock, the compiler process is created suspended, put in the
lock holder's job (original_paths.Holder) and, before its first instruction
runs, its import thunk for that function (`jmp dword ptr [IAT]`) is replaced
by a jump to a stub in the process's own memory that stores the pinned DOS
date and time. The change is to copy-on-write pages of that one process;
the host clock, kernel32 and every other process are untouched.

A make (-M) also compares file times through that function, and with every
time equal it compiles every unit again. For it, stamps_only=True pins just
the call that serves the resource linker and lets the others through.

Hooking GetLocalTime instead does not reach the resource stamps (they come
from file times) and is kept only for the record of the probe.

Every package records the unit alias string in its PACKAGEOPTIONS resource.
dcc32 records its built-in default, `WinTypes=Windows;...;DbiErrs=BDE`, and
no -A option or configuration file changes what it records; the shipped
packages, built from the IDE, record the same list with a final `;`. With
aliases='ide' the same suspended process gets that `;` written over the
constant's terminating NUL (the next byte, already NUL, becomes the new
terminator). The constant has exactly one reference in the executable.
"""
import ctypes
import struct
import subprocess
from ctypes import wintypes
from functools import lru_cache
from pathlib import Path

import original_paths as op

DCC32 = Path(r'C:\Tools\Delphi3\BIN\DCC32.EXE')

_k = ctypes.WinDLL('kernel32', use_last_error=True)
for _name, _restype, _argtypes in [
        ('VirtualAllocEx', ctypes.c_void_p, [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_size_t, wintypes.DWORD,
                                             wintypes.DWORD]),
        ('VirtualProtectEx', wintypes.BOOL, [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_size_t, wintypes.DWORD,
                                             ctypes.POINTER(wintypes.DWORD)]),
        ('WriteProcessMemory', wintypes.BOOL, [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t,
                                               ctypes.POINTER(ctypes.c_size_t)]),
        ('ReadProcessMemory', wintypes.BOOL, [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t,
                                              ctypes.POINTER(ctypes.c_size_t)]),
        ('FlushInstructionCache', wintypes.BOOL, [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_size_t])]:
    getattr(_k, _name).restype = _restype
    getattr(_k, _name).argtypes = _argtypes

MEM_COMMIT_RESERVE = 0x3000
PAGE_READWRITE, PAGE_EXECUTE_READ, PAGE_EXECUTE_READWRITE = 0x04, 0x20, 0x40


@lru_cache(maxsize=None)
def thunk(executable=DCC32, function=b'GetLocalTime'):
    """(VA of the one `jmp [cell]` thunk of `function`, its six bytes) in the executable."""
    import buildgame
    pe = buildgame.pefile.PE(str(executable))
    try:
        base = pe.OPTIONAL_HEADER.ImageBase
        if pe.OPTIONAL_HEADER.DllCharacteristics & 0x40:
            raise RuntimeError('%s may be relocated (dynamic base)' % executable)
        cells = [i.address for d in pe.DIRECTORY_ENTRY_IMPORT for i in d.imports if i.name == function]
        if len(cells) != 1:
            raise RuntimeError('%s imports %s %d times' % (executable, function.decode(), len(cells)))
        image = pe.get_memory_mapped_image()
        pattern = b'\xff\x25' + struct.pack('<I', cells[0])
        hits, at = [], image.find(pattern)
        while at >= 0:
            hits.append(at)
            at = image.find(pattern, at + 1)
        # Every other use of the cell would bypass the thunk.
        uses = image.count(struct.pack('<I', cells[0]))
        if len(hits) != 1 or uses != 1:
            raise RuntimeError('%s: %d thunks and %d uses of the %s cell' % (executable, len(hits), uses,
                                                                           function.decode()))
        return base + hits[0], pattern
    finally:
        pe.close()


def dos_stub(clock, only=None):
    """x86 code: FileTimeToDosDateTime(lpFileTime, lpFatDate, lpFatTime) storing the fixed DOS date and time.

    only = (return address, import cell): the fixed value goes to that one caller and every other call
    reaches the real function.
    """
    year, month, weekday, day, hour, minute, second, millis = clock
    date = (year - 1980) << 9 | month << 5 | day
    time = hour << 11 | minute << 5 | second // 2
    fixed = (b'\x8b\x44\x24\x08' + b'\x66\xc7\x00' + struct.pack('<H', date)
             + b'\x8b\x44\x24\x0c' + b'\x66\xc7\x00' + struct.pack('<H', time)
             + b'\xb8\x01\x00\x00\x00' + b'\xc2\x0c\x00')
    if only is None:
        return fixed
    caller, cell = only
    # cmp dword ptr [esp], caller / je fixed / jmp dword ptr [cell]
    return b'\x81\x3c\x24' + struct.pack('<I', caller) + b'\x74\x06' + b'\xff\x25' + struct.pack('<I', cell) + fixed


@lru_cache(maxsize=None)
def stamp_caller(executable=DCC32):
    """(return address, import cell) of dcc32's one call of FileTimeToDosDateTime for a file's time by handle.

    dcc32 converts a time in three places: a file's time by name (the unit search: it decides what a make
    compiles again), a file's time by handle (the resource linker: the stamps of the resource directories)
    and the current time. The handle call is the one that follows the call of GetFileInformationByHandle.
    """
    import buildgame
    address, pattern = thunk(executable, b'FileTimeToDosDateTime')
    by_handle, _ = thunk(executable, b'GetFileInformationByHandle')
    pe = buildgame.pefile.PE(str(executable))
    try:
        base = pe.OPTIONAL_HEADER.ImageBase
        image = pe.get_memory_mapped_image()
    finally:
        pe.close()

    def calls(target):
        found, at = [], image.find(b'\xe8')
        while at >= 0:
            if at + 5 <= len(image) and base + at + 5 + struct.unpack_from('<i', image, at + 1)[0] == target:
                found.append(base + at)
            at = image.find(b'\xe8', at + 1)
        return found
    sites, readers = calls(address), calls(by_handle)
    near = [s for s in sites if any(0 < s - r < 0x60 for r in readers)]
    if len(sites) != 3 or len(near) != 1:
        raise RuntimeError('%s: %d calls of FileTimeToDosDateTime, %d after GetFileInformationByHandle' % (
            executable, len(sites), len(near)))
    return near[0] + 5, struct.unpack('<I', pattern[2:])[0]


STUBS = {b'GetLocalTime': None, b'FileTimeToDosDateTime': dos_stub}


def stub(clock):
    """x86 code: GetLocalTime(LPSYSTEMTIME) storing the fixed fields; stdcall, one argument."""
    year, month, weekday, day, hour, minute, second, millis = clock
    words = [year | month << 16, weekday | day << 16, hour | minute << 16, second | millis << 16]
    return (b'\x8b\x44\x24\x04' + b'\xc7\x00' + struct.pack('<I', words[0])
            + b'\xc7\x40\x04' + struct.pack('<I', words[1]) + b'\xc7\x40\x08' + struct.pack('<I', words[2])
            + b'\xc7\x40\x0c' + struct.pack('<I', words[3]) + b'\xc2\x04\x00')


ALIASES = b'WinTypes=Windows;WinProcs=Windows;DbiTypes=BDE;DbiProcs=BDE;DbiErrs=BDE'
ALIAS_MODES = ('dcc32', 'ide')


@lru_cache(maxsize=None)
def alias_patch(executable=DCC32):
    """The one write that turns dcc32's default alias string into the IDE's: {va, file_offset, old, new}."""
    import buildgame
    pe = buildgame.pefile.PE(str(executable))
    try:
        base = pe.OPTIONAL_HEADER.ImageBase
        if pe.OPTIONAL_HEADER.DllCharacteristics & 0x40:
            raise RuntimeError('%s may be relocated (dynamic base)' % executable)
        image = pe.get_memory_mapped_image()
        rva = image.find(b'\0' + ALIASES + b'\0\0') + 1
        if rva <= 0 or image.count(ALIASES) != 1:
            raise RuntimeError('%s: the default alias string is not unique' % executable)
        va = base + rva
        if image.count(struct.pack('<I', va)) != 1:
            raise RuntimeError('%s: the default alias string has other than one reference' % executable)
        end = va + len(ALIASES)
        # No reference may point into the two bytes that the patch uses.
        if any(image.count(struct.pack('<I', end + k)) for k in range(4)):
            raise RuntimeError('%s: the bytes after the alias string are referenced' % executable)
        return {'va': end, 'file_offset': pe.get_offset_from_rva(end - base), 'old': '0000', 'new': '3b00'}
    finally:
        pe.close()


def patch_aliases(process, executable=DCC32):
    """Append `;` to the suspended compiler's default alias string."""
    record = alias_patch(executable)
    address, old, new = record['va'], bytes.fromhex(record['old']), bytes.fromhex(record['new'])
    if _read(process, address - len(ALIASES), len(ALIASES)) + _read(process, address, 2) != ALIASES + old:
        raise RuntimeError('the default alias string is not at %#x in the started compiler' % address)
    _write(process, address, new)
    if _read(process, address, 2) != new:
        raise RuntimeError('the alias patch did not take')
    return record


def _write(process, address, data):
    written = ctypes.c_size_t()
    if not _k.WriteProcessMemory(process, address, data, len(data), ctypes.byref(written)) or written.value != len(data):
        raise ctypes.WinError(ctypes.get_last_error(), 'WriteProcessMemory')


def _read(process, address, length):
    buffer, got = ctypes.create_string_buffer(length), ctypes.c_size_t()
    if not _k.ReadProcessMemory(process, address, buffer, length, ctypes.byref(got)) or got.value != length:
        raise ctypes.WinError(ctypes.get_last_error(), 'ReadProcessMemory')
    return buffer.raw


def patch(process, clock, executable=DCC32, function=b'GetLocalTime', stamps_only=False):
    """Redirect the suspended process's thunk of a time function to a fixed-time stub."""
    address, expected = thunk(executable, function)
    if _read(process, address, 6) != expected:
        raise RuntimeError('the %s thunk is not at %#x in the started compiler' % (function.decode(), address))
    if stamps_only:
        if function != b'FileTimeToDosDateTime':
            raise ValueError('only FileTimeToDosDateTime has a stamps-only stub')
        code = dos_stub(clock, stamp_caller(executable))
    else:
        code = (STUBS[function] or stub)(clock)
    memory = _k.VirtualAllocEx(process, None, 4096, MEM_COMMIT_RESERVE, PAGE_READWRITE)
    if not memory:
        raise ctypes.WinError(ctypes.get_last_error(), 'VirtualAllocEx')
    if memory >= 1 << 32:
        raise RuntimeError('stub allocated outside the 32-bit address space')
    _write(process, memory, code)
    old = wintypes.DWORD()
    if not _k.VirtualProtectEx(process, memory, 4096, PAGE_EXECUTE_READ, ctypes.byref(old)):
        raise ctypes.WinError(ctypes.get_last_error(), 'VirtualProtectEx')
    jump = b'\xe9' + struct.pack('<i', memory - (address + 5)) + b'\x90'
    if not _k.VirtualProtectEx(process, address, 6, PAGE_EXECUTE_READWRITE, ctypes.byref(old)):
        raise ctypes.WinError(ctypes.get_last_error(), 'VirtualProtectEx')
    _write(process, address, jump)
    restore = wintypes.DWORD()
    _k.VirtualProtectEx(process, address, 6, old.value, ctypes.byref(restore))
    _k.FlushInstructionCache(process, address, 6)
    if _read(process, address, 6) != jump or _read(process, memory, len(code)) != code:
        raise RuntimeError('the clock patch did not take')
    return {'thunk': address, 'stub': memory}


def run(holder, command, cwd, clock=None, aliases='dcc32', functions=(b'FileTimeToDosDateTime',),
        stamps_only=False):
    """Holder.run with the compiler's clock and/or default aliases fixed: (returncode, output bytes)."""
    proc = None
    try:
        proc = subprocess.Popen([str(part) for part in command], cwd=cwd, stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                creationflags=op.CREATE_SUSPENDED)
        process = int(proc._handle)
        if not op._kernel32.AssignProcessToJobObject(holder.job, process):
            raise ctypes.WinError(ctypes.get_last_error(), 'AssignProcessToJobObject (pid %d)' % proc.pid)
        duplicate = op._HANDLE()
        op._check(op._kernel32.DuplicateHandle(op._kernel32.GetCurrentProcess(), holder.handle, process,
                                               ctypes.byref(duplicate), 0, False, op.DUPLICATE_SAME_ACCESS),
                  'DuplicateHandle')
        if Path(str(command[0])).resolve() != DCC32.resolve():
            raise RuntimeError('the clock and aliases are fixed only for dcc32')
        if clock is not None:
            for function in functions:
                patch(process, clock, function=function, stamps_only=stamps_only)
        if aliases == 'ide':
            patch_aliases(process)
        elif aliases != 'dcc32':
            raise ValueError('alias mode must be one of ' + ', '.join(ALIAS_MODES))
        op._resume(proc.pid)
        while True:
            try:
                output, _ = proc.communicate(timeout=0.25)
                break
            except subprocess.TimeoutExpired:
                pass
    except BaseException:
        if proc is not None:
            op._kernel32.TerminateProcess(int(proc._handle), 1)
        holder.stop()
        if proc is not None:
            proc.wait()
        raise
    finally:
        if proc is not None and proc.stdout:
            proc.stdout.close()
    return proc.returncode, output


def runner(start, clock, holder, aliases='dcc32', stamps_only=False):
    """The process starter for one compile with a fixed clock or aliases; needs the held lock.

    stamps_only fixes the resource stamps and leaves the file times that the compiler compares alone; a
    make (-M) needs that, because with every time equal it compiles every unit again.
    """
    if clock is None and aliases == 'dcc32':
        return start
    if holder is None:
        raise RuntimeError('a fixed-clock or alias-patched compile runs only under the held lock')
    return lambda command, cwd: run(holder, command, cwd, clock, aliases, stamps_only=stamps_only)
