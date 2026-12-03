#!/usr/bin/env python3
"""Recover the fixed Koreplay 10009 payloads offline; verify every authentication layer.

Dependencies: pycryptodome and cryptography. No Android runtime, dlopen, or emulator.
The seed below was recovered by the companion ARM64 CPU probe for GUARD_SHA256.
"""
import argparse
import base64
import hashlib
import hmac
import io
import json
from pathlib import Path
import zipfile

from Crypto.Cipher import AES
from cryptography import x509
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding

GUARD_SHA256 = '48e4270aab1f5072823e8766065991354a0c989897869ac71089eb519e5fd442'
SIGNER_SHA256 = 'ce52c0dd685aca367dfaff9d372de688760a72a38f13e895e9bcbde431326bf9'
ORIGINAL_KEY_ID = '419953a9b44464377f5ef65cce5a17928ccb346e87735692b199a045853b9402'
SEED96 = bytes.fromhex(
    'c1a0d2db8c79bd066bd2271a129d810626ae0632a416f17ff18e4f3147aba30a'
    '75676e5a5e630190708d8532a441caea4f5c1251322e3c11e776f346fc3bf199'
    'a00bbb57e3986202184a672c90c0f03dcde676a5a848f5ec347e9f33869b6fc6'
)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def root_key(cert_sha256=SIGNER_SHA256):
    return hashlib.sha256(SEED96 + bytes.fromhex(cert_sha256)).digest()


def plugin_key(root, plugin_id, abi, plain_sha256):
    message = f'plugin/v3|{plugin_id}|{abi}|{plain_sha256}'.encode('utf-8')
    return hmac.digest(root, message, 'sha256')


def check(condition, message):
    if not condition:
        raise ValueError(message)


def write_checked(path, data):
    if path.exists():
        check(path.is_file() and sha(path.read_bytes()) == sha(data),
              f'Existing output differs: {path}')
    else:
        path.write_bytes(data)


def verify_manifest(raw, signature):
    manifest = json.loads(raw)
    cert_der = base64.b64decode(manifest['signingCertificate'], validate=True)
    check(sha(cert_der) == SIGNER_SHA256 == manifest['signerSha256'], 'Signer mismatch')
    check(manifest['applicationId'] == 'com.koreplay.mobile', 'Package mismatch')
    cert = x509.load_der_x509_certificate(cert_der)
    cert.public_key().verify(signature, raw, padding.PKCS1v15(), hashes.SHA256())
    return manifest, {'manifest_sha256': sha(raw), 'signature_sha256': sha(signature),
                      'rsa_signature': True, 'signer_cert_sha256': sha(cert_der)}


def decrypt(ciphertext, entry, key, aad):
    check(len(ciphertext) == entry['size'], 'Ciphertext size mismatch')
    check(sha(ciphertext) == entry['sha256'], 'Ciphertext digest mismatch')
    iv = base64.b64decode(entry['iv'], validate=True)
    check(len(iv) == 12 and len(ciphertext) >= 16, 'GCM layout mismatch')
    aes = AES.new(key, AES.MODE_GCM, nonce=iv, mac_len=16)
    aes.update(aad.encode('utf-8'))
    plaintext = aes.decrypt_and_verify(ciphertext[:-16], ciphertext[-16:])
    check(sha(plaintext) == entry['plainSha256'], 'Plaintext digest mismatch')
    return plaintext


def verify_members(plaintext, expected_files):
    files = []
    with zipfile.ZipFile(io.BytesIO(plaintext)) as archive:
        check(archive.testzip() is None, 'ZIP CRC failure')
        listed = {item['path']: item for item in expected_files}
        actual = {item.filename for item in archive.infolist() if not item.is_dir()}
        check(len(actual) == len([x for x in archive.infolist() if not x.is_dir()]),
              'Duplicate ZIP paths')
        check(actual == set(listed), 'ZIP member set mismatch')
        for name in sorted(actual):
            data = archive.read(name)
            digest = sha(data)
            check(len(data) == listed[name]['size'], f'Member size mismatch: {name}')
            check(digest == listed[name]['sha256'], f'Member digest mismatch: {name}')
            files.append({'path': name, 'size': len(data), 'sha256': digest, 'verified': True})
    return files


