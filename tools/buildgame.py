"""Build the recovered Delphi 3 runtime, install a separate game copy, and smoke test it.

All compiler products and extracted resources go beneath the supplied build directory.
The installed game is read only. Third party import DPLs are never installed.
tools/config.py says where the compiler, the game and the build workspace are.
A module whose source directory has an original path (modules.ORIGINAL) compiles from
that path, so its Asserts name the original files; see tools/original_paths.py.
"""
import argparse
import ctypes
from contextlib import contextmanager
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import time

import pefile

REPO = Path(__file__).resolve().parents[1]
SOURCE = REPO / 'src' / 'delphi3'
DIRECTPLAY_KEY = (r'Software\Classes\VirtualStore\MACHINE\SOFTWARE\WOW6432Node'
                  r'\Microsoft\DirectPlay\Applications\Age Of Wonders')
import config
from config import DELPHI, GAME
from modules import PACKAGES, IMPORTS, PROGRAMS
import layout_register
import original_paths
import owned
import peraw


def resources(path):
    image = peraw.Image(Path(path).read_bytes())
    for leaf in peraw.resource_tree(image, strict=False)['leaves']:
        if len(leaf['path']) != 3:
            raise peraw.PEError('resource leaf %s is not at depth 3' % peraw.path_text(leaf['path']))
        (_, kind), (_, name), (_, lang) = leaf['path']
        at = image.rva_to_offset(leaf['data_rva'], leaf['size'], initialized=True)
        yield (kind, name, lang, image.data[at:at + leaf['size']])


def package_info(path):
    matches = [d for t, n, l, d in resources(path) if n == 'PACKAGEINFO']
    if len(matches) != 1:
        raise peraw.PEError('expected one PACKAGEINFO resource in %s, found %d' % (path, len(matches)))
    data = matches[0]
    if len(data) < 8:
        raise peraw.PEError('truncated PACKAGEINFO header in %s' % path)
    flags, count = struct.unpack_from('<II', data)
    pos, required, units = 8, [], []
    for _ in range(count):
        if pos + 1 >= len(data):
            raise peraw.PEError('truncated PACKAGEINFO requires entry in %s' % path)
        try:
            end = data.index(b'\0', pos + 1)
        except ValueError as exc:
            raise peraw.PEError('unterminated PACKAGEINFO requires entry in %s' % path) from exc
        required.append(data[pos + 1:end].decode('ascii'))
        pos = end + 1
    if pos + 4 > len(data):
        raise peraw.PEError('truncated PACKAGEINFO unit count in %s' % path)
    count, = struct.unpack_from('<I', data, pos)
    pos += 4
    for _ in range(count):
        if pos + 2 >= len(data):
            raise peraw.PEError('truncated PACKAGEINFO unit entry in %s' % path)
        try:
            end = data.index(b'\0', pos + 2)
        except ValueError as exc:
            raise peraw.PEError('unterminated PACKAGEINFO unit entry in %s' % path) from exc
        units.append((data[pos + 2:end].decode('ascii'), data[pos]))
        pos = end + 1
    if ((pos + 3) & ~3) != len(data) or data[pos:] != bytes(len(data) - pos):
        raise peraw.PEError('trailing bytes after PACKAGEINFO table in %s' % path)
    return flags, required, units


def export_names(path):
    names, _ = peraw.file_export_sets(path)
    return set(names)


def write_text(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='ascii', newline='') as out:
        out.write(text.replace('\r\n', '\n').replace('\n', '\r\n'))


def resource_id(value):
    return (struct.pack('<HH', 0xffff, value) if isinstance(value, int)
            else value.encode('utf-16le') + b'\0\0')


def write_res(path, entries):
    result = bytearray(struct.pack('<IIHHHHIHHII', 0, 32, 0xffff, 0,
                                   0xffff, 0, 0, 0, 0, 0, 0))
    for kind, name, language, data in entries:
        header = resource_id(kind) + resource_id(name)
        header += b'\0' * (-len(header) % 4)
        header += struct.pack('<IHHII', 0, 0x1030, language, 0, 0)
        result += struct.pack('<II', len(data), len(header) + 8) + header + data
        result += b'\0' * (-len(data) % 4)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(result)


def run(command, cwd, log, start=original_paths.run):
    """Run command and log its output; start is the runner (original_paths.staged's under its lock)."""
    returncode, output = start(command, cwd)
    output = output.decode('cp1252', errors='replace').replace('\r\r\n', '\n')
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text(output, encoding='utf-8')
    errors = [line for line in output.splitlines()
              if re.search(r'\b(?:Error|Fatal)\b', line, re.I)]
    if returncode or errors:
        raise RuntimeError(errors[0] if errors else output.strip().splitlines()[-1])
    return output


class Tree:
    """Where one build reads its sources and writes its products.

    src is the source root (a copy of src/delphi3); res is src/../res,
    where each project's $R directive finds its resource file; out
    holds the products, imports, DCUs, forms and logs.
    """

    def __init__(self, src, out):
        self.src, self.out = Path(src), Path(out)
        self.res = self.src.parent / 'res'
        self.imports, self.dcu = self.out / 'imports', self.out / 'dcu'
        self.forms, self.logs, self.exports = self.out / 'forms', self.out / 'logs', self.out / 'exports'


# Resources that dcc32 generates itself; a copy of the original's would be a
# second leaf under the same key (#36). String tables are generated from the
# recovered units.
GENERATED = {'package': ('PACKAGEINFO', 'DESCRIPTION', 'PACKAGEOPTIONS'), 'program': ('PACKAGEINFO', 'DVCLAL')}


import dfm2txt


class DFMObjectReader(dfm2txt.Reader):
    def __init__(self, data):
        super().__init__(data)
        self.objects = []

    def component(self, depth=0):
        start = self.pos
        name, lines = super().component(depth)
        order = None
        if self.data[start] & 0xf0 == 0xf0 and self.data[start] & 2:
            reader = dfm2txt.Reader(self.data)
            reader.pos = start + 1
            order = int(reader.value(depth))
        self.objects.append((start, name, order))
        return name, lines


def zero_positioned_dfm(data, text):
    reader = DFMObjectReader(data)
    reader.component()
    if reader.pos != len(data):
        raise RuntimeError('trailing DFM data')
    reader.objects.sort()
    expected = []
    for line in text.splitlines():
        match = re.match(r'^\s*(?:object|inherited)\s+(?:(\w+):\s+)?(\w+)(?:\s+\[(\d+)\])?\s*$', line)
        if match:
            position = int(match.group(3)) if match.group(3) is not None else None
            expected.append((match.group(1) or '', position))
    if len(expected) != len(reader.objects):
        raise RuntimeError('DFM object count does not match text')
    insertions = []
    for (start, name, order), (text_name, position) in zip(reader.objects, expected):
        missing_zero = order is None and position == 0
        if name != text_name or (order != position and not missing_zero):
            raise RuntimeError('DFM object does not match text: ' + text_name)
        if missing_zero:
            insertions.append(start)
    for start in sorted(insertions, reverse=True):
        data = data[:start] + b'\xf2\x02\x00' + data[start:]
    reader = DFMObjectReader(data)
    reader.component()
    if reader.pos != len(data):
        raise RuntimeError('trailing DFM data after position restore')
    reader.objects.sort()
    for (_, name, order), (text_name, position) in zip(reader.objects, expected):
        if name != text_name or order != position:
            raise RuntimeError('restored DFM object does not match text: ' + text_name)
    return data


def resource_inventory(name):
    """Every leaf of the original's resources in directory order, with its producer in the build."""
    generated = GENERATED['program' if name in PROGRAMS else 'package']
    inventory, seen = [], {}
    for kind, resource, language, data in resources(GAME / module_file(name)):
        key = (str(kind), str(resource), language)
        seen[key] = seen.get(key, 0) + 1
        if kind == 6 or resource in generated:
            producer = 'compiled'
        elif name in PROGRAMS and kind == 10 and data.startswith(b'TPF0'):
            producer = 'converted'
        else:
            producer = 'copied'
        inventory.append({'type': kind, 'name': resource, 'language': language, 'occurrence': seen[key],
                          'sha256': hashlib.sha256(data).hexdigest(), 'producer': producer})
    return inventory


def prepare_resources(name, tree, start=original_paths.run):
    extension = '.exe' if name in PROGRAMS else '.dpl'
    entries = list(resources(GAME / (name + extension)))
    generated = GENERATED['program' if name in PROGRAMS else 'package']
    entries = [r for r in entries if r[1] not in generated and r[0] != 6]
    if name in PROGRAMS:
        forms = tree.forms / name
        forms.mkdir(parents=True, exist_ok=True)
        compiled = {}
        for source in sorted((REPO / 'data' / 'forms' / name).glob('*.txt')):
            target = forms / source.name
            shutil.copy2(source, target)
            dfm = target.with_suffix('.dfm')
            dfm.unlink(missing_ok=True)
            run([DELPHI / 'BIN' / 'convert.exe', target.name], forms,
                tree.logs / ('convert-' + name + '-' + source.stem + '.log'), start)
            data = dfm.read_bytes()
            # Delphi 3 CONVERT writes a legacy resource header before the TPF0 stream.
            begin = data.find(b'TPF0')
            if begin >= 0:
                data = data[begin:]
                dfm.write_bytes(data)
            if data[:4] != b'TPF0':
                raise RuntimeError('convert did not produce binary DFM: ' + source.name)
            data = zero_positioned_dfm(data, source.read_text(encoding='latin1'))
            dfm.write_bytes(data)
            offset = 5 if data[4] & 0xf0 == 0xf0 else 4
            cls = data[offset + 1:offset + 1 + data[offset]].decode('ascii')
            compiled[cls.upper()] = data
        found = set()
        for index, (kind, resource, language, data) in enumerate(entries):
            if kind == 10 and data.startswith(b'TPF0'):
                if resource not in compiled:
                    raise RuntimeError('missing text form: ' + str(resource))
                entries[index] = (kind, resource, language, compiled[resource])
                found.add(resource)
        if found != set(compiled):
            raise RuntimeError('text forms absent from original: ' + str(set(compiled) - found))
    write_res(tree.res / (name + '.res'), entries)
    return tree.res / (name + '.res')


def source_dir(name, root):
    return root if name == 'Enginep' else root / name


def module_file(name):
    return name + ('.exe' if name in PROGRAMS else '.dpl')


RUNTIME_TEST = re.compile(r'\{\$IFN?DEF\s+RUNTIME_PACKAGES\b', re.I)
RUNTIME_DEFINE = re.compile(r'\{\$DEFINE\s+RUNTIME_PACKAGES\b', re.I)
TWO_STAGE_SEEDS = {'Adcpack': ('ZoomControl',)}
ISOLATED_DCP_MODULES = {'Adcpack'}
TWO_STAGE_RECIPE = 'two_stage_seed_v1'
SINGLE_STAGE_RECIPE = 'single_stage_v1'
# Modules linked by a second compile of the project in one compiler process, with every unit built before
# (doc/unit-order.md). A unit that is in the compiler's memory gets another place in the image than one that
# is compiled or loaded for the first time.
WARM_LINK_MODULES = {'AoW'}
WARM_LINK_RECIPE = 'warm_link_v1'
_INTERNAL_OUT_DIRS = {'seeds', 'isolated-dcp', 'variants'}
# Modules that the original linked against another version of a package that they require
# (tools/exporthash/README.md).
LINK_VARIANTS = REPO / 'data' / 'link-variants.json'
_DCC_LINES_RE = re.compile(r'^\s*(\d+)\s+lines,\s+[\d.]+\s+seconds\b', re.M)
IMAGE_SCN_MEM_EXECUTE = 0x20000000
UNSTABLE_SITES = (
    {'module': 'AoWEPACK', 'routine': 'AoWE.Format', 'map_symbol': 'Format', 'map_min_offset': 0x10000,
     'routine_offset': 0x2c, 'good': bytes.fromhex('33c05a5959648910'),
     'bad': bytes.fromhex('648f050000000083c408'), 'attempts': 33},
    {'module': 'AoWEPACK', 'routine': 'TAoWEngine.RegisteredTo', 'map_symbol': 'TAoWEngine.RegisteredTo',
     'map_min_offset': 0, 'routine_offset': 0x95, 'good': bytes.fromhex('33c05a5959648910'),
     'bad': bytes.fromhex('648f050000000083c408'), 'attempts': 42},
    # The first of its two try/finally exits. The other form is rare (at most 1 build in 7).
    {'module': 'SoundP', 'routine': 'Sound.GetSongName', 'map_symbol': 'GetSongName', 'map_min_offset': 0,
     'routine_offset': 0x114, 'good': bytes.fromhex('33c05a5959648910'),
     'bad': bytes.fromhex('648f050000000083c408'), 'attempts': 10},
)


