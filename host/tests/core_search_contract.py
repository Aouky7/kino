#!/usr/bin/env python3
"""Structural contract for the Core search seam (S1-4b T1).

Compares the reference and candidate disassembled trees on:
  * the two root methods and their signatures,
  * the transitive method closure (owners, methods, prototypes),
  * the external dependency surface (owners and referenced members),
  * request-shaping string constants used by the seam.

Nothing is executed; this freezes the surface that the later behavioral replay
must exercise. A mutated candidate is expected to fail (negative control).
"""
from __future__ import annotations
import argparse
import hashlib
import importlib.util
import json
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))


def load_closure():
    spec = importlib.util.spec_from_file_location('core_search_closure', HERE / 'core_search_closure.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


closure_mod = load_closure()
ROOTS = (
    ('Lcom/github/tvbox/osc/viewmodel/SourceViewModel;', 'getSearch',
     '(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;Landroidx/lifecycle/MutableLiveData;Ljava/lang/String;)V'),
    ('Lcom/github/tvbox/osc/viewmodel/SourceViewModel;', 'getDetailFallbackSearch',
     '(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;)V'),
)
REQUIRED_STRINGS = ('wd', 'ac', 'detail', 'search', 'method=searchContent wd=', ' quick=false requestTag=')
IGNORED_LINE = re.compile(r'^\s*(\.line|\.local|\.end local|\.param|\.end param|\.prologue|#)')


def require(value, message):
    if not value:
        raise ValueError(message)


def canonical(body_lines):
    kept = [line.strip() for line in body_lines if not IGNORED_LINE.match(line)]
    return hashlib.sha256('\n'.join(kept).encode('utf-8')).hexdigest()


def method_bodies(tree: Path):
    """{(owner,name,proto): canonical hash} for every method in the tree."""
    out = {}
    for path in tree.rglob('*.smali'):
        owner = 'L' + path.relative_to(tree).with_suffix('').as_posix() + ';'
        lines = path.read_text(encoding='utf-8').split('\n')
        i = 0
        while i < len(lines):
            if not lines[i].startswith('.method'):
                i += 1
                continue
            j = i + 1
            while j < len(lines) and not lines[j].startswith('.end method'):
                j += 1
            match = re.match(r'^\.method\b[^\n]*?([\w$<>-]+)\(([^)]*)\)(\S+)$', lines[i])
            if match:
                key = (owner, match.group(1), '(' + match.group(2) + ')' + match.group(3))
                out[key] = canonical(lines[i:j])
            i = j + 1
    return out


def surface(tree: Path):
    methods = closure_mod.parse(tree)
    seen, _ = closure_mod.closure(methods, ROOTS)
    external = {}
    for key in seen:
        for call in methods[key]['calls']:
            if call not in methods:
                external.setdefault(call[0], set()).add(call[1] + call[2])
        for owner, name in methods[key]['fields']:
            if owner not in {k[0] for k in methods}:
                external.setdefault(owner, set()).add('field:' + name)
    strings = {s for key in seen for s in methods[key]['strings']}
    return {
        'roots': {key: key in seen for key in ROOTS},
        'methods': sorted(seen),
        'owners': sorted({k[0] for k in seen}),
        'external': {owner: sorted(members) for owner, members in sorted(external.items())},
        'strings': sorted(strings),
    }


def compare(reference, candidate, required=REQUIRED_STRINGS):
    problems = []
    for key, present in reference['roots'].items():
        if not present:
            problems.append('reference root missing: %s' % (key,))
        elif key not in candidate['methods']:
            problems.append('candidate root missing: %s' % (key,))
    missing = sorted(set(reference['methods']) - set(candidate['methods']))
    added = sorted(set(candidate['methods']) - set(reference['methods']))
    if missing:
        problems.append('candidate closure lost methods: %s' % (missing,))
    if added:
        problems.append('candidate closure gained methods: %s' % (added,))
    lost_owners = sorted(set(reference['owners']) - set(candidate['owners']))
    if lost_owners:
        problems.append('candidate lost owners: %s' % (lost_owners,))
    for owner, members in reference['external'].items():
        if owner not in candidate['external']:
            problems.append('candidate dropped external owner: %s' % owner)
            continue
        gone = sorted(set(members) - set(candidate['external'][owner]))
        if gone:
            problems.append('candidate dropped external members on %s: %s' % (owner, gone))
    absent = [s for s in required if s not in reference['strings']]
    if absent:
        problems.append('reference seam lost request literals: %s' % (absent,))
    lost_literals = [s for s in required if s in reference['strings'] and s not in candidate['strings']]
    if lost_literals:
        problems.append('candidate lost request literals: %s' % (lost_literals,))
    return problems


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reference-smali', type=Path, required=True)
    parser.add_argument('--candidate-smali', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--negative-control', action='store_true',
                        help='expect a failure; used by the tool tests')
    parser.add_argument('--allow-changed-owner', action='append', default=None,
                        help='owner whose method bodies may differ (already migrated source); repeatable')
    parser.add_argument('--required-literal', action='append', default=None,
                        help='request literal the seam must keep; repeatable, defaults to the real search literals')
    args = parser.parse_args(argv)
    reference_tree, candidate_tree = args.reference_smali.resolve(), args.candidate_smali.resolve()
    for tree in (reference_tree, candidate_tree):
        require(tree.is_dir(), 'smali tree missing: %s' % tree)
    reference, candidate = surface(reference_tree), surface(candidate_tree)
    required = tuple(args.required_literal) if args.required_literal else REQUIRED_STRINGS
    problems = compare(reference, candidate, required)
    bodies_r, bodies_c = method_bodies(reference_tree), method_bodies(candidate_tree)
    allowed = set(args.allow_changed_owner or ['Lcom/github/tvbox/osc/bean/SourceBean;'])
    changed = sorted(key for key in reference['methods']
                     if key in bodies_c and bodies_r.get(key) != bodies_c.get(key))
    unexpected = [key for key in changed if key[0] not in allowed]
    if unexpected:
        problems.append('candidate changed non-migrated bodies: %s'
                        % ([(k[0], k[1]) for k in unexpected],))
    report = {
        'referenceSmali': str(reference_tree),
        'candidateSmali': str(candidate_tree),
        'rootMethods': [{'owner': r[0], 'method': r[1], 'proto': r[2]} for r in ROOTS],
        'methodCount': len(reference['methods']),
        'ownerCount': len(reference['owners']),
        'externalOwnerCount': len(reference['external']),
        'requiredStrings': list(required),
        'referenceStrings': reference['strings'],
        'candidateStrings': candidate['strings'],
        'externalSurface': reference['external'],
        'owners': reference['owners'],
        'allowedChangedOwners': sorted(allowed),
        'changedMethodBodies': [{'owner': k[0], 'method': k[1], 'proto': k[2]} for k in changed],
        'problems': problems,
        'status': 'PASS' if not problems else 'FAIL',
        'executed': False,
    }
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    if args.negative_control:
        if report['status'] != 'FAIL':
            print('CONTRACT_NEGATIVE_CONTROL_MISSED')
            return 2
        print(json.dumps({'status': 'DETECTED', 'problems': problems[:3]}, ensure_ascii=False))
        return 0
    if report['status'] != 'PASS':
        print('CORE_SEARCH_CONTRACT_FAILED')
        for problem in problems:
            print(' -', problem)
        return 1
    print(json.dumps({'status': 'PASS', 'methodCount': report['methodCount'],
                      'externalOwnerCount': report['externalOwnerCount'],
                      'changedMethodBodies': len(changed)}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
