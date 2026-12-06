#!/usr/bin/env python3
"""Authenticate the independent baseline plugin and restore only the DEX input."""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
sys.path[:0] = [str(PROJECT / 'open-plugins'), str(PROJECT)]
from package_split import ARCHIVE, sha, verify_plugin

BASE_SHA = 'c896499f429a95f3908d8a5b50827724efa34c80c931e9c9a85f9a40e4733010'
DEX_SHA = '23432797d0b42b16b7484ae88d10acb74b47b4e89632e46aeeef0df77a6b050b'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', type=Path, default=Path('/sdcard/Download/DSH-Go/kore插件/ui-arm64-v8a-own-1.0.22.koreplugin'))
    parser.add_argument('--work', type=Path, default=Path('/tmp/rev-kore-native-panel'))
    args = parser.parse_args()
    raw = args.base.read_bytes()
    if sha(raw) != BASE_SHA: raise ValueError('Not authenticated standalone UI 1.0.22 container')
    root = (ARCHIVE / 'payload-root.key').read_bytes()
    signer = json.loads((ARCHIVE / 'signer-public.json').read_text())['certificate_sha256']
    meta, members = verify_plugin(raw, root, signer)
    data = members['classes.dex']
    if sha(data) != DEX_SHA: raise ValueError('Baseline DEX changed')
    target = args.work / 'input/ui/classes.dex'
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists() and target.read_bytes() != data: raise ValueError('Existing input drift: ' + str(target))
    if not target.exists(): target.write_bytes(data)
    print(json.dumps({'source': str(args.base), 'pluginVersion': meta['pluginVersion'],
        'pluginSha256': BASE_SHA, 'dex': str(target), 'dexSha256': DEX_SHA,
        'verified': 'RSA signature, GCM and complete member digests'}, ensure_ascii=False))


if __name__ == '__main__': main()
