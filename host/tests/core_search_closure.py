#!/usr/bin/env python3
"""Enumerate the class/method closure of the Core search seam from reference smali.

Roots: SourceViewModel.getSearch / getDetailFallbackSearch. Follows invokes that
stay inside the disassembled tree; owners outside the tree are recorded as
external dependencies with the members actually referenced. Nothing is executed.
"""
from __future__ import annotations
import argparse
import json
import re
from pathlib import Path

METHOD_START = re.compile(r'^\.method\b')
METHOD_END = re.compile(r'^\.end method\b')
METHOD_NAME = re.compile(r'^\.method\b[^\n]*?([\w$<>-]+)\(([^)]*)\)(\S+)$')
INVOKE = re.compile(r'invoke-[\w/-]+ \{[^}]*\}, (L[^;]+;)->([\w$<>-]+)(\([^)]*\)\S+)')
FIELD = re.compile(r'[si]get(?:-\w+)? (L[^;]+;)->([\w$]+):(\S+)')
SPUT_FIELD = re.compile(r'[si]put(?:-\w+)? (L[^;]+;)->([\w$]+):(\S+)')
STRING = re.compile(r'const-string(?:/jumbo)? v\d+, "(.*)"$')


def parse(tree: Path):
    """Return {(owner, name, proto): {'calls': set, 'fields': set, 'strings': list}}."""
    methods = {}
    for path in tree.rglob('*.smali'):
        owner = 'L' + path.relative_to(tree).with_suffix('').as_posix() + ';'
        lines = path.read_text(encoding='utf-8').split('\n')
        i = 0
        while i < len(lines):
            if not METHOD_START.match(lines[i]):
                i += 1
                continue
            head = lines[i]
            j = i + 1
            while j < len(lines) and not METHOD_END.match(lines[j]):
                j += 1
            body = lines[i:j]
            m = METHOD_NAME.match(head)
            if not m:
                i = j + 1
                continue
            key = (owner, m.group(1), '(' + m.group(2) + ')' + m.group(3))
            record = methods.setdefault(key, {'calls': set(), 'fields': set(), 'strings': []})
            for line in body:
                call = INVOKE.search(line)
                if call:
                    record['calls'].add((call.group(1), call.group(2), call.group(3)))
                field = FIELD.search(line) or SPUT_FIELD.search(line)
                if field:
                    record['fields'].add((field.group(1), field.group(2)))
                text = STRING.search(line)
                if text:
                    record['strings'].append(text.group(1))
            i = j + 1
    return methods


def closure(methods, roots, max_depth=12):
    seen, order = set(), []
    queue = [(root, 0) for root in roots]
    while queue:
        key, depth = queue.pop(0)
        if key in seen or key not in methods:
            continue
        seen.add(key)
        order.append({'key': key, 'depth': depth})
        if depth >= max_depth:
            continue
        for call in sorted(methods[key]['calls']):
            if call in methods:
                queue.append((call, depth + 1))
    return seen, order


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reference-smali', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--root', action='append', default=None,
                        help='owner#name#proto, repeatable')
    args = parser.parse_args(argv)
    tree = args.reference_smali.resolve()
    if not tree.is_dir():
        raise SystemExit('reference smali tree missing: %s' % tree)
    roots = [('Lcom/github/tvbox/osc/viewmodel/SourceViewModel;', 'getSearch',
              '(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;Landroidx/lifecycle/MutableLiveData;Ljava/lang/String;)V'),
             ('Lcom/github/tvbox/osc/viewmodel/SourceViewModel;', 'getDetailFallbackSearch',
              '(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;)V')]
    methods = parse(tree)
    seen, order = closure(methods, roots)
    external, internal = {}, {}
    for key in seen:
        owner = key[0]
        bucket = internal if owner in {k[0] for k in methods} else external
        bucket.setdefault(owner, set()).add(key[1] + key[2])
        for call in methods[key]['calls']:
            target = call if call in methods else None
            if target is None:
                external.setdefault(call[0], set()).add(call[1] + call[2])
        for field in methods[key]['fields']:
            external.setdefault(field[0], set()).add('field:' + field[1])
    report = {
        'referenceSmali': str(tree),
        'roots': [{'owner': r[0], 'method': r[1], 'proto': r[2]} for r in roots],
        'methodCount': len(seen),
        'owners': sorted({k[0] for k in seen}),
        'methods': [{'owner': k[0], 'method': k[1], 'proto': k[2]} for k in sorted(seen)],
        'externalOwners': {owner: sorted(members) for owner, members in sorted(external.items())},
        'externalOwnerCount': len(external),
        'strings': sorted({s for k in seen for s in methods[k]['strings']}),
        'executed': False,
    }
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({'methodCount': report['methodCount'],
                      'owners': len(report['owners']),
                      'externalOwners': report['externalOwnerCount']}, ensure_ascii=False))


if __name__ == '__main__':
    main()
