#!/usr/bin/env python3
"""Authenticate the delivered UI 1.0.24 + MPV 1.0.9 and stage only their code."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
sys.path[:0] = [str(PROJECT / 'open-plugins'), str(PROJECT)]
from package_split import ARCHIVE, sha, verify_host, verify_plugin

WORK = Path('/tmp/rev-kore-viewport-followup')
BASE = Path('/sdcard/Download/DSH-Go')
INPUTS = {
    'ui': ('1.0.24', 'b08eda2cc8385a6bd95678fabd84da135bc2dac477186a4a782454eadf4aa5de', '2a3e4c29a5dcb7e14b7a5b905098a548c3168e20496a394c77c7b54e2b4885ce'),
    'mpv': ('1.0.9', '853eb5075f8d4cb4db211e2e4ef73110ad092eaf96d04f785f9fbbfd51f78401', 'cbbadf2225127f96cec6fc05e83a9c5c10409c92038772f2ad3cbb988022ef95'),
}
P = 'com/github/tvbox/osc/mobile/ui/player/'


def prepare(work=WORK):
    root = (ARCHIVE / 'payload-root.key').read_bytes()
    signer = json.loads((ARCHIVE / 'signer-public.json').read_text())['certificate_sha256']
    work.mkdir(parents=True, exist_ok=True)
    inputs = {}
    for label, (version, digest, dex_digest) in INPUTS.items():
        path = BASE / f'kore插件/{label}-arm64-v8a-own-{version}.koreplugin'
        raw = path.read_bytes()
        assert sha(raw) == digest, 'Delivered container drift: ' + label
        meta, members = verify_plugin(raw, root, signer)
        assert meta['pluginId'] == label and meta['pluginVersion'] == version
        assert sha(members['classes.dex']) == dex_digest, 'Delivered DEX drift: ' + label
        target = work / (label + '.dex')
        if target.exists():
            assert target.read_bytes() == members['classes.dex'], 'Staged DEX drift: ' + label
        else:
            target.write_bytes(members['classes.dex'])
        inputs[label] = {'path': str(path), 'version': version, 'sha256': digest, 'dexSha256': dex_digest}
    host = BASE / 'kore/Kore-Own-Open-Hotfix2-arm64-20261205-120535-529249.apk'
    raw = host.read_bytes()
    assert sha(raw) == '9828a8c5a9bdbde42c76e844aeb1ac3cd9c5186ed65ecf192fe8cbc5136f89e5'
    blobs, _, _ = verify_host(raw, root, signer)
    target = work / 'host2.dex'
    if target.exists():
        assert target.read_bytes() == blobs['classes2.dex']
    else:
        target.write_bytes(blobs['classes2.dex'])
    inputs['host'] = {'path': str(host), 'sha256': sha(raw), 'host2DexSha256': sha(blobs['classes2.dex'])}
    for label, classes in {
        'ui': [P + n for n in ('PlayerSession', 'MobileSubtitleView', 'CaptionViewport', 'MpvSubtitleHost')],
        'host2': ['xyz/doikki/videoplayer/' + n for n in ('player/VideoView', 'render/MeasureHelper', 'render/TextureRenderView')],
    }.items():
        subprocess.run(['baksmali', 'd', '--jobs', '2', '--classes', ','.join('L' + n + ';' for n in classes),
                        str(work / (label + '.dex')), '-o', str(work / 'baseline' / label)], check=True)
    subprocess.run(['baksmali', 'd', '--jobs', '2', str(work / 'ui.dex'), '-o', str(work / 'build/ui-smali')], check=True)
    report = {'inputs': inputs, 'signerSha256': signer, 'verification': 'RSA/GCM/all member digests', 'phoneOperations': False}
    (work / 'inputs.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    (HERE / 'reports').mkdir(parents=True, exist_ok=True)
    (HERE / 'reports/inputs.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work', type=Path, default=WORK)
    args = parser.parse_args()
    print(json.dumps(prepare(args.work), ensure_ascii=False, indent=2))
