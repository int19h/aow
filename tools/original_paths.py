"""Compile a module from the source paths its original binary records.

dcc32 passes Assert the name of the source file the statement is in. It
forms that name from the directory text it was given and the file name as
it is on disk:

* a unit found in the current directory: the current directory, as the
  process was started with it (Windows upper-cases the drive letter);
* a unit found through -U, or named by an `in` clause: that path text,
  made absolute against the current directory, letter case kept;
* {$I dir\name}: the including file's directory, then the directive's
  directory text;
* in every case the last component, the file name, is the name on disk.

Junctions are not resolved. The game modules record the developers' paths,
for example D:\\AoWDev\\AoWE\\inc\\Unit.PAS. ORIGINAL in modules.py names, for
each source directory, the path text its module was compiled from. A build
that compiles a project in one of those directories takes the lock, points
a junction at that path to the directory of the tree being built, starts
dcc32 there and removes the junction afterwards.

These paths are bytes of the shipped files, so they cannot be configured: a
build needs a drive D:, on which it may create D:\\AoWDev and D:\\GEngine.
require_roots checks that before anything is compiled. The workspace is the one
place that a user chooses (config.WORK).

D:\\AoWDev and D:\\GEngine are single places on the machine, so builds from
different worktrees take turns. The lock has two parts, because two checkouts
may use different workspaces. The file LOCK, opened with no sharing, guards the
workspace beside it. The kernel object ROOTS_LOCK guards the two roots: it
exists as long as one process has a handle to it, and only the process that
created it holds the lock. Windows closes both handles when the holder exits,
so a crashed build does not leave a stale lock.

A compiler started under the lock reads and writes through the junctions, so
it must not outlive the lock, or it would read another tree's files once the
next holder repoints them. Holder.run starts each process suspended, puts it in a
job object that kills its processes when its last handle closes
(JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE; only the holder has a handle), gives it a
duplicate of each lock handle and only then lets it run. If the holder dies,
Windows closes the job handle and kills the process; the lock stays held
until the last handles, the child's included, are closed, so the next holder
cannot start before the child is gone. When the lock is left normally, by an
exception or by Ctrl-C, the job's processes are killed and waited for before
the junctions go and the lock is released. A process is assigned to the job
per child rather than the holder itself, so the holder's other children
(checkers, git, game runs) and the holder's own lifetime are not tied to a
lock. Nested jobs (Windows 8 and later) let this work when the holder already
runs in a job; if the assignment fails anyway, the child is killed before it
runs and Holder.run raises. A holder that dies after creating a process and
before assigning it leaves that process suspended: it never runs and does not
hold the lock.
"""
import contextlib
import ctypes
import os
import shutil
import stat
import subprocess
import sys
import time
from ctypes import wintypes
from pathlib import Path

import config
import modules
from owned import is_reparse as _is_reparse, overlaps as _overlaps, plain_tree as _plain_tree

LOCK = config.WORK / 'original-paths.lock'
ROOTS_LOCK = 'Global\\aow-original-paths'
# Directories this module owns. Staging deletes their junctions and empty
# directories, and refuses to touch them if anything else is inside.
ROOTS = [Path(r'D:\AoWDev'), Path(r'D:\GEngine')]
# The one compiler workspace, next to the lock. buildgame.py copies its source
# snapshot here under the lock and compiles into its `out`, so dcc32 sees the
# same cwd, -U, -O, -E and -N text whatever the build directory is.
WORKSPACE = LOCK.parent / 'original-paths-workspace'
# The only entries the workspace may hold. Anything else stops the build
# before a file is written or removed.
WORKSPACE_ENTRIES = ('src', 'out')
WAIT = 0.5


_kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)
_HANDLE = wintypes.HANDLE
_INVALID = _HANDLE(-1).value


class _BasicLimits(ctypes.Structure):
    _fields_ = [('PerProcessUserTimeLimit', ctypes.c_int64), ('PerJobUserTimeLimit', ctypes.c_int64),
                ('LimitFlags', wintypes.DWORD), ('MinimumWorkingSetSize', ctypes.c_size_t),
                ('MaximumWorkingSetSize', ctypes.c_size_t), ('ActiveProcessLimit', wintypes.DWORD),
                ('Affinity', ctypes.c_size_t), ('PriorityClass', wintypes.DWORD),
                ('SchedulingClass', wintypes.DWORD)]


