"""Independent local recovery and single-read pending validation."""
import contextlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest import mock
import winreg

import buildgame
import regguard
from tests import test_regguard as fixture


def _crash_child(key, local_key, pending, local_pending, mutex, run_mutex, started):
    saved = {}

    def capture():
        return {local_key: regguard.registry_snapshot(local_key)}

    def restore():
        regguard.registry_restore(local_key, saved[local_key])
        return regguard._restored_equal(local_key, saved[local_key])

    with regguard.registry_session(key, pending_path=Path(pending), mutex_name=mutex,
                                   run_mutex_name=run_mutex, test_mode=True,
                                   capture_local=capture, after_drain=restore,
                                   local_pending_path=Path(local_pending), local_key=local_key) as document:
        saved.update(document)
        Path(started).write_text('started', encoding='utf-8')
        fixture._set_value(local_key, 'General', 'Probe Marker', winreg.REG_SZ, 'modified by child')
        os._exit(23)


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix='regguard-recovery-'))
        self.game = self.root / 'game'
        self.game.mkdir()
        (self.game / 'AoW.exe').write_bytes(b'')
        token = self._testMethodName + '-' + str(os.getpid())
        self.key = regguard.TEST_KEY_PREFIX + '\\' + token + '-main'
        self.local_key = regguard.TEST_KEY_PREFIX + '\\' + token + '-local'
        fixture._seed(self.key, self.game)
        fixture._seed(self.local_key, self.game)
        self.pending = self.root / 'pending.json'
        self.local_pending = self.root / 'directplay-before.json'
        self.mutex = regguard.TEST_MUTEX_PREFIX + 'Guard-' + token
        self.run_mutex = regguard.TEST_MUTEX_PREFIX + 'Run-' + token
        self.expect_original = False

    def tearDown(self):
        regguard.registry_restore(self.key, None)
        regguard.registry_restore(self.local_key, None)
        self.pending.unlink(missing_ok=True)
        self.local_pending.unlink(missing_ok=True)
        shutil.rmtree(self.root)

    def _session(self):
        saved = {}

        def capture():
            if self.expect_original:
                self.assertEqual(fixture._open_value(self.local_key, 'General', 'Probe Marker')[0],
                                 'keeper')
            return {self.local_key: regguard.registry_snapshot(self.local_key)}

        def restore():
            regguard.registry_restore(self.local_key, saved[self.local_key])
            return regguard._restored_equal(self.local_key, saved[self.local_key])

        session = regguard.registry_session(
            self.key, pending_path=self.pending, mutex_name=self.mutex,
            run_mutex_name=self.run_mutex, test_mode=True, capture_local=capture,
            after_drain=restore, local_pending_path=self.local_pending, local_key=self.local_key)
        return session, saved

    def _dead_record(self, key=None, snapshot='default'):
        if snapshot == 'default':
            snapshot = regguard._snapshot_node(regguard.registry_snapshot(key or self.key))
        return {'pid': 4, 'process_started': 1, 'worktree': 'recovery', 'started': 'recovery',
                'key': key or self.key, 'snapshot': snapshot}

    def _make_game_stale(self):
        record = regguard._read_pending(self.pending)
        record['pid'] = 4
        self.pending.write_text(json.dumps(record, indent=2) + '\n', encoding='utf-8')

    def _assert_next_run_recovers(self):
        self.expect_original = True
        session, _saved = self._session()
        with session as document:
            _saved.update(document)
            self.assertEqual(fixture._open_value(self.local_key, 'General', 'Probe Marker')[0],
                             'keeper')
        self.assertFalse(self.pending.exists())
        self.assertFalse(self.local_pending.exists())

    def test_exit_timeout_recovers_local_on_next_run(self):
        original_acquire = regguard._mutex_acquire

        def timeout(name, milliseconds, *args):
            if regguard._registry_lease and args and args[0] == 'exit.guard':
                return None, 0x102
            return original_acquire(name, milliseconds, *args)

        session, _saved = self._session()
        with mock.patch.object(regguard, '_mutex_acquire', side_effect=timeout):
            with self.assertRaises(RuntimeError):
                with session:
                    fixture._set_value(self.local_key, 'General', 'Probe Marker',
                                       winreg.REG_SZ, 'modified')
        self.assertTrue(self.pending.exists())
        self.assertTrue(self.local_pending.exists())
        self._make_game_stale()
        self._assert_next_run_recovers()

    def test_local_restore_error_recovers_on_next_run(self):
        original_restore = regguard.registry_restore
        original_error = OSError('local restore failed')

        def fail_local(path, node):
            if path == self.local_key:
                raise original_error
            return original_restore(path, node)

        session, _saved = self._session()
        with mock.patch.object(regguard, 'registry_restore', side_effect=fail_local):
            with self.assertRaises(OSError) as raised:
                with session as document:
                    _saved.update(document)
                    fixture._set_value(self.local_key, 'General', 'Probe Marker',
                                       winreg.REG_SZ, 'modified')
        self.assertIs(raised.exception, original_error)
        self.assertTrue(self.pending.exists())
        self.assertTrue(self.local_pending.exists())
        self._make_game_stale()
        self._assert_next_run_recovers()

    def test_local_recovery_does_not_need_game_pending(self):
        original_restore = regguard.registry_restore

        def fail_local(path, node):
            if path == self.local_key:
                raise OSError('local restore failed')
            return original_restore(path, node)

        session, saved = self._session()
        with mock.patch.object(regguard, 'registry_restore', side_effect=fail_local):
            with self.assertRaises(OSError):
                with session as document:
                    saved.update(document)
                    fixture._set_value(self.local_key, 'General', 'Probe Marker',
                                       winreg.REG_SZ, 'modified')
        record = regguard._read_pending(self.pending)
        regguard.registry_restore(self.key, regguard._decode_snapshot(record['snapshot']))
        self.pending.unlink()
        self.assertTrue(self.local_pending.exists())
        self._assert_next_run_recovers()

    def test_process_death_recovers_local_on_next_run(self):
        started = self.root / 'started'
        command = [sys.executable, '-B', '-m', 'tests.test_regguard_recovery', '--crash',
                   self.key, self.local_key, str(self.pending), str(self.local_pending),
                   self.mutex, self.run_mutex, str(started)]
        result = subprocess.run(command, cwd=Path(__file__).parents[1], timeout=30)
        self.assertEqual(result.returncode, 23)
        self.assertTrue(started.exists(), 'the child did not reach the guarded body')
        self.assertTrue(self.pending.exists())
        self.assertTrue(self.local_pending.exists())
        self.assertEqual(fixture._open_value(self.local_key, 'General', 'Probe Marker')[0],
                         'modified by child')
        self._assert_next_run_recovers()

    def test_failed_game_write_preserves_later_local_changes(self):
        for populated in (False, True):
            with self.subTest(populated=populated):
                regguard.registry_restore(self.local_key, None)
                if populated:
                    fixture._seed(self.local_key, self.game)
                session, saved = self._session()
                with mock.patch.object(regguard, '_write_pending',
                                       side_effect=OSError('game publication failed')):
                    with self.assertRaises(OSError):
                        with session:
                            self.fail('a failed game publication started the body')
                if not populated:
                    fixture._seed(self.local_key, self.game)
                fixture._set_value(self.local_key, 'General', 'Probe Marker',
                                   winreg.REG_SZ, 'user since refusal')
                session, saved = self._session()
                with session as document:
                    saved.update(document)
                    try:
                        marker = fixture._open_value(self.local_key, 'General', 'Probe Marker')[0]
                    except FileNotFoundError:
                        marker = None
                    self.assertEqual(marker, 'user since refusal')
                self.assertEqual(fixture._open_value(self.local_key, 'General', 'Probe Marker')[0],
                                 'user since refusal')
                self.assertFalse(self.pending.exists())
                self.assertFalse(self.local_pending.exists())

    def test_pending_name_cannot_replace_local_record(self):
        pending = self.root / 'directplay-before.json'
        with self.assertRaises(ValueError):
            with regguard.registry_session(
                    self.key, pending_path=pending, mutex_name=self.mutex,
                    run_mutex_name=self.run_mutex, test_mode=True,
                    local_pending_path=pending, local_key=self.local_key):
                self.fail('the reserved local record name was accepted')

    def test_flush_precedes_unlink_for_both_records(self):
        events = []
        original_flush = regguard._flush_registry
        original_unlink = Path.unlink

        def flush(key):
            events.append(('flush', key))
            return original_flush(key)

        def unlink(path, *args, **kwargs):
            events.append(('unlink', Path(path)))
            return original_unlink(path, *args, **kwargs)

        session, saved = self._session()
        with mock.patch.object(regguard, '_flush_registry', side_effect=flush), \
                mock.patch.object(Path, 'unlink', autospec=True, side_effect=unlink):
            with session as document:
                saved.update(document)
                fixture._set_value(self.key, 'General', 'Probe Marker', winreg.REG_SZ, 'changed')
                fixture._set_value(self.local_key, 'General', 'Probe Marker', winreg.REG_SZ, 'changed')
        self.assertLess(events.index(('flush', self.key)), events.index(('unlink', self.pending)))
        self.assertLess(events.index(('flush', self.local_key)),
                        events.index(('unlink', self.local_pending)))

    def test_flush_failure_keeps_affected_record(self):
        for failed_key in (self.local_key, self.key):
            with self.subTest(failed_key=failed_key):
                original_flush = regguard._flush_registry

                def fail_flush(key):
                    if key == failed_key:
                        raise OSError('registry flush failed')
                    return original_flush(key)

                session, saved = self._session()
                with mock.patch.object(regguard, '_flush_registry', side_effect=fail_flush):
                    with self.assertRaises(OSError):
                        with session as document:
                            saved.update(document)
                            fixture._set_value(self.key, 'General', 'Probe Marker',
                                               winreg.REG_SZ, 'changed')
                            fixture._set_value(self.local_key, 'General', 'Probe Marker',
                                               winreg.REG_SZ, 'changed')
                if failed_key == self.key:
                    self.assertTrue(self.pending.exists())
                    self.assertFalse(self.local_pending.exists())
                else:
                    self.assertTrue(self.pending.exists())
                    self.assertTrue(self.local_pending.exists())
                if self.pending.exists():
                    self._make_game_stale()
                self._assert_next_run_recovers()

    def test_flush_absent_key_uses_existing_parent(self):
        with mock.patch.object(regguard.winreg, 'FlushKey') as flush:
            regguard._flush_registry(self.key + '\\Absent')
        flush.assert_called_once()

    def test_ordinal_value_names_remain_distinct(self):
        node = {'values': [['Straße', 'first', 1], ['Strasse', 'second', 1]], 'children': {}}
        self.assertTrue(regguard._valid_node(node))

    def test_duplicate_member_has_no_effects(self):
        record = self._dead_record()
        text = json.dumps(record)
        self.pending.write_text(text[:-1] + ',"snapshot":null}\n', encoding='utf-8')
        before = self.pending.read_bytes()
        with self.assertRaises(RuntimeError):
            with self._session()[0]:
                self.fail('a duplicate member entered recovery')
        self.assertEqual(self.pending.read_bytes(), before)
        self.assertEqual(fixture._open_value(self.key, 'General', 'Probe Marker')[0], 'keeper')

    def test_foreign_key_has_no_effects(self):
        other = self.local_key
        record = self._dead_record(other, None)
        self.pending.write_text(json.dumps(record) + '\n', encoding='utf-8')
        before = self.pending.read_bytes()
        with self.assertRaises(RuntimeError):
            regguard._recover_pending(self.pending, self.run_mutex, self.key, test_mode=False)
        self.assertEqual(self.pending.read_bytes(), before)
        self.assertEqual(fixture._open_value(other, 'General', 'Probe Marker')[0], 'keeper')

    def test_replaced_pending_is_not_the_parsed_publication(self):
        original = self._dead_record()
        self.pending.write_text(json.dumps(original) + '\n', encoding='utf-8')
        replacement = self.root / 'replacement.json'
        changed = self._dead_record()
        changed['snapshot']['children']['General']['values'] = [
            row for row in changed['snapshot']['children']['General']['values']
            if row[0] != 'Probe Marker']
        changed['snapshot']['children']['General']['values'].append(['Probe Marker', 'B', 1])
        replacement.write_text(json.dumps(changed) + '\n', encoding='utf-8')
        replacement_bytes = replacement.read_bytes()
        original_call = regguard._call
        replaced = []

        def replace_after_read(label, operation, *args, **kwargs):
            result = original_call(label, operation, *args, **kwargs)
            if label == 'pending.read' and not replaced:
                replaced.append(True)
                os.replace(replacement, self.pending)
            return result

        handle = None
        try:
            with mock.patch.object(regguard, '_call', side_effect=replace_after_read):
                with self.assertRaises(RuntimeError) as raised:
                    handle = regguard._recover_pending(self.pending, self.run_mutex,
                                                       self.key, test_mode=True)
            self.assertIn('changed before any recovery effect', str(raised.exception))
            self.assertEqual(replaced, [True], 'the replacement trigger did not fire')
            self.assertEqual(self.pending.read_bytes(), replacement_bytes)
            self.assertEqual(fixture._open_value(self.key, 'General', 'Probe Marker')[0], 'keeper')
        finally:
            if handle is not None:
                regguard._mutex_release(handle)

    def test_verified_job_close_failure_releases_recovered_mutex(self):
        job_name = regguard._test_job_prefix(self.key) + '-close-failure'
        creator = regguard._create_kill_job(job_name)
        record = self._dead_record()
        record['job'] = job_name
        record['children'] = [{'pid': 123, 'process_started': 456}]
        self.pending.write_text(json.dumps(record) + '\n', encoding='utf-8')
        original_open = regguard._open_named_job
        original_close = regguard._mutex_close
        opened = []

        def open_job(name):
            handle = original_open(name)
            opened.append(handle)
            return handle

        def close(handle, phase='handle'):
            if phase == 'recovery.job' and opened and handle == opened[0]:
                raise OSError('recovery job close failed')
            return original_close(handle, phase)

        try:
            with mock.patch.object(regguard, '_open_named_job', side_effect=open_job), \
                    mock.patch.object(regguard, '_job_process_ids', return_value=[123]), \
                    mock.patch.object(regguard, '_drain_job'), \
                    mock.patch.object(regguard, '_mutex_close', side_effect=close):
                with self.assertRaises(OSError):
                    regguard._recover_pending(self.pending, self.run_mutex,
                                               self.key, test_mode=True)
            self.assertTrue(opened, 'the recovery job was not opened')
            self._run_unlocked_wait()
        finally:
            original_close(creator, 'job')
            for handle in opened:
                try:
                    original_close(handle, 'recovery.job')
                except OSError:
                    pass

    def test_timeout_handle_is_detached_before_close(self):
        original_acquire = regguard._mutex_acquire
        original_close = regguard._mutex_close
        original_release = regguard._mutex_release
        timeout_handles = []
        releases = []

        def acquire(name, milliseconds, *args):
            handle, _result = original_acquire(name, milliseconds, *args)
            if args and args[0] == 'entry.run':
                timeout_handles.append(handle)
                return handle, 0x102
            return original_acquire(name, milliseconds, *args)

        def close(handle, phase='handle'):
            if phase == 'entry.run':
                raise OSError('timeout close failed')
            return original_close(handle, phase)

        def release(handle, *args):
            releases.append(handle)
            return original_release(handle, *args)

        with mock.patch.object(regguard, '_mutex_acquire', side_effect=acquire), \
                mock.patch.object(regguard, '_mutex_close', side_effect=close), \
                mock.patch.object(regguard, '_mutex_release', side_effect=release):
            with self.assertRaises(OSError):
                with self._session()[0]:
                    self.fail('a run started after an entry timeout')
        self.assertTrue(timeout_handles)
        self.assertNotIn(timeout_handles[0], releases)
        try:
            original_close(timeout_handles[0], 'entry.run')
        except OSError:
            pass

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


