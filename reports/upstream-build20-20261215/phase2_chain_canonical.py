#!/usr/bin/env python3
"""Canonical comparison of the phase-2 per-batch reference chain.

Disassembles every prefix DEX once, hashes each owner by canonical Smali, then
reports what changed between consecutive prefixes (and against an optional
baseline DEX).
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
from build_host13 import canonical_smali

METHOD = __import__('re').compile(r'^\.method [^\n]+\n.*?^\.end method$', __import__('re').M | __import__('re').S)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def disassemble(dex, dest):
    if dest.exists():
        return
    subprocess.run(['java', '-Xmx3g', '-jar', '/usr/share/java/baksmali.jar', 'disassemble',
                    '-a', '26', '-j', '2', '-o', str(dest), str(dex)],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


def canonical_map(tree):
    rows = {}
    for path in sorted(tree.rglob('*.smali')):
        owner = path.relative_to(tree).with_suffix('').as_posix()
        text = path.read_text(encoding='utf-8')
        value = canonical_smali(text)
        rows[owner] = {'sha': sha(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                             separators=(',', ':')).encode('utf-8')),
                       'methods': methods(text)}
    aggregate = sha(json.dumps({k: v['sha'] for k, v in rows.items()}, sort_keys=True,
                               separators=(',', ':')).encode())
    return rows, aggregate


def methods(text):
    out = {}
    for match in METHOD.finditer(text):
        body = match.group()
        out[body.splitlines()[0].split()[-1]] = sha(
            json.dumps(canonical_smali(body), ensure_ascii=False, sort_keys=True,
                       separators=(',', ':')).encode('utf-8'))
    return out


def compare(a, b):
    changed = sorted(k for k in set(a[0]) & set(b[0]) if a[0][k]['sha'] != b[0][k]['sha'])
    detail = {}
    for owner in changed:
        ma, mb = a[0][owner]['methods'], b[0][owner]['methods']
        detail[owner] = {
            'changedMethods': sorted(k for k in set(ma) & set(mb) if ma[k] != mb[k]),
            'addedMethods': sorted(set(mb) - set(ma)),
            'removedMethods': sorted(set(ma) - set(mb)),
        }
    return {'changedOwners': changed, 'addedOwners': sorted(set(b[0]) - set(a[0])),
            'removedOwners': sorted(set(a[0]) - set(b[0])), 'detail': detail}


def main():
    chain = Path(sys.argv[1])
    kind = sys.argv[2]
    work = Path(sys.argv[3])
    out = Path(sys.argv[4])
    baseline = Path(sys.argv[5]) if len(sys.argv) > 5 else None
    work.mkdir(parents=True, exist_ok=True)
    prefixes = sorted(chain.glob('prefix-*.dex'))
    maps = {}
    for dex in prefixes:
        name = dex.stem
        cache = work / (kind + '-' + name + '.canon.json')
        if cache.exists():
            rows, aggregate = json.loads(cache.read_text())
            maps[name] = ({k: {'sha': v['s'], 'methods': v['m']} for k, v in rows.items()}, aggregate)
            print('cached', name, len(maps[name][0]), maps[name][1][:12], flush=True)
            continue
        tree = work / (kind + '-' + name)
        disassemble(dex, tree)
        maps[name] = canonical_map(tree)
        cache.write_text(json.dumps([{k: {'s': v['sha'], 'm': v['methods']} for k, v in maps[name][0].items()},
                                     maps[name][1]]))
        print('mapped', name, len(maps[name][0]), maps[name][1][:12], flush=True)
    report = {'kind': kind, 'prefixes': [], 'pairs': {}, 'baseline': None}
    for dex in prefixes:
        name = dex.stem
        report['prefixes'].append({'name': name, 'dexSha256': sha(dex.read_bytes()),
                                   'bytes': dex.stat().st_size,
                                   'owners': len(maps[name][0]),
                                   'canonicalAggregateSha256': maps[name][1]})
    names = [p.stem for p in prefixes]
    for a, b in zip(names, names[1:]):
        report['pairs'][a + '->' + b] = compare(maps[a], maps[b])
    if baseline is not None and baseline.is_file():
        tree = work / (kind + '-baseline')
        disassemble(baseline, tree)
        base = canonical_map(tree)
        report['baseline'] = {'path': str(baseline), 'sha256': sha(baseline.read_bytes()),
                              'owners': len(base[0]),
                              'canonicalAggregateSha256': base[1],
                              'vsPrefix00': compare(base, maps[names[0]])}
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    for a, b in zip(names, names[1:]):
        row = report['pairs'][a + '->' + b]
        print(a, '->', b, 'changed', len(row['changedOwners']), 'added', len(row['addedOwners']),
              'removed', len(row['removedOwners']), flush=True)


if __name__ == '__main__':
    main()