class _ExtendedLimits(ctypes.Structure):
    _fields_ = [('BasicLimitInformation', _BasicLimits), ('IoInfo', ctypes.c_uint64 * 6),
                ('ProcessMemoryLimit', ctypes.c_size_t), ('JobMemoryLimit', ctypes.c_size_t),
                ('PeakProcessMemoryUsed', ctypes.c_size_t), ('PeakJobMemoryUsed', ctypes.c_size_t)]


class _Accounting(ctypes.Structure):
    _fields_ = [('TotalUserTime', ctypes.c_int64), ('TotalKernelTime', ctypes.c_int64),
                ('ThisPeriodTotalUserTime', ctypes.c_int64), ('ThisPeriodTotalKernelTime', ctypes.c_int64),
                ('TotalPageFaultCount', wintypes.DWORD), ('TotalProcesses', wintypes.DWORD),
                ('ActiveProcesses', wintypes.DWORD), ('TotalTerminatedProcesses', wintypes.DWORD)]


class _ThreadEntry(ctypes.Structure):
    _fields_ = [('dwSize', wintypes.DWORD), ('cntUsage', wintypes.DWORD), ('th32ThreadID', wintypes.DWORD),
                ('th32OwnerProcessID', wintypes.DWORD), ('tpBasePri', wintypes.LONG),
                ('tpDeltaPri', wintypes.LONG), ('dwFlags', wintypes.DWORD)]


for _name, _restype, _argtypes in [
        ('CreateFileW', _HANDLE, [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p,
                                  wintypes.DWORD, wintypes.DWORD, _HANDLE]),
        ('CloseHandle', wintypes.BOOL, [_HANDLE]),
        ('CreateMutexW', _HANDLE, [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]),
        ('CreateJobObjectW', _HANDLE, [ctypes.c_void_p, wintypes.LPCWSTR]),
        ('SetInformationJobObject', wintypes.BOOL, [_HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]),
        ('QueryInformationJobObject', wintypes.BOOL, [_HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD,
                                                      ctypes.c_void_p]),
        ('AssignProcessToJobObject', wintypes.BOOL, [_HANDLE, _HANDLE]),
        ('TerminateJobObject', wintypes.BOOL, [_HANDLE, wintypes.UINT]),
        ('TerminateProcess', wintypes.BOOL, [_HANDLE, wintypes.UINT]),
        ('GetCurrentProcess', _HANDLE, []),
        ('DuplicateHandle', wintypes.BOOL, [_HANDLE, _HANDLE, _HANDLE, ctypes.POINTER(_HANDLE), wintypes.DWORD,
                                            wintypes.BOOL, wintypes.DWORD]),
        ('CreateToolhelp32Snapshot', _HANDLE, [wintypes.DWORD, wintypes.DWORD]),
        ('Thread32First', wintypes.BOOL, [_HANDLE, ctypes.POINTER(_ThreadEntry)]),
        ('Thread32Next', wintypes.BOOL, [_HANDLE, ctypes.POINTER(_ThreadEntry)]),
        ('OpenThread', _HANDLE, [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]),
        ('ResumeThread', wintypes.DWORD, [_HANDLE])]:
    getattr(_kernel32, _name).restype = _restype
    getattr(_kernel32, _name).argtypes = _argtypes

GENERIC_READ, GENERIC_WRITE = 0x80000000, 0x40000000
OPEN_ALWAYS = 4
ERROR_ACCESS_DENIED, ERROR_SHARING_VIOLATION, ERROR_ALREADY_EXISTS = 5, 32, 183
JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE = 0x2000
JOB_EXTENDED_LIMITS, JOB_ACCOUNTING = 9, 1
CREATE_SUSPENDED = 0x4
DUPLICATE_SAME_ACCESS = 0x2
TH32CS_SNAPTHREAD = 0x4
THREAD_SUSPEND_RESUME = 0x2
# How long the holder waits for killed processes to be gone before it gives up.
DRAIN = 30.0


def _check(result, what):
    if not result:
        raise ctypes.WinError(ctypes.get_last_error(), what)
    return result


def _resume(pid):
    """Resume the one thread of a process created suspended."""
    snapshot = _kernel32.CreateToolhelp32Snapshot(TH32CS_SNAPTHREAD, 0)
    if snapshot == _INVALID:
        raise ctypes.WinError(ctypes.get_last_error(), 'CreateToolhelp32Snapshot')
    try:
        entry = _ThreadEntry()
        entry.dwSize = ctypes.sizeof(entry)
        threads = []
        more = _kernel32.Thread32First(snapshot, ctypes.byref(entry))
        while more:
            if entry.th32OwnerProcessID == pid:
                threads.append(entry.th32ThreadID)
            more = _kernel32.Thread32Next(snapshot, ctypes.byref(entry))
    finally:
        _kernel32.CloseHandle(snapshot)
    if len(threads) != 1:
        raise RuntimeError('process %d has %d threads, expected its one suspended thread' % (pid, len(threads)))
    thread = _check(_kernel32.OpenThread(THREAD_SUSPEND_RESUME, False, threads[0]), 'OpenThread')
    try:
        if _kernel32.ResumeThread(thread) == 0xFFFFFFFF:
            raise ctypes.WinError(ctypes.get_last_error(), 'ResumeThread')
    finally:
        _kernel32.CloseHandle(thread)


