"""Every module the recovery has source for, and how each check measures it.

The game build reads PACKAGES, IMPORTS and PROGRAMS. IMPORTS are link-only:
their declarations are compiled so other modules can link, and their vendor
binaries are not replaced. Coverage reads GROUPS. AoWEPACK is one package and
several groups, because one host program cannot hold it. A group names the
host program, the compiler unit path, the units, the alias files and the
classes that match.py, addrcheck.py, casecheck.py and callcheck.py compare.

The fifteen groups that tools/checkall.sh used to hard-code are unchanged, so
their match totals stay the baseline. AbilityP is covered here and is not part
of the game build: v1.36 does not load it.
"""
import json
import os
import re
from contextlib import contextmanager
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# Checkers are separate processes. checkall.py points them at the tree it
# compiled (git archive HEAD, or a copy of the worktree) so alias files and
# intf_*.inc come from that tree rather than from a later worktree edit.
SOURCE = Path(os.environ['AOW_COVERAGE_SOURCE']) if os.environ.get('AOW_COVERAGE_SOURCE') else ROOT / 'src' / 'delphi3'
GAME = Path(r'D:\Games\GOG\Age of Wonders')
DELPHI = Path(r'C:\Tools\Delphi3')

# Game-build order. buildgame.py compile behavior depends on this order and
# on these names, not on the coverage groups below.
PACKAGES = ['Gfxepack', 'Dcpack', 'Ilpack', 'Enginep', 'aowDPlay', 'VideoP',
            'Network', 'SoundP', 'Adcpack', 'aowFXpck', 'aowInt', 'HSEPack',
            'AoWEPACK', 'AoWTCPCK', 'AOWTools', 'ILToolsP']
IMPORTS = ['Vcladdon', 'Localize', 'ims']
PROGRAMS = ['AoW', 'AoWEd']

# The path text each source directory (relative to src/delphi3) was compiled
# from, as the Assert filenames in the original binaries record it. Builds of
# a project in one of these directories run there (tools/original_paths.py).
# 'search' maps a subdirectory to the -U text that found its units.
ORIGINAL = {
    '': {'path': r'D:\GEngine\Engine'},
    'Gfxepack': {'path': r'D:\GEngine\GFXE\GFXMAIN'},
    'Dcpack': {'path': r'D:\GEngine\GFXE\DisplayC'},
    'HSEPack': {'path': r'D:\GEngine\HSENGINE', 'search': {'edit': r'd:\gengine\hsengine\edit'}},
    'AoWEPACK': {'path': r'D:\AoWDev\AoWE'},
    'AoWTCPCK': {'path': r'D:\AoWDev\AoWTC'},
    'AoW': {'path': r'D:\AoWDev'},
}

# One -U string, relative to the host directory, as the host's build line uses it.
_U_ENGINE = r'..;..\Ilpack;..\Gfxepack'
_U_AOWEPACK = r'..;..\Dcpack;..\Gfxepack;..\Ilpack;..\SoundP;..\Network;..\aowFXpck;..\HSEPack;..\HSEPack\edit;..\Localize'
_U_GAME = (r'..\AoWEPACK;..\AoWTCPCK;..\AbilityP;..\AOWTools;..\ILToolsP;..\HSEPack;..\HSEPack\edit;..;'
           r'..\Gfxepack;..\Ilpack;..\Dcpack;..\SoundP;..\Network;..\aowFXpck;..\aowInt;..\Localize')
_U_TOOL = (r'..\AoWEPACK;..\HSEPack;..\HSEPack\edit;..;..\Gfxepack;..\Ilpack;..\Dcpack;..\SoundP;'
           r'..\Network;..\aowFXpck;..\aowInt;..\Localize')


def _group(name, module, binary, source, host_dir, host, unit_path, units,
           aliases, classes='from-units', links=None):
    """links is the host key of another group that compiles the same program.

    AoWEPACK parts share one matchtest. The first part builds it; the others
    only select units and classes.
    """
    return {
        'name': name,
        'module': module,
        'binary': binary,
        'source': source,
        'host_dir': host_dir,
        'host': host,
        'unit_path': unit_path,
        'units': list(units),
        'aliases': aliases,
        'classes': classes,
        'links': links,
        'link_only': False,
    }