class StabilityError(RuntimeError):
    def __init__(self, message, info):
        super().__init__(message)
        self.info = info


def _dcc_compiled_lines(output, label):
    match = _DCC_LINES_RE.search(output or '')
    if not match:
        raise RuntimeError('%s: compiler output lacks compiled line summary' % label)
    return int(match.group(1))


def _expected_dcc_lines(paths):
    return sum(len(Path(p).read_bytes().splitlines()) + 2 for p in paths)


def module_defines(name, root, imported=False):
    """The -D defines of one compile: RUNTIME_PACKAGES only where one of the module's own sources tests it
    without defining it itself.

    A define is recorded in the generated PACKAGEOPTIONS (#48), so a module
    whose sources never read it, or define it locally where they read it,
    is compiled without it.
    """
    if imported:
        return ['RUNTIME_PACKAGES']
    directory = source_dir(name, root)
    files = directory.glob('*') if name == 'Enginep' else directory.rglob('*')
    for path in files:
        if path.suffix.lower() in ('.pas', '.inc', '.dpk', '.dpr') and path.is_file():
            text = path.read_text(encoding='latin1')
            if RUNTIME_TEST.search(text) and not RUNTIME_DEFINE.search(text):
                return ['RUNTIME_PACKAGES']
    return []


def _date_sources(directory, clock):
    """Give every file of the workspace's copy of a module the pinned time (local, as DOS stores it), or a
    fixed past one.

    A make compares the file time of a source with the time in its unit's DCU, which is the pinned one, and with
    the time of the DCU file, which is the present. With this date the first are equal and the second is later,
    whenever the sources were checked out or edited.
    """
    year, month, _, day, hour, minute, second, _ = clock or (2000, 1, 6, 1, 0, 0, 0, 0)
    local = datetime.datetime(year, month, day, hour, minute, second // 2 * 2, tzinfo=datetime.timezone.utc)
    # Windows converts file times with the present offset, also for a date in the other half of the year.
    moment = (local - datetime.datetime.now().astimezone().utcoffset()).timestamp()
    for path in directory.rglob('*'):
        if path.is_file():
            os.utime(path, (moment, moment))


def module_recipe(name):
    """How this tool compiles a module of the game."""
    return (TWO_STAGE_RECIPE if name in TWO_STAGE_SEEDS else WARM_LINK_RECIPE if name in WARM_LINK_MODULES
            else SINGLE_STAGE_RECIPE)


def _project_lines(project):
    """The lines dcc32 counts for one pass over a project file: its line ends, those of the files it includes,
    and two."""
    text = project.read_text(encoding='latin1')
    files = [project] + [project.parent / name.strip("'") for name in
                         re.findall(r'\{\$I(?:NCLUDE)?\s+([^}\s]+)\s*\}', text, re.I)]
    return sum(path.read_bytes().count(b'\r') for path in files) + 2


def _link_warm(name, project, command, cwd, tree, products, start, link_start):
    """Compile a module's units with command, then link it with every unit in the compiler's memory.

    The link is `dcc32 -M ... X X`: the first pass loads each unit from its DCU or package, the second finds
    them all in memory and writes the product. Neither may compile a unit: a unit that is compiled in the
    process has its uses lists in memory in the other direction, and the unit order changes without an error.
    Returns the two commands without their last argument, the units' first.
    """
    dcu = tree.dcu / name

    def stored():
        return {p.name: (p.stat().st_mtime_ns, digest(p)) for p in dcu.glob('*.dcu')}
    run(command + [project.name], cwd, tree.logs / (name + '-units.log'), start)
    units = stored()
    if not units:
        raise RuntimeError('%s: the unit compile left no DCU in %s' % (name, dcu))
    for product in products:
        if not product.is_file():
            raise RuntimeError('compiler left no ' + str(product))
        product.unlink()
    link = ['-M' if part == '-B' else part for part in command] + [project.name]
    output = run(link + [project.name], cwd, tree.logs / (name + '.log'), link_start)
    after = stored()
    if after != units:
        again = sorted(n for n in set(units) | set(after) if units.get(n) != after.get(n))
        raise RuntimeError('%s: the link compiled units again: %s' % (name, ', '.join(again)))
    lines, expected = _dcc_compiled_lines(output, name), 2 * _project_lines(project)
    if lines != expected:
        raise RuntimeError('%s: the link compiled %d lines, expected %d (the project file twice)' % (
            name, lines, expected))
    return command, link


def link_variant(name, path=None):
    """The substitution of data/link-variants.json for a module, or None."""
    path = Path(path or LINK_VARIANTS)
    return json.loads(path.read_text(encoding='utf-8'))['modules'].get(name) if path.is_file() else None


def variant_source(data, entry):
    """The bytes of a source file with the one substitution of a link variant."""
    old, new = (entry[k].encode('ascii') for k in ('old', 'new'))
    if old == new or len(old) != len(new) or not data.count(old) or data.count(new):
        raise RuntimeError('%s: %s does not hold %s, or holds its replacement' % (
            entry['symbol'], entry['file'], entry['old']))
    return data.replace(old, new)


def variant_directory(name, tree):
    return tree.out / 'variants' / name


def prepare_variant(name, tree, holder=None, clock=None, aliases='dcc32'):
    """Compile the variant of a package that module name links against; returns its manifest record or None.

    The source is the build's own with one substitution. Only the DCP is used, and only by this module: it goes
    first in the search path of the module's package compile. The variant package itself is never delivered.
    """
    entry = link_variant(name)
    if entry is None:
        return None
    base, package = variant_directory(name, tree), entry['package']
    if base.exists():
        raise RuntimeError('stale variant directory exists before compile: ' + str(base))
    shadow = Tree(base / 'src' / 'delphi3', base / 'out')
    shutil.copytree(source_dir(package, tree.src), source_dir(package, shadow.src))
    shadow.res.mkdir()
    shutil.copy2(tree.res / (package + '.res'), shadow.res)
    source = shadow.src / entry['file']
    source.write_bytes(variant_source(source.read_bytes(), entry))
    compile_module(package, shadow, False, holder, clock, aliases)
    names = [n for n in export_names(shadow.out / (package + '.dpl')) if n.split('@')[0] == entry['symbol']]
    if names != ['%s@%s' % (entry['symbol'], entry['hash'])]:
        raise RuntimeError('%s: the variant exports %s, expected %s@%s' % (
            name, ', '.join(names) or 'no ' + entry['symbol'], entry['symbol'], entry['hash']))
    dcp = shadow.out / (package + '.dcp')
    return dict(entry, source_sha256=digest(source), dcp_sha256=digest(dcp),
                dcp='variants/%s/%s.dcp' % (name, package))


def compile_module(name, tree, imported=False, holder=None, clock=None, aliases='dcc32'):
    """Compile one project; returns the effective invocation for the manifest.

    With holder (the held original-paths lock) every process runs in its
    job. clock is None or the SYSTEMTIME tuple of the DOS date and time that
    the compiler gives its output; aliases is 'dcc32' (its built-in default
    unit aliases) or 'ide' (the same list with the final semicolon the IDE writes). See linkclock.py.
    """
    root = tree.src
    directory = root / 'imports' / name if imported else source_dir(name, root)
    project = directory / (name + ('.dpr' if name in PROGRAMS else '.dpk'))
    out = tree.imports if imported else tree.out
    dcu = tree.dcu / name
    out.mkdir(parents=True, exist_ok=True)
    dcu.mkdir(parents=True, exist_ok=True)
    paths = [out, tree.imports, root / 'imports' / 'Vcladdon',
             root / 'imports' / 'Localize', root / 'imports' / 'ims', root]
    paths += [source_dir(p, root) for p in PACKAGES if p != name]
    # HSMEdit is in HSEPack\edit, where the original found it (modules.ORIGINAL).
    paths.append(source_dir('HSEPack', root) / 'edit')
    seed_units = () if imported else TWO_STAGE_SEEDS.get(name, ())
    dcp_dir = ((tree.out / 'isolated-dcp' / name)
               if (not imported and name in ISOLATED_DCP_MODULES) else out)
    dcp_dir.mkdir(parents=True, exist_ok=True)
    variant = variant_directory(name, tree) / 'out'
    if not imported and variant.is_dir():
        paths.insert(0, variant)
    pkg_paths = ([dcu] + paths) if seed_units else paths
    stem = out / name
    products = [stem.with_suffix('.exe' if name in PROGRAMS else '.dpl'), stem.with_suffix('.map')]
    stale = [p for p in products if p.exists()]
    if stale:
        raise RuntimeError('product exists before its compile: ' + str(stale[0]))
    seed_records = []
    warm = not imported and name in WARM_LINK_MODULES
    unit_command = None
    if warm:
        _date_sources(directory, clock)
    with original_paths.staged(root, directory, holder=holder) as (cwd, translate, start):
        rel = lambda p: translate(p, os.path.relpath(p, directory))
        defines = module_defines(name, root, imported)
        command = [DELPHI / 'BIN' / 'DCC32.EXE', '-GD', '-B', '-Q'] + ['-D' + d for d in defines] + [
                   '-U' + ';'.join(rel(p) for p in pkg_paths), '-O' + rel(root),
                   '-E' + rel(out), '-N' + rel(dcu), '-LE' + rel(out), '-LN' + rel(dcp_dir),
                   # {$R '..\..\res\X.res'} is relative to the project directory; when dcc32
                   # runs at the original path, -R lets it find the file from the tree.
                   '-R' + str(directory)]
        original = GAME / (name + ('.exe' if name in PROGRAMS else '.dpl'))
        original_image = peraw.Image(original.read_bytes())
        command.append('-K%X' % original_image.image_base)
        if name not in PROGRAMS and package_info(original)[0] & 1:
            command.append('-Z')
        if name in PROGRAMS:
            packages = list(dict.fromkeys(i.dll[:-4]
                            for i in peraw.imports(original_image) if i.dll.lower().endswith('.dpl')))
            command.append('-LU' + ';'.join(packages))
        emulation = []
        link_start = start
        if clock is not None or aliases != 'dcc32':
            import linkclock
            plain = start
            start = linkclock.runner(plain, clock, holder, aliases)
            # The make of a warm link compares file times, so only the resource stamps are fixed for it.
            link_start = linkclock.runner(plain, clock, holder, aliases, stamps_only=True)
            if aliases == 'ide':
                emulation.append(dict(linkclock.alias_patch(), kind='aliases', mode=aliases))
        if warm:
            unit_command, command = _link_warm(name, project, command, cwd, tree, products, start, link_start)
        elif not seed_units:
            run(command + [project.name], cwd, tree.logs / (name + '.log'), start)
        else:
            seed_root = tree.out / 'seeds' / name
            if seed_root.exists():
                raise RuntimeError('stale seed directory exists before compile: ' + str(seed_root))
            for u in seed_units:
                if (dcu / (u + '.dcu')).exists():
                    raise RuntimeError('stale seed DCU exists before compile: ' + str(dcu / (u + '.dcu')))
            seed_root.mkdir(parents=True, exist_ok=False)
            moved_sources = []
            try:
                seed_meta = []
                for u in seed_units:
                    src_file = directory / (u + '.pas')
                    if not src_file.is_file():
                        raise RuntimeError('missing seed unit source: ' + str(src_file))
                    staged_src = seed_root / src_file.name
                    shutil.move(str(src_file), str(staged_src))
                    moved_sources.append((staged_src, src_file))
                    expected_seed_lines = _expected_dcc_lines([staged_src])
                    seed_cmd = [DELPHI / 'BIN' / 'DCC32.EXE', '-GD', '-B', '-Q'] + [
                        '-D' + d for d in defines] + [staged_src.name]
                    seed_log = tree.logs / ('%s-seed-%s.log' % (name, u))
                    seed_out = run(seed_cmd, seed_root, seed_log, start)
                    seed_lines = _dcc_compiled_lines(seed_out, '%s seed %s' % (name, u))
                    if seed_lines != expected_seed_lines:
                        raise RuntimeError('%s seed %s compiled %d lines, expected %d' % (
                            name, u, seed_lines, expected_seed_lines))
                    produced_dcu = seed_root / (u + '.dcu')
                    if not produced_dcu.is_file():
                        raise RuntimeError('seed compile left no ' + str(produced_dcu))
                    seed_sha = digest(produced_dcu)
                    target_dcu = dcu / (u + '.dcu')
                    shutil.copy2(produced_dcu, target_dcu)
                    produced_dcu.unlink()
                    seed_meta.append({
                        'unit': u,
                        'source': src_file.relative_to(root).as_posix(),
                        'source_sha256': digest(staged_src),
                        'include_files': {},
                        'cwd': str(seed_root),
                        'arguments': [str(part) for part in seed_cmd],
                        'defines': list(defines),
                        'search': [],
                        'clock': list(clock) if clock is not None else None,
                        'input_emulation': list(emulation),
                        'toolchain': toolchain_digests(),
                        'providers': {
                            'vcl30.dcp': digest(DELPHI / 'LIB' / 'vcl30.dcp'),
                            'Gfxepack.dcp': digest(out / 'Gfxepack.dcp') if (out / 'Gfxepack.dcp').is_file() else None,
                        },
                        'seed_dcu_path': 'dcu/%s/%s.dcu' % (name, u),
                        'seed_dcu_sha256': seed_sha,
                        'log': 'logs/%s-seed-%s.log' % (name, u),
                        'log_sha256': digest(seed_log),
                        'compiled_lines': seed_lines,
                    })
                # Fail closed if any seed .pas remains reachable on cwd, -O root, or any -U search directory.
                check_dirs = [directory, root] + list(pkg_paths)
                for u in seed_units:
                    target_lower = (u + '.pas').lower()
                    for sdir in check_dirs:
                        if sdir.is_dir() and any(p.name.lower() == target_lower for p in sdir.iterdir() if p.is_file()):
                            raise RuntimeError('%s: seed source %s.pas reachable in %s' % (name, u, sdir))
                remaining_sources = [project] + sorted(
                    p for p in directory.glob('*.pas') if p.is_file()
                )
                expected_pkg_lines = _expected_dcc_lines(remaining_sources)
                pkg_out = run(command + [project.name], cwd, tree.logs / (name + '.log'), start)
                pkg_lines = _dcc_compiled_lines(pkg_out, name)
                if pkg_lines != expected_pkg_lines:
                    raise RuntimeError('%s package compile reported %d lines, expected %d (source fallback or stale seed)' % (
                        name, pkg_lines, expected_pkg_lines))
                for meta in seed_meta:
                    u = meta['unit']
                    if re.search(r'\b' + re.escape(u) + r'\.pas\b', pkg_out, re.I):
                        raise RuntimeError('%s package compile referenced %s.pas instead of reusing seed DCU' % (name, u))
                    consumed_dcu = dcu / (u + '.dcu')
                    if not consumed_dcu.is_file():
                        raise RuntimeError('%s: consumed seed DCU missing: %s' % (name, consumed_dcu))
                    consumed_sha = digest(consumed_dcu)
                    if consumed_sha != meta['seed_dcu_sha256']:
                        raise RuntimeError('%s: seed DCU %s was overwritten during package compile' % (name, u))
                    other_search_dirs = {
                        out, tree.imports, root / 'imports' / 'Vcladdon',
                        root / 'imports' / 'Localize', root / 'imports' / 'ims', root,
                        *(source_dir(p, root) for p in PACKAGES),
                        source_dir('HSEPack', root) / 'edit',
                    }
                    seed_leaked = (dcu in other_search_dirs) or (seed_root in other_search_dirs)
                    dcp_leaked = (dcp_dir in other_search_dirs) or (out / (name + '.dcp')).exists()
                    if seed_leaked or dcp_leaked:
                        raise RuntimeError('%s: seed or DCP directory leaked into shared search paths' % name)
                    meta['consumed_dcu_sha256'] = consumed_sha
                    meta['package_compiled_lines'] = pkg_lines
                    meta['lookup_isolation'] = {
                        'seed_staged_outside_package_dir': True,
                        'source_reachable_in_package_compile': False,
                        'seed_in_other_module_search_paths': False,
                        'dcp_in_other_module_search_paths': False,
                        'reused_without_recompile': True,
                    }
                    seed_records.append(meta)
            finally:
                for staged_src, orig_src in reversed(moved_sources):
                    if staged_src.exists():
                        shutil.move(str(staged_src), str(orig_src))
                shutil.rmtree(seed_root, ignore_errors=True)
    missing = [p for p in products if not p.is_file()]
    if missing:
        raise RuntimeError('compiler left no ' + str(missing[0]))
    result = {'project': project.relative_to(root).as_posix(), 'cwd': str(cwd),
              'arguments': [str(part) for part in command] + [project.name],
              'defines': defines,
              'search': [{'text': rel(p), 'tree': p.relative_to(tree.src.parent).as_posix()
                          if p.is_relative_to(tree.src.parent) else p.relative_to(tree.out.parent).as_posix()}
                         for p in pkg_paths],
              'clock': list(clock) if clock is not None else None, 'input_emulation': emulation}
    if not imported:
        result['compile_recipe'] = module_recipe(name)
    if unit_command is not None:
        result['unit_arguments'] = [str(part) for part in unit_command] + [project.name]
        result['unit_log_sha256'] = digest(tree.logs / (name + '-units.log'))
    if seed_records:
        result['precompiled_seeds'] = seed_records
    return result


def _stability_site_records(name, product, map_path, sites):
    image = peraw.Image(product.read_bytes())
    code = next((s for s in image.sections if s['name'] in ('CODE', '.text')), None)
    if code is None:
        raise RuntimeError('%s: stability check found no CODE section' % name)
    map_text = map_path.read_text(encoding='ascii', errors='replace')
    symbols = [(int(offset, 16), symbol) for offset, symbol in
               re.findall(r'^\s*0001:([0-9A-Fa-f]{8})\s+(\S+)\s*$', map_text, re.M)]
    records = []
    for site in sites:
        offsets = {offset for offset, symbol in symbols
                   if symbol == site['map_symbol'] and offset >= site['map_min_offset']}
        if len(offsets) != 1:
            raise RuntimeError('%s: stability routine %s expected one map symbol %s, found %d' % (
                name, site['routine'], site['map_symbol'], len(offsets)))
        map_offset = offsets.pop()
        rva = code['rva'] + map_offset + site['routine_offset']
        size = max(len(site['good']), len(site['bad']))
        at = image.rva_to_offset(rva, size, initialized=True)
        data = image.data[at:at + size]
        verdict = 'good' if data.startswith(site['good']) else 'bad' if data.startswith(site['bad']) else 'unknown'
        seen = data if verdict == 'unknown' else data[:len(site[verdict])]
        records.append({'routine': site['routine'], 'map_offset': map_offset,
                        'routine_offset': site['routine_offset'], 'bytes_seen': seen.hex(), 'verdict': verdict})
    return records


def _compile_module_stable(name, tree, imported=False, holder=None, clock=None, aliases='dcc32',
                           compile_once=None):
    sites = [site for site in UNSTABLE_SITES if site['module'] == name]
    if compile_once is None:
        compile_once = lambda: compile_module(
            name, tree, imported, holder, clock, aliases)
    if not sites:
        return compile_once()
    product = tree.out / module_file(name)
    map_path = tree.out / (name + '.map')
    attempts = []
    limits = {site['routine']: site['attempts'] for site in sites}
    limit = max(limits.values())
    number = 0
    while True:
        number += 1
        info = compile_once()
        info['stability_attempts'] = attempts
        try:
            site_records = _stability_site_records(name, product, map_path, sites)
            attempt = {'attempt': number, 'product_sha256': digest(product), 'sites': site_records}
        except (OSError, RuntimeError, peraw.PEError) as error:
            failed = {'attempt': number, 'error': str(error)}
            if product.is_file():
                failed['product_sha256'] = digest(product)
            attempts.append(failed)
            raise StabilityError('%s: stability check failed: %s' % (name, error), info) from error
        attempts.append(attempt)
        unknown = [record for record in site_records if record['verdict'] == 'unknown']
        if unknown:
            raise StabilityError('%s: stability bytes need review: %s' % (
                name, '; '.join('%s has %s' % (record['routine'], record['bytes_seen']) for record in unknown)), info)
        bad = [record for record in site_records if record['verdict'] == 'bad']
        if not bad:
            return info
        exhausted = [record['routine'] for record in bad if number >= limits[record['routine']]]
        if exhausted:
            raise StabilityError('%s: unstable %s after %d attempts' % (
                name, ', '.join(exhausted), number), info)
        print('%s: unstable %s; retrying (%d/%d)' % (
            name, ', '.join(record['routine'] for record in bad), number, limit), flush=True)
        for path in (product, map_path, (tree.out / 'isolated-dcp' / name / (name + '.dcp')),
                     tree.out / (name + '.dcp')):
            path.unlink(missing_ok=True)
        shutil.rmtree(tree.dcu / name, ignore_errors=True)


def bind_import_package(name, tree):
    """Bind link-only declarations to the vendor's decorated export names.

    DCPs store the linker names separately from their Pascal type information.
    Preserve the recovered layouts and virtual slots, but use the vendor's type
    fingerprints in that import-name table. No stub implementation is installed.
    This is deliberately restricted to third party import packages; recovered
    game packages are compared without rewriting any exports.
    """
    key = lambda n: re.sub(r'@[0-9A-F]{8}$', '', n)
    original = {key(n): n for n in export_names(GAME / (name + '.dpl'))}
    generated = export_names(tree.imports / (name + '.dpl'))
    bindings = {}
    for symbol in generated:
        target = original.get(key(symbol))
        if target and symbol != target:
            if len(symbol) != len(target):
                raise RuntimeError('import name length differs: ' + symbol)
            bindings[symbol] = target
    for suffix in ('.dcp', '.dpl'):
        path = tree.imports / (name + suffix)
        data = path.read_bytes()
        for source, target in bindings.items():
            data = data.replace(source.encode('ascii') + b'\0', target.encode('ascii') + b'\0')
        path.write_bytes(data)
    tree.exports.mkdir(parents=True, exist_ok=True)
    (tree.exports / (name + '-imports.json')).write_text(json.dumps(bindings, indent=2))


def compare_exports(build, name):
    original = export_names(GAME / (name + '.dpl'))
    actual = export_names(build / (name + '.dpl'))
    missing, extra = sorted(original - actual), sorted(actual - original)
    report = {'same': len(original & actual), 'missing': missing, 'extra': extra}
    key = lambda n: re.sub(r'@[0-9A-F]{8}$', '', n)
    old = {key(n): n for n in original}
    new = {key(n): n for n in actual}
    report['different_hashes'] = [
        {'name': n, 'original': old[n], 'built': new[n]}
        for n in sorted(old.keys() & new.keys()) if old[n] != new[n]]
    report['missing_names'] = sorted(old.keys() - new.keys())
    report['extra_names'] = sorted(new.keys() - old.keys())
    (build / 'exports' / (name + '.json')).write_text(json.dumps(report, indent=2))
    lines = [name, 'Same: %d; different hashes: %d; missing names: %d; extra names: %d' %
             (report['same'], len(report['different_hashes']), len(report['missing_names']),
              len(report['extra_names']))]
    lines += ['differs  %s -> %s' % (x['original'], x['built']) for x in report['different_hashes']]
    lines += ['missing  ' + old[n] for n in report['missing_names']]
    lines += ['extra    ' + new[n] for n in report['extra_names']]
    (build / 'exports' / (name + '.txt')).write_text('\n'.join(lines) + '\n')
    return report


def original_exports(path):
    names, ordinals = peraw.file_export_sets(path)
    return set(names), set(ordinals)


class ExportSnapshot:
    """Explicit immutable snapshot lifetime for rebuilt provider export sets during a check pass."""

    def __init__(self, build):
        self.build = Path(build)
        self.closed = False
        self._entries = {}
        self._manifest_hashes = {}
        manifest_path = self.build / 'build.json'
        if manifest_path.is_file():
            try:
                manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
            except (OSError, ValueError):
                manifest = None
            if isinstance(manifest, dict) and manifest.get('complete'):
                self._manifest_hashes = dict(manifest.get('modules') or {})

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()
        return False

    def close(self):
        self.closed = True
        self._entries.clear()

    def lookup(self, target):
        if self.closed:
            raise RuntimeError('export snapshot for %s is closed' % self.build)
        target = Path(target)
        data = target.read_bytes()
        digest = hashlib.sha256(data).digest()
        hex_digest = digest.hex()
        expected = self._manifest_hashes.get(target.name)
        if expected is not None and expected != hex_digest:
            raise RuntimeError('rebuilt provider %s differs from build manifest' % target.name)
        if target in self._entries:
            pinned_digest, sets = self._entries[target]
            if pinned_digest != digest:
                raise RuntimeError('rebuilt provider %s changed during export snapshot' % target.name)
            return sets
        sets = peraw.data_export_sets(data, digest)
        self._entries[target] = (digest, sets)
        return sets


def check_imports(path, build, rebuilt_exports=None):
    """Every import of a module and whether its provider exports it; an error when one does not.

    The one exception is the import that a link variant (data/link-variants.json) gives a module on purpose: the
    original has it too, and the original provider does not export it either. It is reported as not found.
    """
    missing, checked = [], []
    variant = link_variant(Path(path).stem)
    expected = (variant['package'].lower() + '.dpl', '%s@%s' % (variant['symbol'], variant['hash'])) \
        if variant else None
    recovered = {p.lower() + '.dpl' for p in PACKAGES}
    seen = {}
    for dependency in peraw.file_imports(path):
        name = dependency.dll
        kind = 'rebuilt' if name.lower() in recovered else 'original'
        target = (build if kind == 'rebuilt' else GAME) / name
        if not target.is_file() and name.lower().endswith('.dll'):
            target = Path(os.environ['WINDIR']) / 'SysWOW64' / name
            kind = 'system'
        if not target.is_file():
            raise RuntimeError('runtime dependency absent: ' + name)
        if kind == 'rebuilt' and isinstance(rebuilt_exports, ExportSnapshot):
            available, ordinals = rebuilt_exports.lookup(target)
        else:
            store = rebuilt_exports if (kind == 'rebuilt' and rebuilt_exports is not None) else seen
            data = target.read_bytes()
            digest = hashlib.sha256(data).digest()
            key = (target, digest)
            if key not in store:
                store[key] = peraw.data_export_sets(data, digest)
            available, ordinals = store[key]
        for symbol in dependency.imports:
            imported = symbol.name if symbol.name is not None else '#' + str(symbol.ordinal)
            found = imported in available if symbol.name is not None else symbol.ordinal in ordinals
            checked.append({'dependency': name, 'name': imported, 'kind': kind, 'found': found})
            if not found and (name.lower(), imported) != expected:
                missing.append(name + '!' + imported)
    if missing:
        raise RuntimeError('unresolved import: ' + missing[0])
    return checked



def initialization_table(path):
    """Read the compiler's actual unit-init table; resolve import thunks and exports."""
    path = Path(path)
    image = peraw.Image(path.read_bytes())
    mapped = image.mapped()
    base = image.image_base
    export_entries = peraw.exports(image)
    exports = {e.rva + base: e.name for e in export_entries if e.name}
    imports = {i.address: d.dll + '!' + (i.name if i.name is not None else '#' + str(i.ordinal))
               for d in peraw.imports(image) for i in d.imports}

    def get_rva(rva, n):
        return mapped[rva:rva + n] if 0 <= rva < len(mapped) else b''

    exec_spans = [(s['rva'], s['rva'] + min(s['virtual_size'], s['raw_size']))
                  for s in image.sections
                  if (s['characteristics'] & IMAGE_SCN_MEM_EXECUTE) and s['virtual_size'] and s['raw_size']]
    if image.entry_point and not any(lo <= image.entry_point < hi for lo, hi in exec_spans):
        raise peraw.PEError('entry point %#x outside initialized executable section: %s' % (image.entry_point, path))
    if path.suffix.lower() == '.dpl':
        gpit = [e for e in export_entries if e.name == '@GetPackageInfoTable']
        if len(gpit) != 1:
            raise RuntimeError('missing or duplicate @GetPackageInfoTable export: ' + str(path))
        if not any(lo <= gpit[0].rva and gpit[0].rva + 5 <= hi for lo, hi in exec_spans):
            raise peraw.PEError('@GetPackageInfoTable export %#x outside initialized executable section: %s' % (
                gpit[0].rva, path))
        acc_off = image.rva_to_offset(gpit[0].rva, 5, initialized=True)
        if image.data[acc_off] != 0xb8:
            raise RuntimeError('unexpected package table accessor: ' + str(path))
        table, = struct.unpack_from('<I', image.data, acc_off + 1)
    else:
        entry_sec = next((s for s in image.sections
                          if (s['characteristics'] & IMAGE_SCN_MEM_EXECUTE)
                          and s['rva'] <= image.entry_point < s['rva'] + min(s['virtual_size'], s['raw_size'])), None)
        if entry_sec is None:
            raise RuntimeError('entry point outside initialized executable section data: ' + str(path))
        max_scan = min(128, entry_sec['rva'] + min(entry_sec['virtual_size'], entry_sec['raw_size']) - image.entry_point)
        entry_off = image.rva_to_offset(image.entry_point, max_scan, initialized=True)
        code = image.data[entry_off:entry_off + max_scan]
        candidates = []
        for i in range(len(code) - 10):
            if code[i] == 0xb8 and code[i + 5] == 0xe8:
                pointer, = struct.unpack_from('<I', code, i + 1)
                if base <= pointer < base + image.size_of_image:
                    try:
                        hdr_off = image.rva_to_offset(pointer - base, 8, initialized=True)
                    except peraw.PEError:
                        continue
                    count, entries = struct.unpack_from('<II', image.data, hdr_off)
                    if count > 0 and entries == pointer + 8:
                        try:
                            image.rva_to_offset(pointer - base, 8 + 8 * count, initialized=True)
                        except peraw.PEError:
                            continue
                        candidates.append(pointer)
        if len(candidates) != 1:
            raise RuntimeError('cannot identify executable unit table: ' + str(path))
        table = candidates[0]
    at = image.rva_to_offset(table - base, 8, initialized=True)
    count, pointer = struct.unpack_from('<II', image.data, at)
    if count == 0 or pointer != table + 8:
        raise RuntimeError('unexpected unit table header: ' + str(path))
    entries_at = image.rva_to_offset(pointer - base, count * 8, initialized=True)
    records = list(struct.iter_unpack('<II', image.data[entries_at:entries_at + count * 8]))
    if len(records) != count:
        raise RuntimeError('truncated unit table: ' + str(path))
    code_rva = next((s['rva'] for s in image.sections if s['name'] in ('CODE', '.text')),
                    image.sections[0]['rva'] if image.sections else 0x1000)
    symbols = {}
    map_path = path.with_suffix('.map')
    if map_path.is_file():
        for match in re.finditer(r'^\s+0001:([0-9A-Fa-f]+)\s+(\S+)\s*$', map_path.read_text(), re.M):
            symbols[base + code_rva + int(match[1], 16)] = match[2]

    def validate_code_target(index, role_name, address):
        if address < base:
            raise peraw.PEError('unit table row %d %s pointer %#x below image base %#x' % (
                index, role_name, address, base))
        rva = address - base
        image.rva_to_offset(rva, 1, initialized=True)
        if not any(lo <= rva < hi for lo, hi in exec_spans):
            raise peraw.PEError('unit table row %d %s pointer %#x outside initialized executable section' % (
                index, role_name, address))

    def describe(address):
        try:
            toff = image.rva_to_offset(address - base, 6, initialized=True)
            raw = image.data[toff:toff + 6]
        except peraw.PEError:
            raw = b''
        if raw[:2] == b'\xff\x25':
            slot, = struct.unpack_from('<I', raw, 2)
            if slot in imports:
                return imports[slot]
        return exports.get(address) or symbols.get(address)
    result = []
    for index, (init, final) in enumerate(records):
        if init:
            validate_code_target(index, 'init', init)
        if final:
            validate_code_target(index, 'final', final)
        symbol = describe(init) if init else None
        result.append({'index': index, 'init_rva': hex(init - base) if init else None,
                       'final_rva': hex(final - base) if final else None,
                       'init_symbol': symbol})
    return result


def write_reports(build):
    imports = {}
    with ExportSnapshot(build) as rebuilt_exports:
        for name in PACKAGES + PROGRAMS:
            imports[name] = check_imports(build / (name + ('.exe' if name in PROGRAMS else '.dpl')), build,
                                          rebuilt_exports)
    summary = {}
    for kind in ('original', 'system', 'rebuilt'):
        entries = [i for items in imports.values() for i in items if i['kind'] == kind]
        summary[kind] = {'import_sites': len(entries),
                         'unique_names': len({(i['dependency'].lower(), i['name']) for i in entries}),
                         'missing': sum(not i['found'] for i in entries)}
    (build / 'runtime-imports.json').write_text(json.dumps({'summary': summary, 'modules': imports}, indent=2))
    totals = dict(same=0, different_hashes=0, missing_names=0, extra_names=0)
    metadata, text = [], []
    for name in PACKAGES:
        report = json.loads((build / 'exports' / (name + '.json')).read_text())
        for key in totals:
            totals[key] += report[key] if key == 'same' else len(report[key])
        text.append((build / 'exports' / (name + '.txt')).read_text())
        old, new = package_info(GAME / (name + '.dpl')), package_info(build / (name + '.dpl'))
        old_units = [u.lower() for u, flags in old[2]]
        new_units = [u.lower() for u, flags in new[2]]
        metadata.append({'module': name, 'flags': old[0] == new[0],
                         'requires_order': old[1] == new[1],
                         'units': set(old_units) == set(new_units),
                         'unit_order': old_units == new_units,
                         'original_unit_order': old_units, 'built_unit_order': new_units})
    (build / 'exports' / 'summary.json').write_text(json.dumps(totals, indent=2))
    (build / 'exports' / 'all.txt').write_text('\n'.join(text))
    for name in PROGRAMS:
        old = package_info(GAME / (name + '.exe'))
        new = package_info(build / (name + '.exe'))
        old_units, new_units = [u.lower() for u, f in old[2]], [u.lower() for u, f in new[2]]
        metadata.append({'module': name, 'flags': old[0] == new[0],
            'requires_order': old[1] == new[1], 'units': set(old_units) == set(new_units),
            'unit_order': old_units == new_units, 'original_unit_order': old_units,
            'built_unit_order': new_units,
            'missing_units': sorted(set(old_units) - set(new_units)),
            'extra_units': sorted(set(new_units) - set(old_units))})
    (build / 'package-metadata.json').write_text(json.dumps(metadata, indent=2))
    initialization = []
    for name in PACKAGES + PROGRAMS:
        suffix = '.exe' if name in PROGRAMS else '.dpl'
        original = initialization_table(GAME / (name + suffix))
        actual = initialization_table(build / (name + suffix))
        def imported_units(records):
            return [x['init_symbol'].lower().split('@')[0] for x in records
                    if x['init_symbol'] and '!' in x['init_symbol']]
        def owned_units(records):
            return [x['init_symbol'].split('.')[0].lower() for x in records
                    if x['init_symbol'] and '!' not in x['init_symbol']
                    and x['init_symbol'].endswith('@00000000')]
        initialization.append({'module': name, 'original_count': len(original),
            'built_count': len(actual),
            'imported_unit_order': imported_units(original) == imported_units(actual),
            'exported_owned_unit_order': owned_units(original) == owned_units(actual) if name in PACKAGES else None,
            'original': original, 'built': actual})
    (build / 'initialization-order.json').write_text(json.dumps(initialization, indent=2))



def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


SNAPSHOT_IGNORE = shutil.ignore_patterns('*.dcu', '*.exe', '*.dpl', '*.dcp', '*.map', '*.drc')
STAMP_MODES = ('none', 'clock', 'copy')
ALIAS_MODES = ('dcc32', 'ide')


def tree_digests(root):
    """{posix relative path: sha256} of every file under root, sorted."""
    root = Path(root)
    return {p.relative_to(root).as_posix(): digest(p)
            for p in sorted(root.rglob('*')) if p.is_file()}


def combined(digests):
    return hashlib.sha256(json.dumps(digests, sort_keys=True).encode()).hexdigest()


def check_output(build):
    """Refuse an output directory before anything is written.

    It must not be, contain or lie inside the compiler workspace, the lock,
    a junction root, the sources, the repository, the compiler or the
    original install; no existing component of it may be a reparse point;
    and it must be new or an empty directory.
    """
    build = Path(build)
    original_paths.refuse_overlap(build)
    for what, path in (('the repository', REPO), ('the sources', SOURCE), ('the original install', GAME),
                       ('the compiler', DELPHI)):
        if original_paths._overlaps(build, path):
            raise RuntimeError('%s overlaps %s %s' % (build, what, path))
    absolute = Path(os.path.abspath(build))
    for part in [absolute, *absolute.parents]:
        if os.path.lexists(part) and original_paths._is_reparse(part):
            raise RuntimeError('%s is a reparse point' % part)
    if os.path.lexists(absolute):
        if not absolute.is_dir() or any(absolute.iterdir()):
            raise RuntimeError('%s exists and is not an empty directory; builds need a fresh one' % absolute)


def toolchain_digests():
    lib = DELPHI / 'LIB'
    return {'DCC32.EXE': digest(DELPHI / 'BIN' / 'DCC32.EXE'),
            'CONVERT.EXE': digest(DELPHI / 'BIN' / 'CONVERT.EXE'),
            'DCC32.CFG': digest(DELPHI / 'BIN' / 'DCC32.CFG'),
            'LIB': combined(tree_digests(lib))}


def revision_state():
    try:
        head = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=REPO, capture_output=True, text=True).stdout.strip()
        dirty = bool(subprocess.run(['git', 'status', '--porcelain', '--', 'src', 'tools', 'data'], cwd=REPO,
                                    capture_output=True, text=True).stdout.strip())
    except OSError:
        head, dirty = None, None
    return {'head': head or None, 'dirty': dirty}


