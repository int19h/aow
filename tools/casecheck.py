"""Audit case data in every selected function, including instruction mismatches.

Takes match.py's arguments, with optional --json FILE first. A nonzero exit
means a differing or incomplete table/constant was found. Target offsets are
strict: compiler layout differences are reported too, never silently accepted.
Mutable globals, relocated pointer cells, and indirect/indexed data loads are
outside the scalar constant check; addrcheck remains necessary for identity.
"""
import json
import sys

sys.dont_write_bytecode = True
import addrcheck
import match
from match_data import case_table, compare_constants
from match_flow import original_extent


def tables(stream, image, start, size):
    instructions, result = [], []
    for _, ins in stream:
        if ins is None:
            continue
        instructions.append(ins)
        table = case_table(image, start, size, instructions)
        if table is not None:
            result.append(table)
    return result


def audit(inp):
    md = match.capstone.Cs(match.capstone.CS_ARCH_X86, match.capstone.CS_MODE_32)
    md.detail = True
    findings, counts = [], dict(functions=0, tables=0, sparse=0)
    from match_flow import helper_addresses
    helpers = helper_addresses(inp)
    seen = set()
    covered_tables = set()
    for f in inp.functions:
        if (f.ova, f.nva) in seen:
            continue
        seen.add((f.ova, f.nva))
        counts['functions'] += 1
        extent = original_extent(inp.sigs, f.ova, f.osize)
        a = match.decode_stream(md, inp.old, f.ova, extent, inp.old_exception)
        b = match.decode_stream(md, inp.new, f.nva, f.nsize, inp.new_exception)
        at, bt = tables(a, inp.old, f.ova, extent), tables(b, inp.new, f.nva, f.nsize)
        covered_tables.update(t['pc'] for t in at)
        counts['tables'] += len(at)
        counts['sparse'] += sum(t['index_base'] is not None for t in at)
        problems = []
        if len(at) != len(bt):
            problems.append(dict(classification='case_count', original=len(at), compiled=len(bt)))
        for k, (x, y) in enumerate(zip(at, bt)):
            context = dict(table=k, original_pc=hex(x['pc']), compiled_pc=hex(y['pc']))
            if x['error'] or y['error']:
                problems.append(dict(classification='invalid_case_table', original=x['error'], compiled=y['error'], **context))
            if (x['index_base'] is None) != (y['index_base'] is None) or x['indices'] != y['indices']:
                problems.append(dict(classification='changed_case_index', original=x['indices'].hex(), compiled=y['indices'].hex(), **context))
            if x['entries'] != y['entries']:
                problems.append(dict(classification='changed_case_targets', original=x['entries'], compiled=y['entries'], **context))
        # Constant comparison uses complete, corresponding reachable code only.
        # An unmatched function does not provide a positional data pairing.
        ca, cb, flow, _, reached_a, reached_b = match.control_flow(
            md, inp.old, inp.new, f.ova, f.nva, f.osize, f.nsize,
            inp.sigs, helpers, include_reached=True)
        if not [c for c in flow if c not in ('changed_constant', 'unverified_constant')]:
            problems.extend(compare_constants(ca, cb, inp.old, inp.new, reached_a & reached_b))
        for problem in problems:
            findings.append(dict(function=f.name, original_function=f.original_name, **problem))
    # The regular match selection can omit unnamed or smart-linked routines.
    # A module-wide audit must expose that missing coverage rather than report
    # success for just the convenient subset of tables.
    # A partial group shares the module's signature file. Tables that belong to
    # another part are not missing coverage of this group.
    paired = {f.ova for f in inp.functions}
    scope = getattr(inp, 'in_scope', None)
    for name, (start, size) in inp.sigs.items():
        if start in paired or (scope is not None and not scope(name)):
            continue
        extent = original_extent(inp.sigs, start, size)
        stream = match.decode_stream(md, inp.old, start, extent, inp.old_exception)
        for table in tables(stream, inp.old, start, extent):
            if table['pc'] not in covered_tables:
                findings.append(dict(function=name, classification='unpaired_case_table',
                                     original_pc=hex(table['pc'])))
                covered_tables.add(table['pc'])
    # Both routines of an alias conflict were audited above; which one is
    # the original's is unsettled until the alias files agree.
    for conflict in getattr(inp, 'alias_conflicts', ()):
        keys = sorted({c.get('key') or c.get('signature') for c in conflict['claims']})
        findings.append(dict(function='|'.join(keys), classification='alias_conflict',
                             original_pc=hex(conflict['address']), claims=conflict['claims']))
    return counts, findings


def main(argv=None):
    import modules
    argv = list(sys.argv[1:] if argv is None else argv)
    output = None
    if argv[:1] == ['--json']:
        output, argv = argv[1], argv[2:]
    argv = modules.expand_group(argv)
    inp = addrcheck.Inputs(argv)
    counts, findings = audit(inp)
    if output:
        with open(output, 'w', encoding='utf-8') as f:
            json.dump(dict(module=inp.original_path.name, counts=counts, findings=findings), f, indent=2)
    for row in findings:
        print(row['function'], json.dumps({k: v for k, v in row.items() if k not in ('function', 'original_function')}))
    print('%d findings; %d case tables (%d sparse) in %d functions' % (
        len(findings), counts['tables'], counts['sparse'], counts['functions']))
    return bool(findings)


if __name__ == '__main__':
    sys.exit(main())
