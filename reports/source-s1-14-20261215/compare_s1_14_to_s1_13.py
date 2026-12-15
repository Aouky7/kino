#!/usr/bin/env python3
"""Compare the S1-14 candidate with the S1-13 baseline by canonical Smali."""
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

S114 = ROOT / 'out/source-s1-14-20261215/release13-s1-14d/release13/dex'
S113 = ROOT / 'out/source-s1-13-20261215/release13-s1-13c/release13/dex'
OUT = ROOT / 'reports/source-s1-14-20261215/s1-14-vs-s1-13-canonical.json'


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
    work = Path(tempfile.mkdtemp(prefix='rev-kore-s114-canon-', dir='/tmp'))
    report = {'status': 'PASS', 'pairs': {}, 'deviceTestsExecuted': False}
    try:
        for label, member in (('core', 'core13'), ('ui', 'ui13')):
            a, b = S114 / member / 'classes.dex', S113 / member / 'classes.dex'
            ta, tb = work / (label + '-s114'), work / (label + '-s113')
            for src, dst in ((a, ta), (b, tb)):
                subprocess.run(['baksmali', 'disassemble', '-a', '26', '-j', '2',
                                '-o', str(dst), str(src)], check=True,
                               stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
            ea, eb = canonical_map(ta), canonical_map(tb)
            ka, kb = set(ea[0]), set(eb[0])
            changed = sorted(k for k in ka & kb if ea[0][k] != eb[0][k])
            pair = {
                's114DexSha256': sha(a.read_bytes()),
                's113DexSha256': sha(b.read_bytes()),
                's114Bytes': a.stat().st_size,
                's113Bytes': b.stat().st_size,
                'canonicalEqual': ea[1] == eb[1] and ka == kb,
                's114OwnerCount': len(ka),
                's113OwnerCount': len(kb),
                'canonicalChangedOwners': changed,
                'canonicalChangedOwnerCount': len(changed),
                'ownerSetEqual': ka == kb,
                's114CanonicalAggregateSha256': ea[1],
                's113CanonicalAggregateSha256': eb[1],
                'onlyExpectedOwnersChanged': (
                    changed == ['com/github/tvbox/osc/viewmodel/SourceViewModel'] if label == 'core'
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
