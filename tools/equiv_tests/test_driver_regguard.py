"""End-to-end driver behavior with native launches mocked."""
import contextlib
import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest import mock
import winreg

import buildgame
import playtest
import regguard
from equiv_tests import test_regguard as fixture

_REAL_WIN_DLL = playtest.ctypes.WinDLL


def _registers(eip=0x1000):
    return '\n'.join('%s=%08x' % (name, 0x1000 if name == 'eip' else 0x2000)
                     for name in ('eax', 'ebx', 'ecx', 'edx', 'esi', 'edi', 'eip', 'esp', 'ebp', 'efl'))


class FakeDebugger:
    def __init__(self, copy, output, arguments, commands):
        self.copy, self.output, self.arguments, self.commands = copy, output, arguments, commands
        self.deadline = None

    def wait_stop(self, timeout):
        return '00400000 00500000 vcl30\n00500000 00600000 aowepack'

    def command(self, command, timeout=120):
        if command == 'lm':
            return self.wait_stop(timeout)
        if command == 'r':
            return _registers()
        if command.startswith('ed '):
            return _registers()
        if command == 'eb %x cc' % 0x1000:
            return ''
        if command.startswith('Allocated'):
            return 'Allocated memory starting at 1000\nPT_DAY\n'
        return 'Allocated memory starting at 1000\nPT_DAY\n'

    def text(self):
        return 'Allocated memory starting at 1000\nPT_DAY\n'

    def close(self):
        pass


class DriverTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix='regguard-driver-'))
        self.build = self.root / 'build'
        self.copy = self.build / 'original'
        (self.copy / 'Save').mkdir(parents=True)
        (self.copy / 'Save' / 'autosave.asg').write_bytes(b'autosave')
        (self.build / 'inputs').mkdir()
        self.save = self.build / 'inputs' / 'small.asg'
        self.save.write_bytes(b'input')
        self.pending = self.root / 'pending.json'
        self.post_error = None
        os.environ['AOW_REGISTRY_PENDING'] = str(self.pending)

    def tearDown(self):
        os.environ.pop('AOW_REGISTRY_PENDING', None)
        shutil.rmtree(self.root)

    def test_run_game_success_and_failures(self):
        with mock.patch.object(playtest, 'expression', return_value='0'), \
                mock.patch.object(playtest, 'seed_commands', return_value=''), \
                mock.patch.object(playtest, 'map_info', return_value={'day': 0}), \
                mock.patch.object(playtest, 'environment', side_effect=self._environment), \
                mock.patch.object(playtest, 'Debugger', FakeDebugger):
            try:
                status = playtest.run_game(self.build, 'original', self.save, 'success', initial_only=True)
            except Exception as exc:
                self.fail('run driver failed: %r' % exc)
        self.assertTrue(status['complete'])
        self.assertEqual(status['error'] if 'error' in status else '', '')
        manifest = json.loads((self.build / 'playtest' / 'success' / 'run.json').read_text())
        self.assertTrue(manifest['complete'])

        original = OSError('before launch')
        with mock.patch.object(playtest, 'expression', return_value='0'), \
                mock.patch.object(playtest, 'seed_commands', return_value=''), \
                mock.patch.object(playtest, 'environment', side_effect=original):
            self._check_original(original, lambda: playtest.run_game(
                self.build, 'original', self.save, 'before'))
        manifest = json.loads((self.build / 'playtest' / 'before' / 'run.json').read_text())
        self.assertEqual(manifest['error'], str(original))

        original = OSError('during run')
        with mock.patch.object(playtest, 'expression', return_value='0'), \
                mock.patch.object(playtest, 'seed_commands', return_value=''), \
                mock.patch.object(playtest, 'environment', side_effect=self._environment), \
                mock.patch.object(playtest, 'Debugger', side_effect=original):
            self._check_original(original, lambda: playtest.run_game(
                self.build, 'original', self.save, 'during', initial_only=True))
        manifest = json.loads((self.build / 'playtest' / 'during' / 'run.json').read_text())
        self.assertEqual(manifest['error'], str(original))

    def _check_original(self, original, operation):
        try:
            operation()
        except Exception as exc:
            self.assertIs(exc, original)
            return exc
        else:
            self.fail('the original driver error was not raised')

    @contextlib.contextmanager
    def _environment(self, copy, output, pending_path=None):
        output.mkdir(parents=True, exist_ok=True)
        yield

    def test_editor_success_and_failures(self):
        source = self.copy / 'Scenario' / 'Custom' / playtest.SCENARIOS['small']
        source.parent.mkdir(parents=True, exist_ok=True)
        source.write_bytes(b'scenario')
        with mock.patch.object(playtest, 'environment', side_effect=self._environment), \
                mock.patch.object(playtest, 'map_info', return_value={'day': 0}), \
                mock.patch.object(playtest, 'dump_save'), \
                mock.patch.object(playtest.regguard, 'register_run_process'), \
                mock.patch.object(playtest.regguard, '_resume_process'), \
                mock.patch.object(playtest, 'decomp_paths', return_value=''), \
                mock.patch.object(playtest.buildgame, 'HiddenProcess', side_effect=self._process), \
                mock.patch.object(playtest.buildgame, 'window_list', return_value=self._window()), \
                mock.patch.object(playtest.ctypes, 'WinDLL', side_effect=self._user):
            try:
                status = playtest.editor_roundtrip(self.build, 'original', 'small', 'success')
            except Exception as exc:
                self.fail('editor driver failed: %r' % exc)
        self.assertTrue(status['complete'])
        self.assertTrue((self.build / 'editor' / 'success' / 'run.json').exists())

        original = OSError('editor before launch')
        with mock.patch.object(playtest, 'environment', side_effect=original):
            self._check_original(original, lambda: playtest.editor_roundtrip(
                self.build, 'original', 'small', 'before'))
        manifest = json.loads((self.build / 'editor' / 'before' / 'run.json').read_text())
        self.assertEqual(manifest['error'], str(original))

        original = OSError('editor during run')
        with mock.patch.object(playtest, 'environment', side_effect=self._environment), \
                mock.patch.object(playtest.buildgame, 'HiddenProcess', side_effect=original):
            self._check_original(original, lambda: playtest.editor_roundtrip(
                self.build, 'original', 'small', 'during'))
        manifest = json.loads((self.build / 'editor' / 'during' / 'run.json').read_text())
        self.assertEqual(manifest['error'], str(original))

    @contextlib.contextmanager
    def _real_playtest_guard(self):
        token = self._testMethodName + '-' + str(os.getpid())
        self.key = regguard.TEST_KEY_PREFIX + '\\' + token + '-main'
        self.local_key = regguard.TEST_KEY_PREFIX + '\\' + token + '-local'
        self.mutex = regguard.TEST_MUTEX_PREFIX + 'Guard-' + token
        self.run_mutex = regguard.TEST_MUTEX_PREFIX + 'Run-' + token
        game = self.root / 'game'
        game.mkdir()
        (game / 'AoW.exe').write_bytes(b'')
        fixture._seed(self.key, game)
        fixture._seed(self.local_key, game)
        fixture._set_value(self.key, 'Video', 'Display Mode', winreg.REG_DWORD, 0)
        fixture._set_value(self.key, 'Video', 'Allow Resolution Switches', winreg.REG_DWORD, 0)
        real_session = regguard.registry_session

        def session(key, **kwargs):
            kwargs['pending_path'] = self.root / 'test-pending.json'
            return real_session(key, mutex_name=self.mutex, run_mutex_name=self.run_mutex,
                                test_mode=True, **kwargs)

        try:
            with mock.patch.object(playtest, 'GAME_KEY', self.key), \
                    mock.patch.object(playtest, 'DP_KEY', self.local_key), \
                    mock.patch.object(regguard, 'registry_session', side_effect=session), \
                    mock.patch.object(playtest.ctypes, 'WinDLL', side_effect=self._user):
                yield
        finally:
            regguard.registry_restore(self.key, None)
            regguard.registry_restore(self.local_key, None)

    def test_run_game_connected_cleanup_preserves_body_error(self):
        original = OSError('run body after startup')
        cleanup = OSError('debugger close after body error')
        launched = []

        class ConnectedDebugger(FakeDebugger):
            def wait_stop(self, timeout):
                launched.append(True)
                return super().wait_stop(timeout)

            def command(self, command, timeout=120):
                if 'dvalloc' in command:
                    raise original
                return super().command(command, timeout)

            def close(self):
                raise cleanup

        with self._real_playtest_guard(), \
                mock.patch.object(playtest, 'expression', return_value='0'), \
                mock.patch.object(playtest, 'seed_commands', return_value=''), \
                mock.patch.object(playtest, 'Debugger', ConnectedDebugger):
            raised = self._check_original(original, lambda: playtest.run_game(
                self.build, 'original', self.save, 'connected', initial_only=True))
        self.assertTrue(launched, 'the debugger did not start')
        self.assertIn(str(cleanup), '\n'.join(getattr(raised, '__notes__', ())))
        manifest = json.loads((self.build / 'playtest' / 'connected' / 'run.json').read_text())
        self.assertEqual(manifest['error'], str(original))
        self.assertFalse(manifest['complete'])
        self.assertFalse((self.root / 'test-pending.json').exists())
        self.assertFalse((self.root / 'directplay-before.json').exists())

    def test_editor_connected_cleanup_preserves_body_error(self):
        source = self.copy / 'Scenario' / 'Custom' / playtest.SCENARIOS['small']
        source.parent.mkdir(parents=True, exist_ok=True)
        source.write_bytes(b'scenario')
        original = OSError('editor body after startup')
        cleanup = OSError('editor terminate after body error')
        self.post_error = original
        launched = []

        def process(*args, **kwargs):
            launched.append(True)
            result = self._process(*args, **kwargs)
            result.terminate.side_effect = cleanup
            return result

        with self._real_playtest_guard(), \
                mock.patch.object(playtest.regguard, 'register_run_process'), \
                mock.patch.object(playtest.regguard, '_resume_process'), \
                mock.patch.object(playtest.buildgame, 'HiddenProcess', side_effect=process), \
                mock.patch.object(playtest.buildgame, 'window_list', return_value=self._window()):
            raised = self._check_original(original, lambda: playtest.editor_roundtrip(
                self.build, 'original', 'small', 'connected'))
        self.assertEqual(launched, [True], 'the editor did not start')
        self.assertIn(str(cleanup), '\n'.join(getattr(raised, '__notes__', ())))
        manifest = json.loads((self.build / 'editor' / 'connected' / 'run.json').read_text())
        self.assertEqual(manifest['error'], str(original))
        self.assertFalse(manifest['complete'])
        self.assertFalse((self.root / 'test-pending.json').exists())
        self.assertFalse((self.root / 'directplay-before.json').exists())

    def test_buildgame_smoke_success_and_failures(self):
        token = self._testMethodName + '-' + str(os.getpid())
        self.key = regguard.TEST_KEY_PREFIX + '\\' + token
        self.local_key = regguard.TEST_KEY_PREFIX + '\\' + token + '-local'
        self.mutex = regguard.TEST_MUTEX_PREFIX + 'Guard-' + token
        self.run_mutex = regguard.TEST_MUTEX_PREFIX + 'Run-' + token
        game = self.root / 'game'
        game.mkdir()
        (game / 'AoW.exe').write_bytes(b'')
        fixture._seed(self.key, game)
        fixture._seed(self.local_key, game)
        real_session = regguard.registry_session
        real_open = winreg.OpenKey
        real_validate = regguard._validate_output_roots

        @contextlib.contextmanager
        def session(_key, **kwargs):
            kwargs['pending_path'] = self.root / 'test-pending.json'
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
            return user if name == 'user32' else _REAL_WIN_DLL(name, **kwargs)

        try:
            with mock.patch.object(buildgame, 'DIRECTPLAY_KEY', self.local_key), \
                    mock.patch.object(regguard, 'registry_session', side_effect=session), \
                    mock.patch.object(buildgame.ctypes, 'WinDLL', side_effect=win_dll), \
                    mock.patch('winreg.OpenKey', side_effect=open_key), \
                    mock.patch.object(buildgame, '_smoke_test') as launch:
                buildgame.smoke_test(self.build, self.copy)
                launch.assert_called_once_with(self.build, self.copy)
            manifest = json.loads((self.build / 'test-isolation.json').read_text())
            self.assertTrue(manifest['registry_restored'])
            self.assertTrue(manifest['game_registry_restored'])
            self.assertTrue(manifest['machine_registry_unchanged'])

            original = OSError('smoke before launch')
            refused = []

            def refuse_once(*args):
                if not refused:
                    refused.append(True)
                    raise original
                return real_validate(*args)

            with mock.patch.object(buildgame, 'DIRECTPLAY_KEY', self.local_key), \
                    mock.patch.object(regguard, 'registry_session', side_effect=session), \
                    mock.patch.object(regguard, '_validate_output_roots', side_effect=refuse_once), \
                    mock.patch.object(buildgame, '_smoke_test') as launch:
                self._check_original(original, lambda: buildgame.smoke_test(self.build, self.copy))
                launch.assert_not_called()
            self.assertEqual(refused, [True], 'the intended entry refusal did not fire')
            manifest = json.loads((self.build / 'test-isolation.json').read_text())
            self.assertFalse(manifest['registry_restored'])
            self.assertIn(str(original), manifest['error'])

            original = OSError('smoke during run')
            with mock.patch.object(buildgame, 'DIRECTPLAY_KEY', self.local_key), \
                    mock.patch.object(regguard, 'registry_session', side_effect=session), \
                    mock.patch.object(buildgame.ctypes, 'WinDLL', side_effect=win_dll), \
                    mock.patch('winreg.OpenKey', side_effect=open_key), \
                    mock.patch.object(buildgame, '_smoke_test', side_effect=original):
                self._check_original(original, lambda: buildgame.smoke_test(self.build, self.copy))
            manifest = json.loads((self.build / 'test-isolation.json').read_text())
            self.assertFalse(manifest['registry_restored'])
            self.assertTrue(manifest['game_registry_restored'])
            self.assertIn(str(original), manifest['error'])

            original = OSError('smoke window query after startup')
            cleanup = OSError('smoke wait after body error')
            process = self._process()
            process.wait.side_effect = cleanup
            with mock.patch.object(buildgame, 'DIRECTPLAY_KEY', self.local_key), \
                    mock.patch.object(regguard, 'registry_session', side_effect=session), \
                    mock.patch.object(buildgame.ctypes, 'WinDLL', side_effect=win_dll), \
                    mock.patch('winreg.OpenKey', side_effect=open_key), \
                    mock.patch.object(buildgame, 'HiddenProcess', return_value=process) as launch, \
                    mock.patch.object(regguard, 'register_run_process'), \
                    mock.patch.object(regguard, '_resume_process'), \
                    mock.patch.object(buildgame, 'window_list', side_effect=original):
                raised = self._check_original(original, lambda: buildgame.smoke_test(self.build, self.copy))
            launch.assert_called_once()
            self.assertIn(str(cleanup), '\n'.join(getattr(raised, '__notes__', ())))
            manifest = json.loads((self.build / 'test-isolation.json').read_text())
            self.assertIn(str(original), manifest['error'])
        finally:
            regguard.registry_restore(self.key, None)
            regguard.registry_restore(self.local_key, None)

    def _window(self):
        return [{'handle': 1, 'class': 'TMainForm', 'visible': True,
                 'title': 'Mountain Clash.hsm - Age of Wonders Editor'}]

    def _process(self, *args, **kwargs):
        process = mock.Mock()
        process.pid = 123
        process.poll.return_value = None
        process.returncode = 0
        return process

    def _user(self, name, use_last_error=True):
        if name != 'user32':
            return _REAL_WIN_DLL(name, use_last_error=use_last_error)
        user = mock.Mock()
        user.GetProcessWindowStation.return_value = 1
        user.CreateDesktopW.return_value = 123
        user.CloseDesktop.return_value = 1

        def station(_handle, _kind, buffer, _size, _needed):
            buffer.value = 'WinSta0'
            return 1

        user.GetUserObjectInformationW.side_effect = station
        user.GetMenu.return_value = 1
        user.GetSubMenu.return_value = 0
        user.GetMenuItemCount.return_value = 1
        user.GetMenuItemID.return_value = 0x1234
        user.GetMenuState.return_value = 0
        user.GetMenuStringW.side_effect = lambda menu, index, text, length, flags: setattr(text, 'value', 'Save')
        user.PostMessageW.side_effect = self._post_save
        return user

    def _post_save(self, handle, message, wparam, lparam):
        if self.post_error is not None:
            raise self.post_error
        target = self.build / 'editor' / 'success' / playtest.SCENARIOS['small']
        target.write_bytes(b'changed')
        return 1


if __name__ == '__main__':
    unittest.main()
