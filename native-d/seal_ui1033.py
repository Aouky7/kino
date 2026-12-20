#!/usr/bin/env python3
"""Seal UI 1.0.33 on top of the phase2 UI 1.0.28: mpv.conf block, MPV renderer option, render label.

Rebuild steps (details in reports/upstream-build20-20261215/ui1033.md):

  baksmali d <phase2 ui 1.0.28 classes.dex> -o ui-smali -j 4
  cp native-d/mpvconf/smali/com/github/tvbox/osc/mobile/ui/settings/*.smali ui-smali/com/github/tvbox/osc/mobile/ui/settings/
  # MpvDecoderSettings.render: after the SettingsBlock call insert
  #   invoke-static {p0}, L.../MpvRendererSettings;->render(Landroidx/compose/runtime/Composer;)V
  #   invoke-static {p0}, L.../MpvConfSettings;->render(Landroidx/compose/runtime/Composer;)V
  # PlaybackSettingScreenKt: const-string v2, "Exo \u6e32\u67d3\u65b9\u5f0f" -> "\u6e32\u67d3\u65b9\u5f0f"
  smali assemble -a 26 -j 4 -o ui-new.dex ui-smali
  python3 -B native-d/seal_ui1033.py --baseline <ui 1.0.28>.koreplugin --dex ui-new.dex

The baseline is the phase2 1.0.28 package (plugin SHA-256 489c6e77..., DEX 0de3c571...).
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [
    str(ROOT / 'mpv-channel' / 'open-plugins'),
    str(ROOT / 'mpv-channel'),
    str(ROOT),
    str(ROOT / 'tools'),
]
from package_split import validate_metadata, verify_plugin  # noqa: E402
from package_channel import (  # noqa: E402
    member_table, packed_symbols, raw_json, unpacked_symbols, zip_members,
)
from package_subtitles import bump_version, dex_facts, seal  # noqa: E402
from package_build13 import actual_exports  # noqa: E402
from cryptography.hazmat.primitives import hashes  # noqa: E402
from cryptography.hazmat.primitives.asymmetric import padding  # noqa: E402
from cryptography.hazmat.primitives.serialization import Encoding, pkcs12  # noqa: E402

ARCHIVE = Path('/root/archive/kore-own-stage1')
BASELINE_SHA = '489c6e7780df5bfb31dea685beab28d85d533ac63cc8a3cc5edd569db4c10ee0'
VERSION = '1.0.33'


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--baseline', required=True, help='phase2 UI 1.0.28 .koreplugin')
    parser.add_argument('--dex', required=True, help='patched classes.dex')
    parser.add_argument('--out', default=str(ROOT / 'out' / 'upstream-build20-20261217' / 'ui1033'))
    parser.add_argument('--version', default=VERSION)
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

    baseline = Path(args.baseline).read_bytes()
    if sha(baseline) != BASELINE_SHA:
        raise SystemExit('baseline digest mismatch: %s' % sha(baseline))
    meta, members = verify_plugin(baseline, root, signer)
    dex = Path(args.dex).read_bytes()
    rebuilt = dict(members)
    rebuilt['classes.dex'] = dex
    changed = sorted(k for k in rebuilt if members.get(k) != rebuilt[k])
    if changed != ['classes.dex']:
        raise SystemExit('unexpected member changes: %r' % changed)
    facts = dex_facts(dex, 'ui')
    declared = unpacked_symbols(meta['compatibility']['exports'])
    missing = declared - actual_exports(set(facts['symbols']))
    if missing:
        raise SystemExit('exports no longer satisfied (%d missing)' % len(missing))

    plain = zip_members(rebuilt)
    info = copy.deepcopy(meta)
    info.update(
        pluginVersion=bump_version(meta['pluginVersion'], args.version),
        contentSha256=sha(plain),
        files=member_table(rebuilt),
    )
    cipher, payload = seal(root, plain, 'ui', 'arm64-v8a', info['guardSha256'])
    info['payload'].update(payload)
    validate_metadata(info)
    raw_meta = raw_json(info)
    raw = zip_members({
        'plugin.json': raw_meta,
        'plugin.sig': key.sign(raw_meta, padding.PKCS1v15(), hashes.SHA256()),
        'payload.kpg': cipher,
    })
    verified, decoded = verify_plugin(raw, root, signer)
    if verified != info or decoded != rebuilt:
        raise SystemExit('sealed read-back differs for ui')

    target = out / ('ui-arm64-v8a-own-%s.koreplugin' % info['pluginVersion'])
    target.write_bytes(raw)
    record = {
        'label': 'ui',
        'file': target.name,
        'sha256': sha(raw),
        'bytes': len(raw),
        'pluginVersion': info['pluginVersion'],
        'contentSha256': info['contentSha256'],
        'payloadSha256': info['payload']['sha256'],
        'changedMembers': changed,
        'dexSha256': sha(dex),
        'dexBytes': len(dex),
        'baseline': {'file': Path(args.baseline).name, 'sha256': BASELINE_SHA},
    }
    (out / 'package-record.json').write_text(
        json.dumps({'schemaVersion': 1, 'plugins': [record]}, indent=1, ensure_ascii=False) + '\n')
    print('SEAL_PASS %s sha256=%s bytes=%d' % (record['file'], record['sha256'], record['bytes']))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())