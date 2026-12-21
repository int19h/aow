"""Shared registry guard for tools that run the game."""
import contextlib
import copy
import ctypes
import dataclasses
from ctypes import wintypes as w
import hashlib
import json
import math
import os
from pathlib import Path, PureWindowsPath
import stat
import struct
import threading
import time
import uuid
import winreg

GAME_KEY = r'Software\Triumph Studios\Age of Wonders'
VIEW = winreg.KEY_WOW64_32KEY
MUTEX_NAME = r'Global\AgeOfWondersRegistryGuard'
RUN_MUTEX_NAME = r'Global\AgeOfWondersRegistryGuardRun'
TEST_KEY_PREFIX = r'Software\AgeOfWondersRegistryGuardTest'
TEST_MUTEX_PREFIX = r'Local\AgeOfWondersRegistryGuardTest-'
TEST_JOB_PREFIX = r'Global\AgeOfWondersRegistryGuardJobTest'
JOB_EMPTY_WAIT_SECONDS = 15
LOCAL_SKIPPED = object()
WORKTREE = Path(__file__).resolve().parents[1]
_TEXT_KINDS = (winreg.REG_SZ, winreg.REG_EXPAND_SZ)
_INT_KINDS = (winreg.REG_DWORD, winreg.REG_QWORD)
_registry_lease = None
_run_job = None
_run_job_name = None
_run_job_serial = 0
_run_pending_path = None
_run_publication = None
_run_output_roots = ()
_run_key = None
_run_mutex_name_held = None
_session_held = False
_session_owner = None
_session_state_lock = threading.Lock()
_FAULT = None
_FAULT_FIRED = []
_NO_NATIVE = object()


@dataclasses.dataclass(frozen=True)
class SessionOutcome:
    events: tuple = ()
    game: str = 'skipped'
    local: str = 'skipped'
    game_capture: str = 'skipped'
    local_capture: str = 'skipped'
    game_attempt: bool = False
    local_attempt: bool = False
    overall: bool = False
    error: BaseException = None

    @classmethod
    def from_events(cls, events, overall=False):
        events = tuple(events)
        errors = [event[1] for event in events if event[0] == 'error']
        if errors:
            for error in errors[1:]:
                errors[0].add_note('additional failure: ' + str(error))
            overall = False

        def state(target):
            if (target, 'verified') in events:
                return 'verified'
            if (target, 'attempted') in events:
                return 'failed'
            return 'skipped'

        return cls(events=events, game=state('game'), local=state('local'),
                   game_capture='captured' if ('game', 'captured') in events else 'skipped',
                   local_capture='captured' if ('local', 'captured') in events else 'skipped',
                   game_attempt=('game', 'attempted') in events,
                   local_attempt=('local', 'attempted') in events,
                   overall=overall, error=errors[0] if errors else None)

    def __bool__(self):
        return self.overall


def _call(label, operation, *args, failure=_NO_NATIVE):
    if _FAULT is not None and _FAULT[0] == label and label not in _FAULT_FIRED:
        _FAULT_FIRED.append(label)
        if _FAULT[1] == 'exception':
            raise RuntimeError('injected failure at ' + label)
        if failure is not _NO_NATIVE:
            return failure
    return operation(*args)


def registry_pending_path():
    raw = os.environ.get('AOW_REGISTRY_PENDING')
    if raw is None:
        raise RuntimeError('AOW_REGISTRY_PENDING is not set. Set it to an absolute path '
                           'for the shared registry pending file.')
    if raw.strip() == '':
        raise RuntimeError('AOW_REGISTRY_PENDING is empty. Set it to an absolute path '
                           'for the shared registry pending file.')
    if raw != raw.strip():
        raise RuntimeError('AOW_REGISTRY_PENDING has leading or trailing whitespace: "%s". '
                           'Set it without surrounding whitespace.' % raw)
    if raw.endswith(('/', '\\')):
        raise RuntimeError('AOW_REGISTRY_PENDING ends with a path separator: "%s". '
                           'Set it to the pending file itself.' % raw)
    windows = PureWindowsPath(raw)
    if not windows.is_absolute() or not windows.drive or len(windows.parts) < 2:
        raise RuntimeError('AOW_REGISTRY_PENDING is not a fully qualified absolute path: '
                           '"%s". Use a rooted drive path or a UNC share.' % raw)
    path = Path(os.path.normpath(raw))
    if path.is_dir():
        raise RuntimeError('AOW_REGISTRY_PENDING names a directory: "%s". '
                           'Set it to the pending file itself.' % raw)
    return path


def _reject_ambiguous_spelling(path):
    reserved = {'CON', 'PRN', 'AUX', 'NUL', 'CONIN$', 'CONOUT$',
                *(f'COM{i}' for i in range(1, 10)), *(f'LPT{i}' for i in range(1, 10)),
                'COM¹', 'COM²', 'COM³', 'LPT¹', 'LPT²', 'LPT³'}
    text = str(path)
    if text.startswith('\\\\?\\UNC\\'):
        text = '\\' + text[7:]
    elif text.startswith('\\\\?\\'):
        text = text[4:]
    for component in PureWindowsPath(text).parts:
        if component.endswith(('.', ' ')) or component != component.strip():
            raise RuntimeError('ambiguous Windows path component: ' + str(path))
        drive_root = (len(component) in (2, 3) and component[0].isalpha()
                      and component[1] == ':' and (len(component) == 2 or component[2] in '\\/'))
        if ':' in component and not drive_root:
            raise RuntimeError('alternate stream path is not a pending destination: ' + str(path))
        if component.split('.')[0].rstrip(' .').upper() in reserved:
            raise RuntimeError('reserved Windows device path: ' + str(path))
        if '~' in component and component.rsplit('~', 1)[-1].isdigit():
            raise RuntimeError('unresolvable short Windows path: ' + str(path))


def _canonical_directory(path):
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.CreateFileW.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD, ctypes.c_void_p,
                                  w.DWORD, w.DWORD, w.HANDLE]
    kernel.CreateFileW.restype = w.HANDLE
    kernel.GetFinalPathNameByHandleW.argtypes = [w.HANDLE, w.LPWSTR, w.DWORD, w.DWORD]
    handle = _call('directory.open', lambda: kernel.CreateFileW(
        str(path), 0x80000000, 1 | 2 | 4, None, 3, 0x02000000, None), failure=None)
    if handle == w.HANDLE(-1).value:
        raise RuntimeError('cannot inspect directory %s: %s'
                           % (path, ctypes.WinError(ctypes.get_last_error())))
    try:
        buffer = ctypes.create_unicode_buffer(32768)
        if not _call('directory.final_path', lambda: kernel.GetFinalPathNameByHandleW(
                handle, buffer, len(buffer), 0), failure=0):
            raise RuntimeError('cannot canonicalize directory %s: %s'
                               % (path, ctypes.WinError(ctypes.get_last_error())))
        final_path = Path(_norm_path(buffer.value))
        if final_path != Path(_norm_path(path)):
            raise RuntimeError('directory handle names a different path: %s != %s'
                               % (final_path, Path(_norm_path(path))))
        return final_path
    finally:
        _mutex_close(handle, 'directory')