class Holder:
    """The held lock: its handles and the job of the processes run under it."""

    def __init__(self, *handles):
        self.handles = handles
        self.job = _check(_kernel32.CreateJobObjectW(None, None), 'CreateJobObjectW')
        limits = _ExtendedLimits()
        limits.BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        if not _kernel32.SetInformationJobObject(self.job, JOB_EXTENDED_LIMITS, ctypes.byref(limits),
                                                 ctypes.sizeof(limits)):
            error = ctypes.get_last_error()
            _kernel32.CloseHandle(self.job)
            raise ctypes.WinError(error, 'SetInformationJobObject')

    def share(self, process):
        """Give a suspended process of the job duplicates of the lock handles, so that the lock outlasts it."""
        for handle in self.handles:
            duplicate = _HANDLE()
            _check(_kernel32.DuplicateHandle(_kernel32.GetCurrentProcess(), handle, process,
                                             ctypes.byref(duplicate), 0, False, DUPLICATE_SAME_ACCESS),
                   'DuplicateHandle')

    def run(self, command, cwd):
        """Run command in cwd as a process of the job; (returncode, stdout and stderr bytes).

        The process is created suspended, assigned to the job and given a
        duplicate of each lock handle before its first instruction runs.
        """
        proc = None
        try:
            proc = subprocess.Popen([str(part) for part in command], cwd=cwd, stdin=subprocess.DEVNULL,
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                    creationflags=CREATE_SUSPENDED)
            process = int(proc._handle)
            if not _kernel32.AssignProcessToJobObject(self.job, process):
                raise ctypes.WinError(ctypes.get_last_error(), 'AssignProcessToJobObject (pid %d)' % proc.pid)
            self.share(process)
            _resume(proc.pid)
            while True:
                # Short waits, so that Ctrl-C is seen while the process runs.
                try:
                    output, _ = proc.communicate(timeout=0.25)
                    break
                except subprocess.TimeoutExpired:
                    pass
        except BaseException:
            # Also a process not yet in the job (an error or Ctrl-C right after Popen).
            if proc is not None:
                _kernel32.TerminateProcess(int(proc._handle), 1)
            self.stop()
            if proc is not None:
                proc.wait()
            raise
        finally:
            if proc is not None and proc.stdout:
                proc.stdout.close()
        return proc.returncode, output

    def active(self):
        info = _Accounting()
        _check(_kernel32.QueryInformationJobObject(self.job, JOB_ACCOUNTING, ctypes.byref(info),
                                                   ctypes.sizeof(info), None), 'QueryInformationJobObject')
        return info.ActiveProcesses

    def stop(self):
        """Kill every process of the job and wait until none is left."""
        _kernel32.TerminateJobObject(self.job, 1)
        deadline = time.monotonic() + DRAIN
        while self.active():
            if time.monotonic() > deadline:
                raise RuntimeError('processes of the original-paths job still run after %gs' % DRAIN)
            time.sleep(0.05)

    def close(self):
        """Kill the job's processes, then close the job and last the lock, whatever interrupts."""
        try:
            self.stop()
        finally:
            try:
                _kernel32.CloseHandle(self.job)
            finally:
                for handle in self.handles:
                    _kernel32.CloseHandle(handle)


def _try_workspace():
    """The handle of the workspace's lock file, or None while another process has it."""
    handle = _kernel32.CreateFileW(str(LOCK), GENERIC_READ | GENERIC_WRITE, 0, None, OPEN_ALWAYS, 0, None)
    if handle != _INVALID:
        return handle
    error = ctypes.get_last_error()
    if error != ERROR_SHARING_VIOLATION:
        raise ctypes.WinError(error, str(LOCK))
    return None


