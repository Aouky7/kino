#!/usr/bin/env python3
"""Authenticate and extract the fixed accepted owner payloads for MPV integration."""
import base64
import hashlib
import hmac
import io
import json
from pathlib import Path
import zipfile
from cryptography import x509
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

PROJECT = Path(__file__).resolve().parent
TEMP = Path('/tmp/rev-kore-mpv-channel')
BASE = Path('/sdcard/Download/DSH-Go/kore-own-stage1/out/Kore-Own-stage1-arm64-20261203-105344.apk')
ARCHIVE = Path('/root/archive/kore-own-stage1')
BASE_SHA = 'a2768dbb3645f97cb2af6934088d458233ed0c00737a37eb3b8c5a0ef535207a'
PACKAGE = 'com.koreplay.ownapp'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def write_fixed(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        assert path.read_bytes() == data, f'Existing input differs: {path}'
    else:
        path.write_bytes(data)


def unpack_payload(label, plain, metadata):
    target = TEMP / 'input' / label
    write_fixed(target / 'plain.zip', plain)
    rows = []
    with zipfile.ZipFile(io.BytesIO(plain)) as package:
        assert package.testzip() is None
        names = [i.filename for i in package.infolist() if not i.is_dir()]
        assert len(names) == len(set(names))
        declared = {r['path']: r for r in metadata['files']}
        assert set(names) == set(declared)
        for name in names:
            assert not name.startswith('/') and '..' not in Path(name).parts
            data = package.read(name)
            row = declared[name]
            assert len(data) == row['size'] and sha(data) == row['sha256'], (label, name)
            if name.endswith('.dex'):
                write_fixed(target / name, data)
            rows.append({'path': name, 'size': len(data), 'sha256': sha(data)})
    return rows


def main():
    host_data = BASE.read_bytes()
    assert sha(host_data) == BASE_SHA
    root_key = (ARCHIVE / 'payload-root.key').read_bytes()
    signer = json.loads((ARCHIVE / 'signer-public.json').read_text())
    key_id = sha(root_key)
    def authenticate(raw, signature):
        obj = json.loads(raw)
        assert obj['applicationId'] == PACKAGE
        cert_bytes = base64.b64decode(obj['signingCertificate'])
        assert sha(cert_bytes) == signer['certificate_sha256'] == obj['signerSha256']
        x509.load_der_x509_certificate(cert_bytes).public_key().verify(signature, raw, padding.PKCS1v15(), hashes.SHA256())
        return obj
    def decrypt(cipher, obj, plugin_id, abi, aad):
        assert len(cipher) == obj['size'] and sha(cipher) == obj['sha256']
        material = f"{PACKAGE}|own-plugin-v1|{plugin_id}|{abi}|{obj['plainSha256']}".encode()
        key = hmac.digest(root_key, material, 'sha256')
        plain = AESGCM(key).decrypt(base64.b64decode(obj['iv']), cipher, aad.encode())
        assert sha(plain) == obj['plainSha256']
        return plain
    result = {'baselineApk': str(BASE), 'baselineSha256': BASE_SHA, 'scratch': str(TEMP), 'payloads': {}}
    with zipfile.ZipFile(io.BytesIO(host_data)) as host:
        protection_raw = host.read('assets/koreplay/protection.json')
        protection = authenticate(protection_raw, host.read('assets/koreplay/protection.sig'))
        assert protection['pluginSystem']['keyId'] == key_id
        write_fixed(TEMP / 'input/host/protection.json', protection_raw)
        for name in ['classes.dex', 'classes2.dex']:
            write_fixed(TEMP / 'input/host' / name, host.read(name))
        core = protection['corePayload']
        plain = decrypt(host.read(core['path']), core, 'core', 'core-payload', f'{PACKAGE}|plugin-v2|core|core-payload|{key_id}')
        result['payloads']['core'] = unpack_payload('core', plain, core)
        result['pluginManifests'] = {}
        for plugin_id in ['ui', 'media3', 'ijk']:
            path = f'assets/kore-own/plugins/{plugin_id}-arm64-v8a.koreplugin'
            container = host.read(path)
            with zipfile.ZipFile(io.BytesIO(container)) as plugin:
                raw = plugin.read('plugin.json')
                meta = authenticate(raw, plugin.read('plugin.sig'))
                assert meta['pluginId'] == plugin_id and meta['abis'] == ['arm64-v8a']
                assert meta['compatibility']['keyId'] == key_id
                aad = f"{PACKAGE}|plugin-v2|{plugin_id}|arm64-v8a|{key_id}|{meta['guardSha256']}"
                plain = decrypt(plugin.read('payload.kpg'), meta['payload'], plugin_id, 'arm64-v8a', aad)
            result['payloads'][plugin_id] = unpack_payload(plugin_id, plain, meta)
            write_fixed(TEMP / 'input' / plugin_id / 'plugin.json', raw)
            result['pluginManifests'][plugin_id] = meta
    reports = PROJECT / 'reports'
    reports.mkdir(parents=True, exist_ok=True)
    (reports / 'input-index.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({'baselineSha256': BASE_SHA, 'payloads': result['payloads']}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