def _part_aliases(part):
    """A marker. The slice files are resolved from SOURCE when they are listed.

    Pa/Pb/Pc name functions of the same part. Which of those files exist
    depends on the tree using_source selected, not on the tree at import.
    """
    return ('part', part)


def _resolve_part_aliases(part):
    directory = SOURCE / 'AoWEPACK' / 'aliases'
    found = []
    for suffix in ('', 'a', 'b', 'c'):
        path = directory / (part + suffix + '.json')
        if path.is_file():
            found.append(path)
    # The package-level file is not a part slice. P1 loads it so an entry
    # there is measured once; the other parts do not load it again.
    if part == 'P1':
        shared = SOURCE / 'AoWEPACK' / 'match-aliases.json'
        if shared.is_file():
            found.append(shared)
    return found


# Units of AoWEPACK outside the AoWE interface slices. P1 also measures the
# AoWE unit routines and the three units compiled with that slice.
_P1_UNITS = ['AoWE', 'Animation', 'EventLog', 'AoWReg']
_P6A = ['GlobalSpells', 'GlobalTargetSpells', 'UnitSpells', 'CombatSpells', 'PassiveAb']
_P6B = ['AGCPlugins', 'AoWHex', 'AoWRoad', 'AoWTer', 'Arena', 'BloodShrine', 'Cave',
        'Crops', 'ExploreS', 'Gems', 'Hill', 'HxBridge', 'MagicSanctuary', 'ManaCrystals',
        'Merchant', 'Mine', 'OverlayObject', 'Pad', 'PoisonC', 'PowerNode',
        'ReflectingPool', 'Sign', 'SmokeCloud', 'Spring', 'Teleport', 'Tower',
        'WizardsTower']
_P6C = ['AlgnmBox', 'AoWEPACK', 'AoWSetup', 'FlagEvents', 'HeroCtrl', 'HeroGrid',
        'ItemCtrl', 'ItemGrid', 'LeadrGrd', 'LicenseF', 'MapCtrl', 'MoveOnEvents',
        'PageTurnCtrl', 'PlayerBox', 'RaceBox', 'UnitIDlg']
_P7 = ['BehaviorAG', 'City', 'Dungeon', 'Farm', 'FileSecurity', 'GlobalEnchantmentSpells',
       'HolyG', 'IndependentAG', 'ItemExpS', 'Mountain', 'PoisonP', 'Storms',
       'SummonSpells', 'UnHolyG', 'UnitGrid', 'UnitIGrd']
_P8 = ['AirNode', 'AltDeath', 'AltFire', 'AltIce', 'AltLife', 'AltLight', 'AltPest',
       'Altar', 'AoWEReg', 'BldGuild', 'CitySpells', 'Crypt', 'DeathNode', 'EarthNode',
       'FireNode', 'LifeNode', 'MainAG', 'MonsterL', 'Pyramid', 'RandomNode', 'Ruin',
       'Shipyard', 'UnitTabC', 'WaterNode']
_X1 = ['PrdPlace']


def _aowepack(name, units, classes, links=None):
    return _group(name, 'AoWEPACK', 'AoWEPACK.dpl', 'AoWEPACK', 'AoWEPACK', 'matchtest',
                  _U_AOWEPACK, units, _part_aliases(name), classes, links)