def _norm_path(path):
    resolved = os.path.normpath(os.path.abspath(str(path)))
    if resolved.startswith('\\\\?\\UNC\\'):
        resolved = '\\' + resolved[7:]
    elif resolved.startswith('\\\\?\\'):
        resolved = resolved[4:]
    return os.path.normcase(resolved)


def _same_path(left, right):
    return _norm_path(left) == _norm_path(right)


def _pending_advice(record, path, run_mutex):
    key = record.get('key') or GAME_KEY
    return ('The run mutex %s shows whether a native run is in progress. When no run holds '
            'that mutex, the next native run restores HKCU\\%s automatically. To restore by '
            'hand, load %s and call regguard.registry_restore(record[\'key\'], '
            'regguard._decode_snapshot(record[\'snapshot\'])), then delete %s. Deleting %s '
            'by hand is safe only when HKCU\\%s already holds the wanted values.'
            % (run_mutex, key, path, path, path, key))


def _invalid_pending_advice(key, path, run_mutex):
    return ('The run mutex %s shows whether a native run is in progress. The pending file and '
            'HKCU\\%s were left untouched. Repair the record at %s or restore the key by hand '
            'before deleting that file.' % (run_mutex, key, path))


def _mutex_acquire(name, timeout_ms, phase='mutex'):
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.CreateMutexW.argtypes = [ctypes.c_void_p, w.BOOL, w.LPCWSTR]
    kernel.CreateMutexW.restype = w.HANDLE
    kernel.WaitForSingleObject.argtypes = [w.HANDLE, w.DWORD]
    kernel.WaitForSingleObject.restype = w.DWORD
    kernel.CloseHandle.argtypes = [w.HANDLE]
    handle = _call(phase + '.create', lambda: kernel.CreateMutexW(None, False, name), failure=None)
    if not handle:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        result = _call(phase + '.wait', lambda: kernel.WaitForSingleObject(handle, timeout_ms), failure=0x102)
        if result not in (0, 0x80, 0x102):
            raise ctypes.WinError(ctypes.get_last_error())
        return handle, result
    except BaseException:
        _mutex_close(handle, phase)
        raise


def _mutex_close(handle, phase='handle'):
    if not handle:
        return
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.CloseHandle.argtypes = [w.HANDLE]
    if not _call(phase + '.close', lambda: kernel.CloseHandle(handle), failure=0):
        raise ctypes.WinError(ctypes.get_last_error())


def _mutex_release(handle, phase='mutex'):
    if not handle:
        return
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.ReleaseMutex.argtypes = [w.HANDLE]
    kernel.ReleaseMutex.restype = w.BOOL
    error = None
    try:
        result = _call(phase + '.release', lambda: kernel.ReleaseMutex(handle), failure=0)
        if not result:
            error = ctypes.WinError(ctypes.get_last_error())
    except BaseException as exc:
        error = exc
    try:
        _mutex_close(handle, phase)
    finally:
        if error is not None:
            raise error


@contextlib.contextmanager
def _registry_mutex(name, key, pending_path, run_mutex, phase='entry'):
    handle, result = _mutex_acquire(name, 60_000, phase + '.guard')
    if result == 0x102:
        _mutex_close(handle)
        raise RuntimeError('timed out waiting for the native registry lock %s for HKCU\\%s. %s'
                           % (name, key, _pending_advice({'key': key}, pending_path, run_mutex)))
    try:
        yield
    finally:
        _mutex_release(handle, phase + '.guard')


def registry_snapshot(path):
    try:
        with _call('registry.open', winreg.OpenKey, winreg.HKEY_CURRENT_USER, path, 0,
                   winreg.KEY_READ | VIEW) as key:
            values = []
            for index in range(_call('registry.info', winreg.QueryInfoKey, key)[1]):
                name, value, kind = _call('registry.enum', winreg.EnumValue, key, index)
                kind &= 0xffffffff
                if value is None and kind == winreg.REG_MULTI_SZ:
                    value = []
                elif value is None and kind not in _TEXT_KINDS + _INT_KINDS:
                    value = b''
                values.append((name, value, kind))
            children = {}
            for index in range(_call('registry.info', winreg.QueryInfoKey, key)[0]):
                name = _call('registry.enum_key', winreg.EnumKey, key, index)
                children[name] = registry_snapshot(path + '\\' + name)
            return {'values': values, 'children': children}
    except FileNotFoundError:
        return None


def _flush_registry(path):
    remaining = path
    while True:
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, remaining, 0,
                                winreg.KEY_READ | VIEW) as handle:
                _call('registry.flush', winreg.FlushKey, handle)
            return
        except FileNotFoundError:
            parent, separator, _name = remaining.rpartition('\\')
            if not separator:
                raise
            remaining = parent


def _canonical_node(node):
    if node is None:
        return None
    return {'values': sorted(([name, value, kind] for name, value, kind in node['values']),
                             key=lambda row: row[0]),
            'children': {name: _canonical_node(child)
                         for name, child in node['children'].items()}}


def _canonical_document(document):
    return {name: _canonical_node(node) for name, node in document.items()}


def registry_restore(path, saved):
    current = registry_snapshot(path)
    if _canonical_node(current) == _canonical_node(saved):
        return
    for name in (current or {}).get('children', {}):
        if saved is None or name not in saved['children']:
            registry_restore(path + '\\' + name, None)
    if saved is None:
        if current is not None:
            _call('registry.delete_key', winreg.DeleteKeyEx, winreg.HKEY_CURRENT_USER, path, VIEW,
                  failure=None)
        return
    with _call('registry.create', winreg.CreateKeyEx, winreg.HKEY_CURRENT_USER, path, 0,
               winreg.KEY_WRITE | VIEW) as key:
        wanted = {name for name, value, kind in saved['values']}
        for name, value, kind in (current or {}).get('values', []):
            if name not in wanted:
                _call('registry.delete_value', winreg.DeleteValue, key, name)
        for name, value, kind in saved['values']:
            _call('registry.set', winreg.SetValueEx, key, name, 0, kind, value)
    for name, child in saved['children'].items():
        registry_restore(path + '\\' + name, child)