def build_game(build, stamps='none', aliases='ide'):
    """Compile every module in the fixed workspace and publish raw and delivered files.

    The source snapshot is copied to build/src and from there into
    original_paths.WORKSPACE under the lock, so no compiler-visible path
    depends on `build`. Products, logs and resources are copied back before
    the lock is released. Every module's linker output is kept unchanged at
    build/raw/<file>; build/<file> is the delivered file, written by the
    stamp step (stamps.py) or, in modes none and clock, a copy of the raw
    file. build.json is the manifest; it is marked complete last. aliases
    selects the unit alias string that packages record (linkclock.py).
    """
    if stamps not in STAMP_MODES:
        raise ValueError('stamp mode must be one of ' + ', '.join(STAMP_MODES))
    if aliases not in ALIAS_MODES:
        raise ValueError('alias mode must be one of ' + ', '.join(ALIAS_MODES))
    check_output(build)
    config.require_delphi()
    config.require_game()
    config.require_work()
    original_paths.require_roots()
    build.mkdir(parents=True, exist_ok=True)
    manifest_path = build / 'build.json'
    manifest = {'schema': 2, 'complete': False, 'modules': {}, 'original_modules': {},
                'stamp_mode': stamps, 'alias_mode': aliases, 'revision': revision_state(),
                'workspace': str(original_paths.WORKSPACE), 'code_page': 'cp1252',
                'python': sys.version.split()[0], 'pefile': getattr(pefile, '__version__', None),
                'register_sha256': digest(layout_register.DEFAULT),
                'tools': {name: digest(REPO / 'tools' / name) for name in
                          ('buildgame.py', 'config.py', 'original_paths.py', 'owned.py', 'modules.py', 'linkclock.py',
                           'layout_register.py', 'reloc_index.py', 'stamps.py', 'peraw.py')
                          if (REPO / 'tools' / name).is_file()},
                'toolchain': toolchain_digests(), 'build': {}, 'imports': {}}
    manifest_path.write_text(json.dumps(manifest, indent=2))
    snapshot = build / 'src'
    shutil.copytree(SOURCE, snapshot, ignore=SNAPSHOT_IGNORE)
    files = tree_digests(snapshot)
    forms = tree_digests(REPO / 'data' / 'forms')
    manifest['snapshot'] = {'sha256': combined(files), 'files': files}
    manifest['forms'] = {'sha256': combined(forms), 'files': forms}
    import stamps as stamp_step
    clocks = {}
    if stamps == 'clock':
        clocks = {name: stamp_step.pinned_clock(GAME / module_file(name)) for name in PACKAGES + PROGRAMS}
    raw = build / 'raw'
    with original_paths.workspace(snapshot, avoid=(build,)) as (holder, stage, out):
        tree = Tree(stage, out)
        tree.logs.mkdir(parents=True, exist_ok=True)
        for name in IMPORTS + PACKAGES + PROGRAMS:
            try:
                resource = None
                if name not in IMPORTS:
                    resource = prepare_resources(name, tree, holder.run)
                variant = None
                if name not in IMPORTS:
                    entry = link_variant(name)
                    variant = prepare_variant(name, tree, holder, clocks.get(entry['package']) if entry else None, aliases)
                info = _compile_module_stable(name, tree, name in IMPORTS, holder, clocks.get(name), aliases)
                if variant is not None:
                    info['link_variant'] = variant
                if name in IMPORTS:
                    bind_import_package(name, tree)
                    info['products'] = {p: digest(tree.imports / p) for p in (name + '.dcp', name + '.dpl')}
                    manifest['imports'][name] = info
                else:
                    info['resource'] = {'path': resource.relative_to(tree.src.parent).as_posix(),
                                        'sha256': digest(resource), 'inventory': resource_inventory(name)}
                    linked = peraw.resource_tree(peraw.Image((tree.out / module_file(name)).read_bytes()), strict=False)
                    info['resource']['duplicates'] = [peraw.path_text(d['path']) for d in linked['duplicates']]
                    if linked['duplicates']:
                        raise RuntimeError('%s: duplicate resource keys %s' % (name, info['resource']['duplicates']))
                    dcp_path = (((tree.out / 'isolated-dcp' / name)
                                 if name in ISOLATED_DCP_MODULES else tree.out)
                                / (name + '.dcp'))
                    info['raw_sha256'] = digest(tree.out / module_file(name))
                    info['map_sha256'] = digest(tree.out / (name + '.map'))
                    info['dcp_sha256'] = digest(dcp_path) if name in PACKAGES else None
                    info['original_sha256'] = digest(GAME / module_file(name))
                    manifest['build'][name] = info
                print(name + ': compiled', flush=True)
            except Exception as error:
                if isinstance(error, StabilityError):
                    manifest['build'][name] = error.info
                print(name + ': ERROR ' + str(error), file=sys.stderr, flush=True)
                # Keep the evidence of a failed compile, then let the workspace go.
                if tree.logs.is_dir():
                    shutil.copytree(tree.logs, build / 'logs', dirs_exist_ok=True)
                manifest_path.write_text(json.dumps(manifest, indent=2))
                raise
        # Export before the lock is released: products, imports, DCUs, forms, logs, resources.
        holder.stop()
        raw.mkdir()
        for iso_mod in sorted(ISOLATED_DCP_MODULES):
            iso_dcp = out / 'isolated-dcp' / iso_mod / (iso_mod + '.dcp')
            if iso_dcp.is_file():
                shutil.copy2(iso_dcp, build / iso_dcp.name)
        for name, info in manifest['build'].items():
            if info.get('link_variant'):
                record = info['link_variant']
                target = build / record['dcp']
                target.parent.mkdir(parents=True)
                shutil.copy2(variant_directory(name, tree) / 'out' / target.name, target)
        for entry in sorted(out.iterdir()):
            if entry.name in _INTERNAL_OUT_DIRS:
                continue
            if original_paths._is_reparse(entry):
                raise RuntimeError('workspace product %s is a reparse point' % entry)
            if entry.is_dir():
                shutil.copytree(entry, build / entry.name)
            elif entry.name in {module_file(n) for n in PACKAGES + PROGRAMS}:
                shutil.copy2(entry, raw / entry.name)
            else:
                shutil.copy2(entry, build / entry.name)
        shutil.copytree(tree.res, build / 'res')
    register = layout_register.load()
    for name in PACKAGES + PROGRAMS:
        info = manifest['build'][name]
        file = module_file(name)
        if digest(raw / file) != info['raw_sha256'] or digest(build / (name + '.map')) != info['map_sha256']:
            raise RuntimeError('exported product differs from the compiled one: ' + file)
        patch_entries = layout_register.post_link_entries(register, file)
        stage_input = raw / file
        stage_temp = None
        if patch_entries:
            try:
                patched_bytes, patch_records = layout_register.apply_post_link_patches(
                    (raw / file).read_bytes(), (build / (name + '.map')).read_bytes(), patch_entries)
            except layout_register.RegisterError as error:
                raise RuntimeError('%s: post-link patch failed: %s' % (name, error))
            info['post_link_patches'] = patch_records
            stage_temp = build / ('.patched-' + file)
            stage_temp.write_bytes(patched_bytes)
            stage_input = stage_temp
        else:
            info['post_link_patches'] = []
        try:
            record = stamp_step.deliver(name, stage_input, build / file, GAME / file, build / 'stamps', stamps)
        finally:
            if stage_temp is not None:
                stage_temp.unlink(missing_ok=True)
        info['stamp_mode'] = record['mode']
        info['stamp_reason'] = record.get('reason')
        info['stamp_record_sha256'] = record.get('record_sha256')
        info['delivered_sha256'] = digest(build / file)
        info['log_sha256'] = digest(build / 'logs' / (name + '.log'))
        manifest['modules'][file] = info['delivered_sha256']
        manifest['original_modules'][file] = info['original_sha256']
        manifest_path.write_text(json.dumps(manifest, indent=2))
    for name in PACKAGES + PROGRAMS:
        check_imports(build / module_file(name), build)
        report = compare_exports(build, name) if name in PACKAGES else None
        suffix = (' (exports: %d same, %d missing, %d extra)' %
                  (report['same'], len(report['missing']), len(report['extra']))) if report else ''
        print(name + ': OK' + suffix, flush=True)
    write_reports(build)
    manifest['complete'] = True
    manifest_path.write_text(json.dumps(manifest, indent=2))


