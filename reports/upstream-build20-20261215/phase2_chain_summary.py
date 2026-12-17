#!/usr/bin/env python3
"""Summarize a phase-2 reference chain: per-batch planned vs bytecode-changed methods."""
from __future__ import annotations

import json
from pathlib import Path
import sys


def main():
    chain = Path(sys.argv[1])
    canonical = Path(sys.argv[2])
    out = Path(sys.argv[3])
    canon = json.loads(canonical.read_text())
    pairs = canon['pairs']
    rows = []
    names = sorted(chain.glob('prefix-*.json'))
    for rep_path in names[1:]:
        rep = json.loads(rep_path.read_text())
        batch = rep['s1Batches'][-1]
        stage = rep['s1']['stages'][batch]
        delta = stage['delta']
        prev = 'prefix-%02d' % (int(rep_path.stem.split('-')[1]) - 1)
        cur = rep_path.stem
        pair = pairs.get(prev + '->' + cur, {})
        norm = lambda o: o[:-6] if o.endswith('.smali') else o
        planned = {norm(o): len(m) for o, m in delta['changedMethods'].items()}
        planned_added = [norm(o) for o in delta['addedOwners']]
        planned_methods = {norm(o): set(m) for o, m in delta['changedMethods'].items()}
        actual = {o: len(v['changedMethods']) for o, v in pair.get('detail', {}).items()}
        rows.append({
            'batch': batch, 'prefix': cur,
            'dexSha256': rep['dexSha256'], 'dexBytes': rep.get('dexBytes') or rep.get('bytes'),
            'classCounts': rep.get('classes') or rep.get('classCounts'),
            'plannedOwners': planned,
            'plannedMethodCount': sum(planned.values()),
            'plannedAddedOwners': planned_added,
            'canonicalChangedOwners': pair.get('changedOwners', []),
            'canonicalChangedMethodCount': sum(actual.values()),
            'canonicalAddedOwners': pair.get('addedOwners', []),
            'canonicalRemovedOwners': pair.get('removedOwners', []),
            'canonicalDetail': pair.get('detail', {}),
            'actualIsSubsetOfPlanned': all(
                (set(v['changedMethods']) | set(v['addedMethods']) | set(v['removedMethods']))
                <= planned_methods.get(o, set()) for o, v in pair.get('detail', {}).items()),
            'noUnplannedOwnerChanged': set(pair.get('changedOwners', [])) <= set(planned_methods),
        })
    report = {'prefixes': canon['prefixes'], 'batches': rows,
              'deviceTestsExecuted': False}
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    for r in rows:
        print(r['batch'], r['prefix'], 'classes', r['classCounts'], 'planned', r['plannedMethodCount'],
              'bytecode-changed', r['canonicalChangedMethodCount'],
              'subset', r['actualIsSubsetOfPlanned'], 'noUnplanned', r['noUnplannedOwnerChanged'])


if __name__ == '__main__':
    main()