def _process_query_native(pid):
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]
    kernel.OpenProcess.restype = w.HANDLE
    kernel.GetProcessTimes.argtypes = [w.HANDLE, ctypes.POINTER(w.FILETIME),
        ctypes.POINTER(w.FILETIME), ctypes.POINTER(w.FILETIME), ctypes.POINTER(w.FILETIME)]
    kernel.GetProcessTimes.restype = w.BOOL
    kernel.GetExitCodeProcess.argtypes = [w.HANDLE, ctypes.POINTER(w.DWORD)]
    kernel.GetExitCodeProcess.restype = w.BOOL
    kernel.CloseHandle.argtypes = [w.HANDLE]
    handle = kernel.OpenProcess(0x1000, False, pid)
    if not handle:
        error = ctypes.get_last_error()
        return (0 if error == 87 else None), None, error
    try:
        created, exited = w.FILETIME(), w.FILETIME()
        kernel_time, user_time, code = w.FILETIME(), w.FILETIME(), w.DWORD()
        if not kernel.GetProcessTimes(handle, ctypes.byref(created), ctypes.byref(exited),
                                      ctypes.byref(kernel_time), ctypes.byref(user_time)):
            return None, None, ctypes.get_last_error()
        if not kernel.GetExitCodeProcess(handle, ctypes.byref(code)):
            return None, None, ctypes.get_last_error()
        return (created.dwHighDateTime << 32) | created.dwLowDateTime, code.value, 0
    finally:
        kernel.CloseHandle(handle)


def _process_query(pid):
    return _call('process.query', _process_query_native, pid, failure=(None, None, 5))


def _process_start_filetime(pid):
    stamp, _exit_code, error = _process_query(pid)
    return stamp, error


def _live_processes(record):
    live = []
    for entry in [record] + list(record.get('children') or []):
        pid = int(entry['pid'])
        stamp, exit_code, error = _process_query(pid)
        if stamp is None:
            if error == 5:
                live.append(pid)
            continue
        if exit_code != 259:
            continue
        expected = entry.get('process_started')
        if expected is None or stamp == int(expected):
            live.append(pid)
    return live


def _terminate_process_native(pid, expected_started):
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]
    kernel.OpenProcess.restype = w.HANDLE
    kernel.GetProcessTimes.argtypes = [w.HANDLE, ctypes.POINTER(w.FILETIME),
        ctypes.POINTER(w.FILETIME), ctypes.POINTER(w.FILETIME), ctypes.POINTER(w.FILETIME)]
    kernel.GetProcessTimes.restype = w.BOOL
    kernel.TerminateProcess.argtypes = [w.HANDLE, w.UINT]
    kernel.TerminateProcess.restype = w.BOOL
    kernel.WaitForSingleObject.argtypes = [w.HANDLE, w.DWORD]
    kernel.WaitForSingleObject.restype = w.DWORD
    kernel.GetExitCodeProcess.argtypes = [w.HANDLE, ctypes.POINTER(w.DWORD)]
    kernel.GetExitCodeProcess.restype = w.BOOL
    kernel.CloseHandle.argtypes = [w.HANDLE]
    handle = kernel.OpenProcess(0x1 | 0x1000 | 0x100000, False, pid)
    if not handle:
        return ctypes.get_last_error() == 87
    try:
        created, exited = w.FILETIME(), w.FILETIME()
        kernel_time, user_time, code = w.FILETIME(), w.FILETIME(), w.DWORD()
        if not kernel.GetProcessTimes(handle, ctypes.byref(created), ctypes.byref(exited),
                                      ctypes.byref(kernel_time), ctypes.byref(user_time)):
            return False
        stamp = (created.dwHighDateTime << 32) | created.dwLowDateTime
        if not kernel.GetExitCodeProcess(handle, ctypes.byref(code)):
            return False
        if stamp != expected_started or code.value != 259:
            return True
        if not kernel.TerminateProcess(handle, 1):
            if not kernel.GetExitCodeProcess(handle, ctypes.byref(code)):
                return False
            return code.value != 259
        if kernel.WaitForSingleObject(handle, 5000) != 0:
            return False
        if not kernel.GetExitCodeProcess(handle, ctypes.byref(code)):
            return False
        return code.value != 259
    finally:
        kernel.CloseHandle(handle)


def _terminate_process(pid, expected_started):
    return _call('process.terminate', _terminate_process_native, pid, expected_started, failure=False)


def _path_is_under(path, root):
    path_n = _norm_path(path)
    root_n = _norm_path(root)
    return path_n == root_n or path_n.startswith(root_n.rstrip('\\/') + os.sep)


def _configured_checkout_roots():
    found = [WORKTREE]
    recovery = os.environ.get('AOW_RECOVERY_ROOT')
    if recovery and recovery.strip():
        found.append(Path(recovery))
    product = os.environ.get('AOW_PRODUCT')
    if product and product.strip():
        try:
            found.append(Path(product).resolve(strict=True))
        except OSError:
            pass
    return found


def _inside_git_checkout(folder):
    current = Path(os.path.abspath(folder))
    for candidate in (current, *current.parents):
        try:
            if (candidate / '.git').exists():
                return True
        except OSError as exc:
            raise RuntimeError('cannot establish directory ancestry for %s: %s'
                               % (folder, exc)) from exc
    return False


def _baseline_problems(value):
    if not isinstance(value, str) or value.strip() == '':
        return ['The value is missing.']
    folder = os.path.abspath(os.path.normpath(value))
    problems = []
    if (_inside_git_checkout(folder)
            or any(_path_is_under(folder, root) for root in _configured_checkout_roots())):
        problems.append('The folder is inside a git repository or worktree.')
    if 'obj' in os.path.normcase(folder).split(os.sep):
        problems.append('The folder is inside a directory named obj.')
    if not os.path.isfile(os.path.join(folder, 'AoW.exe')):
        problems.append('The folder does not contain AoW.exe.')
    return problems


def _directory_setting(key, name):
    try:
        with _call('registry.open', winreg.OpenKey, winreg.HKEY_CURRENT_USER, key + r'\General', 0,
                   winreg.KEY_READ | VIEW) as handle:
            return _call('registry.query', winreg.QueryValueEx, handle, name)
    except FileNotFoundError:
        return None, None


def assert_game_directories(key):
    fix = ('Set it to the installed Age of Wonders folder, the folder that contains AoW.exe. '
           'That folder has to be outside every git repository, worktree and directory named obj.')
    for name in ('Root Directory', 'Startup Directory'):
        value, kind = _directory_setting(key, name)
        checked = value
        if kind not in (None, winreg.REG_SZ, winreg.REG_EXPAND_SZ):
            problems = ['The value is not text.']
        else:
            if kind == winreg.REG_EXPAND_SZ and isinstance(value, str):
                checked = os.path.expandvars(value)
            problems = _baseline_problems(checked)
        if problems:
            shown = 'missing' if value is None else '"%s"' % value
            raise RuntimeError('HKCU\\%s\\General /v "%s" is %s. %s %s'
                               % (key, name, shown, ' '.join(problems), fix))


