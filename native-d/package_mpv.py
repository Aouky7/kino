#!/usr/bin/env python3
"""Phase D: seal the source-built libmpvjni.so into the MPV plugin and read it back.

Input : mpv 1.0.9 plugin (baseline), source-built libmpvjni.so.
Output: mpv 1.0.10 plugin with only that member changed, verified by
        verify_plugin (sealed payload, signatures, member table).

Usage:
  python3 -B native-d/package_mpv.py [--lib PATH] [--out DIR]
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'mpv-channel' / 'open-plugins'), str(ROOT / 'mpv-channel'), str(ROOT)]
from package_split import validate_metadata, verify_plugin  # noqa: E402
from package_channel import member_table, raw_json, zip_members  # noqa: E402
from package_subtitles import bump_version, seal  # noqa: E402
from cryptography.hazmat.primitives import hashes  # noqa: E402
from cryptography.hazmat.primitives.asymmetric import padding  # noqa: E402
from cryptography.hazmat.primitives.serialization import Encoding, pkcs12  # noqa: E402

LOCK = json.loads((ROOT / 'native-d' / 'source-lock.json').read_text())
ARCHIVE = Path('/root/archive/kore-own-stage1')
TARGET_MEMBER = 'lib/arm64-v8a/libmpvjni.so'


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument('--lib', default=str(ROOT / 'out' / 'upstream-build20-20261217' / 'phaseD' / 'libmpvjni.so'))
    parser.add_argument('--out', default=str(ROOT / 'out' / 'upstream-build20-20261217' / 'phaseD'))
    args = parser.parse_args(argv)
    out = Path(args.out)
    built = Path(args.lib).read_bytes()
    root = (ARCHIVE / 'payload-root.key').read_bytes()
    signer = json.loads((ARCHIVE / 'signer-public.json').read_text())['certificate_sha256']

    baseline_path = ROOT / LOCK['baseline']['pluginPath']
    baseline = baseline_path.read_bytes()
    if sha(baseline) != LOCK['baseline']['pluginSha256']:
        raise SystemExit('baseline plugin digest mismatch')
    meta, members = verify_plugin(baseline, root, signer)
    if (meta['pluginId'], meta['pluginVersion']) != ('mpv', '1.0.9'):
        raise SystemExit('expected mpv 1.0.9 baseline')

    rebuilt = dict(members)
    rebuilt[TARGET_MEMBER] = built
    changed = sorted(name for name in rebuilt if members.get(name) != rebuilt[name])
    if changed != [TARGET_MEMBER]:
        raise SystemExit('unexpected member changes: ' + repr(changed))

    key, cert, _ = pkcs12.load_key_and_certificates(
        (ARCHIVE / 'kore-own.keystore').read_bytes(),
        (ARCHIVE / 'keystore-password.txt').read_bytes().strip())
    if sha(cert.public_bytes(Encoding.DER)) != signer:
        raise SystemExit('signing certificate differs from the fixed identity')

    plain = zip_members(rebuilt)
    info = copy.deepcopy(meta)
    info.update(pluginVersion=bump_version(meta['pluginVersion']),
                contentSha256=sha(plain), files=member_table(rebuilt))
    cipher, payload = seal(root, plain, 'mpv', 'arm64-v8a', info['guardSha256'])
    info['payload'].update(payload)
    validate_metadata(info)
    raw_meta = raw_json(info)
    raw = zip_members({'plugin.json': raw_meta,
                       'plugin.sig': key.sign(raw_meta, padding.PKCS1v15(), hashes.SHA256()),
                       'payload.kpg': cipher})

    verified, decoded = verify_plugin(raw, root, signer)
    if verified != info or decoded != rebuilt:
        raise SystemExit('sealed plugin read-back differs from the rebuilt members')
    if decoded[TARGET_MEMBER] != built:
        raise SystemExit('read-back libmpvjni.so differs from the built library')

    target = out / ('mpv-arm64-v8a-own-%s.koreplugin' % info['pluginVersion'])
    target.write_bytes(raw)
    record = {
        'schemaVersion': 1,
        'phase': 'D (S3 native / JNI)',
        'baseline': {'file': baseline_path.name, 'sha256': sha(baseline), 'pluginVersion': meta['pluginVersion']},
        'output': {'file': target.name, 'sha256': sha(raw), 'bytes': len(raw),
                   'pluginVersion': info['pluginVersion'], 'contentSha256': info['contentSha256']},
        'changedMembers': changed,
        'memberSha256': {name: sha(data) for name, data in sorted(rebuilt.items())},
        'readBack': {'verified': True, 'members': len(decoded), 'payloadSha256': info['payload']['sha256'],
                     'payloadSize': info['payload']['size']},
        'unchangedMembers': len(rebuilt) - 1,
        'deviceTestsExecuted': False,
    }
    (out / 'package-record.json').write_text(json.dumps(record, indent=1, ensure_ascii=False) + '\n')
    print('PACKAGE_MPV_PASS file=%s sha256=%s bytes=%d version=%s' % (
        target.name, sha(raw), len(raw), info['pluginVersion']))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
