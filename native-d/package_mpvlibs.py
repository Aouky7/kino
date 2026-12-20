#!/usr/bin/env python3
"""Phase D: seal the source-built mpv core libraries into the MPV plugin.

Replaces lib/arm64-v8a/libmpv.so, libmpvffm.so and libmpv_cxx_rt.so inside
mpv 1.1.3 and re-seals it as 1.1.4, then reads the payload back.

Usage:
  python3 -B native-d/package_mpvlibs.py [--dir PATH] [--out DIR]
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'mpv-channel' / 'open-plugins'), str(ROOT / 'mpv-channel'), str(ROOT), str(ROOT / 'tools')]
from package_split import validate_metadata, verify_plugin  # noqa: E402
from package_channel import member_table, packed_symbols, raw_json, unpacked_symbols, zip_members  # noqa: E402
from package_subtitles import bump_version, dex_facts, seal  # noqa: E402
from package_build13 import actual_exports  # noqa: E402
from cryptography.hazmat.primitives import hashes  # noqa: E402
from cryptography.hazmat.primitives.asymmetric import padding  # noqa: E402
from cryptography.hazmat.primitives.serialization import Encoding, pkcs12  # noqa: E402

ARCHIVE = Path('/root/archive/kore-own-stage1')
BASELINE = ROOT / 'out' / 'upstream-build20-20261217' / 'mpvpass' / 'mpv-arm64-v8a-own-1.1.3.koreplugin'
BASELINE_SHA = 'c17e7248acfcc75c846186852747433e8b093de4bef67c2049b7f9bd009ec610'
OUT = ROOT / 'out' / 'upstream-build20-20261217' / 'phaseD-mpvcore'
MEMBERS = {
    'lib/arm64-v8a/libmpv.so': '/tmp/rev-kore-d/mpvlib/out/libmpv.so',
    'lib/arm64-v8a/libmpvffm.so': '/tmp/rev-kore-d/mpvlib/out/libmpvffm.so',
    'lib/arm64-v8a/libmpv_cxx_rt.so': '/tmp/rev-kore-d/mpvlib/out/libmpv_cxx_rt.so',
}


def sha(data) -> str:
    if isinstance(data, str):
        data = data.encode()
    return hashlib.sha256(data).hexdigest()


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', default=str(OUT))
    parser.add_argument('-v', '--version', default='1.1.4')
    parser.add_argument('--only', default='', help='comma separated member basenames to replace')
    args = parser.parse_args(argv)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    root = (ARCHIVE / 'payload-root.key').read_bytes()
    signer = json.loads((ARCHIVE / 'signer-public.json').read_text())['certificate_sha256']
    key, cert, _ = pkcs12.load_key_and_certificates(
        (ARCHIVE / 'kore-own.keystore').read_bytes(),
        (ARCHIVE / 'keystore-password.txt').read_bytes().strip())
    if sha(cert.public_bytes(Encoding.DER)) != signer:
        raise SystemExit('signing certificate differs')

    baseline = BASELINE.read_bytes()
    if sha(baseline) != BASELINE_SHA:
        raise SystemExit('baseline digest mismatch')
    meta, members = verify_plugin(baseline, root, signer)

    rebuilt = dict(members)
    changed = []
    only = {v.strip() for v in args.only.split(',') if v.strip()}
    for name, path in MEMBERS.items():
        if only and name.rsplit('/', 1)[-1] not in only:
            continue
        data = Path(path).read_bytes()
        if name not in rebuilt:
            raise SystemExit('member missing in baseline: ' + name)
        if rebuilt[name] != data:
            changed.append(name)
        rebuilt[name] = data
    if not changed:
        raise SystemExit('no member changed')

    facts = dex_facts(rebuilt['classes.dex'], 'mpv')
    plain = zip_members(rebuilt)
    info = copy.deepcopy(meta)
    info.update(pluginVersion=bump_version(meta['pluginVersion'], args.version),
                contentSha256=sha(plain), files=member_table(rebuilt))
    info['compatibility']['exports'] = packed_symbols(actual_exports(set(facts['symbols'])))
    cipher, payload = seal(root, plain, 'mpv', 'arm64-v8a', info['guardSha256'])
    info['payload'].update(payload)
    validate_metadata(info)
    raw_meta = raw_json(info)
    raw = zip_members({'plugin.json': raw_meta,
                       'plugin.sig': key.sign(raw_meta, padding.PKCS1v15(), hashes.SHA256()),
                       'payload.kpg': cipher})
    verified, decoded = verify_plugin(raw, root, signer)
    if verified != info or decoded != rebuilt:
        raise SystemExit('sealed read-back differs')

    target = out / ('mpv-arm64-v8a-own-%s.koreplugin' % info['pluginVersion'])
    target.write_bytes(raw)
    record = {
        'label': 'mpv', 'file': target.name, 'sha256': sha(raw), 'bytes': len(raw),
        'pluginVersion': info['pluginVersion'], 'contentSha256': info['contentSha256'],
        'payloadSha256': info['payload']['sha256'], 'changedMembers': sorted(changed),
        'members': {n: {'sha256': sha(d), 'bytes': len(d)} for n, d in MEMBERS.items() if True},
        'baseline': {'file': BASELINE.name, 'sha256': BASELINE_SHA},
    }
    (out / 'package-record.json').write_text(json.dumps(record, indent=1, ensure_ascii=False) + '\n')
    print('MPVCORE_PACKAGE_PASS %s sha256=%s bytes=%d changed=%s'
          % (target.name, record['sha256'], record['bytes'], ','.join(sorted(changed))))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