def _snapshot_node(node):
    return json.loads(json.dumps(node, default=lambda value: {'hex': value.hex()}))


def _decode_snapshot(node):
    if node is None:
        return None
    values = []
    for name, value, kind in node['values']:
        if isinstance(value, dict) and set(value) == {'hex'}:
            value = bytes.fromhex(value['hex'])
        elif value is None and kind not in _TEXT_KINDS + _INT_KINDS + (winreg.REG_MULTI_SZ,):
            value = b''
        values.append((name, value, kind))
    return {'values': values,
            'children': {name: _decode_snapshot(child)
                         for name, child in node['children'].items()}}


def _restored_equal(key, node):
    current = _canonical_node(_snapshot_node(registry_snapshot(key)))
    expected = _canonical_node(_snapshot_node(node))
    return current == expected


def require_registry_lease(key):
    if _registry_lease != (key, os.getpid()):
        raise RuntimeError('refusing to write HKCU\\%s outside a native run that has stored '
                           'its registry snapshot' % key)


def _pending_record(key, node, worktree):
    stamp, error = _process_start_filetime(os.getpid())
    if stamp is None:
        raise RuntimeError('cannot read the process start time: %s' % error)
    return {'pid': os.getpid(), 'process_started': stamp, 'worktree': str(worktree),
            'started': time.strftime('%Y-%m-%dT%H:%M:%S%z'), 'key': key,
            'snapshot': _snapshot_node(node)}


def _file_identity(path, label='file.stat'):
    info = _call(label, lambda: Path(path).stat())
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise RuntimeError('pending path is not a regular file with one link: ' + str(path))
    return info.st_dev, info.st_ino


def _verify_publication(path, publication):
    if not publication or not publication.get('published'):
        raise RuntimeError('pending publication is missing or not owned by this session')
    if _file_identity(path) != publication.get('identity'):
        raise RuntimeError('pending publication identity changed; refusing to modify it')
    content = _call('pending.bytes', lambda: Path(path).read_bytes())
    if content != publication.get('bytes'):
        raise RuntimeError('pending publication content changed; refusing to modify it')


def _move_file_write_through(source, destination, replace):
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.MoveFileExW.argtypes = [w.LPCWSTR, w.LPCWSTR, w.DWORD]
    kernel.MoveFileExW.restype = w.BOOL
    flags = 0x8 | (0x1 if replace else 0)
    if not kernel.MoveFileExW(str(source), str(destination), flags):
        raise ctypes.WinError(ctypes.get_last_error())


def _write_json_atomic(path, record, replace=True, key=None, run_mutex=None, publication=None,
                       output_roots=(), reader=None):
    if output_roots:
        _validate_output_roots(path, output_roots)
    temporary = path.with_name(path.name + '.tmp.' + uuid.uuid4().hex)
    data = (json.dumps(record, indent=2, allow_nan=False) + '\n').encode('utf-8')
    with _call('file.create', lambda: temporary.open('xb')) as handle:
        _call('file.write', lambda: handle.write(data))
        _call('file.flush', handle.flush)
        _call('file.fsync', lambda: os.fsync(handle.fileno()))
    if reader is None:
        _read_pending(temporary, key, run_mutex)
    else:
        reader(temporary)
    identity = _file_identity(temporary)
    if publication is not None and publication.get('published'):
        _verify_publication(path, publication)
    def publish():
        _move_file_write_through(temporary, path, replace)
        if publication is not None:
            publication['identity'] = identity
            publication['bytes'] = data
            publication['published'] = True

    _call('file.replace' if replace else 'file.rename', publish)


def _write_pending(path, record, key=None, run_mutex=None, publication=None, output_roots=()):
    if _call('file.exists', lambda: path.exists(), failure=False):
        raise RuntimeError('registry snapshot still exists: ' + str(path))
    _write_json_atomic(path, record, replace=False, key=key, run_mutex=run_mutex,
                       publication=publication, output_roots=output_roots)


def _value_matches_kind(value, kind):
    if kind in (winreg.REG_SZ, winreg.REG_EXPAND_SZ):
        return isinstance(value, str)
    if kind == winreg.REG_MULTI_SZ:
        return isinstance(value, list) and all(isinstance(item, str) for item in value)
    if kind == winreg.REG_DWORD:
        return type(value) is int and 0 <= value <= 4294967295
    if kind == winreg.REG_QWORD:
        return type(value) is int and 0 <= value <= 18446744073709551615
    if value is None:
        return True
    if not (isinstance(value, dict) and set(value) == {'hex'}
            and isinstance(value['hex'], str)):
        return False
    text = value['hex']
    return len(text) % 2 == 0 and all(char in '0123456789abcdefABCDEF' for char in text)


def _valid_text(value):
    if not isinstance(value, str) or '\x00' in value:
        return False
    try:
        value.encode('utf-8')
    except UnicodeEncodeError:
        return False
    return True


def _valid_json_tree(value):
    if isinstance(value, str):
        return _valid_text(value)
    if isinstance(value, float):
        return math.isfinite(value)
    if isinstance(value, list):
        return all(_valid_json_tree(item) for item in value)
    if isinstance(value, dict):
        return all(_valid_text(name) and _valid_json_tree(item)
                   for name, item in value.items())
    return True


def _valid_child_name(name):
    return _valid_text(name) and bool(name) and '\\' not in name


def _valid_node(node):
    if not isinstance(node, dict):
        return False
    if not isinstance(node.get('values'), list) or not isinstance(node.get('children'), dict):
        return False
    names = set()
    for row in node['values']:
        if not (isinstance(row, list) and len(row) == 3 and isinstance(row[0], str)
                and type(row[2]) is int and 0 <= row[2] <= 4294967295
                and _value_matches_kind(row[1], row[2])):
            return False
        name = row[0]
        if name in names:
            return False
        names.add(name)
    return all(_valid_child_name(name) and _valid_node(child)
               for name, child in node['children'].items())


def _valid_children(record):
    if 'children' not in record or record['children'] is None:
        return True
    if not isinstance(record['children'], list):
        return False
    return all(isinstance(child, dict) and type(child.get('pid')) is int
               and type(child.get('process_started')) is int
               for child in record['children'])


def _reject_json_constant(value):
    raise ValueError('invalid JSON constant ' + value)


def _read_file(path, label):
    def read():
        with Path(path).open('rb') as handle:
            info = os.fstat(handle.fileno())
            data = handle.read()
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise RuntimeError('pending path is not a regular file with one link: ' + str(path))
        return (info.st_dev, info.st_ino), data

    return _call(label + '.read', read)


def _unique_json_object(pairs):
    result = {}
    for name, value in pairs:
        if name in result:
            raise ValueError('duplicate JSON member: ' + name)
        result[name] = value
    return result


