"""Export and import directory reads in peraw and buildgame against pefile."""
import importlib.util
import shutil
import struct
import tempfile
import unittest
from unittest import mock
from pathlib import Path

import pefile

import buildgame
import delphi_rtti
import exports as exports_tool
import match
import modules
import peraw
import reloc_index

from .layout_support import align, pe32

_EXPORTHASH_SPEC = importlib.util.spec_from_file_location(
    'exporthash_cli', Path(peraw.__file__).with_name('exporthash.py'))
exporthash_cli = importlib.util.module_from_spec(_EXPORTHASH_SPEC)
_EXPORTHASH_SPEC.loader.exec_module(exporthash_cli)

GAME = modules.GAME


def pefile_exports(path):
    pe = pefile.PE(str(path), fast_load=True, max_symbol_exports=65536)
    pe.parse_data_directories(directories=[0])
    symbols = getattr(getattr(pe, 'DIRECTORY_ENTRY_EXPORT', None), 'symbols', [])
    names = {s.name.decode('latin1') for s in symbols if s.name}
    ordinals = {s.ordinal for s in symbols}
    rows = [(s.address, s.name.decode('latin1') if s.name else None, s.ordinal,
             s.name_offset if s.name else None) for s in symbols]
    return names, ordinals, rows


def pefile_imports(path):
    pe = pefile.PE(str(path), fast_load=True)
    pe.parse_data_directories(directories=[1])
    return tuple(
        (d.dll.decode('latin1'),
         tuple((i.address, i.name.decode('latin1') if i.name else None,
                None if i.name else i.ordinal) for i in d.imports))
        for d in getattr(pe, 'DIRECTORY_ENTRY_IMPORT', []))


def pe_with_exports(export_names, ordinal_base=1, unnamed_rvas=(), gap_indices=(), same_rva=False,
                    with_reloc=False):
    """A synthetic PE32 with an .edata section carrying named and ordinal-only exports."""
    gaps = set(gap_indices)
    func_rvas = []
    name_entries = []
    idx = 0
    for name in export_names:
        while idx in gaps:
            func_rvas.append(0)
            idx += 1
        func_rvas.append(0x1000 if same_rva else (0x1000 + 4 * idx))
        name_entries.append((name, idx))
        idx += 1
    for rva in unnamed_rvas:
        while idx in gaps:
            func_rvas.append(0)
            idx += 1
        func_rvas.append(rva)
        idx += 1
    max_target = max([0x1000] + [r for r in func_rvas if r], default=0x1000)
    code_size = max(0x100, max_target - 0x1000 + 4)
    base_rva = 0x1000 + align(code_size, 0x1000)
    n_funcs = len(func_rvas)
    n_names = len(name_entries)
    funcs_off = 40
    names_off = funcs_off + 4 * n_funcs
    ords_off = names_off + 4 * n_names
    strs_off = ords_off + 2 * n_names
    strings = bytearray(b'synthetic.dpl\0')
    name_rvas = []
    for text, _ in name_entries:
        name_rvas.append(base_rva + strs_off + len(strings))
        strings += text.encode('latin1') + b'\0'
    edata = bytearray(strs_off) + strings
    struct.pack_into('<IIIIIIIIII', edata, 0,
                     0, 0, 0, base_rva + strs_off, ordinal_base, n_funcs, n_names,
                     base_rva + funcs_off, base_rva + names_off if n_names else 0,
                     base_rva + ords_off if n_names else 0)
    for i, rva in enumerate(func_rvas):
        struct.pack_into('<I', edata, funcs_off + 4 * i, rva)
    for i, (nrva, (_, ord_idx)) in enumerate(zip(name_rvas, name_entries)):
        struct.pack_into('<I', edata, names_off + 4 * i, nrva)
        struct.pack_into('<H', edata, ords_off + 2 * i, ord_idx)
    sections = [('CODE', code_size, b'\xc3' * code_size, 0x60000020),
                ('.edata', len(edata), bytes(edata), 0x40000040)]
    reloc_rva = base_rva + align(len(edata), 0x1000)
    reloc_bytes = struct.pack('<IIHH', 0x1000, 12, 0x3000, 0x0000)
    if with_reloc:
        sections.append(('.reloc', len(reloc_bytes), reloc_bytes, 0x42000040))
    raw = bytearray(pe32(sections))
    coff = struct.unpack_from('<I', raw, 0x3c)[0] + 4
    if with_reloc:
        chars = struct.unpack_from('<H', raw, coff + 18)[0]
        struct.pack_into('<H', raw, coff + 18, chars & ~0x0001)
    opt = coff + 20
    struct.pack_into('<II', raw, opt + 96, base_rva, len(edata))
    if with_reloc:
        struct.pack_into('<II', raw, opt + 96 + 8 * 5, reloc_rva, len(reloc_bytes))
    return bytes(raw)