def _norm_cmd_path(text):
    return str(text or '').replace('\\', '/').rstrip('/').lower()


def _resolve_verified_module_sources(build, name, manifest, *, require_sources=True):
    """Resolve hash-verified project (.dpk/.dpr) and unit (.pas) files for independent line-count checks."""
    build = Path(build)
    snap_files = ((manifest or {}).get('snapshot') or {}).get('files')
    has_snap = isinstance(snap_files, dict) and bool(snap_files)
    proj_ext = '.dpr' if name in PROGRAMS else '.dpk'
    b_src = source_dir(name, build / 'src')
    b_proj = b_src / (name + proj_ext)
    if b_src.is_dir() and b_proj.is_file():
        pas_files = sorted(p for p in b_src.glob('*.pas') if p.is_file())
        if has_snap:
            for p in [b_proj] + pas_files:
                rel = p.relative_to(build / 'src').as_posix()
                if rel not in snap_files or digest(p) != snap_files[rel]:
                    return None, None, ['%s: source %s missing from or differs from snapshot' % (name, rel)]
        return b_proj, pas_files, []
    if has_snap:
        prefix = '' if name == 'Enginep' else (name + '/')
        proj_rel = prefix + name + proj_ext
        pas_rels = sorted(
            rel for rel in snap_files
            if rel.startswith(prefix) and '/' not in rel[len(prefix):] and rel.lower().endswith('.pas')
        )
        repo_proj = SOURCE / proj_rel
        repo_pas = [SOURCE / r for r in pas_rels]
        if (proj_rel in snap_files and repo_proj.is_file() and digest(repo_proj) == snap_files[proj_rel]
                and pas_rels and all(p.is_file() and digest(p) == snap_files[r] for p, r in zip(repo_pas, pas_rels))):
            return repo_proj, repo_pas, []
    if require_sources:
        return None, None, ['%s: verified module sources unavailable for expected line-count check' % name]
    return None, None, []