def _try_roots():
    """The handle of the roots' kernel object, or None while another process has it.

    The mutex is never waited for: that it exists is the lock. A process that finds it gives its handle back.
    """
    ctypes.set_last_error(0)
    handle = _kernel32.CreateMutexW(None, False, ROOTS_LOCK)
    error = ctypes.get_last_error()
    if handle and error != ERROR_ALREADY_EXISTS:
        return handle
    if handle:
        _kernel32.CloseHandle(handle)
    elif error != ERROR_ACCESS_DENIED:      # access is denied when another user's build has it
        raise ctypes.WinError(error, ROOTS_LOCK)
    return None


def _wait_for(attempt, what, report):
    handle = attempt()
    if handle is None:
        report('waiting for ' + what())
    while handle is None:
        time.sleep(WAIT)
        handle = attempt()
    return handle


@contextlib.contextmanager
def lock(report=print):
    """Hold the original-paths lock for the duration of the block; yields a Holder.

    Every process takes the workspace first and the roots second, so two of them never wait for each other.
    """
    LOCK.parent.mkdir(parents=True, exist_ok=True)
    owner = LOCK.with_suffix('.owner')

    def workspace_holder():
        try:
            return '%s (held by %s)' % (LOCK, owner.read_text(encoding='utf-8').strip())
        except OSError:
            return '%s (held by unknown)' % LOCK
    handles = []
    try:
        handles.append(_wait_for(_try_workspace, workspace_holder, report))
        handles.append(_wait_for(_try_roots, lambda: 'a build in another workspace, which uses ' + _roots_text(), report))
        holder = Holder(*handles)
    except BaseException:
        for handle in handles:
            _kernel32.CloseHandle(handle)
        raise
    try:
        owner.write_text('pid %d, %s, since %s\n' % (os.getpid(), os.getcwd(),
                                                     time.strftime('%Y-%m-%d %H:%M:%S')),
                         encoding='utf-8')
        yield holder
    finally:
        holder.close()


