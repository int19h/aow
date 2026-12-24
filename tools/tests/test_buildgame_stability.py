import contextlib
import io
import shutil
import tempfile
import unittest
from pathlib import Path

import buildgame

from .layout_support import pe32


class StabilityTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='build-stability-'))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.tree = buildgame.Tree(self.tmp / 'src', self.tmp / 'out')
        self.tree.out.mkdir(parents=True)
        self.product = self.tree.out / 'AoWEPACK.dpl'
        self.map_path = self.tree.out / 'AoWEPACK.map'

    def fake_compile(self, forms, map_text=None, second_forms=None):
        calls = []
        if map_text is None:
            map_text = (' 0001:00010000       Format\n'
                        ' 0001:00010000       Format\n'
                        ' 0001:000005E4       Format\n'
                        ' 0001:00012000       TAoWEngine.RegisteredTo\n'
                        ' 0001:00012000       TAoWEngine.RegisteredTo\n')
        if second_forms is None:
            second_forms = [buildgame.UNSTABLE_SITES[1]['good']] * len(forms)

        def compile_once():
            form = forms[len(calls)]
            second_form = second_forms[len(calls)]
            calls.append((form, second_form))
            code = bytearray(0x20000)
            at = 0x10000 + buildgame.UNSTABLE_SITES[0]['routine_offset']
            code[at:at + len(form)] = form
            at = 0x12000 + buildgame.UNSTABLE_SITES[1]['routine_offset']
            code[at:at + len(second_form)] = second_form
            self.product.write_bytes(pe32([('CODE', len(code), bytes(code), 0x60000020)]))
            self.map_path.write_text(map_text, encoding='ascii')
            dcu_dir = self.tree.dcu / 'AoWEPACK'
            dcu_dir.mkdir(parents=True, exist_ok=True)
            (dcu_dir / ('attempt%d.dcu' % len(calls))).write_bytes(bytes([len(calls)]))
            return {'project': 'fake'}

        return compile_once, calls

    def run_stable(self, compile_once):
        with contextlib.redirect_stdout(io.StringIO()):
            return buildgame._compile_module_stable('AoWEPACK', self.tree, compile_once=compile_once)

    def test_songname_of_soundp(self):
        site, = [s for s in buildgame.UNSTABLE_SITES if s['module'] == 'SoundP']
        product, calls = self.tree.out / 'SoundP.dpl', []

        def compile_once(forms):
            code = bytearray(0x6000)
            at = 0x5908 + site['routine_offset']
            code[at:at + len(forms[len(calls)])] = forms[len(calls)]
            calls.append(1)
            product.write_bytes(pe32([('CODE', len(code), bytes(code), 0x60000020)]))
            (self.tree.out / 'SoundP.map').write_text(' 0001:00005908       GetSongName\n', encoding='ascii')
            return {}
        for forms, verdicts in (([site['good']], ['good']), ([site['bad'], site['good']], ['bad', 'good'])):
            calls.clear()
            with self.subTest(verdicts=verdicts), contextlib.redirect_stdout(io.StringIO()):
                info = buildgame._compile_module_stable('SoundP', self.tree, compile_once=lambda: compile_once(forms))
                self.assertEqual(verdicts, [a['sites'][0]['verdict'] for a in info['stability_attempts']])

    def test_bad_then_good(self):
        compile_once, calls = self.fake_compile([
            buildgame.UNSTABLE_SITES[0]['bad'], buildgame.UNSTABLE_SITES[0]['good']])
        info = self.run_stable(compile_once)
        self.assertEqual(2, len(calls))
        attempts = info['stability_attempts']
        self.assertEqual([1, 2], [record['attempt'] for record in attempts])
        self.assertEqual(['bad', 'good'], [record['sites'][0]['verdict'] for record in attempts])
        self.assertNotEqual(attempts[0]['product_sha256'], attempts[1]['product_sha256'])
        self.assertEqual(buildgame.UNSTABLE_SITES[0]['good'].hex(), attempts[-1]['sites'][0]['bytes_seen'])
        self.assertEqual(['attempt2.dcu'], [path.name for path in (self.tree.dcu / 'AoWEPACK').iterdir()])

    def test_always_bad_fails_after_site_limit(self):
        limit = buildgame.UNSTABLE_SITES[0]['attempts']
        compile_once, calls = self.fake_compile([buildgame.UNSTABLE_SITES[0]['bad']] * limit)
        with self.assertRaises(buildgame.StabilityError) as raised:
            self.run_stable(compile_once)
        self.assertEqual(limit, len(calls))
        self.assertIn('after 33 attempts', str(raised.exception))
        attempts = raised.exception.info['stability_attempts']
        self.assertEqual(limit, len(attempts))
        self.assertTrue(all(record['sites'][0]['verdict'] == 'bad' for record in attempts))
        self.assertTrue(all(len(record['product_sha256']) == 64 for record in attempts))

    def test_unknown_bytes_fail_at_once(self):
        compile_once, calls = self.fake_compile([bytes(10)])
        with self.assertRaises(buildgame.StabilityError) as raised:
            self.run_stable(compile_once)
        self.assertEqual(1, len(calls))
        self.assertIn('stability bytes need review', str(raised.exception))
        attempt = raised.exception.info['stability_attempts'][0]
        self.assertEqual('unknown', attempt['sites'][0]['verdict'])
        self.assertEqual(bytes(10).hex(), attempt['sites'][0]['bytes_seen'])

    def test_missing_symbol_fails_at_once(self):
        compile_once, calls = self.fake_compile([buildgame.UNSTABLE_SITES[0]['good']],
                                                 ' 0001:00000100       Other\n')
        with self.assertRaises(buildgame.StabilityError) as raised:
            self.run_stable(compile_once)
        self.assertEqual(1, len(calls))
        self.assertIn('expected one map symbol Format, found 0', str(raised.exception))
        attempt = raised.exception.info['stability_attempts'][0]
        self.assertIn('error', attempt)
        self.assertEqual(64, len(attempt['product_sha256']))

    def test_nonunique_symbol_fails_at_once(self):
        compile_once, calls = self.fake_compile([buildgame.UNSTABLE_SITES[0]['good']],
                                                 ' 0001:00010000       Format\n'
                                                 ' 0001:00020000       Format\n')
        with self.assertRaises(buildgame.StabilityError) as raised:
            self.run_stable(compile_once)
        self.assertEqual(1, len(calls))
        self.assertIn('expected one map symbol Format, found 2', str(raised.exception))

    def test_second_site_bad_then_good(self):
        compile_once, calls = self.fake_compile(
            [buildgame.UNSTABLE_SITES[0]['good']] * 2,
            second_forms=[buildgame.UNSTABLE_SITES[1]['bad'], buildgame.UNSTABLE_SITES[1]['good']])
        info = self.run_stable(compile_once)
        self.assertEqual(2, len(calls))
        attempts = info['stability_attempts']
        self.assertEqual(['bad', 'good'], [record['sites'][1]['verdict'] for record in attempts])
        self.assertTrue(all(record['sites'][0]['verdict'] == 'good' for record in attempts))

    def test_retries_until_both_sites_are_good(self):
        first = buildgame.UNSTABLE_SITES[0]
        second = buildgame.UNSTABLE_SITES[1]
        compile_once, calls = self.fake_compile(
            [first['good'], first['bad'], first['good']],
            second_forms=[second['bad'], second['good'], second['good']])
        info = self.run_stable(compile_once)
        self.assertEqual(3, len(calls))
        attempts = info['stability_attempts']
        self.assertEqual([['good', 'bad'], ['bad', 'good'], ['good', 'good']],
                         [[site['verdict'] for site in record['sites']] for record in attempts])

    def test_second_site_symbol_must_be_unique(self):
        compile_once, calls = self.fake_compile(
            [buildgame.UNSTABLE_SITES[0]['good']],
            ' 0001:00010000       Format\n'
            ' 0001:00012000       TAoWEngine.RegisteredTo\n'
            ' 0001:00013000       TAoWEngine.RegisteredTo\n')
        with self.assertRaises(buildgame.StabilityError) as raised:
            self.run_stable(compile_once)
        self.assertEqual(1, len(calls))
        self.assertIn('expected one map symbol TAoWEngine.RegisteredTo, found 2', str(raised.exception))

    def test_second_site_always_bad_uses_its_limit(self):
        limit = buildgame.UNSTABLE_SITES[1]['attempts']
        compile_once, calls = self.fake_compile(
            [buildgame.UNSTABLE_SITES[0]['good']] * limit,
            second_forms=[buildgame.UNSTABLE_SITES[1]['bad']] * limit)
        with self.assertRaises(buildgame.StabilityError) as raised:
            self.run_stable(compile_once)
        self.assertEqual(limit, len(calls))
        self.assertIn('TAoWEngine.RegisteredTo after %d attempts' % limit, str(raised.exception))

    def test_good_first_attempt_is_recorded(self):
        compile_once, calls = self.fake_compile([buildgame.UNSTABLE_SITES[0]['good']])
        info = self.run_stable(compile_once)
        self.assertEqual(1, len(calls))
        self.assertEqual(['good', 'good'],
                         [site['verdict'] for site in info['stability_attempts'][0]['sites']])


if __name__ == '__main__':
    unittest.main()
