#!/usr/bin/env python3
"""Repack with content-addressed plugin seeding (classes2.dex patch)."""
import base64
import hashlib
import io
import json
import re
import subprocess
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives.serialization import Encoding, pkcs12

PROJECT = Path('/root/workspace/kore-own-stage1/.agents/worktrees/add-mpv-channel/mpv-channel')
sys.path.insert(0, str(PROJECT.parent))
sys.path.insert(0, str(PROJECT))
from binary_patch import valid_dex
from verify_dex_order import violations
from package_channel import dex_symbols

ARCHIVE = Path('/root/archive/kore-own-stage1')
PACKAGE = 'com.koreplay.ownapp'
MANIFEST = 'assets/koreplay/protection.json'
SIGNATURE = 'assets/koreplay/protection.sig'
BASE = Path('/sdcard/Download/DSH-Go/kore-own-mpv/decoder-release/Kore-Own-MPV-arm64-20261204-144922.apk')
V6 = PROJECT/'out/decoder-candidate/Kore-Own-MPV-arm64-20261204-151500.apk'
NEW_DEX2 = Path('/tmp/rev-kore-v5-fix/host2/classes-new2.dex')
OUT = PROJECT/'out/decoder-candidate'
REPORTS = PROJECT/'reports/decoder'
STAGING = Path('/tmp/rev-kore-v5-fix/staging8')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def raw_json(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(',', ':')).encode()


def member_table(members):
    return [{'path': n, 'size': len(d), 'sha256': sha(d)} for n, d in sorted(members.items())]


def excluded(name):
    return (name.endswith('/') or name in [MANIFEST, SIGNATURE, 'META-INF/MANIFEST.MF']
            or bool(re.match(r'^META-INF/.*\.(SF|RSA|DSA|EC)$', name, re.I)))


def main():
    signer = json.loads((ARCHIVE/'signer-public.json').read_text())
    key, cert, _ = pkcs12.load_key_and_certificates((ARCHIVE/'kore-own.keystore').read_bytes(),
                                                   (ARCHIVE/'keystore-password.txt').read_bytes().strip())
    certificate = cert.public_bytes(Encoding.DER)
    assert sha(certificate) == signer['certificate_sha256']

    def sign(data):
        signature = key.sign(data, padding.PKCS1v15(), hashes.SHA256())
        cert.public_key().verify(signature, data, padding.PKCS1v15(), hashes.SHA256())
        return signature

    new2 = NEW_DEX2.read_bytes()
    assert valid_dex(new2) and violations(new2)['violations'] == 0

    with zipfile.ZipFile(V6) as base:
        blobs = {i.filename: base.read(i) for i in base.infolist() if not excluded(i.filename)}
        host = json.loads(base.read(MANIFEST))
        cert.public_key().verify(base.read(SIGNATURE), base.read(MANIFEST), padding.PKCS1v15(), hashes.SHA256())
    old2 = blobs['classes2.dex']
    before, after = dex_symbols(old2), dex_symbols(new2)
    removed = sorted(before - after)
    assert all('->stale(' in r or '->intact(' in r for r in removed), removed
    added = sorted(after - before)
    assert 1 <= len(added) <= 2 and all('intact(' in r or 'streamSha(' in r for r in added), added
    blobs['classes2.dex'] = new2

    old_groups = {row['path']: row.get('capability', 'host') for row in host['files']}
    host['files'] = [{**row, 'capability': old_groups.get(row['path'], 'host')} for row in member_table(blobs)]
    host['ownBuild'].update({'stage': 2, 'feature': 'mpv-decoder-seed-v3', 'pluginSeed': 'own-mpv-decoder-v7'})
    raw = raw_json(host)
    blobs[MANIFEST], blobs[SIGNATURE] = raw, sign(raw)

    STAGING.mkdir(parents=True, exist_ok=True)
    unsigned, aligned = STAGING/'unsigned.apk', STAGING/'aligned.apk'
    with zipfile.ZipFile(unsigned, 'w', zipfile.ZIP_DEFLATED, compresslevel=3) as package:
        for name, data in blobs.items():
            package.writestr(name, data, compress_type=zipfile.ZIP_STORED if name.startswith('assets/kore-own/plugins/') else zipfile.ZIP_DEFLATED)
    subprocess.run(['zipalign', '-f', '-p', '4', str(unsigned), str(aligned)], check=True)
    stamp = datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')
    apk = OUT/f'Kore-Own-MPV-arm64-{stamp}.apk'
    subprocess.run(['apksigner', 'sign', '--ks', str(ARCHIVE/'kore-own.keystore'), '--ks-type', 'PKCS12',
                    '--ks-pass', 'file:' + str(ARCHIVE/'keystore-password.txt'), '--ks-key-alias', 'kore-own',
                    '--v1-signing-enabled', 'true', '--v2-signing-enabled', 'true', '--v3-signing-enabled', 'true',
                    '--v4-signing-enabled', 'false', '--out', str(apk), str(aligned)], check=True)
    signature = subprocess.run(['apksigner', 'verify', '--verbose', '--print-certs', str(apk)],
                               check=True, text=True, capture_output=True).stdout
    assert 'Verified using v2 scheme (APK Signature Scheme v2): true' in signature
    assert 'Verified using v3 scheme (APK Signature Scheme v3): true' in signature
    (REPORTS/'apk-signature-v8.txt').write_text(signature)

    with zipfile.ZipFile(apk) as check:
        again = json.loads(check.read(MANIFEST))
        cert.public_key().verify(check.read(SIGNATURE), check.read(MANIFEST), padding.PKCS1v15(), hashes.SHA256())
        entry = [r for r in again['files'] if r['path'] == 'classes2.dex'][0]
        assert entry['sha256'] == sha(new2)
    report = {'apk': str(apk), 'apkSha256': sha(apk.read_bytes()), 'bytes': apk.stat().st_size,
              'baseline': str(V6), 'classes2Before': sha(old2), 'classes2After': sha(new2),
              'addedMethods': added, 'feature': 'mpv-decoder-seed-v3', 'deviceTestsExecuted': False}
    (REPORTS/'build-record-v8.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(report, ensure_ascii=False, indent=2), flush=True)


if __name__ == '__main__':
    main()
