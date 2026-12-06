#!/usr/bin/env python3
"""Verify issued UI 1.0.25 and stage its DEX for the progress visibility fix."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
sys.path[:0] = [str(PROJECT / 'open-plugins'), str(PROJECT)]
from package_split import ARCHIVE, sha, verify_plugin

WORK = Path(os.environ.get('KORE_PROGRESS_WORK', '/tmp/rev-kore-progress-controls'))
BASE = Path(os.environ.get('KORE_PROGRESS_BASE', PROJECT.parent / 'out/viewport-refresh/ui-arm64-v8a-own-1.0.25.koreplugin'))
ARCHIVE = Path(os.environ.get('KORE_PROGRESS_ARCHIVE', ARCHIVE))
REPORTS = Path(os.environ.get('KORE_PROGRESS_REPORTS', HERE / 'reports'))
BASE_SHA = '5bec965a4344eb1b6afcd2a51464b4f3c57fecab93be0aef0029372ec9ce481f'
DEX_SHA = '0aac382751e123585024c2eccb43150f1413ef72fda3bdaf4658908f7eddfb1c'


def prepare(disassemble=False):
    raw = BASE.read_bytes()
    assert sha(raw) == BASE_SHA, 'Issued UI container drift'
    root = (ARCHIVE / 'payload-root.key').read_bytes()
    signer = json.loads((ARCHIVE / 'signer-public.json').read_text())['certificate_sha256']
    meta, members = verify_plugin(raw, root, signer)
    assert meta['pluginId'] == 'ui' and meta['pluginVersion'] == '1.0.25'
    assert sha(members['classes.dex']) == DEX_SHA, 'Issued UI DEX drift'
    WORK.mkdir(parents=True, exist_ok=True)
    dex = WORK / 'ui.dex'
    if dex.exists():
        assert dex.read_bytes() == members['classes.dex'], 'Staged baseline drift'
    else:
        dex.write_bytes(members['classes.dex'])
    if disassemble:
        target = WORK / 'baseline/ui'
        assert not target.exists(), 'Disassembly already exists'
        subprocess.run(['baksmali', 'd', '--jobs', '2', str(dex), '-o', str(target)], check=True)
    report = {'baseline': str(BASE), 'version': '1.0.25', 'containerSha256': BASE_SHA,
              'dexSha256': DEX_SHA, 'signerSha256': signer,
              'verification': 'RSA/GCM/all payload member hashes', 'deviceOperations': False}
    REPORTS.mkdir(parents=True, exist_ok=True)
    (REPORTS / 'inputs.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--disassemble', action='store_true')
    args = parser.parse_args()
    print(json.dumps(prepare(args.disassemble), ensure_ascii=False, indent=2))