def validate_link_variant(build, name, manifest):
    """Problems of the recorded link variant of a module: it must be the substitution of the data file, made from
    the build's own source snapshot, first in this module's search path after the seeds, and in no other module's."""
    build, problems = Path(build), []
    info = ((manifest or {}).get('build') or {}).get(name)
    record = info.get('link_variant') if isinstance(info, dict) else None
    for other, entry in ((manifest or {}).get('build') or {}).items():
        trees = [_norm_cmd_path((e or {}).get('tree')) for e in (entry.get('search') or ())] \
            if isinstance(entry, dict) else []
        found = [i for i, t in enumerate(trees) if t.startswith('out/variants/')]
        if other == name and record is not None:
            if [trees[i] for i in found] != ['out/variants/%s/out' % name.lower()] or found[0] > 1:
                problems.append('%s: the link variant is not first in the search path' % name)
        elif other == name and found:
            problems.append('%s: a link variant is in the search path but not recorded' % name)
        elif any(trees[i] == 'out/variants/%s/out' % name.lower() for i in found):
            problems.append('%s: link variant leaked into the search path of %s' % (name, other))
    if record is None:
        return problems
    entry = link_variant(name)
    if entry is None or any(record.get(k) != v for k, v in entry.items()):
        problems.append('%s: link variant differs from data/link-variants.json' % name)
        return problems
    source, dcp = build / 'src' / entry['file'], build / 'variants' / name / (entry['package'] + '.dcp')
    try:
        if hashlib.sha256(variant_source(source.read_bytes(), entry)).hexdigest() != record.get('source_sha256'):
            problems.append('%s: link variant was not made from the source snapshot' % name)
        if record.get('dcp') != dcp.relative_to(build).as_posix() or digest(dcp) != record.get('dcp_sha256'):
            problems.append('%s: link variant DCP missing or differs from the manifest' % name)
    except (OSError, RuntimeError) as error:
        problems.append('%s: link variant cannot be checked: %s' % (name, error))
    return problems


