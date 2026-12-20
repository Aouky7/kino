#!/usr/bin/env python3
"""Seal the gpu-next renderer option: UI 1.0.31 (renderer block) and MPV 1.1.2 (vo=gpu-next)."""
from __future__ import annotations
import argparse, copy, hashlib, json, sys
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
OUT = ROOT / 'out' / 'upstream-build20-20261217' / 'mpvrenderer'
JOBS = {
    'ui': {'baseline': 'out/upstream-build20-20261217/phaseB-release/ui-arm64-v8a-own-1.0.28.koreplugin',
           'baselineSha': '61843bb2d383fc3ade681b1a7c82725f43fe5f88de51c54a5a676a936cb93659',
           'version': '1.0.31', 'dex': '/tmp/rev-kore-mc/ui-new3.dex'},
    'mpv': {'baseline': 'out/upstream-build20-20261217/mpv120/mpv-arm64-v8a-own-1.1.0.koreplugin',
            'baselineSha': '5a87835e87ff78167a8858c8e126dc99f0d40cdcdf41e5f6221d4be2e434301f',
            'version': '1.1.2', 'dex': '/tmp/rev-kore-mc/adapter/dex/classes.dex'},
}


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def seal_one(label, spec, root, signer, key, cert, out: Path):
    baseline = (ROOT / spec['baseline']).read_bytes()
    if sha(baseline) != spec['baselineSha']:
        raise SystemExit('baseline digest mismatch: ' + label)
    meta, members = verify_plugin(baseline, root, signer)
    dex = Path(spec['dex']).read_bytes()
    rebuilt = dict(members)
    rebuilt['classes.dex'] = dex
    changed = sorted(k for k in rebuilt if members.get(k) != rebuilt[k])
    if changed != ['classes.dex']:
        raise SystemExit('unexpected member changes for %s: %r' % (label, changed))
    facts = dex_facts(dex, label)
    if label != 'mpv' and not unpacked_symbols(meta['compatibility']['exports']) <= actual_exports(set(facts['symbols'])):
        raise SystemExit('exports no longer satisfied for ' + label)
    plain = zip_members(rebuilt)
    info = copy.deepcopy(meta)
    info.update(pluginVersion=bump_version(meta['pluginVersion'], spec['version']),
                contentSha256=sha(plain), files=member_table(rebuilt))
    if label == 'mpv':
        # Rebuilt adapter DEX: synthetic access$ names shift, so exports follow the new DEX.
        info['compatibility']['exports'] = packed_symbols(actual_exports(set(facts['symbols'])))
    cipher, payload = seal(root, plain, label, 'arm64-v8a', info['guardSha256'])
    info['payload'].update(payload)
    validate_metadata(info)
    raw_meta = raw_json(info)
    raw = zip_members({'plugin.json': raw_meta,
                       'plugin.sig': key.sign(raw_meta, padding.PKCS1v15(), hashes.SHA256()),
                       'payload.kpg': cipher})
    verified, decoded = verify_plugin(raw, root, signer)
    if verified != info or decoded != rebuilt:
        raise SystemExit('sealed read-back differs for ' + label)
    target = out / ('%s-arm64-v8a-own-%s.koreplugin' % (label, info['pluginVersion']))
    target.write_bytes(raw)
    return {'label': label, 'file': target.name, 'sha256': sha(raw), 'bytes': len(raw),
            'pluginVersion': info['pluginVersion'], 'contentSha256': info['contentSha256'],
            'payloadSha256': info['payload']['sha256'], 'changedMembers': changed,
            'dexSha256': sha(dex), 'dexBytes': len(dex),
            'baseline': {'file': Path(spec['baseline']).name, 'sha256': spec['baselineSha']}}


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', default=str(OUT))
    args = parser.parse_args(argv)
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    root = (ARCHIVE / 'payload-root.key').read_bytes()
    signer = json.loads((ARCHIVE / 'signer-public.json').read_text())['certificate_sha256']
    key, cert, _ = pkcs12.load_key_and_certificates(
        (ARCHIVE / 'kore-own.keystore').read_bytes(),
        (ARCHIVE / 'keystore-password.txt').read_bytes().strip())
    if sha(cert.public_bytes(Encoding.DER)) != signer:
        raise SystemExit('signing certificate differs')
    records = [seal_one(label, spec, root, signer, key, cert, out) for label, spec in JOBS.items()]
    (out / 'package-record.json').write_text(json.dumps({'schemaVersion': 1, 'plugins': records}, indent=1, ensure_ascii=False) + '\n')
    for r in records:
        print('MPVCONF_PACKAGE_PASS %s %s sha256=%s bytes=%d' % (r['label'], r['file'], r['sha256'], r['bytes']))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
