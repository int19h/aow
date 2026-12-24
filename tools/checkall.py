"""Check every routine of a game build with match, addrcheck, casecheck and callcheck.

    python tools/checkall.py --runtime BUILD --out OUT_DIR [group ...]

BUILD is a build directory of tools/buildgame.py. Every group of
tools/modules.py whose module is in the build is checked against that module's
file and map, with the build's own source snapshot (BUILD/src) for the alias
files and interface slices, and match lists every compared row. The build's
manifest must be complete and every product must match it. Nothing is compiled.

OUT_DIR must be new, empty or an earlier --out of this tool (owned.py). A
checker that finds differences still leaves its log. The summary is
OUT_DIR/summary.json.

storecheck.py status answers whether the files are equal. This tool says which
routine is not, and whether a routine of another build still means the same.
"""
import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import config
import modules
import original_paths
import owned

ROOT = modules.ROOT
CHECKS = ('match', 'addr', 'case', 'call')
TOOL = 'checkall.py'


def revision():
    return subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT).decode().strip()


def claim_output(out):
    """Make out this tool's directory, or raise before anything is written."""
    return owned.claim(out, TOOL, original_paths.protected())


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
    """match lists every compared row, not only the differences: the group is expanded from the same source
    snapshot, without --quiet."""
    log_dir = out / 'logs' / item['name']
    log_dir.mkdir(parents=True, exist_ok=True)
    group_args = ['--group', item['name'], str(exe), str(map_path)]
    result = {'name': item['name'], 'module': item['module'], 'binary': item['binary']}
    if 'match' in checks:
        with modules.using_source(source_root):
            match_args = [a for a in modules.match_argv(item['name'], exe, map_path) if a != '--quiet']
        code, text = run_check('match.py', match_args, log_dir / 'match.txt', source_root)
        line = last_line(text, r'\d+ of \d+ functions match')
        if code or line is None:
            raise RuntimeError('match failed for ' + item['name'])
        matched, total, matched_bytes, total_bytes = re.search(
            r'(\d+) of (\d+) functions match, (\d+) of (\d+) bytes', line).groups()
        result['match'] = {'line': line, 'matched': int(matched), 'total': int(total),
                           'matched_bytes': int(matched_bytes), 'total_bytes': int(total_bytes),
                           'log': str(log_dir / 'match.txt')}
        patched_line = last_line(text, r'^post-link patched \(excluded from MATCH\):')
        if patched_line is not None:
            pa, pt, pab, ptb = re.search(
                r'(\d+) of (\d+) agree, (\d+) of (\d+) bytes', patched_line).groups()
            result['match']['post_link_patched'] = {
                'line': patched_line, 'agreed': int(pa), 'total': int(pt),
                'agreed_bytes': int(pab), 'total_bytes': int(ptb)}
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
    import buildgame
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--runtime', type=Path, required=True, metavar='BUILD', help='the build to check')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--checks', default=','.join(CHECKS))
    parser.add_argument('groups', nargs='*')
    args = parser.parse_args(argv)
    checks = args.checks.split(',')
    unknown = [name for name in checks if name not in CHECKS]
    if unknown:
        raise SystemExit('unknown check: ' + ', '.join(unknown))
    build, out = args.runtime.resolve(), args.out.resolve()
    selected = [modules.group(name) for name in args.groups] if args.groups else list(modules.GROUPS)
    try:
        claim_output(out)
    except RuntimeError as error:
        print('ERROR ' + str(error), file=sys.stderr, flush=True)
        return 2
    summary = {'revision': revision(), 'runtime': str(build), 'checks': checks, 'groups': []}
    summary_path = out / 'summary.json'
    manifest = json.loads((build / 'build.json').read_text(encoding='utf-8')) if (build / 'build.json').is_file() \
        else None
    problems = buildgame.validate_manifest(build) if manifest else ['no manifest']
    source_root = build / 'src'
    if not source_root.is_dir():
        problems.append('no source snapshot')
    summary['snapshot'] = ((manifest or {}).get('snapshot') or {}).get('sha256')
    if problems:
        summary['error'] = 'runtime build invalid: ' + '; '.join(problems)
        summary_path.write_text(json.dumps(summary, indent=2), encoding='utf-8')
        print('ERROR ' + summary['error'], flush=True)
        return 1
    built = set(manifest['build'])
    try:
        config.require_game()
        for item in selected:
            if item['module'] not in built:
                summary['groups'].append({'name': item['name'], 'module': item['module'], 'binary': item['binary'],
                                          'skipped': 'module not in the build'})
                continue
            summary['groups'].append(check_group(item, build / item['binary'], build / (item['module'] + '.map'),
                                                 out, checks, source_root))
            summary_path.write_text(json.dumps(summary, indent=2), encoding='utf-8')
        if 'call' in checks and not args.groups:
            # the whole-build call coverage, every module and the link-only imports
            json_path = out / 'logs' / 'callcheck-build.json'
            code, text = run_check('callcheck.py', ['--build', str(build), '--json', str(json_path)],
                                   out / 'logs' / 'callcheck-build.txt', source_root)
            line = last_line(text, r'^Call audit:')
            if line is None:
                raise RuntimeError('callcheck --build produced no total')
            summary['call_build'] = {'line': line, 'exit': code, 'json': str(json_path),
                                     'log': str(out / 'logs' / 'callcheck-build.txt')}
    except Exception as error:
        summary['error'] = str(error)
        summary_path.write_text(json.dumps(summary, indent=2), encoding='utf-8')
        print('ERROR ' + str(error), flush=True)
        return 1
    summary_path.write_text(json.dumps(summary, indent=2), encoding='utf-8')
    print('summary ' + str(summary_path), flush=True)
    return 0


if __name__ == '__main__':
    sys.exit(main())
