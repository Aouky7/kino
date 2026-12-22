#!/usr/bin/env python3
"""Repackage the Kino 1.6.0 host APK with the download service, new version and re-signed protection."""
import argparse
import base64
import hashlib
import json
import struct
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives.serialization import Encoding, pkcs12

ARCHIVE = Path('/root/archive/kore-own-stage1')
SIGNER = 'dc00781f56d0d448d54a156594604a5866a254cd06b0a31bcf7164c2c504579d'
PACKAGE = 'com.koreplay.ownapp'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--base', default='/root/workspace/kore-dl/inputs/Kore-Own-build20-arm64.apk')
    ap.add_argument('--manifest', required=True)
    ap.add_argument('--dex', required=True)
    ap.add_argument('--dex2', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--version-code', type=int, default=1006002)
    ap.add_argument('--version-name', default='1.6.1')
    args = ap.parse_args()

    base = Path(args.base)
    manifest = Path(args.manifest).read_bytes()
    dex = Path(args.dex).read_bytes()
    dex2 = Path(args.dex2).read_bytes()
    zin = zipfile.ZipFile(base)
    protection_raw = zin.read('assets/koreplay/protection.json')
    protection = json.loads(protection_raw)
    protection['versionCode'] = args.version_code
    protection['versionName'] = args.version_name
    if isinstance(protection.get('ownBuild'), dict):
        protection['ownBuild']['feature'] = 'build20-download'
    changed = {
        'AndroidManifest.xml': manifest,
        'classes.dex': dex,
        'classes2.dex': dex2,
    }
    entries = {e['path']: e for e in protection['files']}
    for path, data in changed.items():
        if path not in entries:
            raise SystemExit('protection list lacks ' + path)
        entries[path]['size'] = len(data)
        entries[path]['sha256'] = sha(data)
    protection_bytes = json.dumps(protection, ensure_ascii=False, separators=(',', ':')).encode()
    key, cert, _ = pkcs12.load_key_and_certificates(
        (ARCHIVE / 'kore-own.keystore').read_bytes(),
        (ARCHIVE / 'keystore-password.txt').read_bytes().strip())
    if sha(cert.public_bytes(Encoding.DER)) != SIGNER:
        raise SystemExit('certificate mismatch')
    sig = key.sign(protection_bytes, padding.PKCS1v15(), hashes.SHA256())
    if len(sig) != 384:
        raise SystemExit('unexpected signature size %d' % len(sig))

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    replacements = dict(changed)
    replacements['assets/koreplay/protection.json'] = protection_bytes
    replacements['assets/koreplay/protection.sig'] = sig

    tmp_zip = out.with_suffix('.unsigned.apk')
    with zipfile.ZipFile(tmp_zip, 'w') as zout:
        for info in zin.infolist():
            data = replacements.get(info.filename, zin.read(info.filename))
            zi = zipfile.ZipInfo(info.filename, info.date_time)
            zi.compress_type = info.compress_type
            zi.external_attr = info.external_attr
            zi.internal_attr = info.internal_attr
            zi.create_system = info.create_system
            zout.writestr(zi, data)
    aligned = out.with_suffix('.aligned.apk')
    subprocess.run(['zipalign', '-p', '-f', '4', str(tmp_zip), str(aligned)], check=True)
    cmd = ['apksigner', 'sign', '--ks', str(ARCHIVE / 'kore-own.keystore'),
           '--ks-pass', 'file:' + str(ARCHIVE / 'keystore-password.txt'),
           '--ks-key-alias', 'kore-own',
           '--v1-signing-enabled', 'false', '--v2-signing-enabled', 'true', '--v3-signing-enabled', 'true',
           '--out', str(out), str(aligned)]
    subprocess.run(cmd, check=True)
    print('APK', out, out.stat().st_size, sha(out.read_bytes()))
    print('DEX', sha(dex), sha(dex2))
    print('protection', len(protection_bytes), sha(protection_bytes), 'sig', sha(sig))


if __name__ == '__main__':
    main()