def _read_pending_owned(path, key=None, run_mutex=None):
    key = key or _run_key or GAME_KEY
    run_mutex = run_mutex or _run_mutex_name_held or RUN_MUTEX_NAME
    advice = _invalid_pending_advice(key, path, run_mutex)
    try:
        identity, data = _read_file(path, 'pending')
        record = json.loads(data.decode('utf-8-sig'), parse_constant=_reject_json_constant,
                            object_pairs_hook=_unique_json_object)
    except (OSError, UnicodeError, ValueError, RuntimeError) as exc:
        raise RuntimeError('registry snapshot is unreadable: %s (%s). %s'
                           % (path, exc, advice)) from exc
    if (not _valid_json_tree(record)
            or not isinstance(record, dict) or not isinstance(record.get('key'), str)
            or type(record.get('pid')) is not int or 'snapshot' not in record
            or not (record['snapshot'] is None or _valid_node(record['snapshot']))
            or not _valid_children(record)
            or ('process_started' in record and type(record['process_started']) is not int)
            or ('job' in record and not isinstance(record['job'], str))):
        raise RuntimeError('registry snapshot is malformed: %s. %s' % (path, advice))
    return record, identity, data


def _read_pending(path, key=None, run_mutex=None):
    return _read_pending_owned(path, key, run_mutex)[0]


def _read_local(path, key):
    identity, data = _read_file(path, 'local.pending')
    record = json.loads(data.decode('utf-8-sig'), parse_constant=_reject_json_constant,
                        object_pairs_hook=_unique_json_object)
    if (not _valid_json_tree(record) or not isinstance(record, dict)
            or record.get('key') != key or 'snapshot' not in record
            or not (record['snapshot'] is None or _valid_node(record['snapshot']))):
        raise RuntimeError('local registry snapshot is malformed: ' + str(path))
    return record['snapshot'], identity, data


def local_registry(key, snapshot=None, restore_fn=None):
    snapshot = snapshot or registry_snapshot
    restore_fn = restore_fn or registry_restore
    saved = {}

    def capture():
        saved[key] = snapshot(key)
        return dict(saved)

    def restore():
        if key not in saved:
            return LOCAL_SKIPPED
        restore_fn(key, saved[key])
        return (_canonical_node(_snapshot_node(snapshot(key)))
                == _canonical_node(_snapshot_node(saved[key])))

    return capture, restore


def _recover_local(path, key):
    if not path.exists():
        return
    snapshot, identity, data = _read_local(path, key)
    node = _decode_snapshot(snapshot)
    registry_restore(key, node)
    if not _restored_equal(key, node):
        raise RuntimeError('local registry snapshot did not restore: ' + str(path))
    if _read_file(path, 'local.final') != (identity, data):
        raise RuntimeError('local registry snapshot changed before deletion')
    _flush_registry(key)
    path.unlink()


def _record_names_this_process(record):
    if int(record.get('pid')) != os.getpid():
        return False
    started = record.get('process_started')
    if started is None:
        return True
    stamp, _error = _process_start_filetime(os.getpid())
    return stamp is None or int(started) == stamp


def _child_matches_live_process(child):
    started = child.get('process_started')
    if started is None:
        return False
    stamp, exit_code, _error = _process_query(int(child['pid']))
    return stamp is not None and exit_code == 259 and stamp == int(started)


def _create_kill_job(name):
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.CreateJobObjectW.argtypes = [ctypes.c_void_p, w.LPCWSTR]
    kernel.CreateJobObjectW.restype = w.HANDLE
    kernel.SetInformationJobObject.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.DWORD]
    kernel.SetInformationJobObject.restype = w.BOOL
    kernel.CloseHandle.argtypes = [w.HANDLE]
    kernel.SetLastError.argtypes = [w.DWORD]
    kernel.SetLastError(0)
    job = _call('job.create', lambda: kernel.CreateJobObjectW(None, name), failure=None)
    if not job:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        if name is not None and ctypes.get_last_error() == 183:
            raise RuntimeError('run job %s already exists' % name)
        limits = ctypes.create_string_buffer(144)
        struct.pack_into('<I', limits, 16, 0x2000)
        if not _call('job.limit', lambda: kernel.SetInformationJobObject(job, 9, limits, len(limits)), failure=0):
            raise ctypes.WinError(ctypes.get_last_error())
        return job
    except BaseException:
        _mutex_close(job, 'job')
        raise


def _job_process_ids(job):
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.QueryInformationJobObject.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p,
                                                w.DWORD, ctypes.POINTER(w.DWORD)]
    kernel.QueryInformationJobObject.restype = w.BOOL
    count = 8
    while True:
        size = 8 + count * 8
        buffer = ctypes.create_string_buffer(size)
        needed = w.DWORD()
        if _call('job.query', lambda: kernel.QueryInformationJobObject(
                job, 3, buffer, size, ctypes.byref(needed)), failure=0):
            _assigned, listed = struct.unpack_from('<II', buffer, 0)
            return [struct.unpack_from('<Q', buffer, 8 + index * 8)[0]
                    for index in range(listed)]
        error = ctypes.get_last_error()
        if error != 234:
            raise ctypes.WinError(error)
        assigned = struct.unpack_from('<I', buffer, 0)[0]
        count = max(assigned, count * 2, 1)


def _drain_job(job, label, record, path, run_mutex):
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.TerminateJobObject.argtypes = [w.HANDLE, w.UINT]
    kernel.TerminateJobObject.restype = w.BOOL
    deadline = time.monotonic() + JOB_EMPTY_WAIT_SECONDS
    while True:
        if not _call('job.terminate', lambda: kernel.TerminateJobObject(job, 1), failure=0):
            raise ctypes.WinError(ctypes.get_last_error())
        pids = _job_process_ids(job)
        if not pids:
            return
        if time.monotonic() >= deadline:
            raise RuntimeError('timed out waiting for run job %s to hold no process (pids %s) '
                               'before restoring HKCU\\%s. The pending file stays. %s'
                               % (label, ', '.join(map(str, pids)), record.get('key'),
                                  _pending_advice(record, path, run_mutex)))
        time.sleep(0.05)


def _open_named_job(name):
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.OpenJobObjectW.argtypes = [w.DWORD, w.BOOL, w.LPCWSTR]
    kernel.OpenJobObjectW.restype = w.HANDLE
    job = _call('job.open', lambda: kernel.OpenJobObjectW(0x0001 | 0x0004 | 0x0008, False, name),
                failure=None)
    if job:
        return job
    if ctypes.get_last_error() == 2:
        return None
    raise ctypes.WinError(ctypes.get_last_error())