# Coverage order: the historical fifteen groups, then the modules they left out.
GROUPS = [
    _group('Gfxepack', 'Gfxepack', 'Gfxepack.dpl', 'Gfxepack', 'Gfxepack', 'matchtest',
           '.', ['GFXE', 'GFXDiag'], ['Gfxepack/match-aliases.json']),
    _group('Dcpack', 'Dcpack', 'Dcpack.dpl', 'Dcpack', 'Dcpack', 'matchtest',
           r'..\Gfxepack', ['DisplayC'], ['Dcpack/match-aliases.json']),
    _group('Ilpack', 'Ilpack', 'Ilpack.dpl', 'Ilpack', 'Ilpack', 'matchtest',
           r'..\Gfxepack',
           ['ImageLib', 'HashTabU', 'ILSpin', 'PerfDlg', 'ILEdGrid', 'ImgSetEd',
            'SImgSEd', 'SubImgEd', 'ILEdForm'],
           ['Ilpack/match-aliases.json']),
    _group('Engine', 'Enginep', 'Enginep.dpl', '', '.', 'matchtest',
           r'Ilpack;Gfxepack', ['Engine', 'FMemStr'], ['match-aliases.json']),
    _group('Grids', 'Enginep', 'Enginep.dpl', '', 'hosts', 'ui',
           _U_ENGINE, ['ImgLComp', 'EResGrid'], ['aliases/ui.json']),
    _group('Small', 'Enginep', 'Enginep.dpl', '', 'hosts', 'misc',
           _U_ENGINE, ['zlib', 'PlugInM', 'EList', 'DebMDlg'], ['aliases/misc.json']),
    _group('aowDPlay', 'aowDPlay', 'aowDPlay.dpl', 'aowDPlay', 'aowDPlay', 'matchtest',
           '.', ['aowDPlayComp', 'DPlay', 'DPLobby'], ['aowDPlay/match-aliases.json']),
    _group('VideoP', 'VideoP', 'VideoP.dpl', 'VideoP', 'VideoP', 'matchtest',
           r'..\Gfxepack', ['Video', 'VFW'], ['VideoP/match-aliases.json']),
    _group('Network', 'Network', 'Network.dpl', 'Network', 'Network', 'matchtest',
           _U_ENGINE, ['NetworkE'], ['Network/match-aliases.json']),
    _group('SoundP', 'SoundP', 'SoundP.dpl', 'SoundP', 'SoundP', 'matchtest',
           _U_ENGINE, ['Sound', 'GalSndS', 'SFXEdDlg', 'Galaxy', 'DSound'],
           ['SoundP/match-aliases.json']),
    _group('Adcpack', 'Adcpack', 'Adcpack.dpl', 'Adcpack', 'Adcpack', 'matchtest',
           r'..\Gfxepack', ['ZoomControl', 'AdvancedDisplay'], ['Adcpack/match-aliases.json']),
    _group('aowFXpck', 'aowFXpck', 'aowFXpck.dpl', 'aowFXpck', 'aowFXpck', 'matchtest',
           '.', ['aowFX'], ['aowFXpck/match-aliases.json']),
    _group('aowInt', 'aowInt', 'aowInt.dpl', 'aowInt', 'aowInt', 'matchtest',
           r'..\Dcpack;..\Gfxepack;..\Ilpack',
           ['AoWComp', 'AOWInterfaceImgLib', 'AoWWinControl', 'AoWWinGeneric', 'AOWToolTip',
            'AOWWinManager', 'AoWBaseWin', 'AoWControl', 'AoWVScroll', 'AoWHScroll', 'AOWMenu',
            'AOWMenuBar', 'AoWMemo', 'AoWComboBox', 'AoWListBox', 'AoWPanel', 'AOWGauge',
            'AoWTabPanel', 'AoWHTMLMemo', 'AoWButton', 'AoWEdit', 'AoWImage', 'AoWFrame',
            'AoWDialogForm', 'AoWLabel', 'AoWWindow', 'aowUserDrawBox', 'AoWCheckBox',
            'AOWInterfaceEditor'],
           ['aowInt/match-aliases.json']),
    _group('HSEPack', 'HSEPack', 'HSEPack.dpl', 'HSEPack', 'HSEPack', 'matchtest',
           r'edit;..;..\Dcpack;..\Gfxepack;..\Ilpack;..\SoundP',
           ['HSEngine', 'HSMEdit', 'IsoHex', 'ILTer', 'HSLib', 'Terrain', 'HSSEdit', 'Hexagon',
            'Bridge', 'Road', 'BorderHx', 'TerCBox', 'RndHex', 'ProgDlg', 'HSEdMod', 'HSEdData'],
           ['HSEPack/match-aliases.json']),
    _group('AoWTCPCK', 'AoWTCPCK', 'AoWTCPCK.dpl', 'AoWTCPCK', 'AoWTCPCK', 'matchtest',
           r'..;..\AoWEPACK;..\HSEPack;..\HSEPack\edit;..\Dcpack;..\Gfxepack;..\Ilpack;..\SoundP;..\Network;..\aowFXpck;..\aowInt;..\Localize',
           ['AoWTC', 'AoWTCPCK', 'AoWTCReg', 'CMapCtrl', 'CenterViewLoc', 'CityWall', 'CombatFire',
            'CombatHex', 'CombatILTer', 'CombatObstacle', 'CombatRoad', 'CombatStructure',
            'CombatTE', 'CombatTerrain', 'FleeLoc', 'House', 'IsoCombatHex', 'MainStructure',
            'OverviewUnit', 'SingleCombatHex', 'Townhall', 'WorkShop'],
           'directory'),
    _aowepack('P1', _P1_UNITS, 'intf'),
    _aowepack('P2', [], 'intf', 'P1'),
    _aowepack('P3', [], 'intf', 'P1'),
    _aowepack('P4', [], 'intf', 'P1'),
    _aowepack('P5', [], 'intf', 'P1'),
    _aowepack('P6a', _P6A, 'from-units', 'P1'),
    _aowepack('P6b', _P6B, 'from-units', 'P1'),
    _aowepack('P6c', _P6C, 'from-units', 'P1'),
    _aowepack('P7', _P7, 'from-units', 'P1'),
    _aowepack('P8', _P8, 'from-units', 'P1'),
    # PrdPlace is the AoWEPACK unit none of P1-P8 names. Its alias file is empty.
    _aowepack('X1', _X1, 'from-units', 'P1'),
    _group('AOWTools', 'AOWTools', 'AOWTools.dpl', 'AOWTools', 'AOWTools', 'matchtest',
           _U_TOOL,
           ['AOWTools', 'AoWArnoLine', 'AoWBookWindow', 'AoWLenLine', 'AowUserWindow',
            'Scanner', 'StartMenu', 'TurnButton'],
           'directory'),
    _group('ILToolsP', 'ILToolsP', 'ILToolsP.dpl', 'ILToolsP', 'ILToolsP', 'matchtest',
           _U_TOOL, ['ILSeqEd', 'ILTools', 'ILToolsP', 'Str2Clip'], 'directory'),
    _group('AbilityP', 'AbilityP', 'AbilityP.dpl', 'AbilityP', 'AbilityP', 'matchtest',
           _U_TOOL,
           ['AbilPack', 'AbilityP', 'ImmAb', 'MoveAb', 'ShootAb', 'StrikeAb', 'UnitAb'],
           'directory'),
    # VideoP and aowDPlay are on the path rather than named with ..\ in matchtest.dpr: AoW
    # compiles from its original path (ORIGINAL), where ..\ is not src/delphi3.
    _group('AoW', 'AoW', 'AoW.exe', 'AoW', 'AoW', 'matchtest', _U_GAME + r';..\VideoP;..\aowDPlay', [],
           'directory', 'program'),
    _group('AoWEd', 'AoWEd', 'AoWEd.exe', 'AoWEd', 'AoWEd', 'matchtest', _U_GAME, [], 'directory', 'program'),
]