def record_payload(outdir, name, cipher, entry, key, aad, files, auth):
    plain = decrypt(cipher, entry, key, aad)
    members = verify_members(plain, files)
    output = outdir / f'{name}.plain.zip'
    write_checked(output, plain)
    if name in ('core', 'ui'):
        with zipfile.ZipFile(io.BytesIO(plain)) as archive:
            dex = archive.read('classes.dex')
            check(dex[:4] == b'dex\n', 'DEX magic mismatch')
            check(hashlib.sha1(dex[32:]).digest() == dex[12:32], 'DEX SHA1 mismatch')
            write_checked(outdir / f'{name}.classes.dex', dex)
    record = dict(auth, id=name, aad=aad, cipher_size=len(cipher), cipher_sha256=sha(cipher),
                  plain_size=len(plain), plain_sha256=sha(plain), aes_gcm_tag=True,
                  output=str(output), files=members)
    print(f'{name}: GCM OK, SHA256 {sha(plain)}, {len(members)} members OK', flush=True)
    return record


def recover(source, outdir):
    outdir.mkdir(parents=True, exist_ok=True)
    root = root_key()
    check(len(SEED96) == 96, 'Seed length')
    check(sha(root) == ORIGINAL_KEY_ID, 'KDF/keyId self-check failed')
    apk = source / 'Koreplay-mobile-universal-v1.0.9.apk'
    records = []
    with zipfile.ZipFile(apk) as host:
        guard = host.read('lib/arm64-v8a/libmobile_guard.so')
        check(sha(guard) == GUARD_SHA256, 'Fixed guard identity mismatch')
        raw = host.read('assets/koreplay/protection.json')
        sig = host.read('assets/koreplay/protection.sig')
        manifest, auth = verify_manifest(raw, sig)
        check(manifest['pluginSystem']['keyId'] == ORIGINAL_KEY_ID, 'Host keyId mismatch')
        entry = manifest['corePayload']
        aad = f'{manifest["applicationId"]}|plugin-v2|core|core-payload|{ORIGINAL_KEY_ID}'
        records.append(record_payload(outdir, 'core', host.read(entry['path']), entry,
                       plugin_key(root, 'core', 'core-payload', entry['plainSha256']),
                       aad, entry['files'], auth))
    plugins = sorted(source.glob('*.koreplugin'), key=lambda p: (not p.name.startswith('ui-'), p.name))
    check(len(plugins) == 9, 'Expected exactly nine fixed plugin containers')
    for path in plugins:
        with zipfile.ZipFile(path) as archive:
            raw, sig = archive.read('plugin.json'), archive.read('plugin.sig')
            manifest, auth = verify_manifest(raw, sig)
            check(manifest['compatibility']['keyId'] == ORIGINAL_KEY_ID, 'Plugin keyId mismatch')
            check(manifest['guardSha256'] == GUARD_SHA256, 'Plugin guard mismatch')
            check(len(manifest['abis']) == 1, 'Expected single-ABI fixed plugin')
            pid, abi, entry = manifest['pluginId'], manifest['abis'][0], manifest['payload']
            aad = '|'.join([manifest['applicationId'], 'plugin-v2', pid, abi,
                            ORIGINAL_KEY_ID, manifest['guardSha256']])
            auth.update(container=path.name, container_sha256=sha(path.read_bytes()))
            records.append(record_payload(outdir, pid, archive.read(entry['path']), entry,
                           plugin_key(root, pid, abi, entry['plainSha256']), aad,
                           manifest['files'], auth))
    report = {'guard_sha256': GUARD_SHA256, 'kdf': 'SHA256(seed96 || certSha256_raw32)',
              'key_id': ORIGINAL_KEY_ID,
              'payload_kdf': 'HMAC-SHA256(root, UTF8(plugin/v3|id|abi|plainSHA))',
              'payloads': records, 'all_verified': True}
    report_path = outdir / 'verification.json'
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=Path('/tmp/rev-kore-stage1/input/KORE-1201'))
    parser.add_argument('--output', type=Path, default=Path('/tmp/rev-kore-stage1/native-worker'))
    args = parser.parse_args()
    recover(args.source, args.output)


if __name__ == '__main__':
    main()