def _drain_recorded_job(record, path, run_mutex, verified_job=None):
    name = record.get('job')
    if not name or verified_job is False:
        return
    if verified_job is not None:
        _drain_job(verified_job, name, record, path, run_mutex)
        return
    job = _open_named_job(name)
    if job is None:
        return
    try:
        _drain_job(job, name, record, path, run_mutex)
    finally:
        _mutex_close(job, 'recovery.job')


def _test_job_prefix(key):
    digest = hashlib.sha256(key.encode('utf-8')).hexdigest()[:16]
    return TEST_JOB_PREFIX + '-' + digest


def _ensure_run_job(pid, test_mode=False, key=None):
    global _run_job, _run_job_name, _run_job_serial
    if _run_job is not None:
        return _run_job_name
    _run_job_serial += 1
    prefix = _test_job_prefix(key) if test_mode else r'Global\AgeOfWondersRegistryGuardJob'
    name = '%s-%d-%d' % (prefix, pid, _run_job_serial)
    _run_job = _create_kill_job(name)
    _run_job_name = name
    return name


def _run_job_close(expected=None):
    global _run_job, _run_job_name
    if _run_job is None or (expected is not None and _run_job is not expected):
        return
    job, _run_job = _run_job, None
    _run_job_name = None
    _mutex_close(job, 'job')


def _record_run_child(pid):
    path = _run_pending_path
    if path is None:
        raise RuntimeError('refusing to record child pid %s without an active pending file' % pid)
    stamp, _code, error = _process_query(pid)
    if stamp is None:
        raise RuntimeError('cannot read the start time of child pid %s for HKCU\\%s: %s. %s'
                           % (pid, _run_key, error,
                              _pending_advice({'key': _run_key}, path, _run_mutex_name_held)))
    record = json.loads(_run_publication['bytes'].decode('utf-8'))
    record.setdefault('children', []).append({'pid': pid, 'process_started': stamp})
    _write_json_atomic(path, record, key=_run_key, run_mutex=_run_mutex_name_held,
                       publication=_run_publication, output_roots=_run_output_roots)


def register_run_process(handle, pid):
    if _run_job is None or _run_pending_path is None:
        raise RuntimeError('refusing to assign pid %s because this process holds no native '
                           'registry session job and pending file' % pid)
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.AssignProcessToJobObject.argtypes = [w.HANDLE, w.HANDLE]
    kernel.AssignProcessToJobObject.restype = w.BOOL
    if not _call('job.assign', lambda: kernel.AssignProcessToJobObject(_run_job, handle), failure=0):
        raise ctypes.WinError(ctypes.get_last_error())
    _record_run_child(pid)


def nest_debugger_process(handle, pid):
    register_run_process(handle, pid)
    job = _create_kill_job(None)
    try:
        kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        kernel.AssignProcessToJobObject.argtypes = [w.HANDLE, w.HANDLE]
        kernel.AssignProcessToJobObject.restype = w.BOOL
        if not _call('job.assign_nested', lambda: kernel.AssignProcessToJobObject(job, handle), failure=0):
            error = ctypes.get_last_error()
            raise RuntimeError('a debugger job in this run was refused (WinError %s). The process '
                               'must join the run job before its nested debugger job.' % error)
        return job
    except BaseException:
        _mutex_close(job)
        raise


def _resume_process(handle):
    ntdll = ctypes.WinDLL('ntdll', use_last_error=True)
    ntdll.NtResumeProcess.argtypes = [w.HANDLE]
    ntdll.NtResumeProcess.restype = ctypes.c_long
    status = ntdll.NtResumeProcess(handle)
    if status != 0:
        raise OSError('NtResumeProcess failed with status 0x%08X' % (status & 0xFFFFFFFF))


def hidden_process(process_class, executable, directory, flags=0, arguments=()):
    process = process_class(executable, directory, flags=flags | 0x4, arguments=arguments)
    try:
        register_run_process(process._handle, process.pid)
        _resume_process(process._handle)
    except BaseException:
        try:
            process.terminate()
            process.wait(timeout=5)
        finally:
            process.close()
        raise
    return process


def _validate_test_recovery(record, key):
    restored_key = record['key']
    if restored_key != key and not restored_key.startswith(key + '\\'):
        raise RuntimeError('test recovery record names a key outside the active test key')
    job_name = record.get('job')
    if job_name is not None and not job_name.startswith(_test_job_prefix(key) + '-'):
        raise RuntimeError('test recovery record names a job outside the active fixture')
    children = record.get('children') or []
    if children and not job_name:
        raise RuntimeError('test recovery record names children without a fixture job')
    if not children:
        return None
    job = _open_named_job(job_name)
    if job is None:
        for child in children:
            stamp, exit_code, error = _process_query(int(child['pid']))
            if stamp == 0:
                continue
            if stamp is None:
                raise RuntimeError('test recovery child identity is unknown')
            elif exit_code == 259 and stamp == int(child['process_started']):
                raise RuntimeError('test recovery child is live but has no fixture job to verify it')
        return False
    try:
        registered = set(_job_process_ids(job))
        if any(int(child['pid']) not in registered for child in children):
            raise RuntimeError('test recovery child is not registered in the active fixture job')
        return job
    except BaseException:
        _mutex_close(job, 'recovery.job')
        raise


def _recover_pending(path, run_mutex, key, test_mode=False):
    if not _call('recovery.exists', lambda: path.exists(), failure=False):
        return None
    record, recovery_identity, recovery_bytes = _read_pending_owned(path, key, run_mutex)
    if not test_mode and record['key'] != GAME_KEY:
        raise RuntimeError('recovery record names an unrelated registry key: %s. %s'
                           % (record['key'], _invalid_pending_advice(key, path, run_mutex)))
    verified_job = None
    if test_mode:
        try:
            verified_job = _validate_test_recovery(record, key)
        except RuntimeError as exc:
            raise RuntimeError('%s. %s' % (exc, _invalid_pending_advice(key, path, run_mutex))) from exc
    handle = None
    try:
        try:
            if _record_names_this_process(record):
                raise RuntimeError('refusing to recover %s because it names this process (pid %s, start '
                                   '%s), which is still running. %s'
                                   % (path, record.get('pid'), record.get('process_started'),
                                      _pending_advice(record, path, run_mutex)))
            handle, result = _mutex_acquire(run_mutex, 0)
            if result == 0x102:
                timeout_handle, handle = handle, None
                _mutex_close(timeout_handle)
                raise RuntimeError('native run pid %s is still running and holds %s (worktree %s, started '
                                   '%s, live pids %s). Two native runs at once are not allowed. %s'
                                   % (record.get('pid'), run_mutex, record.get('worktree'),
                                      record.get('started'), _live_processes(record),
                                      _pending_advice(record, path, run_mutex)))
            if _read_file(path, 'recovery.before') != (recovery_identity, recovery_bytes):
                raise RuntimeError('recovery pending file changed before any recovery effect')
            _drain_recorded_job(record, path, run_mutex, verified_job)
            for child in record.get('children') or []:
                if test_mode:
                    continue
                if not _child_matches_live_process(child):
                    continue
                if not _terminate_process(int(child['pid']), int(child['process_started'])):
                    raise RuntimeError('child pid %d of the dead run is still running and cannot be '
                                       'terminated. %s'
                                       % (child['pid'], _pending_advice(record, path, run_mutex)))
                print('terminated child pid %d of the dead run' % child['pid'], flush=True)
            restored_key = record['key']
            node = _decode_snapshot(record['snapshot'])
            registry_restore(restored_key, node)
            if not _restored_equal(restored_key, node):
                raise RuntimeError('pending registry snapshot did not restore: %s. %s'
                                   % (path, _pending_advice(record, path, run_mutex)))
            if node is not None:
                assert_game_directories(restored_key)
            if _read_file(path, 'recovery.final') != (recovery_identity, recovery_bytes):
                raise RuntimeError('recovery pending file changed before deletion')
            _flush_registry(restored_key)
            _call('recovery.unlink', lambda: path.unlink())
            print('recovered registry key HKCU\\%s left by pid %d from %s, started %s'
                  % (restored_key, record.get('pid'), record.get('worktree'), record.get('started')),
                  flush=True)
        finally:
            if verified_job is not None:
                _mutex_close(verified_job, 'recovery.job')
        return handle
    except BaseException:
        if handle is not None:
            _mutex_release(handle)
        raise


