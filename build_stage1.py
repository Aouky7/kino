#!/usr/bin/env python3
"""Repackage authenticated payloads under the owner signer and encryption root."""
import base64
import copy
from datetime import datetime, timezone
import hashlib
import hmac
import io
import json
import os
from pathlib import Path
import re
import subprocess
import zipfile
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.serialization import pkcs12
from loguru import logger
from binary_patch import NEW_PACKAGE, patch_identity
from rewrite_dex import rewrite_dex

ROOT = Path('/tmp/rev-kore-stage1')
INPUT = ROOT / 'input/KORE-1201'
RECOVERED = ROOT / 'native-worker'
ARCHIVE = Path('/root/archive/kore-own-stage1')
OUT = Path('/sdcard/Download/DSH-Go/kore-own-stage1/out')
BUILD = ROOT / 'build'
MANIFEST = 'assets/koreplay/protection.json'
SIGNATURE = 'assets/koreplay/protection.sig'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def encoded(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(',', ':')).encode('utf-8')


def excluded(name):
    return (name.endswith('/') or name in [MANIFEST, SIGNATURE, 'META-INF/MANIFEST.MF']
            or bool(re.match(r'^META-INF/.*\.(SF|RSA|DSA|EC)$', name, re.I)))


def patch_archive(blob, fingerprint):
    buffer = io.BytesIO()
    members, edits = {}, {}
    with zipfile.ZipFile(io.BytesIO(blob)) as original, zipfile.ZipFile(buffer, 'w') as updated:
        names = [i.filename for i in original.infolist() if not i.is_dir()]
        assert len(names) == len(set(names)), 'Duplicate payload members'
        for info in original.infolist():
            if info.is_dir():
                continue
            assert not info.filename.startswith('/') and '..' not in Path(info.filename).parts
            data = original.read(info)
            if re.fullmatch(r'classes\d*\.dex', info.filename):
                data, changed = rewrite_dex(data, fingerprint)
                if changed:
                    edits[info.filename] = changed
            members[info.filename] = {'path': info.filename, 'size': len(data), 'sha256': sha(data)}
            updated.writestr(copy.copy(info), data)
    return buffer.getvalue(), members, edits


def update_files(template, members):
    assert {r['path'] for r in template} == set(members), 'Payload inventory differs from signed original'
    return [{**r, **members[r['path']]} for r in template]


def seal(blob, plugin_id, abi, root, aad):
    digest = sha(blob)
    key = hmac.digest(root, (NEW_PACKAGE + '|own-plugin-v1|' + plugin_id + '|' + abi + '|' + digest).encode(), 'sha256')
    iv = os.urandom(12)
    encrypted = AESGCM(key).encrypt(iv, blob, aad.encode())
    assert AESGCM(key).decrypt(iv, encrypted, aad.encode()) == blob
    return encrypted, {'size': len(encrypted), 'sha256': sha(encrypted), 'plainSha256': digest,
                       'iv': base64.b64encode(iv).decode()}