class ShippedExportsAndImports(unittest.TestCase):
    MODULES = ('aowDPlay.dpl', 'Enginep.dpl', 'AoWEPACK.dpl', 'VCL30.dpl', 'AoW.exe', 'AoWEd.exe')

    def setUp(self):
        missing = [m for m in self.MODULES if not (GAME / m).is_file()]
        if missing:
            self.skipTest('needs installed game modules: ' + ', '.join(missing))

    def test_exports_equal_pefile_on_shipped_modules(self):
        for filename in self.MODULES:
            with self.subTest(module=filename):
                path = GAME / filename
                want_names, want_ordinals, want_rows = pefile_exports(path)
                got_names, got_ordinals = buildgame.original_exports(path)
                self.assertEqual(got_names, want_names)
                self.assertEqual(got_ordinals, want_ordinals)
                self.assertEqual(buildgame.export_names(path), want_names)
                self.assertEqual([tuple(e) for e in peraw.file_exports(path)], want_rows)

    def test_imports_equal_pefile_on_shipped_modules(self):
        for filename in ('aowDPlay.dpl', 'Enginep.dpl', 'AoWEPACK.dpl', 'AoW.exe'):
            with self.subTest(module=filename):
                path = GAME / filename
                got = tuple((d.dll, tuple((s.address, s.name, s.ordinal) for s in d.imports))
                            for d in peraw.file_imports(path))
                self.assertEqual(got, pefile_imports(path))

    def test_aowepack_crosses_8192_export_cap_across_tools(self):
        path = GAME / 'AoWEPACK.dpl'
        raw_exports = peraw.file_exports(path)
        self.assertGreater(len(raw_exports), 8192)
        self.assertEqual(len(raw_exports), 10036)

        self.assertEqual(len(exports_tool.exports(path)),
                         len({e.name.partition('@')[0] for e in raw_exports}))
        hashes, plain = exporthash_cli.read_names(path)
        self.assertEqual(len(hashes) + len(plain), len(raw_exports))
        rtti_img = delphi_rtti.Image(str(path))
        self.assertEqual(len(rtti_img._exports), len(raw_exports))

        mimg = match.Image(str(path))
        mimg.pe.parse_data_directories(directories=[0])
        self.assertEqual(len(mimg.pe.DIRECTORY_ENTRY_EXPORT.symbols), len(raw_exports))

        relocs = peraw.relocations(peraw.Image(path.read_bytes()))
        self.assertEqual(relocs, tuple(reloc_index.relocations(mimg).starts))
        self.assertGreater(len(relocs), 60000)


