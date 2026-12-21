"""Registry guard tests using a dedicated test key and test mutex names."""
import contextlib
import ctypes
from ctypes import wintypes as w
from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import traceback
import unittest
from unittest import mock
import winreg

sys.dont_write_bytecode = True
ctypes.windll.kernel32.SetErrorMode(0x8003)
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import regguard

CREATE_NO_WINDOW = 0x08000000


def _norm(path):
    return os.path.normcase(os.path.normpath(os.path.abspath(str(path))))


def _check_isolated(key, pending, mutex, run_mutex):
    if not key.startswith(regguard.TEST_KEY_PREFIX + '\\'):
        raise RuntimeError('test key is outside the dedicated test root')
    for name in (mutex, run_mutex):
        if not name.startswith(regguard.TEST_MUTEX_PREFIX):
            raise RuntimeError('test mutex is outside the test namespace')
        if name in (regguard.MUTEX_NAME, regguard.RUN_MUTEX_NAME):
            raise RuntimeError('test mutex is a shared mutex')
    try:
        real_pending = regguard.registry_pending_path()
    except RuntimeError:
        real_pending = None
    if real_pending is not None and _norm(pending) == _norm(real_pending):
        raise RuntimeError('test pending path is the shared pending path')


def _open_value(key, subkey, name):
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key + '\\' + subkey, 0,
                        winreg.KEY_READ | regguard.VIEW) as handle:
        return winreg.QueryValueEx(handle, name)


def _set_value(key, subkey, name, kind, value):
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, key + '\\' + subkey, 0,
                            winreg.KEY_SET_VALUE | regguard.VIEW) as handle:
        winreg.SetValueEx(handle, name, 0, kind, value)


def _set_raw_value(key, subkey, name, kind, data):
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, key + '\\' + subkey, 0,
                            winreg.KEY_SET_VALUE | regguard.VIEW) as handle:
        kernel = ctypes.WinDLL('advapi32', use_last_error=True)
        kernel.RegSetValueExW.argtypes = [w.HKEY, w.LPCWSTR, w.DWORD, w.DWORD,
                                         ctypes.c_void_p, w.DWORD]
        kernel.RegSetValueExW.restype = w.LONG
        buffer = ctypes.create_string_buffer(data, max(1, len(data)))
        error = kernel.RegSetValueExW(handle.handle, name, 0, kind, buffer, len(data))
        if error:
            raise ctypes.WinError(error)


def _seed(key, game):
    folder = str(game) + '\\'
    _set_value(key, 'General', 'Root Directory', winreg.REG_SZ, folder)
    _set_value(key, 'General', 'Startup Directory', winreg.REG_SZ, folder)
    _set_value(key, 'General', 'Probe Marker', winreg.REG_SZ, 'keeper')
    _set_value(key, 'Sound', 'SFX Volume', winreg.REG_DWORD, 7)


def _mark_ready(ready):
    temporary = Path(str(ready) + '.partial')
    temporary.write_text('ready\n', encoding='utf-8', newline='\n')
    os.replace(temporary, ready)


def _child(argv):
    try:
        ctypes.windll.kernel32.SetErrorMode(0x8003)
        key, pending, mutex, run_mutex, ready = argv
        _check_isolated(key, pending, mutex, run_mutex)
        leaked = str(Path(pending).parent / 'obj' / 'native' / 'original')
        with regguard.registry_session(key, pending_path=pending, mutex_name=mutex,
                                       run_mutex_name=run_mutex, test_mode=True):
            _set_value(key, 'General', 'Root Directory', winreg.REG_SZ, leaked + '\\')
            _set_value(key, 'General', 'Startup Directory', winreg.REG_SZ, leaked + '\\')
            _set_value(key, 'General', 'Probe Marker', winreg.REG_SZ, 'leaked')
            _set_value(key, 'Sound', 'SFX Volume', winreg.REG_DWORD, 0)
            _set_value(key, 'Workspace', 'Main Window State', winreg.REG_DWORD, 2)
            _mark_ready(ready)
            while True:
                time.sleep(0.2)
    except Exception:
        if len(argv) >= 5:
            Path(str(argv[4]) + '.error').write_text(traceback.format_exc(), encoding='utf-8', newline='\n')
        raise


def _child_grandchild(argv):
    try:
        ctypes.windll.kernel32.SetErrorMode(0x8003)
        key, pending, mutex, run_mutex, ready = argv
        _check_isolated(key, pending, mutex, run_mutex)
        with regguard.registry_session(key, pending_path=pending, mutex_name=mutex,
                                       run_mutex_name=run_mutex, test_mode=True):
            _set_value(key, 'General', 'Probe Marker', winreg.REG_SZ, 'leaked')
            sleeper = subprocess.Popen([sys.executable, '-B', '-c', 'import time; time.sleep(600)'],
                                       creationflags=CREATE_NO_WINDOW | 4)
            regguard.register_run_process(sleeper._handle, sleeper.pid)
            regguard._resume_process(sleeper._handle)
            _mark_ready(ready)
            while True:
                time.sleep(0.2)
    except Exception:
        if len(argv) >= 5:
            Path(str(argv[4]) + '.error').write_text(traceback.format_exc(), encoding='utf-8', newline='\n')
        raise


def _close_handle(handle):
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.CloseHandle.argtypes = [ctypes.c_void_p]
    kernel.CloseHandle(handle)


def _readline(stream, timeout):
    box = []
    thread = threading.Thread(target=lambda: box.append(stream.readline()))
    thread.start()
    thread.join(timeout)
    if thread.is_alive() or not box or not str(box[0]).strip():
        raise RuntimeError('child did not report a grandchild pid')
    return str(box[0])