class SmokeLocalTests(RecoveryTests):
    @contextlib.contextmanager
    def _smoke_environment(self):
        real_session = regguard.registry_session
        real_open = winreg.OpenKey
        real_win_dll = regguard.ctypes.WinDLL

        @contextlib.contextmanager
        def session(_key, **kwargs):
            kwargs['pending_path'] = self.root / 'smoke-pending.json'
            with real_session(self.key, mutex_name=self.mutex, run_mutex_name=self.run_mutex,
                              test_mode=True, **kwargs) as saved:
                saved[_key] = saved[self.key]
                yield saved

        def open_key(handle, *args):
            if handle == winreg.HKEY_LOCAL_MACHINE:
                raise FileNotFoundError
            return real_open(handle, *args)

        user = mock.Mock()
        user.GetProcessWindowStation.return_value = 1
        user.CreateDesktopW.return_value = 123
        user.CloseDesktop.return_value = 1

        def station(_handle, _kind, buffer, _size, _needed):
            buffer.value = 'WinSta0'
            return 1

        user.GetUserObjectInformationW.side_effect = station

        def win_dll(name, **kwargs):
            return user if name == 'user32' else real_win_dll(name, **kwargs)

        with mock.patch.dict(os.environ, {'AOW_REGISTRY_PENDING': str(self.pending)}), \
                mock.patch.object(buildgame, 'DIRECTPLAY_KEY', self.local_key, create=True), \
                mock.patch.object(regguard, 'registry_session', side_effect=session), \
                mock.patch.object(buildgame.ctypes, 'WinDLL', side_effect=win_dll), \
                mock.patch('winreg.OpenKey', side_effect=open_key):
            yield

    def _run_smoke_timeout(self, game_pending_present):
        build = self.root / 'build'
        target = self.root / 'copy'
        build.mkdir()
        target.mkdir()
        original_acquire = regguard._mutex_acquire
        original_error = TimeoutError('smoke body timed out')

        def timeout(name, milliseconds, *args):
            if regguard._registry_lease and args and args[0] == 'exit.guard':
                return None, 0x102
            return original_acquire(name, milliseconds, *args)

        def change_local(_build, _target):
            fixture._set_value(self.local_key, 'General', 'Probe Marker',
                               winreg.REG_SZ, 'changed by smoke')
            raise original_error

        with self._smoke_environment(), \
                mock.patch.object(buildgame, '_smoke_test', side_effect=change_local), \
                mock.patch.object(regguard, '_mutex_acquire', side_effect=timeout):
            with self.assertRaises(TimeoutError):
                buildgame.smoke_test(build, target)
        game_pending = self.root / 'smoke-pending.json'
        self.assertTrue(game_pending.exists())
        if game_pending_present:
            record = regguard._read_pending(game_pending)
            record['pid'] = 4
            game_pending.write_text(json.dumps(record, indent=2) + '\n', encoding='utf-8')
        else:
            record = regguard._read_pending(game_pending)
            regguard.registry_restore(self.key, regguard._decode_snapshot(record['snapshot']))
            game_pending.unlink()

        def check_local(_build, _target):
            self.assertEqual(fixture._open_value(self.local_key, 'General', 'Probe Marker')[0],
                             'keeper')

        with self._smoke_environment(), \
                mock.patch.object(buildgame, '_smoke_test', side_effect=check_local):
            buildgame.smoke_test(build, target)
        self.assertFalse(game_pending.exists())
        self.assertFalse(self.local_pending.exists())

    def test_smoke_local_restore_independent_of_machine_comparison(self):
        build = self.root / 'build'
        target = self.root / 'copy'
        build.mkdir()
        target.mkdir()
        real_open = winreg.OpenKey
        fail_comparison = []

        def open_key(handle, *args):
            if handle == winreg.HKEY_LOCAL_MACHINE:
                if fail_comparison:
                    raise OSError('machine comparison failed')
                raise FileNotFoundError
            return real_open(handle, *args)

        def change_local(_build, _target):
            fixture._set_value(self.local_key, 'General', 'Probe Marker',
                               winreg.REG_SZ, 'changed by smoke')
            fail_comparison.append(True)

        with self._smoke_environment(), \
                mock.patch('winreg.OpenKey', side_effect=open_key), \
                mock.patch.object(buildgame, '_smoke_test', side_effect=change_local):
            with self.assertRaises(RuntimeError):
                buildgame.smoke_test(build, target)
        self.assertEqual(fail_comparison, [True])
        self.assertEqual(fixture._open_value(self.local_key, 'General', 'Probe Marker')[0],
                         'keeper')
        self.assertFalse(self.local_pending.exists())
        game_pending = self.root / 'smoke-pending.json'
        self.assertFalse(game_pending.exists())

    def test_smoke_recovers_local_with_game_pending(self):
        self._run_smoke_timeout(True)

    def test_smoke_recovers_local_without_game_pending(self):
        self._run_smoke_timeout(False)


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == '--crash':
        _crash_child(*sys.argv[2:])
    else:
        unittest.main()