class SyntheticAndCache(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix='peraw-dir-'))
        self.addCleanup(shutil.rmtree, self.dir, True)

    def test_ordinal_gaps_and_unnamed_exports_match_pefile(self):
        path = self.dir / 'mod.dpl'
        path.write_bytes(pe_with_exports(['Alpha@11111111', 'Beta@22222222'],
                                         ordinal_base=5, unnamed_rvas=[0x1040], gap_indices=[0, 2]))
        want_names, want_ordinals, want_rows = pefile_exports(path)
        got_names, got_ordinals = buildgame.original_exports(path)
        self.assertEqual(got_names, want_names)
        self.assertEqual(got_ordinals, want_ordinals)
        self.assertEqual(got_ordinals, {6, 8, 9})
        self.assertEqual([tuple(e) for e in peraw.file_exports(path)], want_rows)

    def test_cache_reuses_unchanged_content_and_invalidates_on_same_size_overwrite(self):
        path = self.dir / 'same_size.dpl'
        first = pe_with_exports(['Unit.First@AAAAAAAA'])
        second = pe_with_exports(['Unit.Other@BBBBBBBB'])
        self.assertEqual(len(first), len(second))

        path.write_bytes(first)
        self.assertEqual(buildgame.export_names(path), {'Unit.First@AAAAAAAA'})
        with mock.patch.object(peraw, 'exports', wraps=peraw.exports) as spy:
            self.assertEqual(buildgame.export_names(path), {'Unit.First@AAAAAAAA'})
            self.assertEqual(buildgame.original_exports(path), ({'Unit.First@AAAAAAAA'}, {1}))
            self.assertEqual(spy.call_count, 0)

        # Back-to-back same-size overwrite within one filesystem timestamp tick must not return stale data.
        path.write_bytes(second)
        self.assertEqual(buildgame.export_names(path), {'Unit.Other@BBBBBBBB'})
        self.assertEqual(buildgame.original_exports(path), ({'Unit.Other@BBBBBBBB'}, {1}))

    def test_exceeds_pefile_default_export_and_repeated_symbol_caps(self):
        many = ['Unit.Sym%05d@12345678' % i for i in range(9000)]
        p_many = self.dir / 'many.dpl'
        p_many.write_bytes(pe_with_exports(many, with_reloc=True))
        self.assertEqual(len(peraw.file_exports(p_many)), 9000)

        repeated = ['Unit.Alias%03d@12345678' % i for i in range(150)]
        p_rep = self.dir / 'repeated.dpl'
        p_rep.write_bytes(pe_with_exports(repeated, same_rva=True, with_reloc=True))
        self.assertEqual(len(peraw.file_exports(p_rep)), 150)
        hashes, plain = exporthash_cli.read_names(p_rep)
        self.assertEqual(len(hashes) + len(plain), 150)
        mimg = match.Image(str(p_rep))
        mimg.pe.parse_data_directories(directories=[0])
        self.assertEqual(len(mimg.pe.DIRECTORY_ENTRY_EXPORT.symbols), 150)

    def test_null_named_export_and_forwarded_export_fail_closed(self):
        raw = bytearray(pe_with_exports(['Unit.Null@11111111'], with_reloc=True))
        img = peraw.Image(raw)
        edata_rva, edata_size = img.directories[0]
        funcs_rva = struct.unpack_from('<I', raw, img.rva_to_offset(edata_rva + 28, 4))[0]
        struct.pack_into('<I', raw, img.rva_to_offset(funcs_rva, 4), 0)
        with self.assertRaises(peraw.PEError):
            peraw.exports(peraw.Image(raw))

        fwd = bytearray(pe_with_exports(['Unit.Fwd@11111111'], with_reloc=True))
        img2 = peraw.Image(fwd)
        edata_rva2, _ = img2.directories[0]
        funcs_rva2 = struct.unpack_from('<I', fwd, img2.rva_to_offset(edata_rva2 + 28, 4))[0]
        struct.pack_into('<I', fwd, img2.rva_to_offset(funcs_rva2, 4), edata_rva2 + 40)
        p_fwd = self.dir / 'fwd.dpl'
        p_fwd.write_bytes(fwd)
        with self.assertRaises(peraw.PEError):
            peraw.file_exports(p_fwd)

    def test_duplicate_import_address_fails_closed(self):
        idata = bytearray(0x80)
        # Two descriptors sharing the same FirstThunk RVA (0x2050).
        struct.pack_into('<IIIII', idata, 0, 0x2040, 0, 0, 0x2060, 0x2050)
        struct.pack_into('<IIIII', idata, 20, 0x2040, 0, 0, 0x2068, 0x2050)
        struct.pack_into('<I', idata, 0x40, 0x80000001)
        struct.pack_into('<I', idata, 0x50, 0x80000001)
        idata[0x60:0x66] = b'a.dll\0'
        idata[0x68:0x6e] = b'b.dll\0'
        raw = bytearray(pe32([('CODE', 0x100, b'\xc3' * 0x100, 0x60000020),
                              ('.idata', len(idata), bytes(idata), 0xc0000040)]))
        opt = struct.unpack_from('<I', raw, 0x3c)[0] + 24
        struct.pack_into('<II', raw, opt + 96 + 8, 0x2000, len(idata))
        with self.assertRaises(peraw.PEError):
            peraw.imports(peraw.Image(raw))
        mimg = match.Image('dup.exe', data=bytes(raw))
        with self.assertRaises(peraw.PEError):
            match.parse_imports_once(mimg)

    def test_relocations_validation(self):
        def make_reloc_pe(reloc_bytes, stripped=False, code_vsize=0x100):
            raw = bytearray(pe32([('CODE', code_vsize, b'\x00' * 0x200, 0x60000020),
                                  ('.reloc', max(len(reloc_bytes), 1), reloc_bytes or b'\0', 0x42000040)]))
            coff = struct.unpack_from('<I', raw, 0x3c)[0] + 4
            chars = struct.unpack_from('<H', raw, coff + 18)[0]
            struct.pack_into('<H', raw, coff + 18, (chars | 0x0001) if stripped else (chars & ~0x0001))
            opt = coff + 20
            if reloc_bytes:
                struct.pack_into('<II', raw, opt + 96 + 8 * 5, 0x2000, len(reloc_bytes))
            return peraw.Image(raw)

        good = make_reloc_pe(struct.pack('<IIHH', 0x1000, 12, 0x3004, 0x3008))
        self.assertEqual(peraw.relocations(good), (0x401004, 0x401008))
        # Stripped, missing, small block, unsupported type, overlapping, and raw_pad target all fail.
        for bad in (
            make_reloc_pe(struct.pack('<IIHH', 0x1000, 12, 0x3004, 0), stripped=True),
            make_reloc_pe(b''),
            make_reloc_pe(struct.pack('<II', 0x1000, 4)),
            make_reloc_pe(struct.pack('<IIHH', 0x1000, 12, 0x1004, 0)),
            make_reloc_pe(struct.pack('<IIHH', 0x1000, 12, 0x3004, 0x3006)),
            make_reloc_pe(struct.pack('<IIHH', 0x1000, 12, 0x3180, 0), code_vsize=0x100),
        ):
            with self.assertRaises(peraw.PEError):
                peraw.relocations(bad)

    def test_non_depth3_resource_leaf_fails_closed(self):
        raw = pe32([('CODE', 0x10, b'\xc3' * 0x10, 0x60000020)],
                   resource={('id', 10): {('name', 'PACKAGEINFO'): b'1234'}})
        p = self.dir / 'depth2.dpl'
        p.write_bytes(raw)
        with self.assertRaises(peraw.PEError):
            list(buildgame.resources(p))

    def test_unit_table_above_2000_rows_and_truncated_table_rejected(self):
        count = 2500
        # Entry point at 0x401000: B8 <table_va> E8 00 00 00 00 C3
        table_va = 0x402000
        entry_code = b'\xb8' + struct.pack('<I', table_va) + b'\xe8\x00\x00\x00\x00\xc3'
        code = entry_code.ljust(0x100, b'\xc3')
        table = bytearray(8 + 8 * count)
        struct.pack_into('<II', table, 0, count, table_va + 8)
        for i in range(count):
            struct.pack_into('<II', table, 8 + 8 * i, 0x401020, 0)
        reloc = struct.pack('<IIHH', 0x1000, 12, 0x3001, 0)
        raw = bytearray(pe32([('CODE', len(code), code, 0x60000020),
                              ('DATA', len(table), bytes(table), 0xc0000040),
                              ('.reloc', len(reloc), reloc, 0x42000040)]))
        coff = struct.unpack_from('<I', raw, 0x3c)[0] + 4
        struct.pack_into('<H', raw, coff + 18, struct.unpack_from('<H', raw, coff + 18)[0] & ~0x0001)
        reloc_rva = peraw.Image(raw).sections[2]['rva']
        struct.pack_into('<II', raw, coff + 20 + 96 + 8 * 5, reloc_rva, len(reloc))
        exe = self.dir / 'large.exe'
        exe.write_bytes(raw)
        rows = buildgame.initialization_table(exe)
        self.assertEqual(len(rows), count)

        # Declare more rows than file-backed in DATA: must not be silently truncated.
        struct.pack_into('<I', raw, peraw.Image(raw).rva_to_offset(0x2000, 4), count + 500)
        trunc = self.dir / 'trunc.exe'
        trunc.write_bytes(raw)
        with self.assertRaises((RuntimeError, peraw.PEError)):
            buildgame.initialization_table(trunc)


