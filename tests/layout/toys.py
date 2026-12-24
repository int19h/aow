"""Regenerate the unit-order corpus with dcc32 and compare it with the stored one.

Each case is a set of toy units and a root list. A toy unit has one
procedure and an initialization section that calls it. A program case
records the CODE unit order of its map (layout) and its unit-table order
(table); a package case records the layout and the PACKAGEINFO unit list
(pi). The stored files are corpus.json (260 programs), corpus_named.json
(24 programs written by hand), corpus_pkg.json (70 packages),
corpus_s01.json (270 random programs about the order in which suspended
segments resume), corpus_pkg_named.json (54 packages written by hand about
the PACKAGEINFO order) and corpus_imported.json (packages that require a
second toy package Q besides vcl30, about the rows of imported units) and
corpus_loaded.json (random programs against vcl30, linked with every unit in
the compiler's memory: doc/unit-order.md).

An imported case first builds package Q from qspec and qroots in the
subdirectory q, then package TP against Q.dcp. It records the whole unit
table (table: own units by name, imported units as `imported:Unit`, rows
with no name as null), the CODE order of all units including the thunk
blocks of imported units (layout) and the PACKAGEINFO list (pi). A case
with an empty qspec requires vcl30 only. A loaded case builds the program,
then links it with `dcc32 -M T.dpr T.dpr`, which must not compile a unit
again; it records the same three orders.

    python tests/layout/toys.py WORKDIR [--dcc32 PATH] [--only NAME]

WORKDIR receives one directory per case and the report regenerate.json.
The built toys are only read, never run.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / 'tools'))
sys.dont_write_bytecode = True
import buildgame  # noqa: E402
import config  # noqa: E402
import unitsim  # noqa: E402

CORPORA = ('corpus', 'corpus_named', 'corpus_pkg', 'corpus_s01', 'corpus_pkg_named', 'corpus_imported', 'corpus_loaded')

DCC32 = str(config.DCC32)


def write_units(directory, spec):
    for unit, (intf, impl) in spec.items():
        (directory / (unit + '.pas')).write_text(
            'unit %s;\ninterface\n%s\nprocedure P%s;\nimplementation\n%s\nprocedure P%s; begin end;\n'
            'initialization\n  P%s;\nend.\n' % (unit, 'uses %s;' % ', '.join(intf) if intf else '', unit,
                                                 'uses %s;' % ', '.join(impl) if impl else '', unit, unit))


def code_units(map_path, spec):
    text = map_path.read_text(encoding='latin1')
    return [m[1] for m in re.finditer(r'C=CODE\s+S=\S+\s+G=\S+\s+M=(\S+)', text) if m[1] in spec]


def program_case(directory, spec, roots, dcc32):
    write_units(directory, spec)
    (directory / 'T.dpr').write_text('program T;\nuses %s;\nbegin\nend.\n' % ', '.join(roots))
    run = subprocess.run([dcc32, '-GD', '-B', '-Q', 'T.dpr'], cwd=directory, capture_output=True, text=True)
    if not (directory / 'T.exe').exists():
        return {'error': run.stdout.strip().splitlines()[-1:]}
    table = [r['init_symbol'] for r in buildgame.initialization_table((directory / 'T.exe').resolve())]
    return {'layout': code_units(directory / 'T.map', spec), 'table': [s for s in table if s in spec]}


def package_case(directory, spec, roots, dcc32):
    write_units(directory, spec)
    (directory / 'TP.dpk').write_text('package TP;\n{$IMAGEBASE $00400000}\nrequires vcl30;\ncontains %s;\nend.\n'
                                      % ', '.join(roots))
    run = subprocess.run([dcc32, '-GD', '-B', '-Q', 'TP.dpk'], cwd=directory, capture_output=True, text=True)
    if not (directory / 'TP.dpl').exists():
        return {'error': run.stdout.strip().splitlines()[-1:]}
    units = [n for n, flags in buildgame.package_info((directory / 'TP.dpl').resolve())[2]]
    return {'layout': code_units(directory / 'TP.map', spec), 'pi': units}


def all_code_units(map_path):
    text = map_path.read_text(encoding='latin1')
    return [m[1] for m in re.finditer(r'C=CODE\s+S=\S+\s+G=\S+\s+M=(\S+)', text)]


def imported_case(directory, qspec, qroots, spec, roots, dcc32):
    requires = 'vcl30'
    if qspec:
        q = directory / 'q'
        q.mkdir()
        write_units(q, qspec)
        (q / 'Q.dpk').write_text('package Q;\n{$IMAGEBASE $00400000}\nrequires vcl30;\ncontains %s;\nend.\n'
                                 % ', '.join(qroots))
        run = subprocess.run([dcc32, '-GD', '-B', '-Q', 'Q.dpk'], cwd=q, capture_output=True, text=True)
        if not (q / 'Q.dpl').exists():
            return {'error': run.stdout.strip().splitlines()[-1:]}
        requires = 'vcl30, Q'
    write_units(directory, spec)
    (directory / 'TP.dpk').write_text('package TP;\n{$IMAGEBASE $00400000}\nrequires %s;\ncontains %s;\nend.\n'
                                      % (requires, ', '.join(roots)))
    run = subprocess.run([dcc32, '-GD', '-B', '-Q'] + (['-Uq'] if qspec else []) + ['TP.dpk'],
                         cwd=directory, capture_output=True, text=True)
    if not (directory / 'TP.dpl').exists():
        return {'error': run.stdout.strip().splitlines()[-1:]}
    image = (directory / 'TP.dpl').resolve()
    return {'table': unitsim.table_names(buildgame.initialization_table(image)),
            'layout': all_code_units(directory / 'TP.map'),
            'pi': [n for n, flags in buildgame.package_info(image)[2]]}


def loaded_case(directory, spec, roots, dcc32):
    write_units(directory, spec)
    (directory / 'T.dpr').write_text('program T;\nuses %s;\nbegin\nend.\n' % ', '.join(roots))
    past = time.time() - 86400          # a make compiles a unit again when its source is not older than its DCU
    for path in directory.iterdir():
        os.utime(path, (past, past))

    def compiler(*arguments):
        run = subprocess.run([dcc32, '-GD', '-Q', '-LUvcl30', *arguments], cwd=directory, capture_output=True, text=True)
        return run.stdout, {p.name: p.stat().st_mtime_ns for p in directory.glob('*.dcu')}
    output, units = compiler('-B', 'T.dpr')
    if not (directory / 'T.exe').exists():
        return {'error': output.strip().splitlines()[-1:]}
    output, after = compiler('-M', 'T.dpr', 'T.dpr')
    if after != units:
        return {'error': ['the link compiled units again']}
    image = (directory / 'T.exe').resolve()
    return {'table': unitsim.table_names(buildgame.initialization_table(image)),
            'layout': all_code_units(directory / 'T.map'),
            'pi': [n for n, flags in buildgame.package_info(image)[2]]}


def regenerate(name, index, case, directory, dcc32):
    spec = {u: (v[0], v[1]) for u, v in case['spec'].items()}
    if name == 'corpus_imported':
        qspec = {u: (v[0], v[1]) for u, v in case['qspec'].items()}
        return imported_case(directory, qspec, case['qroots'], spec, case['roots'], dcc32), ('table', 'layout', 'pi')
    if name in ('corpus_pkg', 'corpus_pkg_named'):
        return package_case(directory, spec, case['roots'], dcc32), ('layout', 'pi')
    if name == 'corpus_loaded':
        return loaded_case(directory, spec, case['roots'], dcc32), ('table', 'layout', 'pi')
    return program_case(directory, spec, case['roots'], dcc32), ('layout', 'table')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('workdir', type=Path)
    parser.add_argument('--dcc32', default=DCC32)
    parser.add_argument('--only', choices=CORPORA)
    args = parser.parse_args(argv)
    report, failures = {}, 0
    for name in CORPORA:
        if args.only and name != args.only:
            continue
        cases = json.loads((HERE / (name + '.json')).read_text())
        rows = []
        for index, case in enumerate(cases):
            directory = args.workdir / name / str(index)
            directory.mkdir(parents=True, exist_ok=False)
            run, keys = regenerate(name, index, case, directory, args.dcc32)
            differs = [k for k in keys if run.get(k) != case[k]]
            rows.append({'index': index, 'differs': differs, 'run': run})
            failures += bool(differs)
        report[name] = {'cases': len(cases), 'equal': sum(not r['differs'] for r in rows), 'rows': rows}
        print('%s: %d of %d cases reproduced' % (name, report[name]['equal'], len(cases)), flush=True)
    (args.workdir / 'regenerate.json').write_text(json.dumps(report, indent=1))
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main())