class RegistryGuardTests(unittest.TestCase):
    def setUp(self):
        token = self._testMethodName + '-' + str(os.getpid())
        self.root = Path(tempfile.mkdtemp(prefix='regguard-' + token + '-'))
        if regguard._inside_git_checkout(self.root) or 'obj' in os.path.normcase(str(self.root)).split(os.sep):
            shutil.rmtree(self.root)
            self.skipTest('temporary directory must be outside git checkouts and obj folders')
        self.game = self.root / 'game'
        self.game.mkdir()
        (self.game / 'AoW.exe').write_bytes(b'')
        self.key = regguard.TEST_KEY_PREFIX + '\\' + token
        self.pending = self.root / 'pending.json'
        self.mutex = regguard.TEST_MUTEX_PREFIX + 'Guard-' + token
        self.run_mutex = regguard.TEST_MUTEX_PREFIX + 'Run-' + token
        self.proc = None
        _check_isolated(self.key, self.pending, self.mutex, self.run_mutex)
        _seed(self.key, self.game)

    def tearDown(self):
        errors = []
        try:
            if self.proc is not None and self.proc.poll() is None:
                self.proc.kill()
                self.proc.wait(timeout=30)
            if self.pending.exists():
                self._other_session()
        except Exception as exc:
            errors.append(str(exc))
        try:
            regguard.registry_restore(self.key, None)
            try:
                winreg.DeleteKeyEx(winreg.HKEY_CURRENT_USER, regguard.TEST_KEY_PREFIX, regguard.VIEW)
            except OSError:
                pass
        except Exception as exc:
            errors.append(str(exc))
        try:
            shutil.rmtree(self.root)
        except Exception as exc:
            errors.append(str(exc))
        if errors:
            raise RuntimeError(' '.join(errors))

    def _session(self, **extra):
        return regguard.registry_session(self.key, pending_path=self.pending,
                                         mutex_name=self.mutex, run_mutex_name=self.run_mutex,
                                         test_mode=True, **extra)

    def _other_session(self):
        result = subprocess.run(
            [sys.executable, '-B', str(Path(__file__).resolve()), '--recover',
             self.key, str(self.pending), self.mutex, self.run_mutex],
            capture_output=True, text=True, creationflags=CREATE_NO_WINDOW, timeout=60)
        if result.returncode:
            raise RuntimeError(result.stderr or result.stdout)
        return result.stdout

    def _suspended(self):
        return subprocess.Popen([sys.executable, '-B', '-c', 'import time; time.sleep(60)'],
                                creationflags=CREATE_NO_WINDOW | 4)

    def _start_child(self, mode='hold'):
        ready = self.root / ('ready-' + mode)
        error = Path(str(ready) + '.error')
        stdout = (self.root / ('child-out-%s.txt' % mode)).open('w', encoding='utf-8')
        stderr = (self.root / ('child-err-%s.txt' % mode)).open('w', encoding='utf-8')
        try:
            self.proc = subprocess.Popen(
                [sys.executable, '-B', str(Path(__file__).resolve()), '--child', mode,
                 self.key, str(self.pending), self.mutex, self.run_mutex, str(ready)],
                creationflags=CREATE_NO_WINDOW, stdout=stdout, stderr=stderr)
            deadline = time.monotonic() + 30
            while time.monotonic() < deadline:
                if ready.exists():
                    return
                if self.proc.poll() is not None:
                    break
                time.sleep(0.05)
            else:
                self.proc.kill()
                self.proc.wait(timeout=30)
        finally:
            stdout.close()
            stderr.close()
        if error.exists():
            detail = error.read_text(encoding='utf-8')
        else:
            detail = (self.root / ('child-err-%s.txt' % mode)).read_text(encoding='utf-8')
        raise RuntimeError('child did not finish its writes: ' + detail)

    def _pid_running(self, pid):
        stamp, code, _error = regguard._process_query(pid)
        return stamp is not None and code == 259

    def _kill_child(self):
        pid = self.proc.pid
        self.proc.kill()
        self.proc.wait(timeout=30)
        return pid

    def _hold_mutex(self, name):
        held = threading.Event()
        release = threading.Event()
        box = {}

        def holder():
            handle, result = regguard._mutex_acquire(name, 0)
            box['handle'], box['result'] = handle, result
            held.set()
            release.wait(30)
            regguard._mutex_release(handle)

        thread = threading.Thread(target=holder)
        thread.start()
        self.assertTrue(held.wait(10))
        self.assertIn(box['result'], (0, 0x80))
        return release, thread

    def _dead_record(self, key=None):
        key = key or self.key
        node = regguard.registry_snapshot(key)
        return {'pid': 4, 'process_started': 1, 'worktree': 'probe', 'started': 'probe',
                'key': key, 'snapshot': regguard._snapshot_node(node)}

    def test_clean_session_restores_and_removes_pending(self):
        with self._session():
            record = json.loads(self.pending.read_text(encoding='utf-8'))
            self.assertEqual(record['pid'], os.getpid())
            self.assertGreater(record['process_started'], 2 ** 53 - 1)
            self.assertTrue(record['worktree'])
            self.assertRegex(record['started'], r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}[+-]\d{4}$')
            self.assertEqual(record['key'], self.key)
            self.assertTrue(record['job'].startswith(
                regguard._test_job_prefix(self.key) + '-%d-' % os.getpid()))
            _set_value(self.key, 'General', 'Probe Marker', winreg.REG_SZ, 'leaked')
            _set_value(self.key, 'Sound', 'SFX Volume', winreg.REG_DWORD, 0)
        self.assertEqual(_open_value(self.key, 'General', 'Probe Marker')[0], 'keeper')
        self.assertEqual(_open_value(self.key, 'Sound', 'SFX Volume')[0], 7)
        self.assertFalse(self.pending.exists())

    def test_pending_file_encoding_layout_and_job_serial(self):
        first_serial = second_serial = None
        for index in range(2):
            with self._session():
                raw = self.pending.read_bytes()
                record = json.loads(raw.decode('utf-8'))
                self.assertFalse(raw.startswith(b'\xef\xbb\xbf'))
                self.assertTrue(raw.endswith(b'\n'))
                self.assertFalse(raw.endswith(b'\n\n'))
                self.assertNotIn(b'\r', raw)
                self.assertEqual(raw, (json.dumps(record, indent=2) + '\n').encode('utf-8'))
                serial = int(record['job'].rsplit('-', 1)[1])
                if index == 0:
                    first_serial = serial
                else:
                    second_serial = serial
        self.assertGreaterEqual(first_serial, 1)
        self.assertEqual(second_serial, first_serial + 1)

    def test_killed_writer_is_restored_on_the_next_start(self):
        self._start_child()
        self.assertEqual(_open_value(self.key, 'General', 'Probe Marker')[0], 'leaked')
        self.assertIn('obj', _open_value(self.key, 'General', 'Root Directory')[0])
        pid = self._kill_child()
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            with self._session():
                self.assertEqual(_open_value(self.key, 'General', 'Probe Marker')[0], 'keeper')
                self.assertEqual(_open_value(self.key, 'Sound', 'SFX Volume')[0], 7)
                self.assertEqual(_open_value(self.key, 'General', 'Root Directory')[0], str(self.game) + '\\')
                self.assertRaises(FileNotFoundError, _open_value,
                                  self.key, 'Workspace', 'Main Window State')
        self.assertIn('recovered registry key', buffer.getvalue())
        self.assertIn('pid %s' % pid, buffer.getvalue())
        self.assertFalse(self.pending.exists())

    def test_live_writer_refuses_a_second_start(self):
        self._start_child()
        before = self.pending.read_bytes()
        with self.assertRaises(RuntimeError) as raised:
            with self._session():
                pass
        message = str(raised.exception)
        self.assertIn('still running', message)
        self.assertIn(str(self.proc.pid), message)
        self.assertIn('worktree', message)
        self.assertIn('started', message)
        self.assertIn('live pids', message)
        self.assertIn('HKCU\\' + self.key, message)
        self.assertIn(self.run_mutex, message)
        self.assertEqual(self.pending.read_bytes(), before)
        self.assertEqual(_open_value(self.key, 'General', 'Probe Marker')[0], 'leaked')
        self._kill_child()
        with self._session():
            pass

    def test_held_run_mutex_refuses(self):
        release, thread = self._hold_mutex(self.run_mutex)
        try:
            with self.assertRaises(RuntimeError) as raised:
                with self._session():
                    self.fail('a run started while the run mutex was held')
            message = str(raised.exception)
            self.assertIn('HKCU\\' + self.key, message)
            self.assertIn(self.run_mutex, message)
            self.assertIn('Two native runs at once are not allowed', message)
            self.assertFalse(self.pending.exists())
            self.assertEqual(_open_value(self.key, 'General', 'Probe Marker')[0], 'keeper')
        finally:
            release.set()
            thread.join(10)

    def test_wait_abandoned_owns_mutex(self):
        for name in (self.mutex, self.run_mutex):
            box = {}

            def abandon():
                handle, result = regguard._mutex_acquire(name, 0)
                box['handle'], box['result'] = handle, result

            thread = threading.Thread(target=abandon)
            thread.start()
            thread.join(10)
            self.assertIn(box['result'], (0, 0x80))
            handle, result = regguard._mutex_acquire(name, 0)
            self.assertEqual(result, 0x80)
            regguard._mutex_release(handle)
            regguard._mutex_close(box['handle'])
        regguard._write_pending(self.pending, self._dead_record())
        _set_value(self.key, 'General', 'Probe Marker', winreg.REG_SZ, 'changed')
        box = {}

        def abandon_run():
            box['handle'], box['result'] = regguard._mutex_acquire(self.run_mutex, 0)

        thread = threading.Thread(target=abandon_run)
        thread.start()
        thread.join(10)
        try:
            with self._session():
                self.assertEqual(_open_value(self.key, 'General', 'Probe Marker')[0], 'keeper')
        finally:
            regguard._mutex_close(box['handle'])
        self.assertFalse(self.pending.exists())

    def test_nested_session_refused(self):
        with self._session():
            _set_value(self.key, 'General', 'Probe Marker', winreg.REG_SZ, 'leaked')
            with self.assertRaises(RuntimeError) as raised:
                with self._session():
                    self.fail('nested session entered')
            self.assertIn('already holds', str(raised.exception))
            self.assertEqual(_open_value(self.key, 'General', 'Probe Marker')[0], 'leaked')
            self.assertTrue(self.pending.exists())
        self.assertFalse(self.pending.exists())

    def _assert_pending_env_refused(self, value):
        with mock.patch.dict(os.environ, {'AOW_REGISTRY_PENDING': value}):
            with self.assertRaises(RuntimeError) as raised:
                with regguard.registry_session(self.key, pending_path=None,
                                               mutex_name=self.mutex, run_mutex_name=self.run_mutex,
                                               test_mode=True):
                    self.fail('a run started with an invalid pending path')
        message = str(raised.exception)
        self.assertIn('AOW_REGISTRY_PENDING', message)
        self.assertNotIn('HKCU\\', message)
        self.assertEqual(_open_value(self.key, 'General', 'Probe Marker')[0], 'keeper')

    def test_pending_path_values_refused(self):
        rooted = str(self.root / 'pending.json')
        for value in ('', '   ', 'pending.json', 'registry/pending.json', 'D:pending.json',
                      '\\build\\pending.json', '/build/pending.json', '\\\\server\\share',
                      rooted + ' ', ' ' + rooted,
                      str(self.root), str(self.root) + '/', str(self.root) + '\\'):
            with self.subTest(value=value):
                self._assert_pending_env_refused(value)

    def test_pending_path_missing_refused(self):
        env = {name: value for name, value in os.environ.items() if name != 'AOW_REGISTRY_PENDING'}
        with mock.patch.dict(os.environ, env, clear=True):
            with self.assertRaises(RuntimeError) as raised:
                regguard.registry_pending_path()
        self.assertIn('AOW_REGISTRY_PENDING', str(raised.exception))

    def test_pending_path_normalization(self):
        path = self.root / 'one' / '..' / 'pending.json'
        with mock.patch.dict(os.environ, {'AOW_REGISTRY_PENDING': str(path)}):
            self.assertEqual(regguard.registry_pending_path(), Path(os.path.normpath(path)))

    def test_cold_start_creates_parent(self):
        pending = self.root / 'cold' / 'deep' / 'pending.json'
        self.assertFalse(pending.parent.exists())
        pending.parent.mkdir(parents=True)
        with regguard.registry_session(self.key, pending_path=pending, mutex_name=self.mutex,
                                       run_mutex_name=self.run_mutex, test_mode=True):
            self.assertTrue(pending.exists())
        self.assertFalse(pending.exists())

    def test_write_error_leaves_no_pending(self):
        with mock.patch.object(regguard, '_write_pending', side_effect=OSError('disk full for test')):
            with self.assertRaises(OSError):
                with self._session():
                    self.fail('a run started after pending write failure')
        self.assertFalse(self.pending.exists())
        with self._session():
            pass

    def test_snapshot_kind_roundtrips(self):
        values = [
            ('Text', winreg.REG_SZ, 'hello'),
            ('Expand', winreg.REG_EXPAND_SZ, '%TEMP%'),
            ('Multi', winreg.REG_MULTI_SZ, ['one', 'two']),
            ('EmptyMulti', winreg.REG_MULTI_SZ, []),
            ('Dword', winreg.REG_DWORD, 4294967295),
            ('Qword', winreg.REG_QWORD, 18446744073709551615),
            ('Binary', winreg.REG_BINARY, b'\x00\xff'),
            ('EmptyBinary', winreg.REG_BINARY, b''),
            ('NoneKind', winreg.REG_NONE, b'abc'),
        ]
        for name, kind, value in values:
            _set_value(self.key, 'Kinds', name, kind, value)
        before = regguard.registry_snapshot(self.key)
        with self._session():
            record = json.loads(self.pending.read_text(encoding='utf-8'))
            rows = {row[0]: row for row in record['snapshot']['children']['Kinds']['values']}
            self.assertEqual(rows['EmptyBinary'][1], {'hex': ''})
            self.assertEqual(rows['Binary'][1], {'hex': '00ff'})
            self.assertEqual(rows['Qword'][1], 18446744073709551615)
            for name, kind, _value in values:
                replacement = 'changed' if kind in (winreg.REG_SZ, winreg.REG_EXPAND_SZ) else (
                    ['changed'] if kind == winreg.REG_MULTI_SZ else (
                        0 if kind in (winreg.REG_DWORD, winreg.REG_QWORD) else b'changed'))
                _set_value(self.key, 'Kinds', name, kind, replacement)
        self.assertEqual(regguard._canonical_node(regguard.registry_snapshot(self.key)),
                         regguard._canonical_node(before))

    def test_restore_tree_exact_and_case_distinct_names(self):
        _set_value(self.key, 'Tree', 'CaseName', winreg.REG_SZ, 'original')
        _set_value(self.key, 'Tree\\Child', 'Keep', winreg.REG_SZ, 'yes')
        before = regguard.registry_snapshot(self.key)
        with mock.patch.object(regguard.winreg, 'SetValueEx', side_effect=AssertionError('write')), \
                mock.patch.object(regguard.winreg, 'DeleteValue', side_effect=AssertionError('write')), \
                mock.patch.object(regguard.winreg, 'DeleteKeyEx', side_effect=AssertionError('write')), \
                mock.patch.object(regguard.winreg, 'CreateKeyEx', side_effect=AssertionError('write')):
            regguard.registry_restore(self.key, before)
        with self._session():
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, self.key + '\\Tree', 0,
                                winreg.KEY_SET_VALUE | regguard.VIEW) as handle:
                winreg.DeleteValue(handle, 'CaseName')
            _set_value(self.key, 'Tree', 'casename', winreg.REG_SZ, 'changed')
            _set_value(self.key, 'Tree', 'Extra', winreg.REG_SZ, 'delete')
            _set_value(self.key, 'Tree\\Extra\\Deep', 'Value', winreg.REG_SZ, 'delete')
            regguard.registry_restore(self.key + '\\Tree\\Child', None)
            _set_value(self.key, 'Tree\\cHILD', 'Keep', winreg.REG_SZ, 'changed')
        after = regguard.registry_snapshot(self.key)
        self.assertEqual(regguard._canonical_node(after), regguard._canonical_node(before))
        names = [row[0] for row in after['children']['Tree']['values']]
        self.assertIn('CaseName', names)
        self.assertNotIn('casename', names)
        self.assertNotIn('Extra', after['children']['Tree']['children'])

    def test_value_order_does_not_block_session(self):
        for name in ('First', 'Second', 'Third'):
            _set_value(self.key, 'Order', name, winreg.REG_SZ, name)
        with self._session():
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, self.key + '\\Order', 0,
                                winreg.KEY_SET_VALUE | regguard.VIEW) as handle:
                winreg.DeleteValue(handle, 'Second')
            _set_value(self.key, 'Order', 'Second', winreg.REG_SZ, 'Second')
        self.assertFalse(self.pending.exists())

    def test_missing_key_snapshot_null_recovery(self):
        absent = self.key + '\\Absent'
        record = self._dead_record()
        record['key'] = absent
        record['snapshot'] = None
        _set_value(absent, 'General', 'Probe Marker', winreg.REG_SZ, 'leaked')
        regguard._write_pending(self.pending, record)
        with self._session():
            self.assertIsNone(regguard.registry_snapshot(absent))
        self.assertFalse(self.pending.exists())

    def test_bom_pending_recovers(self):
        record = self._dead_record()
        raw = (json.dumps(record) + '\n').encode('utf-8')
        self.pending.write_bytes(b'\xef\xbb\xbf' + raw)
        _set_value(self.key, 'General', 'Probe Marker', winreg.REG_SZ, 'leaked')
        with self._session():
            self.assertEqual(_open_value(self.key, 'General', 'Probe Marker')[0], 'keeper')
        self.assertFalse(self.pending.exists())

    def test_null_byte_kind_reads_empty(self):
        record = self._dead_record()
        record['snapshot']['values'].append(['OldEmpty', None, winreg.REG_BINARY])
        regguard._write_pending(self.pending, record)
        loaded = regguard._read_pending(self.pending)
        decoded = regguard._decode_snapshot(loaded['snapshot'])
        row = next(item for item in decoded['values'] if item[0] == 'OldEmpty')
        self.assertEqual(row, ('OldEmpty', b'', winreg.REG_BINARY))
        self.pending.unlink()

    def test_record_for_current_process_refused(self):
        stamp, error = regguard._process_start_filetime(os.getpid())
        self.assertIsNotNone(stamp, error)
        record = self._dead_record()
        record['pid'], record['process_started'] = os.getpid(), stamp
        regguard._write_pending(self.pending, record)
        before = self.pending.read_bytes()
        with self.assertRaises(RuntimeError) as raised:
            with self._session():
                self.fail('this process recovered its own pending record')
        self.assertIn('this process', str(raised.exception))
        self.assertEqual(self.pending.read_bytes(), before)
        self.assertEqual(_open_value(self.key, 'General', 'Probe Marker')[0], 'keeper')
        self.pending.unlink()

    def test_reused_live_pid_recovers(self):
        sleeper = subprocess.Popen([sys.executable, '-B', '-c', 'import time; time.sleep(120)'],
                                   creationflags=CREATE_NO_WINDOW)
        try:
            stamp, _code, error = regguard._process_query(sleeper.pid)
            self.assertIsNotNone(stamp, error)
            record = self._dead_record()
            record['pid'], record['process_started'] = sleeper.pid, stamp
            regguard._write_pending(self.pending, record)
            with self._session():
                self.assertTrue(self._pid_running(sleeper.pid))
            self.assertFalse(self.pending.exists())
        finally:
            sleeper.kill()
            sleeper.wait(timeout=30)

    def test_register_process_appends_child(self):
        first = second = None
        try:
            with self._session():
                first, second = self._suspended(), self._suspended()
                regguard.register_run_process(first._handle, first.pid)
                regguard.register_run_process(second._handle, second.pid)
                record = json.loads(self.pending.read_text(encoding='utf-8'))
                self.assertEqual([child['pid'] for child in record['children']],
                                 [first.pid, second.pid])
                self.assertTrue(all(child['process_started'] > 2 ** 53 - 1
                                    for child in record['children']))
        finally:
            for process in (first, second):
                if process is not None:
                    if process.poll() is None:
                        process.kill()
                    process.wait(timeout=30)

    def test_child_dies_with_driver(self):
        self._start_child(mode='grandchild')
        record = json.loads(self.pending.read_text(encoding='utf-8'))
        child_pid = record['children'][0]['pid']
        self.assertTrue(self._pid_running(child_pid))
        self._kill_child()
        deadline = time.monotonic() + 30
        while self._pid_running(child_pid) and time.monotonic() < deadline:
            time.sleep(0.1)
        self.assertFalse(self._pid_running(child_pid))
        with self._session():
            pass
        self.assertFalse(self.pending.exists())

    def test_recovery_terminates_matching_child(self):
        sleeper = subprocess.Popen([sys.executable, '-B', '-c', 'import time; time.sleep(120)'],
                                   creationflags=CREATE_NO_WINDOW)
        job_name = regguard._test_job_prefix(self.key) + '-recovery'
        job = regguard._create_kill_job(job_name)
        try:
            kernel = ctypes.WinDLL('kernel32', use_last_error=True)
            kernel.AssignProcessToJobObject.argtypes = [w.HANDLE, w.HANDLE]
            if not kernel.AssignProcessToJobObject(job, sleeper._handle):
                raise ctypes.WinError(ctypes.get_last_error())
            stamp, _code, error = regguard._process_query(sleeper.pid)
            self.assertIsNotNone(stamp, error)
            record = self._dead_record()
            record.update(pid=sleeper.pid, process_started=stamp, job=job_name,
                          children=[{'pid': sleeper.pid, 'process_started': stamp}])
            regguard._write_pending(self.pending, record)
            with self._session():
                self.assertFalse(self._pid_running(sleeper.pid))
            self.assertFalse(self.pending.exists())
        finally:
            _close_handle(job)
            if sleeper.poll() is None:
                sleeper.kill()
            sleeper.wait(timeout=30)

    def test_pid_reuse_wrong_start_left_alone(self):
        sleeper = subprocess.Popen([sys.executable, '-B', '-c', 'import time; time.sleep(120)'],
                                   creationflags=CREATE_NO_WINDOW)
        try:
            stamp, _code, error = regguard._process_query(sleeper.pid)
            self.assertIsNotNone(stamp, error)
            record = self._dead_record()
            record['job'] = regguard._test_job_prefix(self.key) + '-missing'
            record['children'] = [{'pid': sleeper.pid, 'process_started': stamp + 1}]
            regguard._write_pending(self.pending, record)
            with self._session():
                self.assertTrue(self._pid_running(sleeper.pid))
        finally:
            sleeper.kill()
            sleeper.wait(timeout=30)

    def test_hidden_process_joins_job_before_resume(self):
        events = []

        class FakeProcess:
            def __init__(self, executable, directory, flags=0, arguments=()):
                events.append(('create', flags))
                self._handle, self.pid = 123, 456

            def terminate(self):
                events.append(('terminate', 0))

            def wait(self, timeout):
                events.append(('wait', timeout))

            def close(self):
                events.append(('close', 0))

        with mock.patch.object(regguard, 'register_run_process',
                               side_effect=lambda handle, pid: events.append(('assign', pid))), \
                mock.patch.object(regguard, '_resume_process',
                                  side_effect=lambda handle: events.append(('resume', handle))):
            process = regguard.hidden_process(FakeProcess, 'unused', 'unused')
        self.assertIsInstance(process, FakeProcess)
        self.assertEqual(events, [('create', 4), ('assign', 456), ('resume', 123)])

    def test_duplicate_job_name_refused(self):
        name = r'Global\AgeOfWondersRegistryGuardJobTestDuplicate-%d' % os.getpid()
        job = regguard._create_kill_job(name)
        try:
            with self.assertRaises(RuntimeError) as raised:
                regguard._create_kill_job(name)
            self.assertIn('already exists', str(raised.exception))
        finally:
            _close_handle(job)

    def test_debugger_jobs_nest(self):
        first = second = None
        jobs = []
        try:
            with self._session():
                first, second = self._suspended(), self._suspended()
                jobs = [regguard.nest_debugger_process(first._handle, first.pid),
                        regguard.nest_debugger_process(second._handle, second.pid)]
                run_pids = regguard._job_process_ids(regguard._run_job)
                self.assertIn(first.pid, run_pids)
                self.assertIn(second.pid, run_pids)
                self.assertEqual(regguard._job_process_ids(jobs[0]), [first.pid])
                self.assertEqual(regguard._job_process_ids(jobs[1]), [second.pid])
        finally:
            for process in (first, second):
                if process is not None:
                    if process.poll() is None:
                        process.kill()
                    process.wait(timeout=30)
            for job in jobs:
                _close_handle(job)

    def test_untracked_grandchild_drained(self):
        seen = {}
        grandchild = {}
        parent = None
        code = ('import subprocess, sys, time\n'
                'child = subprocess.Popen([sys.executable, "-B", "-c", '
                '"import time; time.sleep(60)"], creationflags=0x08000000)\n'
                'print(child.pid, flush=True)\n'
                'time.sleep(60)\n')

        def hook(outcome):
            seen['outcome'] = outcome
            seen['alive'] = self._pid_running(grandchild['pid'])

        try:
            with self._session(on_restored=hook):
                parent = subprocess.Popen([sys.executable, '-B', '-c', code],
                                          creationflags=CREATE_NO_WINDOW | 4,
                                          stdout=subprocess.PIPE, text=True)
                regguard.register_run_process(parent._handle, parent.pid)
                regguard._resume_process(parent._handle)
                grandchild['pid'] = int(_readline(parent.stdout, 30))
                grandchild['started'] = regguard._process_query(grandchild['pid'])[0]
                parent.kill()
                parent.wait(timeout=30)
                self.assertTrue(self._pid_running(grandchild['pid']))
            self.assertTrue(seen['outcome'])
            self.assertFalse(seen['alive'])
        finally:
            if parent is not None:
                if parent.poll() is None:
                    parent.kill()
                    parent.wait(timeout=30)
                parent.stdout.close()
            if grandchild.get('pid') and self._pid_running(grandchild['pid']):
                regguard._terminate_process(grandchild['pid'], grandchild['started'])

    def test_owner_change_after_restore_hook(self):
        seen = {}

        def hook(outcome):
            seen['outcome'] = outcome
            seen['pending'] = self.pending.exists()
            self._other_session()

        with self._session(on_restored=hook):
            _set_value(self.key, 'General', 'Probe Marker', winreg.REG_SZ, 'leaked')
        self.assertTrue(seen['outcome'])
        self.assertFalse(seen['pending'])
        _set_value(self.key, 'General', 'Probe Marker', winreg.REG_SZ, 'owner-change')
        with self._session():
            pass
        self.assertEqual(_open_value(self.key, 'General', 'Probe Marker')[0], 'owner-change')

    def test_bad_baselines_refused(self):
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, self.key + '\\General', 0,
                            winreg.KEY_SET_VALUE | regguard.VIEW) as handle:
            winreg.DeleteValue(handle, 'Root Directory')
        with self.assertRaises(RuntimeError) as raised:
            with self._session():
                pass
        self.assertIn('The value is missing', str(raised.exception))
        _set_value(self.key, 'General', 'Root Directory', winreg.REG_DWORD, 42)
        with self.assertRaises(RuntimeError) as raised:
            with self._session():
                pass
        self.assertIn('The value is not text', str(raised.exception))
        empty = self.root / 'empty'
        empty.mkdir()
        _set_value(self.key, 'General', 'Root Directory', winreg.REG_SZ, str(empty))
        with self.assertRaises(RuntimeError) as raised:
            with self._session():
                pass
        self.assertIn('does not contain AoW.exe', str(raised.exception))
        self.assertFalse(self.pending.exists())

    def test_obj_and_git_baselines_refused(self):
        for name, marker in (('obj', None), ('repo', '.git')):
            folder = self.root / name / 'game'
            folder.mkdir(parents=True)
            if marker:
                (folder / marker).mkdir()
            (folder / 'AoW.exe').write_bytes(b'')
            _set_value(self.key, 'General', 'Root Directory', winreg.REG_SZ, str(folder))
            with self.assertRaises(RuntimeError):
                with self._session():
                    pass
        self.assertFalse(self.pending.exists())

    def test_expand_sz_baseline(self):
        variable = 'REGGUARD_TEST_GAME'
        with mock.patch.dict(os.environ, {variable: str(self.game)}):
            _set_value(self.key, 'General', 'Root Directory', winreg.REG_EXPAND_SZ,
                       '%' + variable + '%')
            with self._session():
                pass
        self.assertFalse(self.pending.exists())

    def test_directory_check_after_restore_refuses(self):
        try:
            with self.assertRaises(RuntimeError) as raised:
                with self._session():
                    os.remove(self.game / 'AoW.exe')
            self.assertIn('does not contain AoW.exe', str(raised.exception))
            self.assertTrue(self.pending.exists())
            self.assertEqual(_open_value(self.key, 'General', 'Probe Marker')[0], 'keeper')
        finally:
            (self.game / 'AoW.exe').write_bytes(b'')
        self._other_session()
        self.assertFalse(self.pending.exists())

    def test_failing_pending_unlink_keeps_snapshot(self):
        original = Path.unlink
        pending = self.pending

        def fake_unlink(path):
            if Path(path) == pending:
                raise PermissionError('denied for test')
            return original(path)

        outcomes = []
        with mock.patch.object(Path, 'unlink', fake_unlink):
            with self.assertRaises(PermissionError):
                with self._session(on_restored=outcomes.append):
                    _set_value(self.key, 'General', 'Probe Marker', winreg.REG_SZ, 'leaked')
        self.assertEqual(len(outcomes), 1)
        self.assertFalse(bool(outcomes[0]))
        self.assertTrue(self.pending.exists())
        self.assertEqual(_open_value(self.key, 'General', 'Probe Marker')[0], 'keeper')
        self._other_session()
        self.assertFalse(self.pending.exists())

    def test_malformed_pending_refused(self):
        samples = [b'{', b'\xff\xfe\x00', b'[]\n', b'{"pid": 1}\n']
        base = self._dead_record()

        def variant(mutate):
            record = json.loads(json.dumps(base))
            mutate(record)
            return (json.dumps(record) + '\n').encode('utf-8')

        samples += [
            variant(lambda r: r.update(key=1)),
            variant(lambda r: r.pop('key')),
            variant(lambda r: r.update(pid='4')),
            variant(lambda r: r.update(pid=4.0)),
            variant(lambda r: r.update(pid=True)),
            variant(lambda r: r.pop('snapshot')),
            variant(lambda r: r.update(snapshot={'values': [], 'children': {'Bad': None}})),
            variant(lambda r: r['snapshot'].pop('values')),
            variant(lambda r: r['snapshot'].pop('children')),
            variant(lambda r: r['snapshot'].update(values={})),
            variant(lambda r: r['snapshot'].update(children=[])),
            variant(lambda r: r['snapshot']['values'].append(['Short', 1])),
            variant(lambda r: r['snapshot']['values'].append(['Long', 1, 1, 1])),
            variant(lambda r: r['snapshot']['values'].append([1, 'x', 1])),
            variant(lambda r: r['snapshot']['values'].append(['Text', 1, 1])),
            variant(lambda r: r['snapshot']['values'].append(['Expand', 1, 2])),
            variant(lambda r: r['snapshot']['values'].append(['Multi', [1], 7])),
            variant(lambda r: r['snapshot']['values'].append(['Multi', 'x', 7])),
            variant(lambda r: r['snapshot']['values'].append(['Count', '7', 4])),
            variant(lambda r: r['snapshot']['values'].append(['Neg', -1, 4])),
            variant(lambda r: r['snapshot']['values'].append(['Big', 2 ** 32, 4])),
            variant(lambda r: r['snapshot']['values'].append(['Bool', True, 4])),
            variant(lambda r: r['snapshot']['values'].append(['BigQ', 2 ** 64, 11])),
            variant(lambda r: r['snapshot']['values'].append(['NegQ', -1, 11])),
            variant(lambda r: r['snapshot']['values'].append(['Odd', {'hex': '0'}, 3])),
            variant(lambda r: r['snapshot']['values'].append(['Bad', {'hex': 'zz'}, 3])),
            variant(lambda r: r['snapshot']['values'].append(['Bad', {'hex': 1}, 3])),
            variant(lambda r: r['snapshot']['values'].append(['Bad', {'hex': '', 'x': 1}, 3])),
            variant(lambda r: r['snapshot']['values'].append(['Bad', '00', 3])),
            variant(lambda r: r['snapshot']['values'].append(['NegKind', None, -1])),
            variant(lambda r: r['snapshot']['values'].append(['HugeKind', {'hex': ''}, 2 ** 32])),
            variant(lambda r: r['snapshot']['values'].append(['BoolKind', None, True])),
            variant(lambda r: r['snapshot']['values'].append(['StringKind', None, '3'])),
            variant(lambda r: r.update(children='ab')),
            variant(lambda r: r.update(children=[1])),
            variant(lambda r: r.update(children=[{'process_started': 1}])),
            variant(lambda r: r.update(children=[{'pid': 4}])),
            variant(lambda r: r.update(children=[{'pid': '4', 'process_started': 1}])),
            variant(lambda r: r.update(children=[{'pid': 4, 'process_started': True}])),
            variant(lambda r: r.update(process_started='1')),
            variant(lambda r: r.update(process_started=True)),
            variant(lambda r: r.update(job=1)),
        ]
        original = regguard._canonical_node(regguard.registry_snapshot(self.key))
        for sample in samples:
            with self.subTest(sample=sample[:160]):
                self.pending.write_bytes(sample)
                before = self.pending.read_bytes()
                with self.assertRaises(RuntimeError) as raised:
                    with self._session():
                        self.fail('a run started from a malformed pending file')
                self.assertTrue('malformed' in str(raised.exception)
                                or 'unreadable' in str(raised.exception))
                self.assertIn('HKCU\\' + self.key, str(raised.exception))
                self.assertIn(self.run_mutex, str(raised.exception))
                self.assertEqual(self.pending.read_bytes(), before)
                self.assertEqual(regguard._canonical_node(regguard.registry_snapshot(self.key)), original)
        self.pending.write_text('{}\n', encoding='utf-8', newline='\n')
        with mock.patch.object(Path, 'open', side_effect=OSError('denied for test')):
            with self.assertRaises(RuntimeError) as raised:
                with self._session():
                    pass
        self.assertIn('unreadable', str(raised.exception))
        self.pending.unlink()

    def test_test_namespace_is_required_for_custom_names(self):
        with self.assertRaises(ValueError):
            with regguard.registry_session(self.key, pending_path=self.pending,
                                           mutex_name=self.mutex, run_mutex_name=self.run_mutex):
                pass
        with mock.patch.object(regguard, '_mutex_acquire') as acquire:
            with self.assertRaises(ValueError):
                with regguard.registry_session(self.key, pending_path=self.pending,
                                               mutex_name='invalid-sentinel',
                                               run_mutex_name=self.run_mutex, test_mode=True):
                    pass
        acquire.assert_not_called()


    def test_native_values_are_normalized_before_publication(self):
        _set_raw_value(self.key, 'Native', 'HighBit', 0x80000000, b'\x01\x02')
        _set_raw_value(self.key, 'Native', 'UnsignedMax', 0xffffffff, b'\x03\x04')
        _set_raw_value(self.key, 'Native', 'EmptyMulti', winreg.REG_MULTI_SZ, b'\x00\x00')
        _set_raw_value(self.key, 'Native', 'EmptyBytes', winreg.REG_BINARY, b'')
        with self._session():
            record = regguard._read_pending(self.pending)
            rows = {row[0]: row for row in record['snapshot']['children']['Native']['values']}
            self.assertEqual(rows['HighBit'][2], 0x80000000)
            self.assertEqual(rows['UnsignedMax'][2], 0xffffffff)
            self.assertEqual(rows['EmptyMulti'][1], [])
            self.assertEqual(rows['EmptyBytes'][1], {'hex': ''})
        restored = regguard._read_pending(self.pending) if self.pending.exists() else None
        self.assertIsNone(restored)

    def test_unsigned_peer_values_restore_and_compare(self):
        saved = regguard.registry_snapshot(self.key)
        saved['values'].extend([
            ('HighBit', b'\x01\x02', 0x80000000),
            ('UnsignedMax', b'\x03\x04', 0xffffffff),
            ('EmptyMulti', [], winreg.REG_MULTI_SZ),
            ('EmptyBytes', b'', winreg.REG_BINARY),
        ])
        regguard.registry_restore(self.key, saved)
        current = regguard.registry_snapshot(self.key)
        self.assertEqual(regguard._canonical_node(current), regguard._canonical_node(saved))
        self.assertTrue(regguard._restored_equal(self.key, saved))

    def test_invalid_records_have_no_recovery_effects(self):
        base = self._dead_record()

        def encoded(mutate=None, raw=None):
            if raw is not None:
                return raw.encode('utf-8')
            record = json.loads(json.dumps(base))
            mutate(record)
            return (json.dumps(record) + '\n').encode('utf-8')

        samples = [
            encoded(lambda r: r['snapshot']['children'].update({'A\\B': {'values': [], 'children': {}}})),
            encoded(lambda r: r['snapshot']['children'].update({'': {'values': [], 'children': {}}})),
            encoded(lambda r: r['snapshot']['values'].append(['Text', 'bad\x00value', 1])),
            encoded(raw='{"pid": 4, "key": ' + json.dumps(self.key)
                    + ', "worktree": NaN, "snapshot": null}\n'),
            encoded(raw='{"pid": 4, "key": ' + json.dumps(self.key)
                    + ', "worktree": "\\ud800", "snapshot": null}\n'),
            encoded(raw='{"pid": 4, "key": ' + json.dumps(self.key)
                    + ', "display": 1e999, "snapshot": null}\n'),
        ]
        for sample in samples:
            with self.subTest(sample=sample[:100]):
                self.pending.write_bytes(sample)
                _set_value(self.key, 'General', 'Probe Marker', winreg.REG_SZ, 'different-live-marker')
                with mock.patch.object(regguard, '_drain_recorded_job') as drain, \
                        mock.patch.object(regguard, '_terminate_process') as terminate, \
                        mock.patch.object(regguard, 'registry_restore') as restore, \
                        mock.patch.object(Path, 'unlink') as unlink:
                    with self.assertRaises(RuntimeError) as raised:
                        with self._session():
                            self.fail('invalid recovery record started a session')
                self.assertIn('HKCU\\' + self.key, str(raised.exception))
                self.assertNotIn('regguard.registry_restore', str(raised.exception))
                drain.assert_not_called()
                terminate.assert_not_called()
                restore.assert_not_called()
                unlink.assert_not_called()
                self.assertEqual(self.pending.read_bytes(), sample)
                self.assertEqual(_open_value(self.key, 'General', 'Probe Marker')[0],
                                 'different-live-marker')
                if self.pending.exists():
                    self.pending.unlink()
                _seed(self.key, self.game)

    def test_test_recovery_targets_are_validated_before_effects(self):
        variants = []
        outside = self._dead_record()
        outside['key'] = 'Software\\OutsideRegistryGuardTestNamespace'
        variants.append(outside)
        bad_job = self._dead_record()
        bad_job['job'] = 'invalid-job-sentinel'
        variants.append(bad_job)
        bad_child = self._dead_record()
        bad_child['children'] = [{'pid': 123, 'process_started': 456}]
        variants.append(bad_child)
        for record in variants:
            with self.subTest(key=record['key'], job=record.get('job')):
                sample = (json.dumps(record) + '\n').encode('utf-8')
                self.pending.write_bytes(sample)
                with mock.patch.object(regguard, '_drain_recorded_job') as drain, \
                        mock.patch.object(regguard, '_child_matches_live_process', return_value=True), \
                        mock.patch.object(regguard, '_terminate_process') as terminate, \
                        mock.patch.object(regguard, 'registry_restore') as restore, \
                        mock.patch.object(Path, 'unlink') as unlink:
                    with self.assertRaises(RuntimeError) as raised:
                        with self._session():
                            self.fail('out-of-scope recovery started a session')
                before = self.pending.read_bytes()
                self.pending.unlink()
                self.assertNotIn('regguard.registry_restore', str(raised.exception))
                drain.assert_not_called()
                terminate.assert_not_called()
                restore.assert_not_called()
                unlink.assert_not_called()
                self.assertEqual(before, sample)

    def _process_kernel(self, stamp, exit_codes=(259, 0), wait_result=0, open_error=0):
        kernel = mock.Mock()
        handle = 999
        kernel.OpenProcess.return_value = None if open_error else handle
        if open_error:
            ctypes.set_last_error(open_error)
        codes = iter(exit_codes)

        def process_times(_handle, created, _exited, _kernel, _user):
            created._obj.dwLowDateTime = stamp & 0xffffffff
            created._obj.dwHighDateTime = stamp >> 32
            return 1

        def exit_code(_handle, target):
            target._obj.value = next(codes)
            return 1

        kernel.GetProcessTimes.side_effect = process_times
        kernel.GetExitCodeProcess.side_effect = exit_code
        kernel.TerminateProcess.return_value = 1
        kernel.WaitForSingleObject.return_value = wait_result
        kernel.CloseHandle.return_value = 1
        return kernel

    def test_terminate_handle_rechecks_process_identity(self):
        kernel = self._process_kernel(222, exit_codes=(259, 259, 0))
        with mock.patch.object(regguard.ctypes, 'WinDLL', return_value=kernel):
            self.assertTrue(regguard._terminate_process(123, 111))
        kernel.TerminateProcess.assert_not_called()

    def test_terminate_open_errors_and_timeout(self):
        for error, expected in ((5, False), (87, True)):
            kernel = self._process_kernel(111, open_error=error)
            with mock.patch.object(regguard.ctypes, 'WinDLL', return_value=kernel):
                self.assertEqual(regguard._terminate_process(123, 111), expected)
        kernel = self._process_kernel(111, exit_codes=(259, 259), wait_result=0x102)
        with mock.patch.object(regguard.ctypes, 'WinDLL', return_value=kernel):
            self.assertFalse(regguard._terminate_process(123, 111))
        kernel.TerminateProcess.assert_called_once_with(999, 1)
        kernel.WaitForSingleObject.assert_called_once_with(999, 5000)

    def test_output_root_reserves_pending_and_temporary_paths(self):
        output = self.root / 'output'
        pending = output / 'registry-before.json'
        pending.parent.mkdir(parents=True)
        with self.assertRaises(RuntimeError) as raised:
            with regguard.registry_session(self.key, pending_path=pending, mutex_name=self.mutex,
                                           run_mutex_name=self.run_mutex, output_roots=(output,),
                                           test_mode=True):
                self.fail('session output collided with the pending file')
        self.assertIn('output', str(raised.exception))
        self.assertFalse(pending.exists())
        self.assertFalse(Path(str(pending) + '.tmp').exists())
        self.assertEqual(_open_value(self.key, 'General', 'Probe Marker')[0], 'keeper')
        aliased = Path('\\\\?\\' + str(pending))
        with self.assertRaises(RuntimeError):
            regguard._validate_output_roots(aliased, (output,))

    def test_first_publication_does_not_replace_late_record(self):
        pending = self.root / 'late.json'
        first = self._dead_record()
        late = self._dead_record()
        late['pid'] = 99
        late_bytes = (json.dumps(late, indent=2) + '\n').encode('utf-8')
        real_move = regguard._move_file_write_through
        inserted = []

        def interfere(source, destination, replace):
            if not inserted:
                Path(destination).write_bytes(late_bytes)
                inserted.append(True)
            return real_move(source, destination, replace)

        with mock.patch.object(regguard, '_move_file_write_through', side_effect=interfere):
            with self.assertRaises(OSError):
                regguard._write_pending(pending, first)
        self.assertTrue(inserted)
        self.assertEqual(pending.read_bytes(), late_bytes)

    def test_recovery_checks_directories_before_delete(self):
        regguard._write_pending(self.pending, self._dead_record())
        _set_value(self.key, 'General', 'Probe Marker', winreg.REG_SZ, 'changed')
        os.remove(self.game / 'AoW.exe')
        try:
            with self.assertRaises(RuntimeError) as raised:
                with self._session():
                    self.fail('session started without the saved installation marker')
            self.assertIn('does not contain AoW.exe', str(raised.exception))
            self.assertTrue(self.pending.exists())
            self.assertEqual(_open_value(self.key, 'General', 'Probe Marker')[0], 'keeper')
        finally:
            (self.game / 'AoW.exe').write_bytes(b'')
        self._other_session()
        self.assertFalse(self.pending.exists())

    def test_exit_compares_only_immutable_entry_snapshot(self):
        original_restore = regguard.registry_restore

        def incomplete_restore(key, node):
            if key == self.key:
                return
            return original_restore(key, node)

        try:
            with mock.patch.object(regguard, 'registry_restore', side_effect=incomplete_restore):
                with self.assertRaises(RuntimeError):
                    with self._session():
                        _set_value(self.key, 'General', 'Probe Marker', winreg.REG_SZ, 'changed')
            self.assertTrue(self.pending.exists())
        finally:
            if self.pending.exists():
                self._other_session()

    def test_before_persist_cannot_start_recursive_session(self):
        seen = []

        def callback():
            try:
                with self._session():
                    seen.append('entered')
            except RuntimeError as exc:
                seen.append(str(exc))

        with self._session(before_persist=callback):
            pass
        self.assertEqual(len(seen), 1)
        self.assertIn('already holds', seen[0])

        def video_refusal():
            raise RuntimeError('video settings are unusable')

        with self.assertRaises(RuntimeError) as raised:
            with self._session(before_persist=video_refusal):
                pass
        self.assertIn('HKCU\\' + self.key, str(raised.exception))
        self.assertIn(self.run_mutex, str(raised.exception))

    def test_entry_guard_exit_failure_cleans_ownership_and_file(self):
        original = regguard._registry_mutex

        def failing_exit(*args):
            @contextlib.contextmanager
            def wrapped():
                with original(*args):
                    yield
                raise RuntimeError('injected guard exit failure')
            return wrapped()

        try:
            with mock.patch.object(regguard, '_registry_mutex', side_effect=failing_exit):
                with self.assertRaises(RuntimeError):
                    with self._session():
                        self.fail('session yielded after guard exit failure')
            self.assertFalse(self.pending.exists())
            seen = {}

            def probe():
                handle, result = regguard._mutex_acquire(self.run_mutex, 0)
                seen['result'] = result
                if result == 0x102:
                    regguard._mutex_close(handle)
                else:
                    regguard._mutex_release(handle)

            thread = threading.Thread(target=probe)
            thread.start()
            thread.join(10)
            self.assertIn(seen['result'], (0, 0x80))
        finally:
            regguard._run_job_close()
            regguard._clear_session_state(self.key, self.pending)
            if self.pending.exists():
                self.pending.unlink()

    def test_post_publication_failure_removes_only_own_record(self):
        original = regguard._write_pending

        def fail_after_publish(path, record):
            original(path, record)
            raise RuntimeError('injected post-publication failure')

        with mock.patch.object(regguard, '_write_pending', side_effect=fail_after_publish):
            with self.assertRaises(RuntimeError):
                with self._session():
                    self.fail('session yielded after publication failure')
        self.assertFalse(self.pending.exists())
        seen = {}

        def probe():
            handle, result = regguard._mutex_acquire(self.run_mutex, 0)
            seen['result'] = result
            if result == 0x102:
                regguard._mutex_close(handle)
            else:
                regguard._mutex_release(handle)

        thread = threading.Thread(target=probe)
        thread.start()
        thread.join(10)
        self.assertIn(seen['result'], (0, 0x80))

    def test_successor_at_hook_keeps_independent_session(self):
        entered = threading.Event()
        release = threading.Event()
        seen = {}
        errors = []

        def hook(_outcome):
            def successor():
                try:
                    with self._session():
                        seen['job'] = regguard._run_job
                        seen['name'] = regguard._run_job_name
                        entered.set()
                        release.wait(30)
                except BaseException as exc:
                    errors.append(exc)
                    entered.set()

            thread = threading.Thread(target=successor)
            thread.start()
            self.assertTrue(entered.wait(10))
            seen['thread'] = thread

        try:
            with self._session(on_restored=hook):
                pass
            self.assertIsNotNone(seen.get('job'))
            self.assertIs(regguard._run_job, seen['job'])
            self.assertTrue(regguard._session_held)
        finally:
            release.set()
            if seen.get('thread') is not None:
                seen['thread'].join(30)
        self.assertEqual(errors, [])

    def test_after_drain_callback_precedes_restore_and_pending_delete(self):
        events = []
        with mock.patch.object(regguard, '_drain_job', side_effect=lambda *args: events.append('drain')), \
                mock.patch.object(regguard, 'registry_restore',
                                  side_effect=lambda *args: events.append('restore')):
            with self._session(after_drain=lambda: events.append('local-restore')):
                events.append('body')
        self.assertEqual(events, ['body', 'drain', 'local-restore', 'restore'])
        self.assertFalse(self.pending.exists())

    def test_directory_checks_use_absolute_expanded_path(self):
        folder = self.root / 'ObJ' / 'game'
        folder.mkdir(parents=True)
        (folder / 'AoW.exe').write_bytes(b'')
        previous = Path.cwd()
        try:
            os.chdir(folder)
            problems = regguard._baseline_problems('.')
        finally:
            os.chdir(previous)
        self.assertIn('The folder is inside a directory named obj.', problems)
        with mock.patch.dict(os.environ, {'AOW_RECOVERY_ROOT': str(self.root)}):
            problems = regguard._baseline_problems(str(self.game))
        self.assertIn('The folder is inside a git repository or worktree.', problems)

    def test_directory_ancestry_errors_are_refusals(self):
        with mock.patch.object(Path, 'exists', side_effect=OSError('ancestry unavailable')):
            with self.assertRaises(RuntimeError) as raised:
                regguard._baseline_problems(str(self.game))
        self.assertIn('ancestry', str(raised.exception))


    def test_local_restore_failure_still_restores_game_and_keeps_pending(self):
        def fail_local():
            raise RuntimeError('injected local restore failure')

        try:
            with self.assertRaises(RuntimeError) as raised:
                with self._session(after_drain=fail_local):
                    _set_value(self.key, 'General', 'Probe Marker', winreg.REG_SZ, 'changed')
            self.assertIn('local', str(raised.exception))
            self.assertEqual(_open_value(self.key, 'General', 'Probe Marker')[0], 'keeper')
            self.assertTrue(self.pending.exists())
        finally:
            if self.pending.exists():
                self._other_session()
        try:
            with self.assertRaises(RuntimeError):
                with self._session(after_drain=lambda: False):
                    _set_value(self.key, 'General', 'Probe Marker', winreg.REG_SZ, 'changed-again')
            self.assertEqual(_open_value(self.key, 'General', 'Probe Marker')[0], 'keeper')
            self.assertTrue(self.pending.exists())
        finally:
            if self.pending.exists():
                self._other_session()

    def test_failed_first_rename_never_unlinks_destination(self):
        def fail_rename(source, destination, replace):
            shutil.copyfile(source, destination)
            raise FileExistsError(183, 'injected existing destination')

        try:
            with mock.patch.object(regguard, '_move_file_write_through', side_effect=fail_rename):
                with self.assertRaises(FileExistsError):
                    with self._session():
                        self.fail('session yielded after failed first publication')
            self.assertTrue(self.pending.exists())
        finally:
            if self.pending.exists():
                self.pending.unlink()

    def test_yielded_snapshot_is_a_deep_copy(self):
        try:
            with self._session() as saved:
                saved[self.key]['children']['General']['values'] = []
        except RuntimeError:
            pass
        try:
            marker = _open_value(self.key, 'General', 'Probe Marker')[0]
        except FileNotFoundError:
            marker = None
        self.assertEqual(marker, 'keeper')
        self.assertFalse(self.pending.exists())

    def test_fixture_rejects_unregistered_live_recovery_child(self):
        record = self._dead_record()
        record['job'] = regguard.TEST_JOB_PREFIX + '-unbound-fixture'
        record['children'] = [{'pid': 123, 'process_started': 456}]
        self.pending.write_text(json.dumps(record) + '\n', encoding='utf-8')
        with mock.patch.object(regguard, '_drain_recorded_job') as drain, \
                mock.patch.object(regguard, '_child_matches_live_process', return_value=True), \
                mock.patch.object(regguard, '_terminate_process', return_value=True) as terminate, \
                mock.patch.object(regguard, 'registry_restore'):
            with self.assertRaises(RuntimeError):
                with self._session():
                    self.fail('unverifiable child entered recovery')
        drain.assert_not_called()
        terminate.assert_not_called()
        self.pending.unlink()

    def test_literal_forward_slash_is_one_registry_component(self):
        _set_value(self.key, 'One/Two', 'Value', winreg.REG_SZ, 'keeper')
        error = None
        try:
            with self._session():
                record = regguard._read_pending(self.pending)
                self.assertIn('One/Two', record['snapshot']['children'])
        except RuntimeError as exc:
            error = exc
        self.assertIsNone(error)
        self.assertFalse(self.pending.exists())

    def test_release_failure_cannot_retire_successor(self):
        entered = threading.Event()
        release = threading.Event()
        seen = {}
        errors = []
        armed = []
        failed = []
        scheduled = []
        original_release = regguard._mutex_release
        original_guard = regguard._registry_mutex

        def flaky_release(handle, *args):
            seen.setdefault('release_states', []).append((args, regguard._session_held))
            original_release(handle)
            if armed and not failed:
                failed.append(True)
                raise RuntimeError('injected release failure')

        def interleaving_guard(*args):
            @contextlib.contextmanager
            def wrapped():
                try:
                    with original_guard(*args):
                        yield
                finally:
                    if armed and not scheduled:
                        scheduled.append(True)

                        def successor():
                            try:
                                with self._session():
                                    seen['job'] = regguard._run_job
                                    seen['pending'] = regguard._run_pending_path
                                    entered.set()
                                    release.wait(30)
                            except BaseException as exc:
                                errors.append(exc)
                                entered.set()

                        thread = threading.Thread(target=successor)
                        thread.start()
                        seen['thread'] = thread
                        self.assertTrue(entered.wait(10))
            return wrapped()

        try:
            with mock.patch.object(regguard, '_mutex_release', side_effect=flaky_release), \
                    mock.patch.object(regguard, '_registry_mutex', side_effect=interleaving_guard):
                with self.assertRaises(RuntimeError):
                    with self._session():
                        armed.append(True)
            self.assertIsNotNone(seen.get('job'), (seen, errors, regguard._run_job,
                                                   regguard._run_pending_path, regguard._session_held))
            self.assertIs(regguard._run_job, seen['job'])
            self.assertIs(regguard._run_pending_path, seen['pending'])
            self.assertTrue(regguard._session_held)
        finally:
            release.set()
            if seen.get('thread') is not None:
                seen['thread'].join(30)
        self.assertEqual(errors, [])

    def test_containment_and_directory_kind_expansion_boundaries(self):
        self.assertTrue(regguard._path_is_under(self.game, Path(self.game.anchor)))
        with mock.patch.dict(os.environ, {'REGGUARD_DIR': str(self.game)}):
            problems = regguard._baseline_problems('%REGGUARD_DIR%')
        self.assertIn('The folder does not contain AoW.exe.', problems)
        _set_value(self.key, 'General', 'Root Directory', winreg.REG_EXPAND_SZ, '%REGGUARD_FIRST%')
        with mock.patch.dict(os.environ, {'REGGUARD_FIRST': '%REGGUARD_SECOND%',
                                          'REGGUARD_SECOND': str(self.game)}):
            with self.assertRaises(RuntimeError) as raised:
                regguard.assert_game_directories(self.key)
        self.assertIn('does not contain AoW.exe', str(raised.exception))
        _set_value(self.key, 'General', 'Root Directory', winreg.REG_SZ, str(self.game))

    def test_generated_record_error_uses_active_test_context(self):
        record = self._dead_record()
        record['snapshot']['children'][''] = {'values': [], 'children': {}}
        with mock.patch.object(regguard, '_pending_record', return_value=record):
            with self.assertRaises(RuntimeError) as raised:
                with self._session():
                    self.fail('invalid generated record started a session')
        self.assertIn(self.run_mutex, str(raised.exception))
        self.assertNotIn(regguard.RUN_MUTEX_NAME, str(raised.exception))


    def test_exit_guard_timeout_preserves_pending_and_reports(self):
        outcomes = []
        original_acquire = regguard._mutex_acquire

        def timeout(name, milliseconds, *args):
            if regguard._registry_lease and args and args[0] == 'exit.guard':
                return None, 0x102
            return original_acquire(name, milliseconds, *args)

        try:
            with mock.patch.object(regguard, '_mutex_acquire', side_effect=timeout):
                with self.assertRaises(RuntimeError) as raised:
                    with self._session(on_restored=outcomes.append):
                        _set_value(self.key, 'General', 'Probe Marker', winreg.REG_SZ, 'dirty')
            self.assertTrue(self.pending.exists(), (str(raised.exception), outcomes))
            self.assertEqual(_open_value(self.key, 'General', 'Probe Marker')[0], 'dirty')
            self.assertEqual(len(outcomes), 1)
            self.assertFalse(bool(outcomes[0]))
        finally:
            if self.pending.exists():
                self._other_session()

    def test_job_close_exception_still_retires_and_reports(self):
        outcomes = []
        original = regguard._mutex_close

        def fail_close(handle, *args):
            original(handle)
            if args and args[0] == 'job':
                raise OSError('injected close failure')

        try:
            with mock.patch.object(regguard, '_mutex_close', side_effect=fail_close):
                with self.assertRaises(OSError):
                    with self._session(on_restored=outcomes.append):
                        pass
            self.assertFalse(regguard._session_held)
            self.assertIsNone(regguard._registry_lease)
            self.assertIsNone(regguard._run_pending_path)
            self.assertEqual(len(outcomes), 1)
        finally:
            regguard._clear_session_state(self.key, self.pending)
            if self.pending.exists():
                self.pending.unlink()

    def test_foreign_pending_cannot_be_rewritten_or_deleted(self):
        foreign_record = self._dead_record()
        foreign_record['pid'] = 99
        foreign = self.root / 'foreign.json'
        foreign.write_text(json.dumps(foreign_record, indent=2) + '\n', encoding='utf-8')
        foreign_bytes = foreign.read_bytes()
        try:
            with self.assertRaises(RuntimeError):
                with self._session():
                    os.replace(foreign, self.pending)
                    with mock.patch.object(regguard, '_process_query', return_value=(456, 259, 0)):
                        regguard._record_run_child(123)
            self.assertTrue(self.pending.exists())
            self.assertEqual(self.pending.read_bytes(), foreign_bytes)
        finally:
            if self.pending.exists():
                self.pending.unlink()
        foreign.write_bytes(foreign_bytes)
        try:
            with self.assertRaises(RuntimeError):
                with self._session():
                    os.replace(foreign, self.pending)
            self.assertTrue(self.pending.exists())
            self.assertEqual(self.pending.read_bytes(), foreign_bytes)
        finally:
            if self.pending.exists():
                self.pending.unlink()

    def test_in_place_content_change_is_not_owned(self):
        with self.assertRaises(RuntimeError):
            with self._session() as saved:
                record = regguard._read_pending(self.pending)
                record['pid'] = 99
                record['snapshot']['children']['General']['values'] = [
                    row for row in record['snapshot']['children']['General']['values']
                    if row[0] != 'Probe Marker']
                self.pending.write_text(json.dumps(record, indent=2) + '\n', encoding='utf-8')
                before = self.pending.read_bytes()
                regguard._record_run_child(os.getpid())
        self.assertEqual(self.pending.read_bytes(), before)

    def test_junction_and_hardlink_output_aliases_are_refused(self):
        import _winapi
        copy = self.root / 'copy'
        copy.mkdir()
        target = self.root / 'saves'
        target.mkdir()
        link = copy / 'Save'
        _winapi.CreateJunction(str(target), str(link))
        pending = target / 'autosave.asg'
        try:
            with self.assertRaises(RuntimeError):
                regguard._validate_output_roots(pending, (copy,))
        finally:
            link.rmdir()
        prior = copy / 'prior.asg'
        prior.write_bytes(b'prior save')
        temporary = self.pending.with_name(self.pending.name + '.tmp')
        temporary.hardlink_to(prior)
        with self.assertRaises(RuntimeError):
            regguard._validate_output_roots(self.pending, (copy,))
        temporary.unlink()

    def test_temporary_create_never_truncates_existing_alias(self):
        copy = self.root / 'copy'
        copy.mkdir()
        prior = copy / 'prior.asg'
        prior.write_bytes(b'prior save')
        temporary = self.pending.with_name(self.pending.name + '.tmp')
        temporary.hardlink_to(prior)
        try:
            regguard._write_pending(self.pending, self._dead_record())
            self.assertEqual(prior.read_bytes(), b'prior save')
        finally:
            temporary.unlink(missing_ok=True)
            self.pending.unlink(missing_ok=True)

    def test_transient_child_query_never_authorizes_termination(self):
        record = self._dead_record()
        record['job'] = regguard._test_job_prefix(self.key) + '-999-1'
        record['children'] = [{'pid': 123, 'process_started': 456}]
        self.pending.write_text(json.dumps(record) + '\n', encoding='utf-8')
        with mock.patch.object(regguard, '_open_named_job', return_value=None), \
                mock.patch.object(regguard, '_process_query',
                                  side_effect=[(None, None, 5), (111, 259, 0), (456, 259, 0)]), \
                mock.patch.object(regguard, '_terminate_process', return_value=True) as terminate, \
                mock.patch.object(regguard, 'registry_restore', side_effect=RuntimeError('stop')):
            with self.assertRaises(RuntimeError):
                with self._session():
                    self.fail('transiently queryable child entered recovery')
        terminate.assert_not_called()
        self.pending.unlink()

    def test_outcome_preserves_independent_results_and_original_error(self):
        outcomes = []

        def fail_local():
            raise OSError('original local failure')

        try:
            with self.assertRaises(OSError):
                with self._session(after_drain=fail_local, on_restored=outcomes.append):
                    _set_value(self.key, 'General', 'Probe Marker', winreg.REG_SZ, 'changed')
            self.assertEqual(_open_value(self.key, 'General', 'Probe Marker')[0], 'keeper')
            self.assertEqual(len(outcomes), 1)
            outcome = outcomes[0]
            self.assertEqual(getattr(outcome, 'game', None), 'verified')
            self.assertEqual(getattr(outcome, 'local', None), 'failed')
            self.assertFalse(bool(outcome))
            self.assertIn('original local failure', str(getattr(outcome, 'error', '')))
        finally:
            if self.pending.exists():
                self._other_session()
        try:
            def bad_report(_outcome):
                raise RuntimeError('reporting failed')

            with self.assertRaises(OSError) as raised:
                with self._session(after_drain=fail_local, on_restored=bad_report):
                    pass
            self.assertIn('original local failure', str(raised.exception))
            self.assertIn('reporting failed', '\n'.join(raised.exception.__notes__))
        finally:
            if self.pending.exists():
                self._other_session()


    def test_trailing_dot_output_component_is_refused(self):
        root = self.root / 'out.'
        pending = self.root / 'out' / 'registry-before.json'
        with self.assertRaises(RuntimeError):
            regguard._validate_output_roots(pending, (root,))
        self.assertFalse(root.exists())
        self.assertFalse(pending.exists())

    def test_denied_self_record_is_refused_without_effects(self):
        record = self._dead_record()
        record['pid'] = os.getpid()
        record['process_started'] = regguard._process_query(os.getpid())[0]
        self.pending.write_text(json.dumps(record) + '\n', encoding='utf-8')
        _set_value(self.key, 'General', 'Probe Marker', winreg.REG_SZ, 'dirty')
        with mock.patch.object(regguard, '_process_query', return_value=(None, None, 5)), \
                mock.patch.object(regguard, 'registry_restore') as restore, \
                mock.patch.object(Path, 'unlink') as unlink:
            with self.assertRaises(RuntimeError):
                with self._session():
                    self.fail('uncertain self record entered recovery')
        restore.assert_not_called()
        unlink.assert_not_called()
        self.assertEqual(_open_value(self.key, 'General', 'Probe Marker')[0], 'dirty')
        self.pending.unlink()

    def test_fault_paths_close_native_handles(self):
        kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        kernel.GetHandleInformation.argtypes = [w.HANDLE, ctypes.POINTER(w.DWORD)]
        for label in ('entry.guard.wait', 'job.limit'):
            handles = []
            original = regguard._call

            def trace(tag, operation, *args, **kwargs):
                result = original(tag, operation, *args, **kwargs)
                if tag in ('entry.guard.create', 'job.create'):
                    handles.append(result)
                return result

            with mock.patch.object(regguard, '_call', side_effect=trace), \
                    mock.patch.object(regguard, '_FAULT', (label, 'exception')):
                with self.assertRaises(RuntimeError):
                    with self._session():
                        pass
            self.assertTrue(handles)
            for handle in handles:
                flags = w.DWORD()
                valid = kernel.GetHandleInformation(handle, ctypes.byref(flags))
                if valid:
                    kernel.CloseHandle(handle)
                self.assertFalse(valid, label + ' leaked a handle')
        regguard._FAULT = None

    def test_local_capture_failure_has_truthful_frozen_outcome(self):
        outcomes = []
        after_drain = mock.Mock()
        capture_error = OSError('local capture failed')
        with self.assertRaises(OSError) as raised:
            with self._session(capture_local=mock.Mock(side_effect=capture_error),
                               after_drain=after_drain, on_restored=outcomes.append):
                self.fail('session yielded without a local capture')
        self.assertIs(raised.exception, capture_error)
        after_drain.assert_not_called()
        self.assertFalse(self.pending.exists())
        self.assertEqual(len(outcomes), 1)
        outcome = outcomes[0]
        self.assertEqual(outcome.game_capture, 'captured')
        self.assertEqual(outcome.local_capture, 'skipped')
        self.assertFalse(outcome.game_attempt)
        self.assertFalse(outcome.local_attempt)
        self.assertIs(outcome.error, capture_error)
        self.assertEqual(outcome.events,
                         (('game', 'captured'), ('error', capture_error)))
        with self.assertRaises(AttributeError):
            outcome.overall = True

    def test_first_error_is_primary_and_later_errors_are_notes(self):
        outcomes = []
        body_error = OSError('originating body failure')
        local_error = RuntimeError('later local failure')
        try:
            with self.assertRaises(OSError) as raised:
                with self._session(after_drain=mock.Mock(side_effect=local_error),
                                   on_restored=outcomes.append):
                    raise body_error
            self.assertIs(raised.exception, body_error)
            self.assertIn('later local failure',
                          '\n'.join(getattr(raised.exception, '__notes__', ())))
            self.assertEqual(len(outcomes), 1)
            outcome = outcomes[0]
            self.assertIs(outcome.error, body_error)
            self.assertEqual(outcome.game, 'verified')
            self.assertEqual(outcome.local, 'failed')
            self.assertEqual([event[1] for event in outcome.events if event[0] == 'error'],
                             [body_error, local_error])
            self.assertLess(outcome.events.index(('error', body_error)),
                            outcome.events.index(('local', 'attempted')))
        finally:
            if self.pending.exists():
                self._other_session()

    def test_entry_refusal_has_finalized_outcome_and_error(self):
        outcomes = []

        def fail():
            raise OSError('entry refused')

        with self.assertRaises(OSError):
            with self._session(before_persist=fail, on_restored=outcomes.append):
                pass
        self.assertEqual(len(outcomes), 1)
        outcome = outcomes[0]
        self.assertFalse(bool(outcome))
        self.assertIsInstance(getattr(outcome, 'error', None), OSError)
        self.assertIn('entry refused', str(outcome.error))


if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[1] == '--child':
        if sys.argv[2] == 'grandchild':
            _child_grandchild(sys.argv[3:])
        else:
            _child(sys.argv[3:])
    elif len(sys.argv) > 1 and sys.argv[1] == '--recover':
        key, pending, mutex, run_mutex = sys.argv[2:6]
        _check_isolated(key, pending, mutex, run_mutex)
        with regguard.registry_session(key, pending_path=pending, mutex_name=mutex,
                                       run_mutex_name=run_mutex, test_mode=True):
            pass
    else:
        unittest.main()
