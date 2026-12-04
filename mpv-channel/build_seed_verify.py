#!/usr/bin/env python3
"""Verification build: bump only the UI plugin version so seeding must refresh it."""
import base64
import copy
import hashlib
import hmac
import io
import json
import os
import re
import subprocess
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.serialization import Encoding, pkcs12

PROJECT = Path('/root/workspace/kore-own-stage1/.agents/worktrees/add-mpv-channel/mpv-channel')
sys.path.insert(0, str(PROJECT.parent))
sys.path.insert(0, str(PROJECT))

ARCHIVE = Path('/root/archive/kore-own-stage1')
PACKAGE = 'com.koreplay.ownapp'
MANIFEST = 'assets/koreplay/protection.json'
SIGNATURE = 'assets/koreplay/protection.sig'
V7 = PROJECT/'out/decoder-candidate/Kore-Own-MPV-arm64-20261204-151340.apk'
NEW_VERSION = '1.0.18'
OUT = PROJECT/'out/decoder-candidate'
REPORTS = PROJECT/'reports/decoder'
STAGING = Path('/tmp/rev-kore-v5-fix/staging7b')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def raw_json(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(',', ':')).encode()


def zip_members(members):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, 'w', zipfile.ZIP_DEFLATED, compresslevel=3) as package:
        for name, data in sorted(members.items()):
            package.writestr(name, data)
    return stream.getvalue()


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
    root_key = (ARCHIVE/'payload-root.key').read_bytes()
    key_id = sha(root_key)

    def sign(data):
        signature = key.sign(data, padding.PKCS1v15(), hashes.SHA256())
        cert.public_key().verify(signature, data, padding.PKCS1v15(), hashes.SHA256())
        return signature

    def seal(plain, plugin_id, abi, guard=None):
        material = f'{PACKAGE}|own-plugin-v1|{plugin_id}|{abi}|{sha(plain)}'.encode()
        aes_key = hmac.digest(root_key, material, 'sha256')
        aad = f'{PACKAGE}|plugin-v2|{plugin_id}|{abi}|{key_id}'
        if guard is not None:
            aad += '|' + guard
        iv = os.urandom(12)
        encrypted = AESGCM(aes_key).encrypt(iv, plain, aad.encode())
        assert AESGCM(aes_key).decrypt(iv, encrypted, aad.encode()) == plain
        return encrypted, {'size': len(encrypted), 'sha256': sha(encrypted), 'plainSha256': sha(plain),
                           'iv': base64.b64encode(iv).decode()}

    with zipfile.ZipFile(V7) as base:
        blobs = {i.filename: base.read(i) for i in base.infolist() if not excluded(i.filename)}
        host = json.loads(base.read(MANIFEST))
        cert.public_key().verify(base.read(SIGNATURE), base.read(MANIFEST), padding.PKCS1v15(), hashes.SHA256())

    path = 'assets/kore-own/plugins/ui-arm64-v8a.koreplugin'
    with zipfile.ZipFile(io.BytesIO(blobs[path])) as package:
        meta = json.loads(package.read('plugin.json'))
        payload = package.read('payload.kpg')
    abi, = meta['abis']
    aes_key = hmac.digest(root_key, f'{PACKAGE}|own-plugin-v1|ui|{abi}|{meta["contentSha256"]}'.encode(), 'sha256')
    aad = f'{PACKAGE}|plugin-v2|ui|{abi}|{key_id}'
    if meta.get('guardSha256'):
        aad += '|' + meta['guardSha256']
    plain = AESGCM(aes_key).decrypt(base64.b64decode(meta['payload']['iv']), payload, aad.encode())
    assert sha(plain) == meta['payload']['plainSha256']

    meta = copy.deepcopy(meta)
    meta['pluginVersion'] = NEW_VERSION
    encrypted, info = seal(plain, 'ui', abi, meta['guardSha256'])
    meta['payload'].update(info)
    raw = raw_json(meta)
    container = zip_members({'plugin.json': raw, 'plugin.sig': sign(raw), 'payload.kpg': encrypted})
    before = len(blobs[path])
    blobs[path] = container
    print('container size before/after:', before, len(container))

    for row in host['plugins']:
        if row.get('id') == 'ui' and row.get('abi') == 'arm64-v8a':
            row.update({'size': len(encrypted), 'sha256': sha(encrypted), 'plainSha256': sha(plain),
                        'iv': base64.b64encode(base64.b64decode(meta['payload']['iv'])).decode()})

    old_groups = {row['path']: row.get('capability', 'host') for row in host['files']}
    host['files'] = [{**row, 'capability': old_groups.get(row['path'], 'host')} for row in member_table(blobs)]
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
    report = {'apk': str(apk), 'apkSha256': sha(apk.read_bytes()), 'uiVersion': NEW_VERSION,
              'uiContainerSha256': sha(container), 'containerSize': len(container)}
    (REPORTS/'build-record-v7b.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
