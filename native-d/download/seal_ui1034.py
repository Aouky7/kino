#!/usr/bin/env python3
"""Seal UI 1.0.34: UI 1.0.33 baseline with the player-menu download entry helper."""
import argparse
import base64
import hashlib
import json
import sys
import zipfile
from pathlib import Path

ROOT = Path('/root/workspace/kore-dl/kore-own')
sys.path[:0] = [str(ROOT / 'mpv-channel/open-plugins'), str(ROOT / 'mpv-channel'), str(ROOT / 'tools'), str(ROOT)]
from package_split import validate_metadata, verify_plugin
from package_channel import member_table, packed_symbols, raw_json, unpacked_symbols, zip_members
from package_subtitles import dex_facts, seal, symbol_id, update_imports
from package_build13 import actual_exports
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives.serialization import Encoding, pkcs12

ARCHIVE = Path('/root/archive/kore-own-stage1')
SIGNER = 'dc00781f56d0d448d54a156594604a5866a254cd06b0a31bcf7164c2c504579d'
BASE_SHA = 'e8e685d408888b0e0d96d98fc9066e6991ea836e9e44e5e88d183b7896d82aa4'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--baseline', default='/sdcard/Download/DSH-Go/kore插件/ui-arm64-v8a-own-1.0.33.koreplugin')
    ap.add_argument('--dex', default='/tmp/rev-kore-dl/out/ui-classes.dex')
    ap.add_argument('--host', default='/root/workspace/kore-dl/inputs/Kore-Own-build20-arm64.apk')
    ap.add_argument('--out', default='/root/workspace/kore-dl/out/ui')
    ap.add_argument('--version', default='1.0.34')
    ap.add_argument('--host-version', type=int, default=1006002)
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    root = (ARCHIVE / 'payload-root.key').read_bytes()
    key, cert, _ = pkcs12.load_key_and_certificates(
        (ARCHIVE / 'kore-own.keystore').read_bytes(),
        (ARCHIVE / 'keystore-password.txt').read_bytes().strip())
    if sha(cert.public_bytes(Encoding.DER)) != SIGNER:
        raise SystemExit('certificate mismatch')

    baseline = Path(args.baseline).read_bytes()
    if sha(baseline) != BASE_SHA:
        raise SystemExit('baseline digest mismatch: ' + sha(baseline))
    meta, members = verify_plugin(baseline, root, SIGNER)
    old_facts = dex_facts(members['classes.dex'], 'ui-old')
    dex = Path(args.dex).read_bytes()
    new_facts = dex_facts(dex, 'ui-new')
    rebuilt = dict(members)
    rebuilt['classes.dex'] = dex
    changed = sorted(k for k in rebuilt if members.get(k) != rebuilt[k])
    if changed != ['classes.dex']:
        raise SystemExit('unexpected member changes: %r' % changed)

    host = json.loads(zipfile.ZipFile(args.host).read('assets/koreplay/protection.json'))
    host_exports = unpacked_symbols(host['pluginSystem']['exports'])

    info = json.loads(json.dumps(meta))
    exports = actual_exports(new_facts['symbols'])
    old_exports = unpacked_symbols(meta['compatibility']['exports'])
    if not old_exports <= exports:
        raise SystemExit('old exports lost: %d' % len(old_exports - exports))
    info['compatibility']['exports'] = packed_symbols(exports)
    update_imports(info['compatibility'], 'host', host_exports, new_facts['references'])
    info['pluginVersion'] = args.version
    info['builtWithHostVersion'] = args.host_version
    plain = zip_members(rebuilt)
    info['contentSha256'] = sha(plain)
    info['files'] = member_table(rebuilt)
    cipher, payload = seal(root, plain, 'ui', 'arm64-v8a', info['guardSha256'])
    info['payload'].update(payload)
    validate_metadata(info)
    raw_meta = raw_json(info)
    raw = zip_members({
        'plugin.json': raw_meta,
        'plugin.sig': key.sign(raw_meta, padding.PKCS1v15(), hashes.SHA256()),
        'payload.kpg': cipher,
    })
    verified, decoded = verify_plugin(raw, root, SIGNER)
    if verified != info or decoded != rebuilt:
        raise SystemExit('sealed read-back differs')
    target = out / ('ui-arm64-v8a-own-%s.koreplugin' % info['pluginVersion'])
    target.write_bytes(raw)
    record = {
        'file': target.name, 'bytes': len(raw), 'sha256': sha(raw),
        'pluginVersion': info['pluginVersion'], 'dexSha256': sha(dex), 'dexBytes': len(dex),
        'baseline': {'file': Path(args.baseline).name, 'sha256': BASE_SHA},
        'addedSymbols': len(new_facts['symbols'] - old_facts['symbols']),
        'importsHostBefore': len(unpacked_symbols(meta['compatibility']['imports']['host'])),
        'importsHostAfter': len(unpacked_symbols(info['compatibility']['imports']['host'])),
    }
    (out / 'package-record.json').write_text(json.dumps(record, indent=1, ensure_ascii=False) + '\n')
    print('SEAL_PASS', target.name, len(raw), sha(raw), 'dex', sha(dex), 'added', record['addedSymbols'])


if __name__ == '__main__':
    main()