def _clear_session_state(key, pending_path, owner=None):
    global _registry_lease, _run_pending_path, _run_publication, _run_output_roots
    global _session_held, _session_owner, _run_key, _run_mutex_name_held
    with _session_state_lock:
        if owner is not None and _session_owner is not owner:
            return
        _session_owner = None
        _session_held = False
        if _registry_lease == (key, os.getpid()):
            _registry_lease = None
        if _run_pending_path == pending_path:
            _run_pending_path = None
            _run_publication = None
            _run_output_roots = ()
        if _run_key == key:
            _run_key = None
        _run_mutex_name_held = None


def _session_busy_message(key, pending_path, run_mutex):
    return ('this process already holds a native registry session for HKCU\\%s. A second session '
            'in this process is refused. %s'
            % (key, _pending_advice({'key': key}, pending_path, run_mutex)))


def _validate_test_namespace(key, pending_path, mutex_name, run_mutex_name):
    if not key.startswith(TEST_KEY_PREFIX + '\\'):
        raise ValueError('test registry sessions require a key below ' + TEST_KEY_PREFIX)
    for name in (mutex_name, run_mutex_name):
        if not name.startswith(TEST_MUTEX_PREFIX):
            raise ValueError('test registry sessions require names beginning ' + TEST_MUTEX_PREFIX)
    real_pending = os.environ.get('AOW_REGISTRY_PENDING')
    if real_pending:
        try:
            if (_same_path(real_pending, registry_pending_path())
                    and _same_path(pending_path, real_pending)):
                raise ValueError('test registry sessions cannot use the shared pending file')
        except RuntimeError:
            pass


def _reserve_session(key, pending_path, run_mutex_name):
    global _session_held, _session_owner
    with _session_state_lock:
        if _session_held:
            raise RuntimeError(_session_busy_message(key, pending_path, run_mutex_name))
        owner = object()
        _session_owner = owner
        _session_held = True
        return owner


def _validate_output_roots(pending_path, output_roots):
    _reject_ambiguous_spelling(pending_path)
    pending_parent = _canonical_directory(pending_path.parent)
    pending_path = pending_parent / pending_path.name
    candidates = (pending_path, pending_path.with_name(pending_path.name + '.tmp'))
    for root in output_roots:
        try:
            _reject_ambiguous_spelling(root)
            root = Path(os.path.abspath(os.path.normpath(str(root))))
            if root.exists():
                root = _canonical_directory(root)
            root_n = _norm_path(root)
            for candidate in candidates:
                if _path_is_under(candidate, root_n):
                    raise RuntimeError('AOW_REGISTRY_PENDING aliases run output: ' + str(root))

            def inspect(folder):
                entries = _call('file.scan', lambda: list(os.scandir(folder)))
                for entry in entries:
                    info = _call('file.lstat', lambda: entry.stat(follow_symlinks=False))
                    reparse = entry.is_symlink() or bool(info.st_file_attributes & 0x400)
                    if reparse:
                        raise RuntimeError('writable reparse point in output tree: ' + entry.path)
                    for candidate in candidates:
                        if (_call('file.exists', lambda: candidate.exists(), failure=False)
                                and _call('file.samefile', lambda: os.path.samefile(candidate, entry.path),
                                          failure=False)):
                            raise RuntimeError('AOW_REGISTRY_PENDING aliases writable file: ' + entry.path)
                    if entry.is_dir(follow_symlinks=False) and not reparse:
                        inspect(entry.path)

            if Path(root).exists():
                if not Path(root).is_dir():
                    raise RuntimeError('writable root is not a directory: ' + str(root))
                inspect(root)
        except OSError as exc:
            raise RuntimeError('AOW_REGISTRY_PENDING collision with run output %s is ambiguous: %s'
                               % (root, exc)) from exc


def _remove_own_pending(path, record, publication=None):
    if not publication or not publication.get('published'):
        return
    _verify_publication(path, publication)
    _call('entry.rollback.unlink', lambda: Path(path).unlink())


def _delete_verified_pending(path, publication):
    _verify_publication(path, publication)
    _call('exit.unlink', lambda: Path(path).unlink())


def _session_error(key, pending_path, run_mutex_name, error):
    text = str(error)
    if isinstance(error, OSError) or 'HKCU\\' in text or 'AOW_REGISTRY_PENDING' in text:
        return error
    return RuntimeError('registry session for HKCU\\%s failed: %s. %s'
                        % (key, error, _pending_advice({'key': key}, pending_path, run_mutex_name)))