def run(command, cwd):
    """Run command outside the lock; (returncode, stdout and stderr bytes)."""
    proc = subprocess.run([str(part) for part in command], cwd=cwd, stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    return proc.returncode, proc.stdout


def _is_junction(path):
    return os.path.isjunction(path) or os.path.islink(path)


def _clear(path):
    """Remove the junctions and empty directories under path, never a file.

    The junction targets are trees being built; os.rmdir on a junction
    removes the link only.
    """
    if not os.path.lexists(path):
        return
    if _is_junction(path):
        os.rmdir(path)
        return
    if not path.is_dir():
        raise RuntimeError('%s is not a staging directory: %s is a file' % (ROOTS, path))
    for child in path.iterdir():
        _clear(child)
    os.rmdir(path)


def _junction(link, target):
    # In process: no process is started under the lock except through Holder.run.
    import _winapi
    link.parent.mkdir(parents=True, exist_ok=True)
    try:
        _winapi.CreateJunction(str(target), str(link))
    except OSError as error:
        raise RuntimeError('cannot create the junction %s (%s); drive %s must have the NTFS file system' % (
            link, error, link.drive)) from error


def _roots_text():
    return ' and '.join(map(str, ROOTS))


def _check_staging(path):
    """Raise when path is or holds anything but directories and junctions. Nothing is changed.

    It runs outside the lock, so another build may remove what it looks at. What is gone is no obstacle.
    """
    try:
        info = os.lstat(path)
        children = [] if _is_reparse(path) or not stat.S_ISDIR(info.st_mode) else list(path.iterdir())
    except OSError:
        return
    if not stat.S_ISDIR(info.st_mode) and not info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise RuntimeError('a build creates and removes the directories %s, but there is a file: %s' % (
            _roots_text(), path))
    for child in children:
        _check_staging(child)


def require_roots():
    """Raise when this machine cannot give the sources the paths that the shipped files record. Nothing is changed."""
    for root in ROOTS:
        if not Path(root.anchor).is_dir():
            raise RuntimeError(
                'drive %s is missing or not ready. The shipped files contain source paths below %s, so a build must '
                'create these directories. Give the letter to a directory of an NTFS drive, for example: subst %s %s' % (
                    root.drive, _roots_text(), root.drive, r'C:\aow-drive'))
        _check_staging(root)


def original(source_dir):
    """The ORIGINAL entry for a directory relative to src/delphi3, or None."""
    key = Path(source_dir).as_posix().strip('/')
    key = '' if key == '.' else key
    return modules.ORIGINAL.get(key)


@contextlib.contextmanager
def staged(source_root, directory, report=print, holder=None):
    """Compile in `directory` (under source_root) from its original path.

    Yields (cwd, translate, run). cwd is the path text to start dcc32 in.
    translate(path, text) gives the text to pass to dcc32 for a path under
    the tree that the caller would pass as `text` (relative to directory):
    a directory with an original path text gets that text, any other path
    becomes absolute, because a relative one would resolve against the
    original path rather than the tree. run(command, cwd) starts a process
    and returns (returncode, output bytes); every process of the block must
    be started with it, so that none outlives the lock (see the module
    comment). A directory without an ORIGINAL entry compiles as before: its
    own cwd and the caller's texts. Without `holder` it takes no lock.

    `holder` is a lock the caller already holds (workspace()). The block
    then runs every process with holder.run, also for a directory without
    an ORIGINAL entry, and does not take the lock a second time.
    """
    source_root = Path(source_root).resolve()
    directory = Path(directory).resolve()
    entry = original(directory.relative_to(source_root))
    if entry is None:
        yield str(directory), lambda path, text: text, holder.run if holder is not None else run
        return
    texts = {directory: entry['path']}
    for sub, text in entry.get('search', {}).items():
        texts[(directory / sub).resolve()] = text

    def translate(path, text=None):
        path = Path(path).resolve()
        return texts.get(path, str(path))

    held = contextlib.nullcontext(holder) if holder is not None else lock(report)
    with held as holder:
        for root in ROOTS:
            _clear(root)
        link = Path(entry['path'])
        try:
            _junction(link, directory)
            yield entry['path'], translate, holder.run
        finally:
            # No process of the block may see the junctions go or outlive them. stop()
            # has killed them even if a second Ctrl-C interrupts its wait, and the
            # lock (whose handle they share) is still held, so the junctions go anyway.
            try:
                holder.stop()
            finally:
                for root in ROOTS:
                    _clear(root)


def protected():
    """The paths this module owns: the workspace, the lock and the junction roots."""
    return [('the compiler workspace', WORKSPACE), ('the lock', LOCK)] + [('a junction root', root) for root in ROOTS]


def refuse_overlap(*paths):
    """Raise before anything is written when a path is, contains or lies
    inside the workspace, the lock or a junction root. Another build may
    hold them; a caller that writes there first (its output directory, a
    snapshot, a summary or an error report) can erase that build."""
    for path in paths:
        for what, owned in protected():
            if _overlaps(path, owned):
                raise RuntimeError('%s overlaps %s %s' % (path, what, owned))


def _remove_workspace():
    """Delete the workspace, which only this module writes.

    It must be a plain directory that holds only WORKSPACE_ENTRIES and no
    reparse point, so the removal cannot follow a link into a tree that is
    not ours. Anything else stops the build with the workspace untouched.
    """
    if not os.path.lexists(WORKSPACE):
        return
    if _is_reparse(WORKSPACE) or not WORKSPACE.is_dir():
        raise RuntimeError('%s is not a workspace directory' % WORKSPACE)
    unexpected = sorted(child.name for child in WORKSPACE.iterdir() if child.name not in WORKSPACE_ENTRIES)
    if unexpected:
        raise RuntimeError('%s holds unexpected entries: %s' % (WORKSPACE, ', '.join(unexpected)))
    _plain_tree(WORKSPACE)
    shutil.rmtree(WORKSPACE)


@contextlib.contextmanager
def workspace(source_root, avoid=(), report=print):
    """Hold the lock with a fresh copy of source_root in the fixed workspace.

    Yields (holder, stage, output): the held lock (pass it to staged()), the
    copy of source_root, WORKSPACE/src/delphi3, and the empty directory
    WORKSPACE/out for -E and -N. The paths are the same for every caller, so
    nothing a compiler sees depends on where the caller keeps its tree. The
    caller copies what it needs from output before the block ends. Leaving
    the block, also by an error or Ctrl-C, kills the processes the holder
    started and then deletes the workspace. Neither source_root nor a path in
    `avoid` may overlap the workspace: they are checked before any write.
    """
    source_root = Path(source_root).resolve()
    refuse_overlap(source_root, *avoid)
    _plain_tree(source_root)
    with lock(report) as holder:
        try:
            _remove_workspace()
            stage = WORKSPACE / 'src' / 'delphi3'
            shutil.copytree(source_root, stage)
            output = WORKSPACE / 'out'
            output.mkdir()
            yield holder, stage, output
        finally:
            try:
                holder.stop()
            finally:
                _remove_workspace()


if __name__ == '__main__':
    # python tools/original_paths.py: show the lock holder and the staging roots.
    owner = LOCK.with_suffix('.owner')
    print('lock', LOCK, 'last holder:', owner.read_text().strip() if owner.exists() else 'none')
    for root in ROOTS:
        print(root, 'present' if os.path.lexists(root) else 'absent')
    sys.exit(0)
