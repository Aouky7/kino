#!/usr/bin/env python3
"""Phase D: seal the source-built FFmpeg libraries into the media3 plugin.

Replaces the seven libav*/libsw* members inside media3 1.0.9 and re-seals it as
1.0.10, then reads the payload back. The Kore-private libffmpegJNI bridge and
libkoreDovi/librtmp-jni stay untouched (no public source).

Usage:
  python3 -B native-d/package_media3ffmpeg.py [--dir PATH] [--out DIR]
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
BASELINE = ROOT / 'out' / 'upstream-build20-20261217' / 'phase2-final1' / 'release20' / 'media3-arm64-v8a-own-1.0.9.koreplugin'
BASELINE_SHA = 'bd55aa3cbb209f4ee5205205101b719fcf692a18a67577286007e7a8a168a2d1'
OUT = ROOT / 'out' / 'upstream-build20-20261217' / 'phaseD-media3ffmpeg'
LIBDIR = Path('/tmp/rev-kore-m3/work/prefix/lib')
MEMBERS = {
    'lib/arm64-v8a/libavcodec.so': LIBDIR / 'libavcodec.so',
    'lib/arm64-v8a/libavdevice.so': LIBDIR / 'libavdevice.so',
    'lib/arm64-v8a/libavfilter.so': LIBDIR / 'libavfilter.so',
    'lib/arm64-v8a/libavformat.so': LIBDIR / 'libavformat.so',
    'lib/arm64-v8a/libavutil.so': LIBDIR / 'libavutil.so',
    'lib/arm64-v8a/libswresample.so': LIBDIR / 'libswresample.so',
    'lib/arm64-v8a/libswscale.so': LIBDIR / 'libswscale.so',
}


def sha(data) -> str:
    if isinstance(data, str):
        data = data.encode()
    return hashlib.sha256(data).hexdigest()


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', default=str(OUT))
    parser.add_argument('-v', '--version', default='1.0.10')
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
    for name, path in MEMBERS.items():
        data = Path(path).read_bytes()
        if name not in rebuilt:
            raise SystemExit('member missing in baseline: ' + name)
        if rebuilt[name] != data:
            changed.append(name)
        rebuilt[name] = data
    if not changed:
        raise SystemExit('no member changed')

    facts = dex_facts(rebuilt['classes.dex'], 'media3')
    plain = zip_members(rebuilt)
    info = copy.deepcopy(meta)
    info.update(pluginVersion=bump_version(meta['pluginVersion'], args.version),
                contentSha256=sha(plain), files=member_table(rebuilt))
    info['compatibility']['exports'] = packed_symbols(actual_exports(set(facts['symbols'])))
    cipher, payload = seal(root, plain, 'media3', 'arm64-v8a', info['guardSha256'])
    info['payload'].update(payload)
    validate_metadata(info)
    raw_meta = raw_json(info)
    raw = zip_members({'plugin.json': raw_meta,
                       'plugin.sig': key.sign(raw_meta, padding.PKCS1v15(), hashes.SHA256()),
                       'payload.kpg': cipher})
    verified, decoded = verify_plugin(raw, root, signer)
    if verified != info or decoded != rebuilt:
        raise SystemExit('sealed read-back differs')

    target = out / ('media3-arm64-v8a-own-%s.koreplugin' % info['pluginVersion'])
    target.write_bytes(raw)
    record = {
        'label': 'media3', 'file': target.name, 'sha256': sha(raw), 'bytes': len(raw),
        'pluginVersion': info['pluginVersion'], 'contentSha256': info['contentSha256'],
        'payloadSha256': info['payload']['sha256'], 'changedMembers': sorted(changed),
        'members': {n: {'sha256': sha(d), 'bytes': len(d)} for n, d in rebuilt.items()},
        'fixedInputs': ['lib/arm64-v8a/libffmpegJNI.so', 'lib/arm64-v8a/libkoreDovi.so', 'lib/arm64-v8a/librtmp-jni.so'],
        'baseline': {'file': BASELINE.name, 'sha256': BASELINE_SHA},
    }
    (out / 'package-record.json').write_text(json.dumps(record, indent=1, ensure_ascii=False) + '\n')
    print('MEDIA3_PACKAGE_PASS %s sha256=%s bytes=%d changed=%s'
          % (target.name, record['sha256'], record['bytes'], ','.join(sorted(changed))))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