# Third-party packages. Source under src/delphi3/imports is declarations for
# the linker; coverage does not byte-match them.
LINK_ONLY = [
    {'name': 'Vcladdon', 'binary': 'Vcladdon.dpl', 'source': 'imports/Vcladdon', 'link_only': True},
    {'name': 'Localize', 'binary': 'Localize.dpl', 'source': 'imports/Localize', 'link_only': True},
    {'name': 'ims', 'binary': 'ims.dpl', 'source': 'imports/ims', 'link_only': True},
]

_BY_NAME = {group['name']: group for group in GROUPS}


def group(name):
    try:
        return _BY_NAME[name]
    except KeyError:
        known = ', '.join(_BY_NAME)
        raise KeyError('unknown coverage group %s; known groups: %s' % (name, known))


def host_key(group):
    """Groups that compile the same host program share one build."""
    owner = _BY_NAME[group['links']] if group['links'] else group
    return owner['host_dir'] + '/' + owner['host']


@lru_cache(maxsize=None)
def signature_name(name):
    """Drop a trailing @HHHHHHHH export hash.

    Unit.Class.Method@HASH becomes Unit.Class.Method. PKG.@GetPackageInfoTable@HASH
    keeps the export name. Splitting on the first @ used to turn that into "PKG.".
    """
    return re.sub(r'@[0-9A-Fa-f]{8}$', '', name)


def signatures(binary):
    path = ROOT / 'data' / 'signatures' / (binary + '.json')
    with path.open(encoding='utf-8') as handle:
        rows = json.load(handle)
    names = []
    for row in rows:
        names.append(signature_name(row['name']))
    return names


