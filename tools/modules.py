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
    """The part's alias file, plus Pa/Pb/Pc when those slices exist.

    The slice files name functions of the same part (nested routines and
    functions Ghidra did not create). Loading them is what the part totals
    were measured with.
    """
    directory = SOURCE / 'AoWEPACK' / 'aliases'
    found = []
    for suffix in ('', 'a', 'b', 'c'):
        path = directory / (part + suffix + '.json')
        if path.is_file():
            found.append('AoWEPACK/aliases/' + path.name)
    # The package-level file is not a part slice. P1 loads it so an entry
    # there is measured once; the other parts do not load it again.
    if part == 'P1':
        shared = SOURCE / 'AoWEPACK' / 'match-aliases.json'
        if shared.is_file():
            found.append('AoWEPACK/match-aliases.json')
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