def _is_minimal_fixture(manifest, info):
    """A manifest that names no tools and no command says nothing about how the module was compiled."""
    return manifest.get('tools') is None and info.get('precompiled_seeds') is None and all(
        k not in info for k in ('compile_recipe', 'arguments', 'project', 'log_sha256', 'search'))


def validate_recipe(build, name, manifest):
    """Problems of the way the manifest says a module was compiled: the recipe that this tool uses for the module,
    with its evidence. Two-stage seeds and link variants have their own checks; for the link with every unit in
    memory (WARM_LINK_MODULES) this is both commands, both logs and the number of lines of the link."""
    build = Path(build)
    info = ((manifest or {}).get('build') or {}).get(name)
    if not isinstance(info, dict):
        return ['%s: no manifest entry' % name]
    problems = validate_two_stage_seeds(build, name, manifest, require_logs=True)[0]
    problems = problems + validate_link_variant(build, name, manifest)
    if _is_minimal_fixture(manifest, info):
        return problems
    recipe, expected = info.get('compile_recipe'), module_recipe(name)
    if recipe != expected:
        if name not in TWO_STAGE_SEEDS:         # reported there
            problems.append('%s: compile_recipe is %r, expected %r' % (name, recipe, expected))
        return problems
    if expected != WARM_LINK_RECIPE:
        if 'unit_arguments' in info or 'unit_log_sha256' in info:
            problems.append('%s: a second compile is recorded for the recipe %r' % (name, recipe))
        return problems
    units, link = info.get('unit_arguments'), info.get('arguments')
    if (not isinstance(units, list) or not units or '-B' not in units or units[-1].lower() != name.lower() + '.dpr'
            or link != ['-M' if part == '-B' else part for part in units] + units[-1:]):
        problems.append('%s: the commands are not a compile of the units and a link of the project named twice' % name)
    lines = {}
    for label, key in (('-units', 'unit_log_sha256'), ('', 'log_sha256')):
        log = build / 'logs' / (name + label + '.log')
        if not info.get(key) or not log.is_file() or digest(log) != info[key]:
            problems.append('%s: compiler log %s missing or differs from the manifest' % (name, log.name))
            continue
        try:
            lines[label] = _dcc_compiled_lines(log.read_text(encoding='utf-8', errors='replace'), log.name)
        except RuntimeError as error:
            problems.append('%s: %s' % (name, error))
    project, _, source_problems = _resolve_verified_module_sources(build, name, manifest)
    problems.extend(source_problems)
    if project is not None and len(lines) == 2:
        want = 2 * _project_lines(project)
        if lines[''] != want:
            problems.append('%s: the link compiled %d lines, expected %d (the project file twice)' % (
                name, lines[''], want))
        if lines['-units'] <= want:
            problems.append('%s: the first compile has %d lines, too few for the units' % (name, lines['-units']))
    return problems