def _classes_of_units(binary, units):
    units = set(units)
    found = set()
    for name in signatures(binary):
        parts = name.split('.')
        if len(parts) == 3 and parts[0] in units:
            found.add(parts[1])
    return found


def _declared_intf_classes(part):
    found = set()
    directory = SOURCE / 'AoWEPACK' / 'inc'
    for path in sorted(directory.glob('intf_%s_*.inc' % part)):
        for line in path.read_text(encoding='latin1').splitlines():
            match = re.match(r'\s*(\w+)\s*=\s*class\b', line)
            if match and not line.rstrip().endswith('class;'):
                found.add(match.group(1))
    # Cracker views live in the implementation includes and are named for the
    # part (THeroCastingViewP4). They have no signature of their own.
    for path in sorted(directory.glob('*.pas')):
        for line in path.read_text(encoding='latin1').splitlines():
            match = re.match(r'\s*(T\w+%s)\s*=\s*class\b' % part, line)
            if match and not line.rstrip().endswith('class;'):
                found.add(match.group(1))
    return found


def _classes_with_methods(binary, class_names):
    """Class names that own at least one signature, so an empty view is not passed."""
    class_names = set(class_names)
    found = set()
    for name in signatures(binary):
        parts = name.split('.')
        if len(parts) == 3 and parts[1] in class_names:
            found.add(parts[1])
        elif len(parts) == 2 and parts[0] in class_names:
            found.add(parts[0])
    return found


def _program_selection(binary):
    """Units and classes of an executable.

    Package signatures are Unit.Class.Method. Executable signatures are
    Class.Method, and a unit routine is Unit.Name. A class name passed as a
    unit does not double-count: the map symbol is Class.Method, not the bare
    method, so the unit scan does not resolve it.
    """
    units, classes = set(), set()
    for name in signatures(binary):
        parts = name.split('.')
        if len(parts) >= 2:
            units.add(parts[0])
        if len(parts) == 3:
            classes.add(parts[1])
        elif len(parts) == 2 and parts[0].startswith('T'):
            classes.add(parts[0])
    return sorted(units), sorted(classes)


def units_of(name):
    item = group(name)
    if item['classes'] == 'program':
        units, _ = _program_selection(item['binary'])
        return units
    return list(item['units'])


def classes_of(name):
    item = group(name)
    if item['classes'] == 'program':
        _, classes = _program_selection(item['binary'])
        return classes
    if item['classes'] == 'intf':
        # AoWE is one unit. Its classes are split across P1-P5 by the interface
        # slices; --units AoWE still picks up AoWE's unit routines for P1 only.
        declared = _declared_intf_classes(item['name'])
        found = _classes_with_methods(item['binary'], declared)
        # Part-named views have no signature; pass them so a map symbol is reported
        # rather than silently dropped. An empty interface class is not a view.
        found |= {name for name in declared if name.endswith(item['name'])}
        found |= _classes_of_units(item['binary'], [unit for unit in item['units'] if unit != 'AoWE'])
        return sorted(found)
    return sorted(_classes_of_units(item['binary'], item['units']))


def _list_alias_paths(name):
    item = group(name)
    if item['aliases'] == 'directory':
        paths = sorted((SOURCE / item['source'] / 'aliases').glob('*.json'))
        shared = SOURCE / item['source'] / 'match-aliases.json'
        if shared.is_file():
            paths.append(shared)
        return paths
    spec = item['aliases']
    if isinstance(spec, tuple) and spec and spec[0] == 'part':
        return _resolve_part_aliases(spec[1])
    paths = []
    for relative in item['aliases']:
        path = SOURCE / relative
        if not path.is_file():
            raise FileNotFoundError(path)
        paths.append(path)
    return paths


def alias_paths(name):
    """Alias files for one group, in load order.

    A later file must not replace an earlier file's key. Two files that name
    the same original used to do that silently, and the surviving value was
    whichever file sorted last.
    """
    paths = _list_alias_paths(name)
    seen = {}
    for path in paths:
        data = json.loads(path.read_text(encoding='utf-8'))
        if not isinstance(data, dict):
            raise ValueError('alias file %s is not an object' % path)
        for key in data:
            if key in seen:
                raise ValueError('alias key %s in %s overrides %s' % (key, path, seen[key]))
            seen[key] = path
    return paths


