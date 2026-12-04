#!/usr/bin/env python3
"""Verify the actual signed APK and its embedded plugins independently of build metadata."""
import base64
import hashlib
import hmac
import io
import json
from pathlib import Path
import re
import subprocess
import zipfile
from cryptography import x509
from cryptography.exceptions import InvalidSignature, InvalidTag
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from binary_patch import NEW_PACKAGE, OLD_PACKAGE, OLD_SIGNER, valid_dex
from verify_dex_order import violations

ROOT = Path('/tmp/rev-kore-stage1')
ARCHIVE = Path('/root/archive/kore-own-stage1')
OUT = Path('/sdcard/Download/DSH-Go/kore-own-stage1/out')
MANIFEST = 'assets/koreplay/protection.json'
SIGNATURE = 'assets/koreplay/protection.sig'
EXPECTED_PLUGIN_COUNT = 9


def sha(data):
    return hashlib.sha256(data).hexdigest()


def omitted(name):
    return (name.endswith('/') or name in (MANIFEST, SIGNATURE, 'META-INF/MANIFEST.MF')
            or (name.startswith('META-INF/') and name.rsplit('.', 1)[-1].upper() in ('SF', 'RSA', 'DSA', 'EC')))


def signature_check(cert, raw, signature):
    cert.public_key().verify(signature, raw, padding.PKCS1v15(), hashes.SHA256())