def validate_two_stage_seeds(build, name, manifest, *, require_logs=True):
    """Validate two-stage seed recipe/version, canonical consumed path, commands and independently expected counts.

    Returns (problems, active_seed_units_frozenset). A module of TWO_STAGE_SEEDS needs canonical seed evidence.
    """
    build = Path(build)
    if not isinstance(manifest, dict):
        return ['manifest unreadable'], frozenset()
    info = (manifest.get('build') or {}).get(name) if isinstance(manifest.get('build'), dict) else None
    if not isinstance(info, dict):
        return ['%s: no manifest entry' % name], frozenset()
    seeds = info.get('precompiled_seeds')
    allowed_units = TWO_STAGE_SEEDS.get(name)
    if not allowed_units:
        if seeds is not None:
            return ['%s: precompiled_seeds not authorized for module' % name], frozenset()
        return [], frozenset()

    if _is_minimal_fixture(manifest, info):
        return [], frozenset()

    problems = []
    recipe = info.get('compile_recipe')
    name_low = name.lower()
    pkg_args = info.get('arguments') if isinstance(info.get('arguments'), list) else None
    pkg_search = info.get('search') if isinstance(info.get('search'), list) else None

    if recipe != TWO_STAGE_RECIPE:
        problems.append('%s: unsupported compile_recipe %r for two-stage module' % (name, recipe))
    if not isinstance(seeds, list) or not seeds:
        problems.append('%s: precompiled_seeds missing for two-stage module' % name)
        return problems, frozenset()
    if any(not isinstance(s, dict) for s in seeds) or tuple(s.get('unit') for s in seeds) != allowed_units:
        problems.append('%s: precompiled_seeds units do not match %r' % (name, allowed_units))
        return problems, frozenset()

    # Validate package compile command and search-path isolation.
    if not pkg_args or not all(isinstance(a, str) for a in pkg_args):
        problems.append('%s: package compile arguments missing from manifest' % name)
    else:
        exe_base = Path(pkg_args[0].replace('\\', '/')).name.upper()
        u_args = [a[2:] for a in pkg_args if a.startswith('-U')]
        n_args = [a[2:] for a in pkg_args if a.startswith('-N')]
        ln_args = [a[3:] for a in pkg_args if a.startswith('-LN')]
        first_u = _norm_cmd_path(u_args[0].split(';')[0]) if u_args and u_args[0] else ''
        n_norm = _norm_cmd_path(n_args[0]) if n_args else ''
        ln_norm = _norm_cmd_path(ln_args[0]) if ln_args else ''
        if (exe_base not in ('DCC32.EXE', 'DCC32')
                or not all(flag in pkg_args for flag in ('-GD', '-B', '-Q'))
                or pkg_args[-1].lower() != (name_low + '.dpk')):
            problems.append('%s: package compile command does not match two-stage recipe' % name)
        if not first_u.endswith('dcu/' + name_low) or not n_norm.endswith('dcu/' + name_low):
            problems.append('%s: package compile command lacks seed DCU directory prefix' % name)
        if name in ISOLATED_DCP_MODULES and not ln_norm.endswith('isolated-dcp/' + name_low):
            problems.append('%s: package compile command lacks isolated DCP output directory' % name)
    if not pkg_search or not isinstance(pkg_search[0], dict) or _norm_cmd_path(pkg_search[0].get('tree')) != 'out/dcu/' + name_low:
        problems.append('%s: package search path does not start with out/dcu/%s' % (name, name))
    forbidden_trees = {'out/dcu/' + name_low, 'out/seeds/' + name_low, 'out/isolated-dcp/' + name_low}
    for other_name, other_info in (manifest.get('build') or {}).items():
        if other_name == name or not isinstance(other_info, dict):
            continue
        for entry in other_info.get('search') or ():
            if isinstance(entry, dict) and _norm_cmd_path(entry.get('tree')) in forbidden_trees:
                problems.append('%s: isolated seed/DCP directory leaked into %s search path' % (name, other_name))
        for arg in other_info.get('arguments') or ():
            norm_a = _norm_cmd_path(arg)
            if (norm_a.startswith('-u') or norm_a.startswith('-ln')) and any(
                    tok.endswith(('dcu/' + name_low, 'seeds/' + name_low, 'isolated-dcp/' + name_low))
                    for tok in norm_a[2:].lstrip('n').split(';')):
                problems.append('%s: isolated seed/DCP directory leaked into %s compiler arguments' % (name, other_name))

    check_logs = require_logs or bool(info.get('log_sha256'))
    proj_file, pas_files, src_probs = _resolve_verified_module_sources(
        build, name, manifest, require_sources=check_logs)
    problems.extend(src_probs)
    pas_by_low = {p.stem.lower(): p for p in (pas_files or ())}
    seed_lows = {u.lower() for u in allowed_units}
    expected_pkg_lines = None
    if proj_file is not None and pas_files is not None:
        remaining = [proj_file] + [p for p in pas_files if p.stem.lower() not in seed_lows]
        expected_pkg_lines = _expected_dcc_lines(remaining)

    pkg_log_text = None
    if check_logs:
        pkg_log_path = build / 'logs' / (name + '.log')
        if not info.get('log_sha256') or not pkg_log_path.is_file() or digest(pkg_log_path) != info.get('log_sha256'):
            problems.append('%s: package compiler log missing or differs from manifest' % name)
        else:
            pkg_log_text = pkg_log_path.read_text(encoding='utf-8', errors='replace')
            m_pl = _DCC_LINES_RE.search(pkg_log_text)
            if not m_pl:
                problems.append('%s: package compiler log lacks compiled line count' % name)
            elif expected_pkg_lines is not None and int(m_pl.group(1)) != expected_pkg_lines:
                problems.append('%s: package log compiled %d lines, expected %d' % (
                    name, int(m_pl.group(1)), expected_pkg_lines))

    expected_iso = {
        'seed_staged_outside_package_dir': True,
        'source_reachable_in_package_compile': False,
        'seed_in_other_module_search_paths': False,
        'dcp_in_other_module_search_paths': False,
        'reused_without_recompile': True,
    }
    valid_units = set()
    for s in seeds:
        u = s.get('unit') or '?'
        u_low = u.lower()
        unit_ok = True
        canonical_dcu_rel = 'dcu/%s/%s.dcu' % (name, u)
        canonical_src_rel = ('%s.pas' % u) if name == 'Enginep' else ('%s/%s.pas' % (name, u))
        canonical_log_rel = 'logs/%s-seed-%s.log' % (name, u)
        if s.get('seed_dcu_path') != canonical_dcu_rel:
            problems.append('%s: seed %s path %r is not canonical %r' % (
                name, u, s.get('seed_dcu_path'), canonical_dcu_rel))
            unit_ok = False
        if s.get('source') != canonical_src_rel:
            problems.append('%s: seed %s source %r is not canonical %r' % (
                name, u, s.get('source'), canonical_src_rel))
            unit_ok = False
        consumed_file = build / 'dcu' / name / (u + '.dcu')
        seed_sha = s.get('seed_dcu_sha256')
        cons_sha = s.get('consumed_dcu_sha256')
        if not seed_sha or seed_sha != cons_sha:
            problems.append('%s: seed %s DCU hash mismatch in manifest' % (name, u))
            unit_ok = False
        elif (not consumed_file.is_file() or original_paths._is_reparse(consumed_file)
              or digest(consumed_file) != seed_sha):
            problems.append('%s: canonical consumed seed %s DCU missing or differs from manifest' % (name, u))
            unit_ok = False
        seed_cwd = _norm_cmd_path(s.get('cwd'))
        if not seed_cwd.endswith('/seeds/' + name_low):
            problems.append('%s: seed %s staging cwd %r is not isolated' % (name, u, s.get('cwd')))
            unit_ok = False
        s_args = s.get('arguments')
        if (not isinstance(s_args, list) or not s_args or not all(isinstance(a, str) for a in s_args)
                or Path(s_args[0].replace('\\', '/')).name.upper() not in ('DCC32.EXE', 'DCC32')
                or not all(flag in s_args for flag in ('-GD', '-B', '-Q'))
                or s_args[-1].lower() != (u_low + '.pas')
                or any(a.startswith(('-U', '-O')) for a in s_args)
                or (s.get('search') or []) != []):
            problems.append('%s: seed %s compile command does not match standalone recipe' % (name, u))
            unit_ok = False
        iso = s.get('lookup_isolation')
        if not isinstance(iso, dict) or any(iso.get(k) != v for k, v in expected_iso.items()):
            problems.append('%s: seed %s lookup_isolation verification failed' % (name, u))
            unit_ok = False
        seed_src_file = pas_by_low.get(u_low)
        expected_seed_lines = _expected_dcc_lines([seed_src_file]) if seed_src_file is not None else None
        if check_logs:
            if seed_src_file is None or s.get('source_sha256') != digest(seed_src_file):
                problems.append('%s: seed %s source_sha256 differs from verified source' % (name, u))
                unit_ok = False
            if s.get('log') != canonical_log_rel:
                problems.append('%s: seed %s log path %r is not canonical %r' % (
                    name, u, s.get('log'), canonical_log_rel))
                unit_ok = False
            slog_file = build / canonical_log_rel
            if not s.get('log_sha256') or not slog_file.is_file() or digest(slog_file) != s.get('log_sha256'):
                problems.append('%s: seed %s compiler log missing or differs from manifest' % (name, u))
                unit_ok = False
            else:
                slog_text = slog_file.read_text(encoding='utf-8', errors='replace')
                m_sl = _DCC_LINES_RE.search(slog_text)
                if not m_sl or int(m_sl.group(1)) != s.get('compiled_lines'):
                    problems.append('%s: seed %s log compiled line count differs from manifest' % (name, u))
                    unit_ok = False
                elif expected_seed_lines is not None and int(m_sl.group(1)) != expected_seed_lines:
                    problems.append('%s: seed %s compiled %d lines, expected %d' % (
                        name, u, int(m_sl.group(1)), expected_seed_lines))
                    unit_ok = False
            if expected_pkg_lines is not None and s.get('package_compiled_lines') != expected_pkg_lines:
                problems.append('%s: seed %s package_compiled_lines %r differs from expected %d' % (
                    name, u, s.get('package_compiled_lines'), expected_pkg_lines))
                unit_ok = False
            if pkg_log_text is not None:
                m_pl = _DCC_LINES_RE.search(pkg_log_text)
                if not m_pl or int(m_pl.group(1)) != s.get('package_compiled_lines'):
                    problems.append('%s: package compiled line count differs from manifest' % name)
                    unit_ok = False
                if re.search(r'\b' + re.escape(u) + r'\.pas\b', pkg_log_text, re.I):
                    problems.append('%s: package compiler log references %s.pas (source fallback)' % (name, u))
                    unit_ok = False
        if unit_ok and not problems:
            valid_units.add(u_low)
    return problems, (frozenset(valid_units) if not problems else frozenset())


def validate_manifest(build, modules=None, register=None):
    """Recheck a build's manifest against its files; returns a list of problems.

    A complete manifest binds every delivered file, raw file and map by its
    hash; a swapped or edited product, or an incomplete build, is a problem.
    """
    build = Path(build)
    try:
        manifest = json.loads((build / 'build.json').read_text())
    except (OSError, ValueError) as error:
        return ['manifest unreadable: %s' % error]
    if register is None:
        try:
            register = layout_register.load()
        except layout_register.RegisterError as error:
            return ['register invalid: %s' % error]
    else:
        try:
            layout_register.validate_register(register)
        except layout_register.RegisterError as error:
            return ['register invalid: %s' % error]
    problems = []
    if not manifest.get('complete'):
        problems.append('build not complete')
    for name in modules or PACKAGES + PROGRAMS:
        info = manifest.get('build', {}).get(name) if isinstance(manifest.get('build'), dict) else None
        if not isinstance(info, dict):
            problems.append('%s: no manifest entry' % name)
            continue
        file = module_file(name)
        delivery = layout_register.validate_module_delivery(build, name, file, manifest, register)
        for p in delivery['problems']:
            if p == 'build not complete':
                continue
            problems.append('%s: %s' % (name, p))
        problems.extend(validate_recipe(build, name, manifest))
    return problems


GAME_COPY = 'buildgame.py install'


def install_game(build, target):
    original = GAME.resolve()
    if owned.overlaps(target, build) and not (target != build and target.is_relative_to(build)):
        raise ValueError('game copy must not contain the build directory')
    manifest = json.loads((build / 'build.json').read_text())
    if not manifest.get('complete'):
        raise RuntimeError('build did not complete; see build.json and logs')
    modules = [(name, '.dpl') for name in PACKAGES] + [(name, '.exe') for name in PROGRAMS]
    for name, suffix in modules:
        if not (build / (name + suffix)).is_file():
            raise RuntimeError('missing build product: ' + name + suffix)
        if manifest['modules'].get(name + suffix) != digest(build / (name + suffix)):
            raise RuntimeError('build product changed since compilation: ' + name + suffix)
    # The copy overwrites files, so the target must be new, empty or an earlier copy.
    owned.claim(target, GAME_COPY, original_paths.protected())
    shutil.copytree(original, target, dirs_exist_ok=True)
    for name, suffix in modules:
        shutil.copy2(build / (name + suffix), target / (name + suffix))
        print(name + ': OK installed', flush=True)


def verify_exports(build):
    for name in PACKAGES:
        report = compare_exports(build, name)
        differs = bool(report['missing'] or report['extra'])
        print('%s: %s exports (%d same, %d hashes differ, %d missing names, %d extra names)' %
              (name, 'DIFF' if differs else 'OK', report['same'],
               len(report['different_hashes']), len(report['missing_names']),
               len(report['extra_names'])), flush=True)
    write_reports(build)
    print('Runtime imports: OK; counts in ' + str(build / 'runtime-imports.json'), flush=True)


def window_list(pid):
    from ctypes import wintypes as w
    user = ctypes.WinDLL('user32', use_last_error=True)
    user.IsWindowVisible.argtypes = [w.HWND]
    user.GetWindowThreadProcessId.argtypes = [w.HWND, ctypes.POINTER(w.DWORD)]
    user.GetWindowTextW.argtypes = [w.HWND, w.LPWSTR, ctypes.c_int]
    user.GetClassNameW.argtypes = [w.HWND, w.LPWSTR, ctypes.c_int]
    result = []
    callback = ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)

    def describe(hwnd):
        title, cls = ctypes.create_unicode_buffer(2048), ctypes.create_unicode_buffer(256)
        user.GetWindowTextW(hwnd, title, len(title))
        user.GetClassNameW(hwnd, cls, len(cls))
        return {'handle': int(hwnd), 'title': title.value, 'class': cls.value,
                'visible': bool(user.IsWindowVisible(hwnd))}

    @callback
    def visit(hwnd, param):
        owner = w.DWORD()
        user.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
        if owner.value == pid:
            item = describe(hwnd)
            children = []

            @callback
            def child(child_hwnd, param):
                children.append(describe(child_hwnd))
                return True
            user.EnumChildWindows(hwnd, child, 0)
            item['children'] = children
            result.append(item)
        return True
    if _TEST_DESKTOP_HANDLE is None:
        raise RuntimeError('window enumeration requires WinSta0\\AoWTest')
    user.EnumDesktopWindows.argtypes = [w.HANDLE, callback, w.LPARAM]
    ctypes.set_last_error(0)
    if not user.EnumDesktopWindows(_TEST_DESKTOP_HANDLE, visit, 0):
        error = ctypes.get_last_error()
        if error:
            raise ctypes.WinError(error)
    return result



_TEST_DESKTOP = None
_TEST_DESKTOP_HANDLE = None
_TEST_PROCESSES = []


