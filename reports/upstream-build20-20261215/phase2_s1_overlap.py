#!/usr/bin/env python3
"""Phase-2 S1 overlap: which S1 owner methods/classes did upstream build.20 change?

Targets come from the phase-2 chain reports (per-batch deltas). Upstream change
facts come from the phase-1 semantic diff (diff2-core.json / diff2-ui-origbase.json),
which already normalizes R8 recompilation noise.
"""
from __future__ import annotations

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
DIFF = {'core': 'diff2-core.json', 'ui': 'diff2-ui-origbase.json'}


def main():
    chain = Path(sys.argv[1])
    kind = sys.argv[2]
    out = Path(sys.argv[3])
    diff = json.loads((ROOT / 'out/upstream-build20-20261215' / DIFF[kind]).read_text())
    upstream_changed = {tuple(row) for row in diff['upstreamChangedAdopt']}
    class_changes = diff['upstreamClassChanges']
    rows = []
    for rep_path in sorted(chain.glob('prefix-*.json'))[1:]:
        rep = json.loads(rep_path.read_text())
        batch = rep['s1Batches'][-1]
        delta = rep['s1']['stages'][batch]['delta']
        owners = dict(delta['changedMethods'])
        for owner in delta['addedOwners']:
            owners.setdefault(owner, [])
        for owner, names in owners.items():
            smali = owner
            row = {'batch': batch, 'owner': smali, 'targetMethods': names,
                   'targetMethodCount': len(names),
                   'upstreamChangedTargets': [m for m in names
                                              if (smali, m) in upstream_changed],
                   'upstreamClassChange': class_changes.get(smali),
                   'upstreamAddedClass': owner in delta['addedOwners']}
            rows.append(row)
    out.write_text(json.dumps({'kind': kind, 'batches': rows,
                               'deviceTestsExecuted': False}, ensure_ascii=False, indent=2) + '\n')
    for row in rows:
        flag = 'UPSTREAM-CHANGED' if row['upstreamChangedTargets'] else ''
        cls = ' class-change' if row['upstreamClassChange'] else ''
        print(row['batch'], row['owner'], row['targetMethodCount'], flag, cls)


if __name__ == '__main__':
    main()
