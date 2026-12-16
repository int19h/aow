"""Build every coverage group and run match, addrcheck, casecheck and callcheck.

The groups come from tools/modules.py. One host program is compiled once when
several groups share it (the AoWEPACK parts). Usage, from the repository root:

    python tools/checkall.py --out D:/Build/tmp/gk_cov/before
    python tools/checkall.py --out DIR Gfxepack P1

--source head compiles git archive HEAD (the committed tree). --source worktree
compiles the src/delphi3 tree as it is. Checkers read aliases and interface
slices from that same tree (AOW_COVERAGE_SOURCE), not from a later edit.
Build products stay under --out. A host in a directory that has an original path
(modules.ORIGINAL) compiles from that path, see tools/original_paths.py.
A checker that finds differences still leaves its log; a failed build stops
the run. The summary is out/summary.json.
"""
import argparse
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

import modules
import original_paths

ROOT = modules.ROOT
CHECKS = ('match', 'addr', 'case', 'call')


def revision():
    return subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT).decode().strip()


def extract_source(out, kind):
    destination = out / 'src'
    if destination.exists():
        shutil.rmtree(destination)
    destination.mkdir(parents=True)
    if kind == 'head':
        payload = subprocess.check_output(['git', 'archive', 'HEAD', 'src/delphi3'], cwd=ROOT)
        with tarfile.open(fileobj=io.BytesIO(payload)) as archive:
            archive.extractall(destination, filter='data')
    else:
        shutil.copytree(modules.SOURCE, destination / 'src' / 'delphi3',
                        ignore=shutil.ignore_patterns('*.dcu', '*.exe', '*.dpl', '*.dcp',
                                                      '*.map', '*.drc'))
    return destination / 'src' / 'delphi3'


