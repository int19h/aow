"""Direct checks for the small registry-guard fault table."""
import contextlib
import ctypes
from ctypes import wintypes as w
import json
import os
from pathlib import Path
import shutil
import tempfile
import threading
import unittest
from unittest import mock
import winreg

import regguard
from equiv_tests import test_regguard as fixture


class DirectFaultTests(unittest.TestCase):
    HANDLE_CALLS = {
        'directory.open', 'job.create', 'job.open',
        'entry.guard.create', 'entry.run.create', 'exit.guard.create',
        'recovery.guard.create', 'recovery.run.create',
    }

    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix='regguard-faults-'))
        self.game = self.root / 'game'
        self.game.mkdir()
        (self.game / 'AoW.exe').write_bytes(b'')
        token = self._testMethodName + '-' + str(os.getpid())
        self.key = regguard.TEST_KEY_PREFIX + '\\' + token
        self.pending = self.root / 'pending.json'
        self.mutex = regguard.TEST_MUTEX_PREFIX + 'Guard-' + token
        self.run_mutex = regguard.TEST_MUTEX_PREFIX + 'Run-' + token
        regguard._FAULT = None
        regguard._FAULT_FIRED.clear()
        fixture._seed(self.key, self.game)
        self.baseline = regguard._canonical_node(regguard.registry_snapshot(self.key))
        self.handles = []

    def tearDown(self):
        regguard._FAULT = None
        regguard._FAULT_FIRED.clear()
        self._close_tracked_handles()
        if self.pending.exists():
            regguard.registry_restore(self.key, self.baseline)
            self.pending.unlink()
        regguard.registry_restore(self.key, None)
        shutil.rmtree(self.root)

    def _session(self, **extra):
        return regguard.registry_session(self.key, pending_path=self.pending,
                                         mutex_name=self.mutex, run_mutex_name=self.run_mutex,
                                         test_mode=True, **extra)

    def _dead_record(self, job_name=None, children=None):
        record = {'pid': 4, 'process_started': 1, 'worktree': 'fault', 'started': 'fault',
                  'key': self.key,
                  'snapshot': regguard._snapshot_node(regguard.registry_snapshot(self.key))}
        if job_name is not None:
            record['job'] = job_name
        if children is not None:
            record['children'] = children
        return record

    def _run_unlocked_wait(self):
        seen = {}

        def wait():
            handle, result = regguard._mutex_acquire(self.run_mutex, 0)
            seen['result'] = result
            if result == 0x102:
                regguard._mutex_close(handle)
            else:
                regguard._mutex_release(handle)

        thread = threading.Thread(target=wait)
        thread.start()
        thread.join(10)
        self.assertEqual(seen.get('result'), 0)

    def _trace_handles(self, label, operation, *args, **kwargs):
        result = self.original_call(label, operation, *args, **kwargs)
        if label in self.HANDLE_CALLS and result and result != w.HANDLE(-1).value:
            self.handles.append(result)
        return result

    def _close_tracked_handles(self):
        if not self.handles:
            return []
        kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        kernel.GetHandleInformation.argtypes = [w.HANDLE, ctypes.POINTER(w.DWORD)]
        live = []
        for handle in self.handles:
            flags = w.DWORD()
            if kernel.GetHandleInformation(handle, ctypes.byref(flags)):
                live.append(handle)
                kernel.CloseHandle(handle)
        self.handles.clear()
        return live

    def _assert_handles_closed(self):
        self.assertEqual(self._close_tracked_handles(), [], 'a native handle stayed open')

    def _assert_final_state(self):
        current = regguard._canonical_node(regguard.registry_snapshot(self.key))
        self.assertTrue(current == self.baseline or self.pending.exists(),
                        'the key is dirty and the pending evidence is missing')

    @contextlib.contextmanager
    def _checked_session(self):
        self.original_call = regguard._call
        original_write = regguard._write_pending
        original_restore = regguard.registry_restore
        original_equal = regguard._restored_equal
        original_delete = regguard._delete_verified_pending
        state = {'published': False, 'verified': False}

        def write(*args, **kwargs):
            result = original_write(*args, **kwargs)
            state['published'] = True
            return result

        def restore(path, node):
            if path == self.key and state['published']:
                self.assertTrue(self.pending.exists(), 'pending missing before registry restore')
            result = original_restore(path, node)
            if path == self.key and state['published']:
                self.assertTrue(self.pending.exists(), 'pending missing after registry restore')
            return result

        def equal(path, node):
            result = original_equal(path, node)
            if path == self.key and state['published'] and result:
                state['verified'] = True
            return result

        def delete(path, publication):
            self.assertTrue(original_equal(self.key, self.baseline),
                            'pending deleted before the key was verified')
            return original_delete(path, publication)

        with mock.patch.object(regguard, '_call', side_effect=self._trace_handles), \
                mock.patch.object(regguard, '_write_pending', side_effect=write), \
                mock.patch.object(regguard, 'registry_restore', side_effect=restore), \
                mock.patch.object(regguard, '_restored_equal', side_effect=equal), \
                mock.patch.object(regguard, '_delete_verified_pending', side_effect=delete):
            yield state

    def test_fault_table(self):
        faults = (
            ('entry.guard.wait', 'exception'),
            ('entry.guard.wait', 'result'),
            ('job.limit', 'exception'),
            ('file.rename', 'exception'),
            ('exit.guard.wait', 'result'),
            ('job.query', 'exception'),
            ('registry.set', 'exception'),
            ('exit.unlink', 'exception'),
            ('run.release', 'result'),
        )
        for label, kind in faults:
            with self.subTest(fault=label, kind=kind):
                try:
                    with self._checked_session() as state, \
                            mock.patch.object(regguard, '_FAULT', (label, kind)):
                        with self.assertRaises(Exception):
                            with self._session():
                                fixture._set_value(self.key, 'General', 'Probe Marker',
                                                   winreg.REG_SZ, 'dirty')
                        self.assertEqual(regguard._FAULT_FIRED, [label], 'fault did not fire once')
                        if state['published'] and not state['verified']:
                            self.assertTrue(self.pending.exists(),
                                            'unverified restoration lost its pending evidence')
                        self._assert_final_state()
                        self._assert_handles_closed()
                finally:
                    regguard._FAULT = None
                    regguard._FAULT_FIRED.clear()
                    self._close_tracked_handles()
                    regguard.registry_restore(self.key, self.baseline)
                    self.pending.unlink(missing_ok=True)

    def test_evidence_check_negative_control(self):
        original_restore = regguard.registry_restore

        def lose_evidence(path, node):
            result = original_restore(path, node)
            if path == self.key:
                self.pending.unlink()
            return result

        with mock.patch.object(regguard, 'registry_restore', side_effect=lose_evidence), \
                self._checked_session():
            with self.assertRaisesRegex(AssertionError, 'pending missing after registry restore'):
                with self._session():
                    fixture._set_value(self.key, 'General', 'Probe Marker', winreg.REG_SZ, 'dirty')
        self.assertEqual(regguard._canonical_node(regguard.registry_snapshot(self.key)), self.baseline)
        self._assert_handles_closed()

    def test_final_state_check_negative_control(self):
        with self._checked_session():
            with self._session():
                fixture._set_value(self.key, 'General', 'Probe Marker', winreg.REG_SZ, 'dirty')
        self.assertFalse(self.pending.exists())
        fixture._set_value(self.key, 'General', 'Probe Marker', winreg.REG_SZ, 'dirty-again')
        with self.assertRaisesRegex(AssertionError, 'key is dirty'):
            self._assert_final_state()
        self._assert_handles_closed()

    def test_handle_check_negative_control(self):
        handle, result = regguard._mutex_acquire(self.run_mutex + '-leak', 0)
        self.assertEqual(result, 0)
        self.handles.append(handle)
        with self.assertRaisesRegex(AssertionError, 'handle stayed open'):
            self._assert_handles_closed()

    def test_recovery_authority_refusal_has_no_effects(self):
        record = {'pid': os.getpid(), 'process_started': regguard._process_query(os.getpid())[0],
                  'worktree': 'fault', 'started': 'fault', 'key': self.key,
                  'snapshot': regguard._snapshot_node(regguard.registry_snapshot(self.key))}
        self.pending.write_text(json.dumps(record) + '\n', encoding='utf-8')
        fixture._set_value(self.key, 'General', 'Probe Marker', winreg.REG_SZ, 'dirty')
        with mock.patch.object(regguard, '_process_query', return_value=(None, None, 5)), \
                mock.patch.object(regguard, 'registry_restore') as restore, \
                mock.patch.object(Path, 'unlink') as unlink:
            with self.assertRaises(RuntimeError):
                with self._session():
                    self.fail('denied self entered recovery')
        restore.assert_not_called()
        unlink.assert_not_called()
        self.assertEqual(fixture._open_value(self.key, 'General', 'Probe Marker')[0], 'dirty')
        self.pending.unlink()

    def test_recovery_job_closes_on_early_refusal(self):
        job_name = regguard._test_job_prefix(self.key) + '-early-refusal'
        job = regguard._create_kill_job(job_name)
        self.handles.append(job)
        record = {'pid': os.getpid(), 'process_started': regguard._process_query(os.getpid())[0],
                  'worktree': 'fault', 'started': 'fault', 'key': self.key, 'job': job_name,
                  'children': [{'pid': 123, 'process_started': 456}],
                  'snapshot': regguard._snapshot_node(regguard.registry_snapshot(self.key))}
        self.pending.write_text(json.dumps(record) + '\n', encoding='utf-8')
        opened = []
        original_open = regguard._open_named_job

        def open_job(name):
            handle = original_open(name)
            if handle:
                opened.append(handle)
            return handle

        with mock.patch.object(regguard, '_open_named_job', side_effect=open_job), \
                mock.patch.object(regguard, '_job_process_ids', return_value=[123]), \
                mock.patch.object(regguard, 'registry_restore') as restore, \
                mock.patch.object(Path, 'unlink') as unlink:
            with self.assertRaises(RuntimeError) as raised:
                with self._session():
                    self.fail('a self record entered recovery')
        self.assertIn('names this process', str(raised.exception))
        regguard._mutex_close(job, 'job')
        self.handles.remove(job)
        restore.assert_not_called()
        unlink.assert_not_called()
        self.assertTrue(opened, 'the recovery job was not opened')
        self.handles.extend(opened)
        self._assert_handles_closed()
        self.pending.unlink()

    def test_publication_survives_wrapper_failure_until_rollback(self):
        original_call = regguard._call
        renamed = []

        def after_rename(label, operation, *args, **kwargs):
            result = original_call(label, operation, *args, **kwargs)
            if label == 'file.rename':
                renamed.append(True)
                raise RuntimeError('wrapper failed after publication')
            return result

        with mock.patch.object(regguard, '_call', side_effect=after_rename):
            with self.assertRaisesRegex(RuntimeError, 'after publication'):
                with self._session():
                    self.fail('session yielded after a publication wrapper failure')
        self.assertEqual(renamed, [True], 'the native publication did not happen')
        self.assertFalse(self.pending.exists(), 'rollback did not own the published file')

    def test_failed_child_query_is_not_process_absence(self):
        job_name = regguard._test_job_prefix(self.key) + '-missing'
        record = self._dead_record(job_name, [{'pid': 123, 'process_started': 456}])
        self.pending.write_text(json.dumps(record) + '\n', encoding='utf-8')
        with mock.patch.object(regguard, '_process_query', return_value=(None, None, 87)), \
                mock.patch.object(regguard, 'registry_restore') as restore, \
                mock.patch.object(Path, 'unlink') as unlink:
            with self.assertRaises(RuntimeError):
                with self._session():
                    self.fail('an unknown child entered recovery')
        restore.assert_not_called()
        unlink.assert_not_called()
        self.pending.unlink()

    def test_proven_missing_job_is_not_reopened(self):
        job_name = regguard._test_job_prefix(self.key) + '-absent'
        record = self._dead_record(job_name, [{'pid': 123, 'process_started': 456}])
        self.pending.write_text(json.dumps(record) + '\n', encoding='utf-8')
        original_close = regguard._mutex_close

        def close(handle, *args):
            if handle != 321:
                original_close(handle, *args)

        with mock.patch.object(regguard, '_open_named_job', side_effect=[None, 321]) as open_job, \
                mock.patch.object(regguard, '_process_query', return_value=(111, 259, 0)), \
                mock.patch.object(regguard, '_drain_job') as drain, \
                mock.patch.object(regguard, '_mutex_close', side_effect=close):
            with self._session():
                pass
        self.assertEqual(open_job.call_count, 1, 'a missing job was reopened by name')
        self.assertFalse([call for call in drain.call_args_list if call.args[1] == job_name],
                         'the stale job reached the drain step')

    def test_component_refusal_rules(self):
        for name in ('CONIN$', 'CONOUT$', 'COM¹.bin', 'NUL .txt'):
            with self.subTest(name=name):
                with self.assertRaises(RuntimeError):
                    regguard._reject_ambiguous_spelling(self.root / name)
        try:
            regguard._reject_ambiguous_spelling(self.root / 'record~backup.json')
        except RuntimeError as exc:
            self.fail('an ordinary tilde filename was refused: %s' % exc)

    def test_changed_content_is_never_adopted(self):
        with self.assertRaises(RuntimeError):
            with self._session():
                record = regguard._read_pending(self.pending)
                record['pid'] = 99
                self.pending.write_text(json.dumps(record, indent=2) + '\n', encoding='utf-8')
                before = self.pending.read_bytes()
                regguard._record_run_child(os.getpid())
        self.assertEqual(self.pending.read_bytes(), before)

    def test_trailing_spelling_cannot_hide_output(self):
        root = self.root / 'out.'
        pending = self.root / 'out' / 'registry-before.json'
        with self.assertRaises(RuntimeError):
            regguard._validate_output_roots(pending, (root,))
        self.assertFalse(pending.exists())

    def test_limits_allocation_closes_job_handle(self):
        self.original_call = regguard._call
        with mock.patch.object(regguard, '_call', side_effect=self._trace_handles), \
                mock.patch.object(regguard.ctypes, 'create_string_buffer',
                                  side_effect=MemoryError('limits allocation')):
            with self.assertRaises(MemoryError):
                regguard._create_kill_job(regguard._test_job_prefix(self.key) + '-limits')
        self.assertTrue(self.handles, 'the job was not created')
        self._assert_handles_closed()

    def test_nested_assignment_exception_closes_job_handle(self):
        self.original_call = regguard._call
        with mock.patch.object(regguard, 'register_run_process'), \
                mock.patch.object(regguard, '_call', side_effect=self._trace_handles), \
                mock.patch.object(regguard, '_FAULT', ('job.assign_nested', 'exception')):
            with self.assertRaises(RuntimeError):
                regguard.nest_debugger_process(123, 456)
        self.assertTrue(self.handles, 'the nested job was not created')
        self._assert_handles_closed()

    def test_process_query_allocation_closes_process_handle(self):
        real_kernel = regguard.ctypes.WinDLL('kernel32', use_last_error=True)
        kernel = mock.Mock(wraps=real_kernel)
        opened = []

        def open_process(*args):
            handle = real_kernel.OpenProcess(*args)
            if handle:
                opened.append(handle)
            return handle

        class FailTime(w.FILETIME):
            def __init__(self):
                raise MemoryError('FILETIME allocation')

        kernel.OpenProcess.side_effect = open_process
        with mock.patch.object(regguard.ctypes, 'WinDLL', return_value=kernel), \
                mock.patch.object(regguard.w, 'FILETIME', FailTime):
            with self.assertRaises(MemoryError):
                regguard._process_query_native(os.getpid())
        self.assertTrue(opened, 'the process was not opened')
        self.handles.extend(opened)
        self._assert_handles_closed()

    def test_failed_job_limit_closes_job_handle(self):
        with mock.patch.object(regguard, '_FAULT', ('job.limit', 'exception')):
            with self.assertRaises(RuntimeError):
                with self._session():
                    pass
        self._run_unlocked_wait()
        self.assertFalse(regguard._session_held)


if __name__ == '__main__':
    unittest.main()
