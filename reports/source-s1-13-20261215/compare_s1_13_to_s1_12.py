#!/usr/bin/env python3
"""Compare the S1-13 candidate with the S1-12 baseline by canonical Smali."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
from build_host13 import canonical_smali

S113 = ROOT / 'out/source-s1-13-20261215/release13-s1-13c/release13/dex'
S112 = ROOT / 'out/source-s1-12-20261214/release13-s1-12e/release13/dex'
OUT = ROOT / 'reports/source-s1-13-20261215/s1-13-vs-s1-12-canonical.json'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def canonical_map(root):
    rows = {}
    for path in sorted(root.rglob('*.smali')):
        owner = path.relative_to(root).with_suffix('').as_posix()
        value = canonical_smali(path.read_text(encoding='utf-8'))
        rows[owner] = sha(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                     separators=(',', ':')).encode('utf-8'))
    aggregate = sha(json.dumps(rows, sort_keys=True, separators=(',', ':')).encode())
    return rows, aggregate


def main():
    work = Path(tempfile.mkdtemp(prefix='rev-kore-s113-canon-', dir='/tmp'))
    report = {'status': 'PASS', 'pairs': {}, 'deviceTestsExecuted': False}
    try:
        for label, member in (('core', 'core13'), ('ui', 'ui13')):
            a, b = S113 / member / 'classes.dex', S112 / member / 'classes.dex'
            ta, tb = work / (label + '-s113'), work / (label + '-s112')
            for src, dst in ((a, ta), (b, tb)):
                subprocess.run(['baksmali', 'disassemble', '-a', '26', '-j', '2',
                                '-o', str(dst), str(src)], check=True,
                               stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
            ea, eb = canonical_map(ta), canonical_map(tb)
            ka, kb = set(ea[0]), set(eb[0])
            changed = sorted(k for k in ka & kb if ea[0][k] != eb[0][k])
            pair = {
                's113DexSha256': sha(a.read_bytes()),
                's112DexSha256': sha(b.read_bytes()),
                's113Bytes': a.stat().st_size,
                's112Bytes': b.stat().st_size,
                'canonicalEqual': ea[1] == eb[1] and ka == kb,
                's113OwnerCount': len(ka),
                's112OwnerCount': len(kb),
                'canonicalChangedOwners': changed,
                'canonicalChangedOwnerCount': len(changed),
                'ownerSetEqual': ka == kb,
                's113CanonicalAggregateSha256': ea[1],
                's112CanonicalAggregateSha256': eb[1],
                'onlyExpectedOwnersChanged': (
                    changed == ['com/github/tvbox/osc/bean/VodInfo'] if label == 'core'
                    else changed == []),
            }
            report['pairs'][label] = pair
            if not pair['onlyExpectedOwnersChanged']:
                report['status'] = 'FAIL'
    finally:
        shutil.rmtree(work)
        assert not work.exists()
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report['status'] == 'PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())
