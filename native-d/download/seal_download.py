#!/usr/bin/env python3
"""Seal the download extension plugin from its DEX using the host's own plugin format."""
import argparse, base64, hashlib, json, sys, zipfile
from pathlib import Path

ROOT = Path('/root/workspace/kore-dl/kore-own')
sys.path[:0] = [str(ROOT / 'mpv-channel/open-plugins'), str(ROOT / 'mpv-channel'), str(ROOT / 'tools'), str(ROOT)]
from package_split import verify_plugin, validate_metadata
from package_channel import member_table, packed_symbols, raw_json, unpacked_symbols, zip_members
from package_subtitles import seal, dex_facts, symbol_id
from package_build13 import actual_exports
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives.serialization import Encoding, pkcs12

ARCHIVE = Path('/root/archive/kore-own-stage1')
PACKAGE = 'com.koreplay.ownapp'
SIGNER = 'dc00781f56d0d448d54a156594604a5866a254cd06b0a31bcf7164c2c504579d'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--host', default='/root/workspace/kore-dl/inputs/Kore-Own-build20-arm64.apk')
    ap.add_argument('--dex', default='/root/workspace/kore-dl/download-plugin/build/dex/classes.dex')
    ap.add_argument('--out', default='/root/workspace/kore-dl/out/download')
    ap.add_argument('--version', default='1.0.0')
    ap.add_argument('--host-version', type=int, default=1006002)
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    root = (ARCHIVE / 'payload-root.key').read_bytes()
    key, cert, _ = pkcs12.load_key_and_certificates(
        (ARCHIVE / 'kore-own.keystore').read_bytes(),
        (ARCHIVE / 'keystore-password.txt').read_bytes().strip())
    assert sha(cert.public_bytes(Encoding.DER)) == SIGNER
    apk = zipfile.ZipFile(args.host)
    host = json.loads(apk.read('assets/koreplay/protection.json'))
    guard = sha(apk.read('lib/arm64-v8a/libmobile_guard.so'))
    dex = Path(args.dex).read_bytes()
    facts = dex_facts(dex, 'download')
    own = actual_exports(facts['symbols'])
    external = {symbol_id(r) for r in facts['references']} - {symbol_id(r) for r in own}
    host_exports = unpacked_symbols(host['pluginSystem']['exports'])
    imports = sorted(r for r in host_exports if symbol_id(r) in external)
    members = {'classes.dex': dex}
    plain = zip_members(members)
    meta = {
        'schema': 2,
        'applicationId': PACKAGE,
        'contentSha256': sha(plain),
        'builtWithHostVersion': args.host_version,
        'variant': 'universal',
        'pluginId': 'download',
        'pluginVersion': args.version,
        'compatibility': {
            'hostApiMin': 1, 'hostApiMax': 1, 'pluginApi': 1,
            'keyId': sha(root),
            'exports': packed_symbols(own),
            'imports': {'host': packed_symbols(imports)},
            'resources': packed_symbols([]),
        },
        'signerSha256': SIGNER,
        'guardSha256': guard,
        'batchId': host.get('batchId', ''),
        'signingCertificate': base64.b64encode(cert.public_bytes(Encoding.DER)).decode(),
        'payload': {'path': 'payload.kpg'},
        'abis': ['arm64-v8a'],
        'files': member_table(members),
        'kind': 'extension',
        'title': '下载',
        'description': '离线下载与下载管理（直链、HLS、断点续传）',
        'requires': ['ui'],
        'capabilities': [],
        'category': 'extension',
        'displayOrder': 30,
    }
    cipher, payload = seal(root, plain, 'download', 'arm64-v8a', guard)
    meta['payload'].update(payload)
    validate_metadata(meta)
    raw_meta = raw_json(meta)
    raw = zip_members({
        'plugin.json': raw_meta,
        'plugin.sig': key.sign(raw_meta, padding.PKCS1v15(), hashes.SHA256()),
        'payload.kpg': cipher,
    })
    verified, decoded = verify_plugin(raw, root, SIGNER)
    assert verified == meta and decoded == members
    target = out / ('download-arm64-v8a-own-%s.koreplugin' % args.version)
    target.write_bytes(raw)
    (out / 'package-record.json').write_text(json.dumps({
        'file': target.name, 'bytes': len(raw), 'sha256': sha(raw), 'dexSha256': sha(dex),
        'pluginVersion': args.version, 'imports': len(imports), 'exports': len(own),
        'guardSha256': guard, 'hostExports': len(host_exports),
    }, indent=1, ensure_ascii=False) + '\n')
    print('SEAL_PASS', target.name, len(raw), sha(raw), 'dex', sha(dex), 'imports', len(imports))


if __name__ == '__main__':
    main()