def module_alias_paths(binary):
    """Every alias file a coverage group of one binary loads, once each."""
    found, seen = [], set()
    for item in GROUPS:
        if item['binary'].casefold() != binary.casefold():
            continue
        for path in _list_alias_paths(item['name']):
            key = str(path.resolve()).casefold()
            if key not in seen:
                seen.add(key)
                found.append(path)
    return found


def match_argv(name, exe, map_path):
    """Arguments for match.py, addrcheck.py, casecheck.py and callcheck.py."""
    item = group(name)
    argv = ['--quiet']
    units = units_of(name)
    if units:
        argv += ['--units', ','.join(units)]
    for path in alias_paths(name):
        argv += ['--alias', str(path)]
    argv += [str(exe), str(map_path), str(GAME / item['binary']),
             str(ROOT / 'data' / 'signatures' / (item['binary'] + '.json'))]
    argv += classes_of(name)
    return argv


def expand_group(argv):
    """Replace `--group NAME exe map` with that group's match arguments.

    Checkers call this before their own option parsing. Without `--group` the
    argument list is unchanged. Options other than the group itself, such as
    `--show Method`, stay in front of the positional arguments.
    """
    argv = list(argv)
    if '--group' not in argv:
        return argv
    index = argv.index('--group')
    if index + 3 >= len(argv):
        raise SystemExit('--group NAME expects compiled.exe compiled.map')
    name, exe, map_path = argv[index + 1], argv[index + 2], argv[index + 3]
    if exe.startswith('--') or map_path.startswith('--'):
        raise SystemExit('--group NAME expects compiled.exe compiled.map')
    extra = argv[:index] + argv[index + 4:]
    return extra + match_argv(name, exe, map_path)


def copy_units(item):
    """Units in which a second copy of this group's bare alias is the same routine.

    An interface slice names no units of its own and still owns AoWE. A linked
    unit of another module is not in the set.
    """
    if item['classes'] == 'program':
        directory = SOURCE / item['source']
        names = {entry.stem.casefold() for entry in directory.glob('*.pas')}
    else:
        names = {unit.casefold() for unit in item['units']}
    if item['classes'] == 'intf':
        names.add('aowe')
    return names


def group_for_alias_paths(binary, paths):
    """The group of `binary` whose alias files are exactly `paths`, or None."""
    wanted = {str(Path(path).resolve()).casefold() for path in paths}
    for item in GROUPS:
        if item['binary'].casefold() != binary.casefold():
            continue
        try:
            have = {str(path.resolve()).casefold() for path in _list_alias_paths(item['name'])}
        except FileNotFoundError:
            continue
        if have == wanted:
            return item['name']
    return None


@lru_cache(maxsize=None)
def _alias_file_groups(binary):
    found = {}
    names = []
    for item in GROUPS:
        if item['binary'].casefold() != binary.casefold():
            continue
        names.append(item['name'])
        try:
            candidates = _list_alias_paths(item['name'])
        except FileNotFoundError:
            continue
        for candidate in candidates:
            found.setdefault(str(candidate.resolve()).casefold(), item['name'])
    return found, tuple(names)


def group_of_alias_file(binary, path):
    """Which group of `binary` loads this alias file.

    A path that is not one of the group's files still counts when its stem is
    that group's name, so a fixture can name the group without the real tree.
    """
    found, names = _alias_file_groups(binary)
    target = str(Path(path).resolve()).casefold()
    if target in found:
        return found[target]
    stem = Path(path).stem
    if stem in names:
        return stem
    return None


def counting_group(binary, claimants, unit):
    """The one group that measures a routine several groups alias.

    A group whose units own `unit` wins. An interface slice owns AoWE. When
    none of them does, or more than one does, the earliest group in coverage
    order measures it.
    """
    claimants = set(claimants)
    order = [item['name'] for item in GROUPS if item['binary'].casefold() == binary.casefold()]
    owners = []
    if unit:
        folded = unit.casefold()
        for name in order:
            if name in claimants and folded in copy_units(group(name)):
                owners.append(name)
    pool = owners or [name for name in order if name in claimants]
    for name in order:
        if name in pool:
            return name
    return next(iter(claimants))