class MalformedAndTruncationControls(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix='peraw-controls-'))
        self.addCleanup(shutil.rmtree, self.dir, True)

    @staticmethod
    def import_blob(ilt=0x1080, iat=0x1080, oft=0x1040, ft=0x1060, ts=0, dll=b'Enginep.dpl',
                    dir_size=40, name=b'Missing', hint=41):
        sec = bytearray(512)
        struct.pack_into('<IIIII', sec, 0, oft, ts, 0, 0x10c0, ft)
        if 0x1000 <= oft < 0x1200:
            struct.pack_into('<I', sec, oft - 0x1000, ilt)
        if 0x1000 <= ft < 0x1200:
            struct.pack_into('<I', sec, ft - 0x1000, iat)
        struct.pack_into('<H', sec, 128, hint)
        sec[130:130 + len(name)] = name
        sec[192:192 + len(dll)] = dll
        raw = bytearray(pe32([('.idata', 512, bytes(sec), 0xc0000040)]))
        opt = struct.unpack_from('<I', raw, 0x3c)[0] + 24
        struct.pack_into('<II', raw, opt + 96 + 8, 0x1000, dir_size)
        return bytes(raw)

    def test_import_oft_iat_inconsistency_and_malformed_descriptors_fail_closed(self):
        provider = self.dir / 'Enginep.dpl'
        consumer = self.dir / 'AoW.exe'
        provider.write_bytes(pe_with_exports(['Present']))

        # Valid positive controls: no OFT, bound with OFT, ordinal, and absent import directory.
        for valid in (
            self.import_blob(oft=0, ilt=0, iat=0x1080, name=b'Present'),
            self.import_blob(ts=1, ilt=0x1080, iat=0x12345678, name=b'Present'),
            self.import_blob(ilt=0x80000001, iat=0x80000001, name=b'Present'),
            pe32([('CODE', 5, b'abcde', 0x60000020)]),
        ):
            consumer.write_bytes(valid)
            buildgame.check_imports(consumer, self.dir)

        # Malformed / inconsistent cases that must fail loudly in peraw.imports and in the build's import check.
        malformed = {
            'empty_ilt_live_iat': self.import_blob(ilt=0, iat=0x1080, name=b'Missing'),
            'empty_both': self.import_blob(ilt=0, iat=0),
            'short_directory': self.import_blob(dir_size=8, name=b'Present'),
            'reserved_ordinal_bits': self.import_blob(ilt=0x80010001, iat=0x80010001),
            'bound_without_oft': self.import_blob(oft=0, ts=1, iat=0x81230001),
            'unmapped_iat': self.import_blob(ft=0x2000, name=b'Present'),
            'unbound_oft_ne_iat': self.import_blob(ts=0, ilt=0x1080, iat=0x1090, name=b'Present'),
            'empty_symbol_name': self.import_blob(name=b''),
            'empty_dll_name': self.import_blob(dll=b'', name=b'Present'),
        }
        for label, blob in malformed.items():
            with self.subTest(case=label):
                with self.assertRaises(peraw.PEError):
                    peraw.imports(peraw.Image(blob))
                consumer.write_bytes(blob)
                peraw._IMPORTS_CACHE.clear()
                with self.assertRaises(peraw.PEError):
                    buildgame.check_imports(consumer, self.dir)

    def test_export_extent_unmapped_target_forwarder_and_name_bounds(self):
        # 530-byte export name preserved without 512-byte truncation.
        long_name = 'A' * 530
        p_long = self.dir / 'long.dpl'
        p_long.write_bytes(pe_with_exports([long_name]))
        self.assertEqual(buildgame.export_names(p_long), {long_name})

        # Valid forwarder inside string area is accepted by peraw.exports; BSS export is accepted.
        valid_fwd = bytearray(pe_with_exports(['Present']) + b'\0' * 0x200)
        img = peraw.Image(valid_fwd)
        edata_rva, edata_sz = img.directories[0]
        edata_sec = next(s for s in img.sections if s['name'] == '.edata')
        fwd_off_in_sec = edata_sz
        fwd_text = b'Other.Hello\0'
        valid_fwd[edata_sec['file_offset'] + fwd_off_in_sec:
                  edata_sec['file_offset'] + fwd_off_in_sec + len(fwd_text)] = fwd_text
        opt = struct.unpack_from('<I', valid_fwd, 0x3c)[0] + 24
        struct.pack_into('<I', valid_fwd, opt + 100, edata_sz + len(fwd_text))
        struct.pack_into('<I', valid_fwd, edata_sec['header_offset'] + 8, edata_sz + len(fwd_text))
        funcs_rva = struct.unpack_from('<I', valid_fwd, img.rva_to_offset(edata_rva + 28, 4))[0]
        struct.pack_into('<I', valid_fwd, img.rva_to_offset(funcs_rva, 4), edata_rva + fwd_off_in_sec)
        parsed_fwd = peraw.exports(peraw.Image(valid_fwd))
        self.assertEqual(len(parsed_fwd), 1)
        self.assertTrue(peraw.is_forwarded_export(peraw.Image(valid_fwd), parsed_fwd[0].rva))

        # Short directory, unmapped target, in-table bogus forwarder, and empty export name all fail closed.
        short_dir = bytearray(pe_with_exports(['Present']))
        struct.pack_into('<I', short_dir, opt + 100, 16)

        unmapped = bytearray(pe_with_exports(['Present']))
        struct.pack_into('<I', unmapped, img.rva_to_offset(funcs_rva, 4), 0x50000)

        in_table_fwd = bytearray(pe_with_exports(['Present']))
        struct.pack_into('<I', in_table_fwd, img.rva_to_offset(funcs_rva, 4), edata_rva + 40)

        empty_name = pe_with_exports([''])

        for label, bad in (('short_dir', short_dir), ('unmapped', unmapped),
                           ('in_table_fwd', in_table_fwd), ('empty_name', empty_name)):
            with self.subTest(case=label):
                with self.assertRaises(peraw.PEError):
                    peraw.exports(peraw.Image(bad))

    def test_match_image_path_and_buffer_agree_above_pefile_import_budget(self):
        n = 4300
        sec = bytearray(0x100 + 8 * (n + 1))
        struct.pack_into('<IIIII', sec, 0, 0x1100, 0, 0, 0x1040, 0x1100 + 4 * (n + 1))
        struct.pack_into('<IIIII', sec, 20, 0x1100 + 4 * 4000, 0, 0, 0x1050, 0x1100 + 4 * (n + 1 + 4000))
        sec[0x40:0x4b] = b'Enginep.dpl'
        sec[0x50:0x59] = b'Other.dpl'
        for i in range(n):
            val = 0 if i == 3999 else (0x80000000 + i + 1)
            struct.pack_into('<I', sec, 0x100 + 4 * i, val)
            struct.pack_into('<I', sec, 0x100 + 4 * (n + 1) + 4 * i, val)
        raw = bytearray(pe32([('.idata', len(sec), bytes(sec), 0xc0000040)]))
        opt = struct.unpack_from('<I', raw, 0x3c)[0] + 24
        struct.pack_into('<II', raw, opt + 96 + 8, 0x1000, 60)
        path = self.dir / 'split.bin'
        path.write_bytes(raw)

        by_path = match.Image(str(path), data=None)
        match.parse_imports_once(by_path)
        by_buf = match.Image(str(path), data=bytes(raw))
        match.parse_imports_once(by_buf)
        self.assertEqual([len(d.imports) for d in by_path.pe.DIRECTORY_ENTRY_IMPORT], [3999, 300])
        self.assertEqual([len(d.imports) for d in by_buf.pe.DIRECTORY_ENTRY_IMPORT], [3999, 300])

        # Known system DLL ordinal (e.g. ws2_32.dll #1) also gives identical records by path and by buffer.
        ord_path = self.dir / 'ws2_ord.bin'
        ord_blob = self.import_blob(dll=b'ws2_32.dll', ilt=0x80000001, iat=0x80000001)
        ord_path.write_bytes(ord_blob)
        ord_by_path = match.Image(str(ord_path), data=None)
        match.parse_imports_once(ord_by_path)
        ord_by_buf = match.Image(str(ord_path), data=ord_blob)
        match.parse_imports_once(ord_by_buf)
        self.assertEqual(ord_by_path.pe.DIRECTORY_ENTRY_IMPORT, ord_by_buf.pe.DIRECTORY_ENTRY_IMPORT)
        self.assertEqual(ord_by_path.pe.DIRECTORY_ENTRY_IMPORT[0].imports[0].name, None)
        self.assertEqual(ord_by_path.pe.DIRECTORY_ENTRY_IMPORT[0].imports[0].ordinal, 1)

        # Path-backed match.Image must also fail closed on malformed imports without falling back to pefile.
        bad_path = self.dir / 'bad_imp.bin'
        bad_path.write_bytes(self.import_blob(ilt=0, iat=0x1080))
        bad_img = match.Image(str(bad_path), data=None)
        with self.assertRaises(peraw.PEError):
            match.parse_imports_once(bad_img)

    def test_export_target_change_above_8192_is_read(self):
        names = ['U.Sym%05d@12345678' % i for i in range(8205)]
        base_raw = bytearray(pe_with_exports(names, with_reloc=True))
        new_raw = bytearray(base_raw)
        img = peraw.Image(new_raw)
        ex = peraw.exports(img)
        edata_rva, _ = img.directories[0]
        base_ord = peraw.u32(new_raw, img.rva_to_offset(edata_rva + 16, 4))
        funcs_rva = peraw.u32(new_raw, img.rva_to_offset(edata_rva + 28, 4))
        victim = ex[8195]
        other = ex[8196]
        slot_off = img.rva_to_offset(funcs_rva + 4 * (victim.ordinal - base_ord), 4)
        struct.pack_into('<I', new_raw, slot_off, other.rva)

        before, after = ([(e.name, e.rva) for e in peraw.exports(peraw.Image(raw))] for raw in (base_raw, new_raw))
        self.assertEqual(sum(a != b for a, b in zip(before, after)), 1)

    def test_init_table_spilling_into_raw_pad_and_out_of_order_sections_rejected(self):
        # CODE virtual_size=504, raw_size=512 (8 bytes raw_pad). Table at offset 488 declares 2 rows (row 1 in raw_pad).
        sec = bytearray(504)
        struct.pack_into('<BIB', sec, 0, 0xb8, 0x4011e8, 0xe8)
        struct.pack_into('<IIII', sec, 488, 2, 0x4011f0, 0x401010, 0)
        raw = pe32([('CODE', 504, bytes(sec), 0x60000020)])
        p = self.dir / 'pad_init.exe'
        p.write_bytes(raw)
        with self.assertRaises((RuntimeError, peraw.PEError)):
            buildgame.initialization_table(p)

        # Out-of-order section headers must raise PEError rather than truncating mapped().
        two_sec = bytearray(pe32([('CODE', 512, b'A' * 512, 0x60000020),
                                  ('DATA', 512, b'B' * 512, 0xc0000040)]))
        at = 0x98 + 224
        two_sec[at:at + 80] = two_sec[at + 40:at + 80] + two_sec[at:at + 40]
        with self.assertRaises(peraw.PEError):
            peraw.Image(two_sec)

    def test_rebuilt_exports_store_invalidates_on_rewrite_and_snapshot_lifetime(self):
        provider = self.dir / 'Enginep.dpl'
        consumer = self.dir / 'AoW.exe'
        provider.write_bytes(pe_with_exports(['Present']))
        consumer.write_bytes(self.import_blob(name=b'Present'))

        store = {}
        checked = buildgame.check_imports(consumer, self.dir, store)
        self.assertEqual(checked[0]['found'], True)

        # Overwrite provider with equal-size PE lacking 'Present' while reusing store.
        provider.write_bytes(pe_with_exports(['Missing']))
        with self.assertRaisesRegex(RuntimeError, r'unresolved import: Enginep\.dpl!Present'):
            buildgame.check_imports(consumer, self.dir, store)

        # Explicit ExportSnapshot lifetime: detects mid-snapshot rewrite and refuses closed use.
        provider.write_bytes(pe_with_exports(['Present']))
        with buildgame.ExportSnapshot(self.dir) as snap:
            self.assertEqual(buildgame.check_imports(consumer, self.dir, snap)[0]['found'], True)
            provider.write_bytes(pe_with_exports(['Missing']))
            with self.assertRaises(RuntimeError):
                buildgame.check_imports(consumer, self.dir, snap)
        with self.assertRaises(RuntimeError):
            buildgame.check_imports(consumer, self.dir, snap)