@contextlib.contextmanager
def registry_session(key, pending_path=None, mutex_name=None, run_mutex_name=None, worktree=None,
                     before_persist=None, on_restored=None, test_mode=False,
                     output_roots=(), after_drain=None, capture_local=None,
                     local_pending_path=None, local_key=None):
    global _registry_lease, _run_pending_path, _run_publication, _run_output_roots
    global _run_key, _run_mutex_name_held
    events = []
    owner = None
    run_handle = None
    job = None
    node = None
    record = None
    publication = {}
    local_publication = {}
    retired = False
    entered = False
    overall = False

    def fail(error):
        events.append(('error', error))

    def retire():
        nonlocal run_handle, job, retired
        if retired:
            return
        retired = True
        job_handle, job = job, None
        handle, run_handle = run_handle, None
        if job_handle is not None:
            try:
                _run_job_close(job_handle)
            except BaseException as exc:
                fail(exc)
        try:
            _clear_session_state(key, pending_path, owner)
        except BaseException as exc:
            fail(exc)
        if handle is not None:
            try:
                _mutex_release(handle, 'run')
            except BaseException as exc:
                fail(exc)

    def cleanup_entry():
        if not retired and owner is not None:
            for path, owned in ((pending_path, publication), (local_pending_path, local_publication)):
                try:
                    _remove_own_pending(path, record, owned)
                except BaseException as exc:
                    fail(exc)
            retire()

    try:
        custom_names = mutex_name is not None or run_mutex_name is not None
        if custom_names != test_mode:
            raise ValueError('custom registry guard names require test_mode and a test namespace')
        if custom_names and (mutex_name is None or run_mutex_name is None):
            raise ValueError('test registry sessions require both mutex names')
        pending_path = registry_pending_path() if pending_path is None else Path(pending_path)
        mutex_name = MUTEX_NAME if mutex_name is None else mutex_name
        run_mutex_name = RUN_MUTEX_NAME if run_mutex_name is None else run_mutex_name
        worktree = WORKTREE if worktree is None else worktree
        if (local_pending_path is None) != (local_key is None):
            raise ValueError('local registry recovery requires both a key and a pending path')
        if local_pending_path is not None:
            local_pending_path = Path(local_pending_path)
            if pending_path.name.lower() == local_pending_path.name.lower():
                raise ValueError('the shared pending path cannot use the local record name')
        if test_mode:
            _validate_test_namespace(key, pending_path, mutex_name, run_mutex_name)
        _validate_output_roots(pending_path, output_roots)
        owner = _reserve_session(key, pending_path, run_mutex_name)
        with _registry_mutex(mutex_name, key, pending_path, run_mutex_name, 'entry'):
            run_handle = _recover_pending(pending_path, run_mutex_name, key, test_mode)
            if run_handle is None:
                run_handle, result = _mutex_acquire(run_mutex_name, 0, 'entry.run')
                if result == 0x102:
                    timeout_handle, run_handle = run_handle, None
                    _mutex_close(timeout_handle, 'entry.run')
                    raise RuntimeError('the native registry run lock is held for HKCU\\%s (%s). '
                                       'Two native runs at once are not allowed. %s'
                                       % (key, run_mutex_name,
                                          _pending_advice({'key': key}, pending_path, run_mutex_name)))
            if local_pending_path is not None:
                _recover_local(local_pending_path, local_key)
            if before_persist is not None:
                _call('hook.before_persist', before_persist)
            assert_game_directories(key)
            node = registry_snapshot(key)
            events.append(('game', 'captured'))
            local_document = {}
            if capture_local is not None:
                local_document = _call('hook.capture_local', capture_local)
                events.append(('local', 'captured'))
            job_name = _ensure_run_job(os.getpid(), test_mode, key)
            job = _run_job
            record = _pending_record(key, node, worktree)
            record['job'] = job_name
            _write_pending(pending_path, record, key, run_mutex_name, publication, output_roots)
            if local_pending_path is not None:
                local_record = {'key': local_key, 'snapshot': _snapshot_node(local_document[local_key])}
                _write_json_atomic(local_pending_path, local_record, replace=False,
                                   publication=local_publication,
                                   reader=lambda temporary: _read_local(temporary, local_key))
            _registry_lease = (key, os.getpid())
            _run_pending_path = pending_path
            _run_publication = publication
            _run_output_roots = tuple(output_roots)
            _run_key = key
            _run_mutex_name_held = run_mutex_name
    except BaseException as exc:
        fail(exc)
        cleanup_entry()
    else:
        entered = True
        try:
            yield copy.deepcopy({key: node, **local_document})
        except BaseException as exc:
            fail(exc)
        try:
            with _registry_mutex(mutex_name, key, pending_path, run_mutex_name, 'exit'):
                try:
                    try:
                        if job is not None:
                            _drain_job(job, _run_job_name or 'run', {'key': key},
                                       pending_path, run_mutex_name)
                    except BaseException as exc:
                        fail(exc)
                    else:
                        local_ok = True
                        if after_drain is not None:
                            try:
                                local_result = _call('hook.after_drain', after_drain)
                                if local_result is LOCAL_SKIPPED:
                                    events.append(('local', 'skipped'))
                                else:
                                    events.append(('local', 'attempted'))
                                    local_ok = local_result is not False
                                    if local_ok:
                                        events.append(('local', 'verified'))
                                    else:
                                        fail(RuntimeError('local restoration did not complete'))
                            except BaseException as exc:
                                events.append(('local', 'attempted'))
                                local_ok = False
                                fail(exc)
                        if local_ok and local_pending_path is not None and ('local', 'verified') in events:
                            try:
                                if not _restored_equal(local_key, local_document[local_key]):
                                    raise RuntimeError('local registry snapshot comparison did not match')
                                _verify_publication(local_pending_path, local_publication)
                                _flush_registry(local_key)
                                _call('local.unlink', lambda: local_pending_path.unlink())
                            except BaseException as exc:
                                local_ok = False
                                fail(exc)
                        game_ok = False
                        try:
                            events.append(('game', 'attempted'))
                            registry_restore(key, node)
                            game_ok = _restored_equal(key, node)
                            if not game_ok:
                                fail(RuntimeError('game snapshot comparison did not match'))
                            else:
                                assert_game_directories(key)
                                events.append(('game', 'verified'))
                        except BaseException as exc:
                            game_ok = False
                            fail(exc)
                        if local_ok and game_ok:
                            _flush_registry(key)
                            _delete_verified_pending(pending_path, publication)
                            overall = True
                except BaseException as exc:
                    fail(exc)
                finally:
                    retire()
        except BaseException as exc:
            fail(exc)
        finally:
            retire()

    if entered and not overall and not any(event[0] == 'error' for event in events):
        fail(RuntimeError('registry restoration failed'))
    outcome = SessionOutcome.from_events(events, overall)
    report_error = None
    if on_restored is not None:
        try:
            _call('hook.on_restored', on_restored, outcome)
        except BaseException as exc:
            if outcome.error is None:
                report_error = exc
            else:
                outcome.error.add_note('reporting hook failed: ' + str(exc))
    primary = outcome.error or report_error
    if primary is not None:
        if not entered and not isinstance(primary, (KeyboardInterrupt, SystemExit, ValueError)):
            wrapped = _session_error(key, pending_path, run_mutex_name, primary)
            if wrapped is not primary:
                for note in getattr(primary, '__notes__', ()):
                    wrapped.add_note(note)
                raise wrapped from primary
        raise primary