def compile_host(item, source_root, out):
    directory = modules.host_dir(item, source_root)
    dest = out / 'hosts' / item['name']
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    log_dir = out / 'logs'
    log_dir.mkdir(parents=True, exist_ok=True)
    print('BUILD ' + item['name'], flush=True)
    with original_paths.staged(source_root, directory) as (cwd, translate):
        units = ';'.join(translate(directory / part, part) for part in item['unit_path'].split(';'))
        command = [str(modules.DELPHI / 'BIN' / 'DCC32.EXE'), '-GD', '-B', '-Q',
                   '-U' + units, '-O' + translate(source_root, str(source_root)),
                   '-E' + str(dest), '-N' + str(dest), item['host'] + '.dpr']
        proc = subprocess.run([str(part) for part in command], cwd=cwd,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    output = proc.stdout.decode('cp1252', errors='replace').replace('\r\r\n', '\n')
    (log_dir / (item['name'] + '-build.log')).write_text(output, encoding='utf-8')
    for drc in directory.rglob('*.drc'):
        drc.unlink()
    errors = [line for line in output.splitlines()
              if re.search(r'\b(?:Error|Fatal)\b', line, re.I)]
    exe = dest / (item['host'] + '.exe')
    map_path = dest / (item['host'] + '.map')
    if proc.returncode or errors or not exe.is_file() or not map_path.is_file():
        detail = errors[0] if errors else 'no %s.exe' % item['host']
        raise RuntimeError('build %s failed: %s (see %s)' % (item['name'], detail, log_dir))
    return exe, map_path


def run_check(script, args, log_path, source_root):
    env = os.environ.copy()
    env['AOW_COVERAGE_SOURCE'] = str(source_root)
    proc = subprocess.run([sys.executable, str(ROOT / 'tools' / script)] + args,
                          cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    text = proc.stdout.decode('utf-8', errors='replace')
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.write_text(text, encoding='utf-8')
    return proc.returncode, text


def last_line(text, pattern):
    found = None
    for line in text.splitlines():
        if re.search(pattern, line):
            found = line.strip()
    return found


def check_group(item, exe, map_path, out, checks, source_root):
    log_dir = out / 'logs' / item['name']
    log_dir.mkdir(parents=True, exist_ok=True)
    group_args = ['--group', item['name'], str(exe), str(map_path)]
    result = {'name': item['name'], 'module': item['module'], 'binary': item['binary']}
    if 'match' in checks:
        code, text = run_check('match.py', group_args, log_dir / 'match.txt', source_root)
        line = last_line(text, r'\d+ of \d+ functions match')
        if line is None:
            raise RuntimeError('match produced no total for ' + item['name'])
        matched, total, matched_bytes, total_bytes = re.search(
            r'(\d+) of (\d+) functions match, (\d+) of (\d+) bytes', line).groups()
        result['match'] = {'line': line, 'matched': int(matched), 'total': int(total),
                           'matched_bytes': int(matched_bytes), 'total_bytes': int(total_bytes),
                           'log': str(log_dir / 'match.txt')}
        print('%-10s %s' % (item['name'], line), flush=True)
    if 'addr' in checks:
        code, text = run_check('addrcheck.py', group_args, log_dir / 'addrcheck.txt', source_root)
        line = last_line(text, r'\d+ findings in \d+ functions')
        if line is None:
            raise RuntimeError('addrcheck produced no total for ' + item['name'])
        result['addr'] = {'line': line, 'exit': code, 'log': str(log_dir / 'addrcheck.txt')}
        print('%-10s addr %s' % (item['name'], line), flush=True)
    if 'case' in checks:
        json_path = log_dir / 'casecheck.json'
        code, text = run_check('casecheck.py', ['--json', str(json_path)] + group_args,
                               log_dir / 'casecheck.txt', source_root)
        line = last_line(text, r'\d+ findings;')
        if line is None:
            raise RuntimeError('casecheck produced no total for ' + item['name'])
        result['case'] = {'line': line, 'exit': code, 'log': str(log_dir / 'casecheck.txt'),
                          'json': str(json_path)}
        print('%-10s case %s' % (item['name'], line), flush=True)
    if 'call' in checks:
        json_path = log_dir / 'callcheck.json'
        code, text = run_check('callcheck.py', ['--json', str(json_path)] + group_args,
                               log_dir / 'callcheck.txt', source_root)
        line = last_line(text, r'^Call audit:')
        if line is None:
            raise RuntimeError('callcheck produced no total for ' + item['name'])
        result['call'] = {'line': line, 'exit': code, 'log': str(log_dir / 'callcheck.txt'),
                          'json': str(json_path)}
        print('%-10s %s' % (item['name'], line), flush=True)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--source', choices=('head', 'worktree'), default='head')
    parser.add_argument('--checks', default=','.join(CHECKS))
    parser.add_argument('groups', nargs='*')
    args = parser.parse_args(argv)
    checks = args.checks.split(',')
    unknown = [name for name in checks if name not in CHECKS]
    if unknown:
        raise SystemExit('unknown check: ' + ', '.join(unknown))
    selected = [modules.group(name) for name in args.groups] if args.groups else list(modules.GROUPS)
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    source_root = extract_source(out, args.source)
    summary = {'revision': revision(), 'source': args.source, 'checks': checks, 'groups': []}
    summary_path = out / 'summary.json'
    built = {}
    try:
        for item in selected:
            key = modules.host_key(item)
            if key not in built:
                owner = modules.group(item['links']) if item['links'] else item
                built[key] = compile_host(owner, source_root, out)
            summary['groups'].append(check_group(item, built[key][0], built[key][1], out, checks, source_root))
            summary_path.write_text(json.dumps(summary, indent=2), encoding='utf-8')
    except Exception as error:
        summary['error'] = str(error)
        summary_path.write_text(json.dumps(summary, indent=2), encoding='utf-8')
        print('ERROR ' + str(error), flush=True)
        return 1
    print('summary ' + str(summary_path), flush=True)
    return 0


if __name__ == '__main__':
    sys.exit(main())
