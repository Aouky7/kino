#!/usr/bin/env python3
"""Authenticate the accepted detached host/UI and extract only DEX for local resume."""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
sys.path[:0] = [str(PROJECT / 'open-plugins'), str(PROJECT)]
from package_split import ARCHIVE, sha, verify_host, verify_plugin

WORK = Path('/tmp/rev-kore-local-resume')
BASE = Path('/sdcard/Download/DSH-Go')
UI = BASE / 'kore插件/ui-arm64-v8a-own-1.0.23.koreplugin'
HOST = BASE / 'kore/Kore-Own-Open-Hotfix2-arm64-20261205-120535-529249.apk'
UI_SHA = 'f3f6e132f598a4d2fb1b2f1244ab31e6342adc246760d4f1b52658b0b85308d0'
UI_DEX_SHA = 'eeb6b80dabbdd5248f05e5fc7e8e36d93ea8a32e8fbf41ec3f4a9aaf974ce3d7'
HOST_SHA = '9828a8c5a9bdbde42c76e844aeb1ac3cd9c5186ed65ecf192fe8cbc5136f89e5'


def prepare(work=WORK, ui=UI, host=HOST):
    raw, host_raw = ui.read_bytes(), host.read_bytes()
    if sha(raw) != UI_SHA or sha(host_raw) != HOST_SHA:
        raise ValueError('Accepted UI 1.0.23 / Hotfix2 identity changed')
    root = (ARCHIVE / 'payload-root.key').read_bytes()
    signer = json.loads((ARCHIVE / 'signer-public.json').read_text())['certificate_sha256']
    meta, members = verify_plugin(raw, root, signer)
    blobs, _, core = verify_host(host_raw, root, signer)
    if meta['pluginId'] != 'ui' or meta['pluginVersion'] != '1.0.23':
        raise ValueError('Unexpected UI identity')
    if sha(members['classes.dex']) != UI_DEX_SHA:
        raise ValueError('UI DEX identity changed')
    files = {'ui.dex': members['classes.dex'], 'core.dex': core['classes.dex'],
             'host.dex': blobs['classes.dex'], 'host2.dex': blobs['classes2.dex']}
    target = work / 'input'
    target.mkdir(parents=True, exist_ok=True)
    for name, data in files.items():
        path = target / name
        if path.exists() and path.read_bytes() != data:
            raise ValueError('Existing input drift: ' + str(path))
        if not path.exists():
            path.write_bytes(data)
    result = {'ui': str(ui), 'uiSha256': UI_SHA, 'host': str(host),
              'hostSha256': HOST_SHA, 'dex': {n: sha(d) for n, d in files.items()},
              'verification': 'RSA, GCM, full payload members; no user data/device reads'}
    (target / 'index.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work', type=Path, default=WORK)
    args = parser.parse_args()
    print(json.dumps(prepare(args.work), ensure_ascii=False, indent=2))