class HiddenProcess:
    """Create a GUI child explicitly on the test desktop, without switching desktops."""
    def __init__(self, executable, directory, flags=0, arguments=()):
        from ctypes import wintypes as w
        if _TEST_DESKTOP is None:
            raise RuntimeError('GUI startup requires the isolated test desktop')
        class Startup(ctypes.Structure):
            _fields_ = [('cb', w.DWORD), ('reserved', w.LPWSTR), ('desktop', w.LPWSTR),
                        ('title', w.LPWSTR), ('x', w.DWORD), ('y', w.DWORD),
                        ('width', w.DWORD), ('height', w.DWORD), ('chars_x', w.DWORD),
                        ('chars_y', w.DWORD), ('fill', w.DWORD), ('flags', w.DWORD),
                        ('show', w.WORD), ('reserved_size', w.WORD),
                        ('reserved_bytes', ctypes.c_void_p), ('stdin', w.HANDLE),
                        ('stdout', w.HANDLE), ('stderr', w.HANDLE)]
        class ProcessInfo(ctypes.Structure):
            _fields_ = [('process', w.HANDLE), ('thread', w.HANDLE),
                        ('pid', w.DWORD), ('tid', w.DWORD)]
        kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        kernel.CreateProcessW.argtypes = [w.LPCWSTR, w.LPWSTR, ctypes.c_void_p,
            ctypes.c_void_p, w.BOOL, w.DWORD, ctypes.c_void_p, w.LPCWSTR,
            ctypes.POINTER(Startup), ctypes.POINTER(ProcessInfo)]
        kernel.CloseHandle.argtypes = [w.HANDLE]
        startup, info = Startup(), ProcessInfo()
        startup.cb, startup.desktop = ctypes.sizeof(startup), _TEST_DESKTOP
        command = ctypes.create_unicode_buffer(subprocess.list2cmdline([str(executable), *map(str, arguments)]))
        if not kernel.CreateProcessW(str(executable), command, None, None, False,
                                     flags, None, str(directory), ctypes.byref(startup), ctypes.byref(info)):
            raise ctypes.WinError(ctypes.get_last_error())
        kernel.CloseHandle(info.thread)
        self._handle, self.pid = info.process, info.pid
        self.returncode = None
        _TEST_PROCESSES.append(self)

    def poll(self):
        if self._handle is None:
            return self.returncode
        from ctypes import wintypes as w
        kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        kernel.GetExitCodeProcess.argtypes = [w.HANDLE, ctypes.POINTER(w.DWORD)]
        result = w.DWORD()
        if not kernel.GetExitCodeProcess(self._handle, ctypes.byref(result)):
            raise ctypes.WinError(ctypes.get_last_error())
        self.returncode = None if result.value == 259 else result.value
        return self.returncode

    def wait(self, timeout=None):
        deadline = time.monotonic() + timeout if timeout is not None else float('inf')
        while self.poll() is None:
            if time.monotonic() >= deadline:
                raise subprocess.TimeoutExpired(str(self.pid), timeout)
            time.sleep(.05)
        return self.returncode

    def terminate(self):
        from ctypes import wintypes as w
        kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        kernel.TerminateProcess.argtypes = [w.HANDLE, w.UINT]
        if self.poll() is None and not kernel.TerminateProcess(self._handle, 1):
            raise ctypes.WinError(ctypes.get_last_error())

    def close(self):
        from ctypes import wintypes as w
        kernel = ctypes.WinDLL('kernel32')
        kernel.CloseHandle.argtypes = [w.HANDLE]
        if self._handle is not None:
            kernel.CloseHandle(self._handle)
            self._handle = None
        if self in _TEST_PROCESSES:
            _TEST_PROCESSES.remove(self)


@contextmanager
def _isolated_test_environment_unguarded(build, original, state):
    """Keep GUI tests off the user's desktop and restore the game's user settings."""
    import winreg
    import base64
    from ctypes import wintypes as w
    global _TEST_DESKTOP, _TEST_DESKTOP_HANDLE
    machine_paths = [r'Software\Microsoft\DirectPlay\Applications\Age Of Wonders',
                     r'Software\Classes\.hsm', r'Software\Classes\AOWMAP']
    def machine_snapshot():
        def read(path, view):
            try:
                with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, path, 0, winreg.KEY_READ | view) as key:
                    return {'values': [winreg.EnumValue(key, i) for i in range(winreg.QueryInfoKey(key)[1])],
                            'children': {winreg.EnumKey(key, i): read(path + '\\' + winreg.EnumKey(key, i), view)
                                         for i in range(winreg.QueryInfoKey(key)[0])}}
            except FileNotFoundError:
                return None
        return {str(view) + ':' + path: read(path, view) for view in
                (winreg.KEY_WOW64_32KEY, winreg.KEY_WOW64_64KEY) for path in machine_paths}
    state['machine_snapshot'] = machine_snapshot
    try:
        state['machine_before'] = machine_snapshot()
    except OSError as exc:
        state['machine_error'] = exc
        raise
    (build / 'registry-before.json').write_text(json.dumps(original,
        default=lambda value: {'bytes_base64': base64.b64encode(value).decode()}, indent=2))
    user, kernel = ctypes.WinDLL('user32', use_last_error=True), ctypes.WinDLL('kernel32')
    user.CreateDesktopW.argtypes = [w.LPCWSTR, w.LPCWSTR, ctypes.c_void_p, w.DWORD, w.DWORD, ctypes.c_void_p]
    user.CreateDesktopW.restype = w.HANDLE
    user.GetProcessWindowStation.restype = w.HANDLE
    user.GetUserObjectInformationW.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p,
                                             w.DWORD, ctypes.POINTER(w.DWORD)]
    user.CloseDesktop.argtypes = [w.HANDLE]
    station = ctypes.create_unicode_buffer(256)
    needed = w.DWORD()
    if not user.GetUserObjectInformationW(user.GetProcessWindowStation(), 2, station,
                                         ctypes.sizeof(station), ctypes.byref(needed)):
        raise ctypes.WinError(ctypes.get_last_error())
    if station.value.lower() != 'winsta0':
        raise RuntimeError('startup test requires WinSta0; found ' + station.value)
    name = r'WinSta0\AoWTest'
    state['name'] = name
    desktop = user.CreateDesktopW('AoWTest', None, None, 0, 0x01ff, None)
    if not desktop:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        _TEST_DESKTOP, _TEST_DESKTOP_HANDLE = name, desktop
        yield
    finally:
        for process in list(_TEST_PROCESSES):
            try:
                process.terminate()
                process.wait(timeout=5)
            finally:
                process.close()
        _TEST_DESKTOP, _TEST_DESKTOP_HANDLE = None, None
        user.CloseDesktop(desktop)


@contextmanager
def isolated_test_environment(build, target=None):
    import regguard
    key_path = r'Software\Triumph Studios\Age of Wonders'
    state = {}

    capture_local, restore_local = regguard.local_registry(DIRECTPLAY_KEY)

    def after_drain():
        local_error = None
        try:
            local_result = restore_local()
        except BaseException as exc:
            local_error = exc
        try:
            if 'machine_error' not in state:
                try:
                    state['machine_unchanged'] = state['machine_snapshot']() == state['machine_before']
                except OSError as exc:
                    state['machine_error'] = exc
                    raise
        except BaseException as exc:
            if local_error is not None:
                local_error.add_note('machine comparison failed: ' + str(exc))
        if local_error is not None:
            raise local_error
        return local_result

    def on_restored(outcome):
        regguard._validate_output_roots(pending_path, roots)
        machine_unchanged = state.get('machine_unchanged') if 'machine_error' not in state else None
        (build / 'test-isolation.json').write_text(json.dumps({
            'hidden_desktop': state.get('name', r'WinSta0\AoWTest'),
            'switched_input_desktop': False, 'registry_key': 'HKCU\\' + key_path,
            'registry_restored': bool(outcome), 'game_registry_restored': outcome.game == 'verified',
            'machine_registry_unchanged': machine_unchanged,
            'machine_registry_unavailable': 'machine_error' in state,
            'error': '; '.join(str(error) for error in (outcome.error, state.get('machine_error')) if error)},
            indent=2))
        if not outcome or machine_unchanged is not True:
            raise RuntimeError('game registry preservation check failed')

    roots = (build,) if target is None else (build, target)
    pending_path = regguard.registry_pending_path()
    with regguard.registry_session(key_path, pending_path=pending_path, output_roots=roots,
                                   after_drain=after_drain, on_restored=on_restored,
                                   capture_local=capture_local,
                                   local_pending_path=pending_path.with_name('directplay-before.json'),
                                   local_key=DIRECTPLAY_KEY) as saved:
        with _isolated_test_environment_unguarded(build, saved[key_path], state):
            yield


def smoke_test(build, target):
    with isolated_test_environment(build, target):
        _smoke_test(build, target)


def _smoke_test(build, target):
    """Check only the hidden desktop; stop all launches after the first failure."""
    import regguard
    from ctypes import wintypes as w
    user = ctypes.WinDLL('user32', use_last_error=True)
    user.PostMessageW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM]
    results = {}
    for name in PROGRAMS:
        started = time.monotonic()
        process = regguard.hidden_process(HiddenProcess, target / (name + '.exe'), target)
        visible = []
        primary = None
        try:
            history = []
            while time.monotonic() - started < 30:
                windows = window_list(process.pid)
                visible = [x for x in windows if x['visible']]
                errors = [x for x in visible if x['class'] == '#32770'
                          or x['class'].lower() in ('tmessageform', 'texceptiondialog')]
                if not history or history[-1]['windows'] != windows:
                    history.append({'seconds': round(time.monotonic() - started, 2), 'windows': windows})
                if process.poll() is not None or errors:
                    break
                time.sleep(0.25)
            windows = window_list(process.pid)
            visible = [x for x in windows if x['visible']]
            errors = [x for x in visible if x['class'] == '#32770'
                      or x['class'].lower() in ('tmessageform', 'texceptiondialog')]
            main = [x for x in visible if x['class'].lower() == 'tmainform']
            passed = process.poll() is None and bool(main) and not errors and time.monotonic() - started >= 30
            result = {'pid': process.pid, 'desktop': _TEST_DESKTOP,
                      'seconds': round(time.monotonic() - started, 2),
                      'exit_code': process.poll(), 'passed': passed, 'windows': windows, 'history': history}
            results[name] = result
            (build / 'startup.json').write_text(json.dumps(results, indent=2))
            print(name + ': ' + ('OK' if passed else 'ERROR') + ' startup ' +
                  json.dumps({'exit_code': result['exit_code'], 'desktop': _TEST_DESKTOP,
                              'windows': visible if not passed else
                                  [{k: v for k, v in item.items() if k != 'children'} for item in visible]}), flush=True)
        except BaseException as exc:
            primary = exc
            raise
        finally:
            try:
                for window in visible:
                    user.PostMessageW(window['handle'], 0x10, 0, 0)
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.terminate()
                    process.wait(timeout=5)
                finally:
                    process.close()
            except BaseException as cleanup_error:
                if primary is None:
                    raise
                primary.add_note('startup cleanup failed: ' + str(cleanup_error))
        if not passed:
            raise RuntimeError('hidden-desktop startup failed; stopping all launches; see ' + str(build / 'startup.json'))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    build_parser = commands.add_parser('build')
    build_parser.add_argument('directory', type=Path)
    build_parser.add_argument('--stamps', choices=STAMP_MODES, default='clock',
                              help='resource directory stamps: none (as linked), clock (link at the '
                                   'pinned time) or copy (copy the pinned values after linking)')
    build_parser.add_argument('--aliases', choices=ALIAS_MODES, default='ide',
                              help='unit alias string recorded in packages: dcc32 (its built-in default) '
                                   'or ide (the same list with the final semicolon the IDE writes)')
    commands.add_parser('verify').add_argument('directory', type=Path)
    install = commands.add_parser('install')
    install.add_argument('directory', type=Path)
    install.add_argument('game_copy', type=Path)
    smoke = commands.add_parser('test')
    smoke.add_argument('directory', type=Path)
    smoke.add_argument('game_copy', type=Path)
    args = parser.parse_args(argv)
    try:
        # Before any output: the build tree and the game copy must not be,
        # contain or lie inside a path that another build holds.
        original_paths.refuse_overlap(*[getattr(args, name).resolve() for name in ('directory', 'game_copy')
                                        if getattr(args, name, None) is not None])
    except RuntimeError as error:
        parser.exit(2, str(error) + '\n')
    try:
        if args.command != 'build':
            config.require_game()
        if args.command == 'build':
            try:
                check_output(args.directory)
            except RuntimeError as error:
                parser.exit(2, str(error) + '\n')
            build_game(Path(os.path.abspath(args.directory)), args.stamps, args.aliases)
        elif args.command == 'verify':
            verify_exports(args.directory.resolve())
        elif args.command == 'install':
            install_game(args.directory.resolve(), args.game_copy.resolve())
        else:
            smoke_test(args.directory.resolve(), args.game_copy.resolve())
    except (OSError, RuntimeError, ValueError) as error:
        parser.exit(1, str(error) + '\n')


if __name__ == '__main__':
    main()
