#!/usr/bin/env python3
"""Repack the UI plugin with the modern-settings entry fix (engine >= 2)."""
import base64
import copy
import hashlib
import hmac
import io
import json
import os
import re
import shutil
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
from binary_patch import valid_dex
from verify_dex_order import violations
from package_channel import dex_symbols

ARCHIVE = Path('/root/archive/kore-own-stage1')
PACKAGE = 'com.koreplay.ownapp'
MANIFEST = 'assets/koreplay/protection.json'
SIGNATURE = 'assets/koreplay/protection.sig'
BASE = Path('/sdcard/Download/DSH-Go/kore-own-mpv/decoder-release/Kore-Own-MPV-arm64-20261204-144922.apk')
UI_DEX = Path('/tmp/rev-kore-v5-fix/ui/classes-new.dex')
NEW_VERSION = '1.0.17'
FEATURE = 'mpv-decoder-entry'
SEED = 'own-mpv-decoder-v5'
OUT = PROJECT/'out/decoder-candidate'
REPORTS = PROJECT/'reports/decoder'
STAGING = Path('/tmp/rev-kore-v5-fix/staging')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def raw_json(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(',', ':')).encode()


def zip_members(members):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, 'w', zipfile.ZIP_DEFLATED, compresslevel=3) as package:
        for name, data in sorted(members.items()):
            assert not name.startswith('/') and '..' not in Path(name).parts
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

    new_dex = UI_DEX.read_bytes()
    assert valid_dex(new_dex) and violations(new_dex)['violations'] == 0

    with zipfile.ZipFile(BASE) as base:
        blobs = {i.filename: base.read(i) for i in base.infolist() if not excluded(i.filename)}
        host = json.loads(base.read(MANIFEST))
        cert.public_key().verify(base.read(SIGNATURE), base.read(MANIFEST), padding.PKCS1v15(), hashes.SHA256())
    assert host['pluginSystem']['keyId'] == key_id
    assert host['signerSha256'] == sha(certificate)

    plugin_path = 'assets/kore-own/plugins/ui-arm64-v8a.koreplugin'
    container = blobs[plugin_path]
    with zipfile.ZipFile(io.BytesIO(container)) as package:
        meta = json.loads(package.read('plugin.json'))
        payload = package.read('payload.kpg')
    assert meta['pluginId'] == 'ui'
    abi, = meta['abis']
    aes_key = hmac.digest(root_key, f'{PACKAGE}|own-plugin-v1|ui|{abi}|{meta["contentSha256"]}'.encode(), 'sha256')
    aad = f'{PACKAGE}|plugin-v2|ui|{abi}|{key_id}'
    if meta.get('guardSha256'):
        aad += '|' + meta['guardSha256']
    plain = AESGCM(aes_key).decrypt(base64.b64decode(meta['payload']['iv']), payload, aad.encode())
    assert sha(plain) == meta['payload']['plainSha256']

    with zipfile.ZipFile(io.BytesIO(plain)) as package:
        members = {i.filename: package.read(i) for i in package.infolist() if not i.is_dir()}
    old_dex = members['classes.dex']
    assert dex_symbols(old_dex) == dex_symbols(new_dex), 'UI declarations changed'
    members['classes.dex'] = new_dex
    new_plain = zip_members(members)
    files = member_table(members)

    meta = copy.deepcopy(meta)
    meta['pluginVersion'] = NEW_VERSION
    meta['files'] = files
    meta['contentSha256'] = sha(new_plain)
    encrypted, info = seal(new_plain, 'ui', abi, meta['guardSha256'])
    meta['payload'].update(info)
    raw = raw_json(meta)
    new_container = zip_members({'plugin.json': raw, 'plugin.sig': sign(raw), 'payload.kpg': encrypted})
    with zipfile.ZipFile(io.BytesIO(new_container)) as package:
        assert sorted(package.namelist()) == ['payload.kpg', 'plugin.json', 'plugin.sig']
        assert package.testzip() is None
    blobs[plugin_path] = new_container

    for row in host['plugins']:
        if row.get('id') == 'ui' and row.get('abi') == 'arm64-v8a':
            row.update({'size': len(encrypted), 'sha256': sha(encrypted), 'plainSha256': sha(new_plain),
                        'iv': base64.b64encode(base64.b64decode(meta['payload']['iv'])).decode(), 'files': files})

    old_groups = {row['path']: row.get('capability', 'host') for row in host['files']}
    host['files'] = [{**row, 'capability': old_groups.get(row['path'], 'host')} for row in member_table(blobs)]
    host['ownBuild'].update({'stage': 2, 'feature': FEATURE, 'pluginSeed': SEED})
    raw = raw_json(host)
    blobs[MANIFEST], blobs[SIGNATURE] = raw, sign(raw)

    STAGING.mkdir(parents=True, exist_ok=True)
    unsigned, aligned = STAGING/'unsigned.apk', STAGING/'aligned.apk'
    with zipfile.ZipFile(unsigned, 'w', zipfile.ZIP_DEFLATED, compresslevel=3) as package:
        for name, data in blobs.items():
            package.writestr(name, data, compress_type=zipfile.ZIP_STORED if name.startswith('assets/kore-own/plugins/') else zipfile.ZIP_DEFLATED)
    subprocess.run(['zipalign', '-f', '-p', '4', str(unsigned), str(aligned)], check=True)
    OUT.mkdir(parents=True, exist_ok=True)
    REPORTS.mkdir(parents=True, exist_ok=True)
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
    (REPORTS/'apk-signature-v6.txt').write_text(signature)

    with zipfile.ZipFile(apk) as check:
        again = json.loads(check.read(MANIFEST))
        cert.public_key().verify(check.read(SIGNATURE), check.read(MANIFEST), padding.PKCS1v15(), hashes.SHA256())
        entry = [r for r in again['files'] if r['path'] == plugin_path][0]
        assert entry['sha256'] == sha(blobs[plugin_path]) and entry['size'] == len(blobs[plugin_path])
    report = {'apk': str(apk), 'apkSha256': sha(apk.read_bytes()), 'bytes': apk.stat().st_size,
              'baseline': str(BASE), 'baselineSha256': sha(BASE.read_bytes()),
              'uiVersion': NEW_VERSION, 'uiPlainSha256': sha(new_plain), 'uiDexSha256': sha(new_dex),
              'uiOldDexSha256': sha(old_dex), 'uiContainerSha256': sha(new_container),
              'uiFiles': len(files), 'uiDeclarationsPreserved': True,
              'feature': FEATURE, 'pluginSeed': SEED, 'deviceTestsExecuted': False}
    (REPORTS/'build-record-v6.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(report, ensure_ascii=False, indent=2), flush=True)


if __name__ == '__main__':
    main()