@unittest.skipUnless((GAME / 'aowDPlay.dpl').is_file(), 'needs installed aowDPlay.dpl')
class ReaderPolicyAndPropagationControls(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix='peraw-policy-'))
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.orig_path = GAME / 'aowDPlay.dpl'
        self.orig = self.orig_path.read_bytes()
        self.img = peraw.Image(self.orig)

    def test_half_zero_directory_entries_fail_closed(self):
        readers = (
            (0, peraw.exports),
            (1, peraw.imports),
            (2, lambda im: peraw.resource_tree(im, strict=False)),
            (5, peraw.relocations),
        )
        for idx, fn in readers:
            at = self.img.pe_offset + 24 + 96 + 8 * idx
            # Clearing RVA while keeping non-zero Size must fail closed.
            zero_rva = bytearray(self.orig)
            struct.pack_into('<I', zero_rva, at, 0)
            with self.subTest(index=idx, case='zero_rva_nonzero_size'):
                with self.assertRaises(peraw.PEError):
                    fn(peraw.Image(zero_rva))
            # Clearing Size while keeping non-zero RVA must fail closed.
            zero_sz = bytearray(self.orig)
            struct.pack_into('<I', zero_sz, at + 4, 0)
            with self.subTest(index=idx, case='nonzero_rva_zero_size'):
                with self.assertRaises(peraw.PEError):
                    fn(peraw.Image(zero_sz))
        # reloc_index must also mark half-zeroed relocation directory entries opaque and incomplete.
        for off in (0, 4):
            bad_rel = bytearray(self.orig)
            struct.pack_into('<I', bad_rel, self.img.pe_offset + 24 + 96 + 8 * 5 + off, 0)
            idx_peraw = reloc_index.relocations(peraw.Image(bad_rel))
            self.assertFalse(idx_peraw.complete)
            self.assertTrue(idx_peraw.opaque)
            idx_mimg = reloc_index.relocations(match.Image('bad.dpl', data=bytes(bad_rel)))
            self.assertFalse(idx_mimg.complete)
            self.assertTrue(idx_mimg.opaque)

    def test_virtual_size_initialized_policy_across_directory_graph(self):
        # Shrinking VirtualSize to 1 on export, import, or resource section rejects even though raw_size is intact.
        for idx, fn in (
            (0, peraw.exports),
            (1, peraw.imports),
            (2, lambda im: peraw.resource_tree(im, strict=False)),
        ):
            rva = self.img.directories[idx][0]
            sec = next(s for s in self.img.sections if s['rva'] <= rva < s['rva'] + s['raw_size'])
            shrunk = bytearray(self.orig)
            struct.pack_into('<I', shrunk, sec['header_offset'] + 8, 1)
            with self.subTest(section=sec['name'], case='vsize_1'):
                with self.assertRaises(peraw.PEError):
                    fn(peraw.Image(shrunk))

        # Shrinking .edata VirtualSize so only the last export name string spills into raw_pad must reject.
        ex = peraw.exports(self.img)
        edata_sec = next(s for s in self.img.sections if s['name'] == '.edata')
        max_name_end = max(e.name_offset + len(e.name) + 1 for e in ex if e.name is not None)
        edata_vsize_cut = max_name_end - edata_sec['file_offset'] - 1
        cut_edata = bytearray(self.orig)
        struct.pack_into('<I', cut_edata, edata_sec['header_offset'] + 8, edata_vsize_cut)
        struct.pack_into('<I', cut_edata, self.img.pe_offset + 24 + 100, min(self.img.directories[0][1], edata_vsize_cut))
        with self.assertRaises(peraw.PEError):
            peraw.exports(peraw.Image(cut_edata))

        # Shrinking .rsrc VirtualSize so the last resource leaf payload spills into raw_pad must reject.
        rsrc_sec = next(s for s in self.img.sections if s['name'] == '.rsrc')
        leaves = peraw.resource_tree(self.img, strict=False)['leaves']
        max_leaf_end_rva = max(l['data_rva'] + l['size'] for l in leaves)
        cut_rsrc = bytearray(self.orig)
        struct.pack_into('<I', cut_rsrc, rsrc_sec['header_offset'] + 8, max_leaf_end_rva - rsrc_sec['rva'] - 1)
        struct.pack_into('<I', cut_rsrc, self.img.pe_offset + 24 + 96 + 8 * 2 + 4, 16)
        with self.assertRaises(peraw.PEError):
            peraw.resource_tree(peraw.Image(cut_rsrc), strict=False)

        # Shrinking .idata VirtualSize so the import thunk zero terminator spills into raw_pad must reject.
        blob = bytearray(MalformedAndTruncationControls.import_blob(name=b'Present'))
        b_img = peraw.Image(blob)
        idata_sec = b_img.sections[0]
        # Name 'Present\0' ends at 130 + 8 = 138; DLL 'Enginep.dpl\0' ends at 192 + 12 = 204.
        # Put FT at 0x10e0 (offset 224) with 1 entry + zero terminator at 228..232, and cut VirtualSize to 230.
        struct.pack_into('<I', blob, idata_sec['file_offset'] + 16, 0x10e0)
        struct.pack_into('<I', blob, idata_sec['file_offset'] + 0, 0)
        struct.pack_into('<II', blob, idata_sec['file_offset'] + 0xe0, 0x1080, 0)
        struct.pack_into('<I', blob, idata_sec['header_offset'] + 8, 0xe6)
        with self.assertRaises(peraw.PEError):
            peraw.imports(peraw.Image(blob))

        # Non-forwarder export target pointing past CODE VirtualSize into raw_pad must reject.
        syn = bytearray(pe_with_exports(['Unit.InRawPad@11111111']))
        syn_img = peraw.Image(syn)
        code_sec = syn_img.sections[0]
        edata_rva, _ = syn_img.directories[0]
        funcs_rva = peraw.u32(syn, syn_img.rva_to_offset(edata_rva + 28, 4))
        struct.pack_into('<I', syn, syn_img.rva_to_offset(funcs_rva, 4), code_sec['rva'] + code_sec['virtual_size'])
        with self.assertRaises(peraw.PEError):
            peraw.exports(peraw.Image(syn))

        # Zero VirtualSize section cannot satisfy initialized=True reads.
        zero_v = bytearray(pe32([('CODE', 0, b'\x90' * 16, 0x60000020)]))
        with self.assertRaises(peraw.PEError):
            peraw.Image(zero_v).rva_to_offset(0x1000, 1, initialized=True)

    def test_duplicate_export_lookup_names_rejected_while_distinct_aliases_allowed(self):
        # Legitimate aliases: distinct names sharing the same target RVA and even the same ordinal slot.
        alias_same_rva = bytearray(pe_with_exports(['Unit.First@11111111', 'Unit.Second@22222222'], same_rva=True))
        self.assertEqual(len(peraw.exports(peraw.Image(alias_same_rva))), 2)
        alias_same_ord = bytearray(alias_same_rva)
        a_img = peraw.Image(alias_same_ord)
        er, _ = a_img.directories[0]
        funcs_rva = peraw.u32(alias_same_ord, a_img.rva_to_offset(er + 28, 4))
        ords_rva = peraw.u32(alias_same_ord, a_img.rva_to_offset(er + 36, 4))
        # Both distinct names map to ordinal index 0; zero out unused slot 1 so ordinal coverage stays exact.
        struct.pack_into('<H', alias_same_ord, a_img.rva_to_offset(ords_rva + 2, 2), 0)
        struct.pack_into('<I', alias_same_ord, a_img.rva_to_offset(funcs_rva + 4, 4), 0)
        parsed_same_ord = peraw.exports(peraw.Image(alias_same_ord))
        self.assertEqual([(e.name, e.ordinal) for e in parsed_same_ord],
                         [('Unit.First@11111111', 1), ('Unit.Second@22222222', 1)])

        # Conflicting duplicate lookup name in aowDPlay (names[1] = names[0]) must fail closed across every consumer.
        dup = bytearray(self.orig)
        ex_off = self.img.rva_to_offset(self.img.directories[0][0], 40)
        names_off = self.img.rva_to_offset(struct.unpack_from('<I', dup, ex_off + 32)[0], 8)
        dup[names_off + 4:names_off + 8] = dup[names_off:names_off + 4]
        dup_path = self.dir / 'aowDPlay.dpl'
        dup_path.write_bytes(dup)
        peraw._EXPORTS_CACHE.clear()
        peraw._EXPORT_SETS_CACHE.clear()
        with self.assertRaises(peraw.PEError):
            peraw.exports(peraw.Image(dup))
        with self.assertRaises(peraw.PEError):
            peraw.data_export_sets(bytes(dup))
        with self.assertRaises(peraw.PEError):
            buildgame.export_names(dup_path)
        with buildgame.ExportSnapshot(self.dir) as snap:
            with self.assertRaises(peraw.PEError):
                snap.lookup(dup_path)

    def test_match_parse_imports_once_never_trusts_prepopulated_or_pefile_fallback(self):
        idata = bytearray(0x80)
        struct.pack_into('<IIIII', idata, 0, 0x2040, 0, 0, 0x2060, 0x2050)
        struct.pack_into('<IIIII', idata, 20, 0x2040, 0, 0, 0x2068, 0x2050)
        struct.pack_into('<I', idata, 0x40, 0x80000001)
        struct.pack_into('<I', idata, 0x50, 0x80000001)
        idata[0x60:0x66] = b'a.dll\0'
        idata[0x68:0x6e] = b'b.dll\0'
        raw = bytearray(pe32([('CODE', 0x100, b'\xc3' * 0x100, 0x60000020),
                              ('.idata', len(idata), bytes(idata), 0xc0000040)]))
        opt = struct.unpack_from('<I', raw, 0x3c)[0] + 24
        struct.pack_into('<II', raw, opt + 96 + 8, 0x2000, len(idata))
        dup_file = self.dir / 'dup.exe'
        dup_file.write_bytes(raw)

        for buf in (None, bytes(raw)):
            mimg = match.Image(str(dup_file), data=buf)
            try:
                # Even if pefile's parser already populated DIRECTORY_ENTRY_IMPORT, parse_imports_once must re-verify.
                mimg.pe.parse_data_directories(
                    directories=[pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_IMPORT']])
                with self.assertRaises(peraw.PEError):
                    match.parse_imports_once(mimg)
            finally:
                mimg.pe.close()

    def test_initialization_table_validates_accessor_and_row_targets(self):
        acc = next(x for x in peraw.exports(self.img) if x.name == '@GetPackageInfoTable')
        tab_rva = peraw.u32(self.orig, self.img.rva_to_offset(acc.rva, 5) + 1) - self.img.image_base
        tab_off = self.img.rva_to_offset(tab_rva, 16)

        # Unmapped target 0xffffffff in row 0 init slot must raise rather than returning 0xffbfffff.
        bad_unmapped = bytearray(self.orig)
        struct.pack_into('<I', bad_unmapped, tab_off + 8, 0xffffffff)
        p_unmapped = self.dir / 'bad_unmapped.dpl'
        p_unmapped.write_bytes(bad_unmapped)
        with self.assertRaises((peraw.PEError, RuntimeError)):
            buildgame.initialization_table(p_unmapped)

        # Non-executable DATA target in row 0 init slot must raise.
        data_sec = next(s for s in self.img.sections if s['name'] == 'DATA')
        bad_data_target = bytearray(self.orig)
        struct.pack_into('<I', bad_data_target, tab_off + 8, self.img.image_base + data_sec['rva'])
        p_data_target = self.dir / 'bad_data_target.dpl'
        p_data_target.write_bytes(bad_data_target)
        with self.assertRaises((peraw.PEError, RuntimeError)):
            buildgame.initialization_table(p_data_target)

    def test_export_dll_name_rva_and_executable_bit_validated_across_consumers(self):
        soundp_path = GAME / 'SoundP.dpl'
        if not soundp_path.is_file():
            self.skipTest('needs installed SoundP.dpl')
        soundp_buf = soundp_path.read_bytes()
        soundp_img = peraw.Image(soundp_buf)
        reloc_sec = next(s for s in soundp_img.sections if s['name'] == '.reloc')
        edata_rva, _ = soundp_img.directories[0]
        edata_off = soundp_img.rva_to_offset(edata_rva, 40, initialized=True)

        # 1. DLL Name RVA == 0 (omitted) stays accepted on synthetic export directories.
        zero_dll_name = bytearray(pe_with_exports(['Present']))
        z_img = peraw.Image(zero_dll_name)
        struct.pack_into('<I', zero_dll_name, z_img.rva_to_offset(z_img.directories[0][0], 40) + 12, 0)
        self.assertEqual(len(peraw.exports(peraw.Image(zero_dll_name))), 1)

        # 2. DLL Name RVA pointing into .reloc raw padding, unmapped RVA, empty string, or export header fails every consumer.
        bad_dll_cases = {}
        raw_pad_dll = bytearray(soundp_buf)
        struct.pack_into('<I', raw_pad_dll, edata_off + 12, reloc_sec['rva'] + reloc_sec['virtual_size'])
        bad_dll_cases['raw_pad_dll_name'] = bytes(raw_pad_dll)

        unmapped_dll = bytearray(soundp_buf)
        struct.pack_into('<I', unmapped_dll, edata_off + 12, 0x7fff0000)
        bad_dll_cases['unmapped_dll_name'] = bytes(unmapped_dll)

        overlap_dll = bytearray(soundp_buf)
        struct.pack_into('<I', overlap_dll, edata_off + 12, edata_rva + 16)
        bad_dll_cases['overlap_dll_name'] = bytes(overlap_dll)

        empty_dll = bytearray(pe_with_exports(['Present']))
        e_img = peraw.Image(empty_dll)
        e_off = e_img.rva_to_offset(e_img.directories[0][0], 40)
        name_ptr = struct.unpack_from('<I', empty_dll, e_off + 12)[0]
        empty_dll[e_img.rva_to_offset(name_ptr, 1)] = 0
        bad_dll_cases['empty_dll_name'] = bytes(empty_dll)

        for label, blob in bad_dll_cases.items():
            with self.subTest(case=label):
                with self.assertRaises(peraw.PEError):
                    peraw.exports(peraw.Image(blob))
                bad_path = self.dir / f'{label}_SoundP.dpl'
                bad_path.write_bytes(blob)
                peraw._EXPORTS_CACHE.clear()
                peraw._EXPORT_SETS_CACHE.clear()
                with self.assertRaises(peraw.PEError):
                    buildgame.export_names(bad_path)
                with self.assertRaises(peraw.PEError):
                    exports_tool.exports(str(bad_path))

        # 3. Clearing IMAGE_SCN_MEM_EXECUTE (0x20000000) while keeping CNT_CODE (0x20) fails initialization_table.
        with self.subTest(case='nonexec_code_section'):
            nonexec_dpl = bytearray(soundp_buf)
            code_sec = next(s for s in soundp_img.sections if s['name'] == 'CODE')
            struct.pack_into('<I', nonexec_dpl, code_sec['header_offset'] + 36, code_sec['characteristics'] & ~0x20000000)
            p_nonexec = self.dir / 'nonexec_SoundP.dpl'
            p_nonexec.write_bytes(nonexec_dpl)
            with self.assertRaises((peraw.PEError, RuntimeError)):
                buildgame.initialization_table(p_nonexec)

    def test_failed_required_reads(self):
        # 1. Corrupt unit-table count.
        bad_ut = bytearray(self.orig)
        acc = next(x for x in peraw.exports(self.img) if x.name == '@GetPackageInfoTable')
        ptr = peraw.u32(bad_ut, self.img.rva_to_offset(acc.rva, 5) + 1)
        struct.pack_into('<I', bad_ut, self.img.rva_to_offset(ptr - self.img.image_base, 4), 0x7fffffff)
        p_ut = self.dir / 'bad_ut.dpl'
        p_ut.write_bytes(bad_ut)
        with self.assertRaises((peraw.PEError, RuntimeError)):
            buildgame.initialization_table(p_ut)

        # 2. Corrupt resource leaf data_rva.
        bad_leaf = bytearray(self.orig)
        leaf = peraw.resource_tree(self.img)['leaves'][-1]
        struct.pack_into('<I', bad_leaf, leaf['offset'], 0xffffffff)
        p_leaf = self.dir / 'bad_leaf.dpl'
        p_leaf.write_bytes(bad_leaf)
        with self.assertRaises(peraw.PEError):
            list(buildgame.resources(p_leaf))

        # 3. Corrupt PACKAGEINFO unit count.
        bad_pi = bytearray(self.orig)
        for lf in peraw.resource_tree(self.img, strict=False)['leaves']:
            if lf['path'][1] == ('name', 'PACKAGEINFO'):
                pi_off = self.img.rva_to_offset(lf['data_rva'], lf['size'])
                struct.pack_into('<I', bad_pi, pi_off + 4, 0xffff)
                break
        p_pi = self.dir / 'bad_pi.dpl'
        p_pi.write_bytes(bad_pi)
        with self.assertRaises((peraw.PEError, UnicodeDecodeError)):     # the names run into the flags behind them
            buildgame.package_info(p_pi)


if __name__ == '__main__':
    unittest.main()