def main():
    apk_path = Path((ROOT / 'build/current-apk.txt').read_text().strip())
    owner_cert = (ARCHIVE / 'signer.der').read_bytes()
    fingerprint = sha(owner_cert)
    root = (ARCHIVE / 'payload-root.key').read_bytes()
    key_id = sha(root)
    cert = x509.load_der_x509_certificate(owner_cert)
    counter = {'dex': 0, 'payload_members': 0}
    negative = {}

    def manifest_check(raw, signature):
        signature_check(cert, raw, signature)
        obj = json.loads(raw)
        assert obj['applicationId'] == NEW_PACKAGE
        assert obj['signerSha256'] == fingerprint
        assert base64.b64decode(obj['signingCertificate'], validate=True) == owner_cert
        return obj

    def decrypt_payload(cipher, entry, plugin_id, abi, aad):
        assert len(cipher) == entry['size'] and sha(cipher) == entry['sha256']
        iv = base64.b64decode(entry['iv'], validate=True)
        assert len(iv) == 12
        message = NEW_PACKAGE + '|own-plugin-v1|' + plugin_id + '|' + abi + '|' + entry['plainSha256']
        key = hmac.digest(root, message.encode(), 'sha256')
        aes = AESGCM(key)
        plain = aes.decrypt(iv, cipher, aad.encode())
        assert sha(plain) == entry['plainSha256']
        if plugin_id == 'core':
            for label, broken, broken_aad in [
                    ('modified_gcm_tag_rejected', cipher[:-1] + bytes([cipher[-1] ^ 1]), aad),
                    ('incorrect_aad_rejected', cipher, aad + '|incorrect')]:
                try:
                    aes.decrypt(iv, broken, broken_aad.encode())
                except InvalidTag:
                    negative[label] = True
                else:
                    raise AssertionError(label)
        return plain

    def check_dex(data):
        assert valid_dex(data), 'DEX checksum/signature mismatch'
        assert violations(data)['violations'] == 0, 'DEX string_ids are unordered or duplicated'
        assert OLD_PACKAGE.encode() not in data and OLD_SIGNER.encode() not in data
        counter['dex'] += 1

    def member_check(plain, expected):
        with zipfile.ZipFile(io.BytesIO(plain)) as payload:
            actual = [i.filename for i in payload.infolist() if not i.is_dir()]
            assert len(actual) == len(set(actual)) == len(expected)
            assert set(actual) == {r['path'] for r in expected}
            assert payload.testzip() is None
            for item in expected:
                name = item['path']
                assert not name.startswith('/') and '..' not in Path(name).parts
                data = payload.read(name)
                assert len(data) == item['size'] and sha(data) == item['sha256'], name
                if re.fullmatch(r'classes\d*\.dex', name):
                    check_dex(data)
                counter['payload_members'] += 1

    with zipfile.ZipFile(apk_path) as apk:
        actual = [i.filename for i in apk.infolist() if not i.is_dir()]
        assert len(actual) == len(set(actual))
        raw, sig = apk.read(MANIFEST), apk.read(SIGNATURE)
        manifest = manifest_check(raw, sig)
        try:
            signature_check(cert, raw + b' ', sig)
        except InvalidSignature:
            negative['modified_manifest_rejected'] = True
        else:
            raise AssertionError('Modified manifest accepted')
        assert manifest['pluginSystem']['keyId'] == key_id
        expected = {r['path']: r for r in manifest['files']}
        assert len(expected) == len(manifest['files'])
        assert {n for n in actual if not omitted(n)} == set(expected), 'Host protected file set mismatch'
        for name, item in expected.items():
            data = apk.read(name)
            assert len(data) == item['size'] and sha(data) == item['sha256'], name
        for name in ('classes.dex', 'classes2.dex'):
            check_dex(apk.read(name))
        core = manifest['corePayload']
        plain = decrypt_payload(apk.read(core['path']), core, 'core', 'core-payload',
                                NEW_PACKAGE + '|plugin-v2|core|core-payload|' + key_id)
        member_check(plain, core['files'])
        paths = [n for n in actual if n.startswith('assets/kore-own/plugins/') and n.endswith('.koreplugin')]
        assert len(paths) == EXPECTED_PLUGIN_COUNT
        ids, plugins = set(), []
        for name in sorted(paths):
            container = apk.read(name)
            with zipfile.ZipFile(io.BytesIO(container)) as archive:
                assert sorted(archive.namelist()) == ['payload.kpg', 'plugin.json', 'plugin.sig']
                plugin = manifest_check(archive.read('plugin.json'), archive.read('plugin.sig'))
                assert plugin['compatibility']['keyId'] == key_id
                pid, abi = plugin['pluginId'], plugin['abis'][0]
                assert plugin['abis'] == ['arm64-v8a'] and pid not in ids
                ids.add(pid)
                assert name == 'assets/kore-own/plugins/' + pid + '-arm64-v8a.koreplugin'
                assert plugin['guardSha256'] == sha(apk.read('lib/' + abi + '/libmobile_guard.so'))
                aad = '|'.join([NEW_PACKAGE, 'plugin-v2', pid, abi, key_id, plugin['guardSha256']])
                plain = decrypt_payload(archive.read('payload.kpg'), plugin['payload'], pid, abi, aad)
                member_check(plain, plugin['files'])
                exported = OUT / 'plugins' / (pid + '-arm64-v8a-own-' + plugin['pluginVersion'] + '.koreplugin')
                assert exported.read_bytes() == container, 'Embedded/exported plugin differs'
                if pid == 'ui':
                    from loguru import logger
                    logger.remove()
                    from androguard.core.dex import DEX
                    with zipfile.ZipFile(io.BytesIO(plain)) as ui:
                        target = 'L' + manifest['uiEntry'].replace('.', '/') + ';'
                        assert DEX(ui.read('classes.dex')).get_class(target) is not None
                plugins.append({'id': pid, 'container_sha256': sha(container), 'files': len(plugin['files']),
                                'rsa_signature': True, 'gcm_tag': True, 'member_hashes': True})
    checked = subprocess.run(['apksigner', 'verify', '--verbose', '--print-certs', str(apk_path)],
                             capture_output=True, text=True, check=True)
    assert fingerprint in checked.stdout
    assert 'Verified using v2 scheme (APK Signature Scheme v2): true' in checked.stdout
    assert 'Verified using v3 scheme (APK Signature Scheme v3): true' in checked.stdout
    badging = subprocess.run(['aapt', 'dump', 'badging', str(apk_path)], capture_output=True, text=True, check=True)
    assert "package: name='" + NEW_PACKAGE + "'" in badging.stdout
    assert "application-label:'Kore Own'" in badging.stdout
    assert len(negative) == 3 and all(negative.values())
    report = {'apk': str(apk_path), 'apk_sha256': sha(apk_path.read_bytes()), 'apk_bytes': apk_path.stat().st_size,
              'package': NEW_PACKAGE, 'label': 'Kore Own', 'signer_sha256': fingerprint,
              'apk_v2_v3_valid': True, 'host_manifest_signature': True, 'host_protected_files': len(expected),
              'core_gcm_and_files': True, 'ui_entry': manifest['uiEntry'], 'plugins': plugins,
              'negative_checks': negative, **counter, 'dex_string_ids_strictly_sorted': True, 'device_tests': 'not executed by this static suite; see device-verification.json'}
    (OUT / 'static-verification.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    (OUT / 'apk-signature.txt').write_text(checked.stdout)
    (OUT / 'apk-badging.txt').write_text(badging.stdout)
    print(json.dumps(report, ensure_ascii=False, indent=2))

if __name__ == '__main__':
    main()
