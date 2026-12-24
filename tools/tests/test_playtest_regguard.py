"""Mocked integration checks for native-run registry guard call sites."""
import ast
import contextlib
import ctypes as native_ctypes
import inspect
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest import mock

import playtest
import buildgame
import regguard

_REAL_WIN_DLL = native_ctypes.WinDLL


def _win32(name, **kwargs):
    if name == 'user32':
        return _user32()
    return _REAL_WIN_DLL(name, **kwargs)


def _outcome(overall):
    events = [('game', 'captured'), ('local', 'captured'),
              ('game', 'attempted'), ('local', 'attempted')]
    if overall:
        events.extend([('game', 'verified'), ('local', 'verified')])
    else:
        events.append(('error', RuntimeError('restoration failed')))
    return regguard.SessionOutcome.from_events(events, overall)


def _user32():
    user = mock.Mock()
    user.GetProcessWindowStation.return_value = 1

    def station(_handle, _kind, buffer, _size, needed):
        buffer.value = 'WinSta0'
        if needed:
            needed._obj.value = 16
        return 1

    user.GetUserObjectInformationW.side_effect = station
    user.CreateDesktopW.return_value = 123
    user.CloseDesktop.return_value = 1
    return user


class PlaytestGuardIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix='regguard-integration-'))

    def tearDown(self):
        shutil.rmtree(self.root)

    def test_environment_reserves_outputs_and_restores_directplay_after_drain(self):
        calls = {}
        events = []
        saved = {'values': [], 'children': {}}

        @contextlib.contextmanager
        def session(key, **kwargs):
            calls['key'], calls['kwargs'] = key, kwargs
            events.append('entry')
            document = {key: saved}
            if 'capture_local' in kwargs:
                document.update(kwargs['capture_local']())
            yield document
            if 'after_drain' in kwargs:
                events.append('drained')
                kwargs['after_drain']()
            if 'on_restored' in kwargs:
                kwargs['on_restored'](_outcome(True))
            events.append('exit')

        copy = self.root / 'copy'
        output = self.root / 'output'
        copy.mkdir()
        with mock.patch.dict(os.environ, {'AOW_REGISTRY_PENDING': str(self.root.parent / (self.root.name + '-pending.json'))}), \
                mock.patch.object(playtest.regguard, 'registry_session', side_effect=session), \
                mock.patch.object(playtest.regguard, 'require_registry_lease'), \
                mock.patch.object(playtest, 'registry_snapshot', return_value=None), \
                mock.patch.object(playtest, 'registry_restore',
                                  side_effect=lambda *args: events.append('directplay-restore')), \
                mock.patch.object(playtest.ctypes, 'WinDLL', side_effect=_win32), \
                mock.patch.object(playtest.winreg, 'OpenKey',
                                  return_value=contextlib.nullcontext(mock.Mock())), \
                mock.patch.object(playtest.winreg, 'SetValueEx'):
            with playtest.environment(copy, output):
                events.append('body')
        self.assertEqual(calls['key'], playtest.GAME_KEY)
        self.assertIn('output_roots', calls['kwargs'])
        self.assertIn(output, calls['kwargs']['output_roots'])
        self.assertIn(copy, calls['kwargs']['output_roots'])
        self.assertIn('after_drain', calls['kwargs'])
        self.assertLess(events.index('body'), events.index('directplay-restore'))
        self.assertLess(events.index('drained'), events.index('directplay-restore'))
        self.assertTrue((output / 'registry-before.json').exists())
        self.assertTrue((output / 'isolation.json').exists())

    def test_directplay_capture_failure_never_restores_or_deletes(self):
        calls = {}

        @contextlib.contextmanager
        def session(key, **kwargs):
            calls.update(kwargs)
            try:
                document = {key: {'values': [], 'children': {}}}
                if 'capture_local' in kwargs:
                    document.update(kwargs['capture_local']())
                yield document
            finally:
                if 'after_drain' in kwargs:
                    kwargs['after_drain']()
                if 'on_restored' in kwargs:
                    kwargs['on_restored'](_outcome(True))

        copy = self.root / 'copy'
        copy.mkdir()
        with mock.patch.dict(os.environ, {'AOW_REGISTRY_PENDING': str(self.root.parent / (self.root.name + '-pending.json'))}), \
                mock.patch.object(playtest.regguard, 'registry_session', side_effect=session), \
                mock.patch.object(playtest, 'registry_snapshot',
                                  side_effect=RuntimeError('injected capture failure')), \
                mock.patch.object(playtest, 'registry_restore') as restore, \
                mock.patch.object(playtest.ctypes, 'WinDLL', side_effect=_win32), \
                mock.patch.object(playtest.winreg, 'OpenKey',
                                  return_value=contextlib.nullcontext(mock.Mock())), \
                mock.patch.object(playtest.winreg, 'SetValueEx'):
            with self.assertRaises(RuntimeError):
                with playtest.environment(copy, self.root / 'output'):
                    self.fail('body ran after failed DirectPlay capture')
        restore.assert_not_called()

    def test_editor_refusal_never_writes_pending_output(self):
        build = self.root / 'build'
        source = build / 'original' / 'Scenario' / 'Custom' / playtest.SCENARIOS['small']
        source.parent.mkdir(parents=True)
        source.write_bytes(b'scenario')
        copy = build / 'rebuilt'
        copy.mkdir(parents=True)
        pending = build / 'editor' / 'collision' / 'run.json'

        @contextlib.contextmanager
        def refuse(*args, **kwargs):
            raise RuntimeError('injected entry refusal')
            yield

        with mock.patch.dict(os.environ, {'AOW_REGISTRY_PENDING': str(pending)}), \
                mock.patch.object(playtest, 'environment', side_effect=refuse):
            with self.assertRaises(RuntimeError):
                playtest.editor_roundtrip(build, 'rebuilt', 'small', 'collision')
        self.assertFalse(pending.exists())
        self.assertFalse((pending.parent / source.name).exists())
        save = build / 'inputs' / 'small.asg'
        save.parent.mkdir(exist_ok=True)
        save.write_bytes(b'save')
        run_pending = build / 'playtest' / 'collision-run' / 'run.json'
        with mock.patch.dict(os.environ, {'AOW_REGISTRY_PENDING': str(run_pending)}), \
                mock.patch.object(playtest, 'expression', return_value='0'), \
                mock.patch.object(playtest, 'environment', side_effect=refuse):
            with self.assertRaises(RuntimeError):
                playtest.run_game(build, 'rebuilt', save, 'collision-run')
        self.assertFalse(run_pending.exists())

    def test_diagnosis_entry_point_is_removed(self):
        self.assertFalse(hasattr(buildgame, 'diagnose_game'))

    def test_editor_offline_dump_is_outside_guarded_environment(self):
        tree = ast.parse(inspect.getsource(playtest.editor_roundtrip))
        guarded_lines = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.With):
                for item in node.items:
                    if (isinstance(item.context_expr, ast.Call)
                            and isinstance(item.context_expr.func, ast.Name)
                            and item.context_expr.func.id == 'environment'):
                        guarded_lines.update(range(node.lineno, node.end_lineno + 1))
        dump_lines = [node.lineno for node in ast.walk(tree)
                      if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                      and node.func.id == 'dump_save']
        self.assertTrue(dump_lines)
        self.assertFalse(set(dump_lines) & guarded_lines)

    def test_smoke_environment_uses_registry_guard(self):
        calls = {}
        key_path = r'Software\Triumph Studios\Age of Wonders'

        @contextlib.contextmanager
        def session(key, **kwargs):
            calls['key'], calls['kwargs'] = key, kwargs
            yield {key: None}
            if 'after_drain' in kwargs:
                opened.extend([None] * 15)
                kwargs['after_drain']()
            if 'on_restored' in kwargs:
                kwargs['on_restored'](_outcome(True))

        opened = []
        current = mock.Mock()
        current.QueryInfoKey.return_value = (0, 0, 0)

        def open_key(*args):
            opened.append(args)
            if len(opened) in (8, 9):
                return contextlib.nullcontext(current)
            raise FileNotFoundError

        with mock.patch.dict(os.environ, {'AOW_REGISTRY_PENDING': str(self.root.parent / (self.root.name + '-pending.json'))}), \
                mock.patch.object(regguard, 'registry_session', side_effect=session), \
                mock.patch.object(buildgame.ctypes, 'WinDLL', side_effect=_win32), \
                mock.patch('winreg.OpenKey', side_effect=open_key), \
                mock.patch('winreg.QueryInfoKey', return_value=(0, 0, 0)), \
                mock.patch('winreg.DeleteKeyEx') as delete_key:
            with buildgame.isolated_test_environment(self.root):
                pass
        self.assertEqual(calls.get('key'), key_path)
        self.assertIn(self.root, calls['kwargs'].get('output_roots', ()))
        delete_key.assert_not_called()
        calls.clear()
        target = self.root / 'copy'
        with mock.patch.dict(os.environ, {'AOW_REGISTRY_PENDING': str(self.root.parent / (self.root.name + '-pending.json'))}), \
                mock.patch.object(regguard, 'registry_session', side_effect=session), \
                mock.patch.object(buildgame, '_smoke_test'), \
                mock.patch.object(buildgame.ctypes, 'WinDLL', side_effect=_win32), \
                mock.patch('winreg.OpenKey', side_effect=FileNotFoundError):
            buildgame.smoke_test(self.root, target)
        self.assertIn(target, calls['kwargs'].get('output_roots', ()))

    def test_smoke_machine_capture_failure_is_unavailable(self):
        @contextlib.contextmanager
        def session(key, **kwargs):
            try:
                yield {key: None}
            finally:
                if 'after_drain' in kwargs:
                    kwargs['after_drain']()
                if 'on_restored' in kwargs:
                    kwargs['on_restored'](_outcome(False))

        with mock.patch.dict(os.environ, {'AOW_REGISTRY_PENDING': str(self.root.parent / (self.root.name + '-pending.json'))}), \
                mock.patch.object(regguard, 'registry_session', side_effect=session), \
                mock.patch.object(buildgame.ctypes, 'WinDLL', side_effect=_win32), \
                mock.patch('winreg.OpenKey', side_effect=OSError('machine read unavailable')):
            with self.assertRaises(RuntimeError):
                with buildgame.isolated_test_environment(self.root):
                    pass
        report = (self.root / 'test-isolation.json').read_text(encoding='utf-8')
        self.assertIn('machine_registry_unavailable', report)
        self.assertIn('machine read unavailable', report)

    def test_smoke_native_launch_uses_suspended_job_registration(self):
        process = mock.Mock()
        process.poll.return_value = 0
        process.pid = 123
        with mock.patch.object(regguard, 'hidden_process', return_value=process) as launcher, \
                mock.patch.object(buildgame, 'HiddenProcess', return_value=process), \
                mock.patch.object(buildgame.ctypes, 'WinDLL', side_effect=_win32), \
                mock.patch.object(buildgame, 'window_list', return_value=[]), \
                mock.patch.object(buildgame, '_TEST_DESKTOP', r'WinSta0\AoWTest'):
            with self.assertRaises(RuntimeError):
                buildgame._smoke_test(self.root, self.root)
        launcher.assert_called_once()


if __name__ == '__main__':
    unittest.main()
