"""checkall --runtime refuses a build without a manifest, and match.py counts patched routines apart from MATCH."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path

import checkall


class InvalidBuild(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix='runtime-build-'))
        self.addCleanup(shutil.rmtree, self.dir, True)

    def test_invalid_build_is_refused(self):
        """checkall --runtime checks nothing on a build without a valid manifest or source snapshot."""
        build = self.dir / 'build'
        build.mkdir()
        out = self.dir / 'out'
        self.assertEqual(checkall.main(['--runtime', str(build), '--out', str(out)]), 1)
        summary = json.loads((out / 'summary.json').read_text())
        self.assertIn('no manifest', summary['error'])
        self.assertEqual(summary['groups'], [])
        (build / 'build.json').write_text(json.dumps({'complete': False, 'build': {}}))
        self.assertEqual(checkall.main(['--runtime', str(build), '--out', str(out)]), 1)
        summary = json.loads((out / 'summary.json').read_text())
        self.assertIn('build not complete', summary['error'])
        self.assertIn('no source snapshot', summary['error'])


class PostLinkPatchedMatchExclusion(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix='runtime-patched-'))
        self.addCleanup(shutil.rmtree, self.dir, True)

    def _run_match_fixture(self, quiet=False, corrupt_patch=False, reg_override=None):
        import io, struct, sys
        from contextlib import redirect_stdout
        from unittest import mock
        import layout_register, match
        from .layout_support import pe32

        # Two functions in AoWReg:
        # 1) NormalHelper at 0x00 (B8 2A 00 00 00 C3, 6 bytes, nominal 6) -> recovery MATCH
        # 2) AoWCDInserted at 0x08 (prologue 6B + 56B patched body + 10B tail, nominal 25) -> post_link_patch
        normal = bytes.fromhex('b82a000000c39090')
        prologue = bytes.fromhex('5356575133db')
        patched_body = b'\xb3\x01' + b'\x90' * 54
        new_body = (b'\xb3\x00' + b'\x90' * 54) if corrupt_patch else patched_body
        tail = bytes.fromhex('8bc35a5f5e5bc38d4000')
        orig_code = normal + prologue + patched_body + tail
        new_code = normal + prologue + new_body + tail
        reloc = struct.pack('<IIHH', 0x1000, 12, 0, 0)

        def make_img(code, base):
            raw = bytearray(pe32([('CODE', len(code), code, 0x60000020),
                                  ('.reloc', len(reloc), reloc, 0x42000040)], image_base=base))
            struct.pack_into('<II', raw, 0x98 + 96 + 8 * 5, 0x2000, len(reloc))
            return bytes(raw)

        orig_bytes = make_img(orig_code, 0x55700000)
        new_bytes = make_img(new_code, 0x00400000)
        sub = Path(tempfile.mkdtemp(dir=self.dir))
        orig_pe = sub / 'AoWEPACK.dpl'
        new_pe = sub / 'host.exe'
        map_path = sub / 'host.map'
        sig_path = sub / 'sigs.json'
        reg_path = sub / 'register.json'
        orig_pe.write_bytes(orig_bytes)
        new_pe.write_bytes(new_bytes)
        map_path.write_text(
            ' Start         Length     Name                   Class\n'
            ' 0001:00000000 %08XH .text                   CODE\n'
            'Detailed map of segments\n'
            ' 0001:00000000 %08X C=CODE     S=.text    G=(none)   M=AoWReg   ACBP=A9\n'
            '  Address         Publics by Value\n'
            ' 0001:00000000       NormalHelper\n'
            ' 0001:00000008       AoWCDInserted\n' % (len(new_code), len(new_code)),
            encoding='latin1',
        )
        sig_path.write_text(json.dumps([
            {'name': 'AoWReg.NormalHelper@11111111', 'addr': '55701000', 'size': 6},
            {'name': 'AoWReg.AoWCDInserted@82678C4D', 'addr': '55701008', 'size': 25},
        ]), encoding='utf-8')
        reg_path.write_text(json.dumps({
            'schema': 1,
            'entries': [{
                'id': 'cd-inserted',
                'kind': 'shipped_content',
                'delivery': 'post_link_patch',
                'module': 'AoWEPACK.dpl',
                'original_sha256': layout_register.sha256_bytes(orig_bytes),
                'symbol': 'AoWCDInserted',
                'symbol_offset': 6,
                'before_hex': prologue.hex(),
                'after_hex': tail.hex(),
                'source': [],
                'evidence': 'test',
                'spans': [{'file_offset': 0x200 + 8 + 6, 'va': 0x5570100e,
                           'length': 56, 'shipped_hex': patched_body.hex()}],
            }],
        }), encoding='utf-8')

        argv = ['match.py'] + (['--quiet'] if quiet else []) + [
            '--units', 'AoWReg', str(new_pe), str(map_path), str(orig_pe), str(sig_path)]
        buf = io.StringIO()
        with mock.patch.object(layout_register, 'DEFAULT', reg_override or reg_path), \
             mock.patch.object(sys, 'argv', argv), \
             mock.patch('ownership.owned_units_of', return_value={'aowreg'}), \
             redirect_stdout(buf):
            match.main()
        return buf.getvalue()

    def test_post_link_patched_routine_excluded_from_match_credit_and_reported_separately(self):
        # Runtime-style full output: NormalHelper earns MATCH (1 of 1, 6 of 6 bytes); AoWCDInserted is PATCHED, not MATCH.
        out_full = self._run_match_fixture(quiet=False, corrupt_patch=False)
        self.assertIn('1 of 1 functions match, 6 of 6 bytes', out_full)
        self.assertIn('AoWCDInserted', out_full)
        self.assertIn('PATCHED', out_full)
        self.assertIn('post-link patched (excluded from MATCH): 1 of 1 agree, 25 of 25 bytes', out_full)

        # Host-style --quiet output: identical 1 of 1 MATCH total and separate patched summary.
        out_quiet = self._run_match_fixture(quiet=True, corrupt_patch=False)
        self.assertIn('1 of 1 functions match, 6 of 6 bytes', out_quiet)
        self.assertIn('post-link patched (excluded from MATCH): 1 of 1 agree, 25 of 25 bytes', out_quiet)

        # Corrupted patched byte: reported even under --quiet.
        out_bad_quiet = self._run_match_fixture(quiet=True, corrupt_patch=True)
        self.assertIn('patched differs', out_bad_quiet)
        self.assertIn('post-link patched (excluded from MATCH): 0 of 1 agree, 0 of 25 bytes', out_bad_quiet)

        out_bad_full = self._run_match_fixture(quiet=False, corrupt_patch=True)
        self.assertIn('1 of 1 functions match, 6 of 6 bytes', out_bad_full)
        self.assertRegex(out_bad_full, r'AoWCDInserted +patched differs')

        # Missing or unreadable register evidence must fail visibly rather than restoring MATCH accounting.
        missing_reg = self.dir / 'missing-register.json'
        corrupt_reg = self.dir / 'corrupt-register.json'
        corrupt_reg.write_text('{not valid json', encoding='utf-8')
        for label, bad_reg in (('missing_register', missing_reg), ('corrupt_register', corrupt_reg)):
            with self.subTest(case=label):
                with self.assertRaises(SystemExit) as ctx:
                    self._run_match_fixture(quiet=False, corrupt_patch=False, reg_override=bad_reg)
                self.assertNotEqual(ctx.exception.code, 0)


if __name__ == '__main__':
    unittest.main()
