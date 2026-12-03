#!/usr/bin/env python3
"""Record the original-pass / broken-fail / corrected-pass DEX ordering regression."""
import json
from pathlib import Path
import zipfile
from verify_dex_order import violations

OUT = Path('/sdcard/Download/DSH-Go/kore-own-stage1/out')
SAMPLES = {
    'original': Path('/tmp/rev-kore-stage1/input/KORE-1201/Koreplay-mobile-universal-v1.0.9.apk'),
    'broken_trial': OUT / 'Kore-Own-stage1-arm64-20261203-102424.apk',
    'corrected': OUT / 'Kore-Own-stage1-arm64-20261203-105344.apk',
}


def main():
    report = {}
    for label, path in SAMPLES.items():
        with zipfile.ZipFile(path) as archive:
            checks = {n: violations(archive.read(n)) for n in ['classes.dex', 'classes2.dex']}
        report[label] = {'path': str(path), 'dex': checks,
                         'total_violations': sum(c['violations'] for c in checks.values())}
    assert report['original']['total_violations'] == 0
    assert report['broken_trial']['total_violations'] >= 1
    assert report['corrected']['total_violations'] == 0
    report['regression'] = 'PASS: original green, historical bug red, corrected green'
    (OUT / 'dex-regression.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({k: v['total_violations'] for k, v in report.items() if isinstance(v, dict)}, indent=2))
    print(report['regression'])

if __name__ == '__main__':
    main()