def _signature_table(binary):
    path = ROOT / 'data' / 'signatures' / (binary + '.json')
    with path.open(encoding='utf-8') as handle:
        rows = json.load(handle)
    table = {}
    for row in rows:
        table[signature_name(row['name'])] = (int(row['addr'], 16), row['size'])
    return table


def _alias_key_address(table, key):
    if key in table:
        return table[key][0]
    if re.fullmatch(r'[0-9a-fA-F]{8}:\d+', key):
        return int(key.split(':')[0], 16)
    return None


def _group_anchors(item, table):
    """Named original addresses this group already measures."""
    units = {unit.casefold() for unit in item['units']}
    if item['classes'] == 'intf':
        units.add('aowe')
    classes = {name.casefold() for name in classes_of(item['name'])}
    anchors = []
    for name, (addr, _size) in table.items():
        parts = name.split('.')
        if len(parts) == 3 and parts[1].casefold() in classes and parts[0].casefold() in units:
            anchors.append(addr)
        elif len(parts) == 2 and (parts[0].casefold() in units or parts[0].casefold() in classes):
            anchors.append(addr)
    return anchors


def _nearest_group(addr, anchors, order):
    best = None
    best_dist = None
    for name in order:
        points = anchors.get(name) or ()
        if not points:
            continue
        dist = min(abs(addr - point) for point in points)
        # Equal distance stays with the earlier group.
        if best_dist is None or dist < best_dist:
            best = name
            best_dist = dist
    return best if best is not None else order[0]


@lru_cache(maxsize=None)
def orphan_owners(binary):
    """Unaliased dot-less originals of a shared binary, each in exactly one group.

    A FUN_ whose address an alias key already names is not assigned: that alias
    is the measurement. A binary with one group keeps these names through
    whole_module, so this returns nothing for it. The nearest named address of
    a group's units decides; a tie goes to the earlier group.
    """
    groups = [item for item in GROUPS if item['binary'].casefold() == binary.casefold()]
    if len(groups) <= 1:
        return {}
    table = _signature_table(binary)
    alias_keys = set()
    claimed = set()
    for item in groups:
        for path in _list_alias_paths(item['name']):
            data = json.loads(Path(path).read_text(encoding='utf-8'))
            for key in data:
                alias_keys.add(key)
                address = _alias_key_address(table, key)
                if address is not None and (key in table or re.fullmatch(r'[0-9a-fA-F]{8}:\d+', key)):
                    claimed.add(address)
    order = [item['name'] for item in groups]
    anchors = {item['name']: _group_anchors(item, table) for item in groups}
    owners = {}
    for name, (addr, _size) in table.items():
        if '.' in name or name in alias_keys or addr in claimed:
            continue
        owners[name] = _nearest_group(addr, anchors, order)
    return owners


@contextmanager
def using_source(root):
    """Read alias files and interface slices from `root` until the block ends."""
    global SOURCE
    previous = SOURCE
    SOURCE = Path(root)
    _clear_source_caches()
    try:
        yield SOURCE
    finally:
        SOURCE = previous
        _clear_source_caches()


def _clear_source_caches():
    orphan_owners.cache_clear()
    _alias_file_groups.cache_clear()
    import ownership
    ownership.clear_caches()


def covered_units():
    """Pascal units named by a coverage group, lower-cased."""
    found = set()
    for item in GROUPS:
        for unit in units_of(item['name']):
            found.add(unit.lower())
    return found


def host_dir(item, source_root):
    return source_root / item['host_dir'] if item['host_dir'] != '.' else source_root


def hosts():
    seen = []
    seen_keys = set()
    for item in GROUPS:
        key = host_key(item)
        if key in seen_keys:
            continue
        seen_keys.add(key)
        owner = _BY_NAME[item['links']] if item['links'] else item
        seen.append(owner)
    return seen


if __name__ == '__main__':
    print('packages', len(PACKAGES), 'imports', len(IMPORTS), 'programs', len(PROGRAMS))
    print('groups', len(GROUPS), 'hosts', len(hosts()))
    for item in GROUPS:
        print('%-10s classes %4d  units %3d  aliases %2d' % (
            item['name'], len(classes_of(item['name'])), len(units_of(item['name'])),
            len(alias_paths(item['name']))))
