"""Compute Delphi 3.02 package export fingerprints from resolved declarations."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import sys

from exporthash import predict
from exporthash.search import solve


def read_names(path):
    import peraw
    hashes = {}
    plain = []
    for symbol in peraw.file_exports(path):
        if symbol.name is None:
            raise ValueError(f'{path} has an unnamed export')
        match = re.fullmatch(r'(.+)@([0-9a-fA-F]{8})', symbol.name)
        if not match:
            plain.append(symbol.name)
        elif match[1] in hashes:
            raise ValueError('multiple exports for ' + match[1])
        else:
            hashes[match[1]] = int(match[2], 16)
    return hashes, sorted(plain)


def validate(folder, originals):
    from buildgame import PACKAGES
    by_kind = defaultdict(Counter)
    packages = {}
    for name in PACKAGES:
        filename = name + '.dpl'
        graph = json.loads((folder / (name + '.json')).read_text())
        expected = predict(graph)
        built, plain = read_names(folder / filename)
        shipped, other = read_names(originals / filename)
        count = Counter()
        errors = []
        for key in sorted(built.keys() | shipped.keys()):
            label, value = expected.get(key, ('unmodelled', None))
            stats = by_kind[label]
            if key not in built:
                field = 'original only'
            elif value != built[key]:
                field = 'model error'
                errors.append(key)
            elif key not in shipped:
                field = 'build only'
            elif value != shipped[key]:
                field = 'source differs'
            else:
                field = 'exact'
            stats[field] += 1
            count[field] += 1
        packages[name] = dict(counts=count, errors=errors, undecorated=plain,
                              original_undecorated=other)
    return dict(packages=packages, by_kind=by_kind)


def main():
    if sys.argv[1:2] == ['fit']:
        from exporthash.fit import main as fit
        return fit(sys.argv[2:])
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('capture').add_argument('directory', type=Path)
    commands.add_parser('fit', help='fit the hashes of declarations that are not recovered (README.md)')
    show = commands.add_parser('hash')
    show.add_argument('graph', type=Path)
    show.add_argument('name', nargs='?')
    check = commands.add_parser('validate')
    check.add_argument('directory', type=Path)
    search = commands.add_parser('solve')
    search.add_argument('graph', type=Path)
    for cmd in (check, search):
        cmd.add_argument('--originals', type=Path)
    args = parser.parse_args()
    if args.command == 'capture':
        from exporthash.frontend import packages
        packages(args.directory)
        return
    if args.command == 'hash':
        data = json.loads(args.graph.read_text())
        values = predict(data)
        if args.name and args.name not in values:
            parser.error('unknown symbol ' + args.name)
        for key, (label, value) in values.items():
            if not args.name or args.name == key:
                print(f'{key}@{value:08X} {label}')
        return
    from buildgame import GAME
    originals = args.originals or GAME
    if args.command == 'validate':
        result = validate(args.directory, originals)
        print(json.dumps(result, indent=2))
        if any(p['errors'] for p in result['packages'].values()):
            raise SystemExit(1)
    else:
        data = json.loads(args.graph.read_text())
        path = args.graph.with_suffix('.dpl')
        built, _ = read_names(path)
        shipped, _ = read_names(originals / path.name)
        values = predict(data)
        if any(k not in values or values[k][1] != v for k, v in built.items()):
            parser.error('the model does not reproduce the build')
        result = solve(data, built, shipped)
        if {'DPlay', 'DPLobby'} <= data.keys():
            from exporthash.directplay import directplay
            directplay(data, result, built, shipped)
        print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