def main():
    BUILD.mkdir(exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'plugins').mkdir(exist_ok=True)
    signer = json.loads((ARCHIVE / 'signer-public.json').read_text())
    password = (ARCHIVE / 'keystore-password.txt').read_bytes().strip()
    key, cert, _ = pkcs12.load_key_and_certificates((ARCHIVE / 'kore-own.keystore').read_bytes(), password)
    from cryptography.hazmat.primitives.serialization import Encoding
    cert_bytes = cert.public_bytes(Encoding.DER)
    fingerprint = sha(cert_bytes)
    assert fingerprint == signer['certificate_sha256']
    root = (ARCHIVE / 'payload-root.key').read_bytes()
    key_id = sha(root)
    sign = lambda data: key.sign(data, padding.PKCS1v15(), hashes.SHA256())
    host = INPUT / 'Koreplay-mobile-universal-v1.0.9.apk'
    with zipfile.ZipFile(host) as original:
        manifest = json.loads(original.read(MANIFEST))
        blobs = {i.filename: original.read(i) for i in original.infolist()
                 if not excluded(i.filename)}
    assert sha(host.read_bytes()) == 'd4dcb8a080a7affb338371beff90df01ebeaf9860a02225c69b9c28b0aa8b795'
    report = {'package': NEW_PACKAGE, 'certificate_sha256': fingerprint, 'key_id': key_id,
              'private_signing_material_in_apk': False, 'payloads': {}, 'tests': 'static only; device tests pending'}
    for name in ['classes.dex', 'classes2.dex']:
        blobs[name] = (ROOT / 'host-code-build' / name).read_bytes()
    for name in ['AndroidManifest.xml', 'resources.arsc']:
        blobs[name], edits = patch_identity(blobs[name], fingerprint, label=name == 'resources.arsc')
        report[name] = edits
    manifest['applicationId'] = NEW_PACKAGE
    manifest['signerSha256'] = fingerprint
    manifest['signingCertificate'] = base64.b64encode(cert_bytes).decode()
    manifest['pluginSystem']['keyId'] = key_id
    manifest['ownBuild'] = {'stage': 1, 'label': 'Kore Own', 'pluginSeed': 'own-baseline-v2', 'abi': 'arm64-v8a'}
    core = manifest['corePayload']
    core_original = (RECOVERED / 'core.plain.zip').read_bytes()
    assert sha(core_original) == core['plainSha256']
    core_plain, core_members, edits = patch_archive(core_original, fingerprint)
    core_cipher, core_metadata = seal(core_plain, 'core', 'core-payload', root,
                                      NEW_PACKAGE + '|plugin-v2|core|core-payload|' + key_id)
    core.update(core_metadata)
    core['files'] = update_files(core['files'], core_members)
    blobs[core['path']] = core_cipher
    report['payloads']['core'] = {'identity_edits': edits, 'plain_sha256': sha(core_plain), 'files': len(core_members)}
    rebuilt_plugins = []
    for path in sorted(INPUT.glob('*.koreplugin')):
        with zipfile.ZipFile(path) as original:
            plugin = json.loads(original.read('plugin.json'))
        plugin_id = plugin['pluginId']
        abi, = plugin['abis']
        assert abi == 'arm64-v8a'
        plain_original = (RECOVERED / (plugin_id + '.plain.zip')).read_bytes()
        assert sha(plain_original) == plugin['payload']['plainSha256']
        plain, members, edits = patch_archive(plain_original, fingerprint)
        plugin['applicationId'] = NEW_PACKAGE
        plugin['signerSha256'] = fingerprint
        plugin['signingCertificate'] = base64.b64encode(cert_bytes).decode()
        plugin['compatibility']['keyId'] = key_id
        plugin['files'] = update_files(plugin['files'], members)
        # A content identity for this derivative; loaders authenticate the raw signed manifest and file digests.
        plugin['contentSha256'] = sha(plain)
        aad = NEW_PACKAGE + '|plugin-v2|' + plugin_id + '|' + abi + '|' + key_id + '|' + plugin['guardSha256']
        encrypted, payload = seal(plain, plugin_id, abi, root, aad)
        plugin['payload'].update(payload)
        raw = encoded(plugin)
        container = io.BytesIO()
        with zipfile.ZipFile(container, 'w', compression=zipfile.ZIP_STORED) as packed:
            packed.writestr('plugin.json', raw)
            packed.writestr('plugin.sig', sign(raw))
            packed.writestr('payload.kpg', encrypted)
        data = container.getvalue()
        output = OUT / 'plugins' / (plugin_id + '-arm64-v8a-own-' + plugin['pluginVersion'] + '.koreplugin')
        output.write_bytes(data)
        blobs['assets/kore-own/plugins/' + plugin_id + '-arm64-v8a.koreplugin'] = data
        rebuilt_plugins.append({'id': plugin_id, 'abi': abi, **plugin['payload'], 'files': plugin['files']})
        report['payloads'][plugin_id] = {'identity_edits': edits, 'files': len(members), 'plain_sha256': sha(plain),
                                         'container_sha256': sha(data), 'output': str(output)}
    assert len(rebuilt_plugins) == 9
    logger.remove()
    from androguard.core.dex import DEX
    ui_dex = (RECOVERED / 'ui.classes.dex').read_bytes()
    candidates = [c.get_name()[1:-1].replace('/', '.') for c in DEX(ui_dex).get_classes()
                  if 'Lcom/github/tvbox/osc/mobile/plugins/MobileUiPlugin;' in c.get_interfaces()]
    assert len(candidates) == 1, 'Ambiguous UI entry: ' + repr(candidates)
    manifest['uiEntry'] = candidates[0]
    report['ui_entry'] = candidates[0]
    # Keep the legacy catalogue for diagnostics; the existing loader reads the signed seeded plugin containers.
    old_groups = {r['path']: r.get('capability', 'host') for r in manifest['files']}
    manifest['files'] = [{'path': name, 'size': len(data), 'sha256': sha(data),
                          'capability': old_groups.get(name, 'host')}
                         for name, data in sorted(blobs.items())]
    raw = encoded(manifest)
    blobs[MANIFEST], blobs[SIGNATURE] = raw, sign(raw)
    unsigned, aligned = BUILD / 'kore-own-unsigned.apk', BUILD / 'kore-own-aligned.apk'
    with zipfile.ZipFile(unsigned, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as apk:
        for name, data in blobs.items():
            method = zipfile.ZIP_STORED if name.startswith('assets/kore-own/plugins/') else zipfile.ZIP_DEFLATED
            apk.writestr(name, data, compress_type=method)
    subprocess.run(['zipalign', '-f', '-p', '4', str(unsigned), str(aligned)], check=True)
    stamp = datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')
    output = OUT / ('Kore-Own-stage1-arm64-' + stamp + '.apk')
    subprocess.run(['apksigner', 'sign', '--ks', str(ARCHIVE / 'kore-own.keystore'), '--ks-type', 'PKCS12',
                    '--ks-pass', 'file:' + str(ARCHIVE / 'keystore-password.txt'), '--ks-key-alias', 'kore-own',
                    '--v1-signing-enabled', 'true', '--v2-signing-enabled', 'true', '--v3-signing-enabled', 'true',
                    '--v4-signing-enabled', 'false', '--out', str(output), str(aligned)], check=True)
    subprocess.run(['apksigner', 'verify', '--verbose', '--print-certs', str(output)], check=True)
    report['apk'] = str(output)
    report['apk_sha256'] = sha(output.read_bytes())
    report['apk_bytes'] = output.stat().st_size
    report['host_file_count'] = len(manifest['files'])
    (OUT / 'build-record.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    (BUILD / 'current-apk.txt').write_text(str(output) + '\n')
    print(json.dumps(report, ensure_ascii=False, indent=2))

if __name__ == '__main__':
    main()
