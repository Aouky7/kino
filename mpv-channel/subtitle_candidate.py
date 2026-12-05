#!/usr/bin/env python3
"""Prepare or verify authenticated v8 inputs for the isolated subtitle candidate."""
import argparse
import base64
import hashlib
import hmac
import io
import json
from pathlib import Path, PurePosixPath
import re
import zipfile
from cryptography import x509
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

PROJECT = Path(__file__).resolve().parent
WORK = Path('/tmp/rev-kore-subtitles')
BASE = PROJECT / 'out/decoder-candidate/Kore-Own-MPV-arm64-20261204-151948.apk'
BASE_SHA = '8de5f5173426f5d7fee7ca82c3bcd0d540219d89583b0661f7f7bd1dd9ece405'
ARCHIVE = Path('/root/archive/kore-own-stage1')
PACKAGE = 'com.koreplay.ownapp'
MANIFEST = 'assets/koreplay/protection.json'
SIGNATURE = 'assets/koreplay/protection.sig'
APK_SIGNATURE = re.compile(r'^META-INF/(MANIFEST\.MF|[^/]*\.(SF|RSA|DSA|EC))$', re.I)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def protected(name):
    return not (name.endswith('/') or name in (MANIFEST, SIGNATURE) or APK_SIGNATURE.match(name))


def zip_members(raw):
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        names = archive.namelist()
        require(len(names) == len(set(names)), 'Duplicate ZIP member')
        for name in names:
            path = PurePosixPath(name)
            require(name and not path.is_absolute() and '..' not in path.parts
                    and '\\' not in name and str(path) == name.rstrip('/'), 'Unsafe ZIP member path')
        return {info.filename: archive.read(info) for info in archive.infolist() if not info.is_dir()}


def verify_members(members, table):
    declared = {row['path']: row for row in table}
    require(len(declared) == len(table), 'Duplicate manifest member')
    require(set(members) == set(declared), 'Manifest member set differs')
    for name, data in members.items():
        row = declared[name]
        require(len(data) == row['size'] and sha(data) == row['sha256'], 'Member integrity: ' + name)


def authenticated(raw, signature, signer_sha):
    meta = json.loads(raw)
    require(meta['applicationId'] == PACKAGE, 'Unexpected application identity')
    cert = base64.b64decode(meta['signingCertificate'], validate=True)
    require(sha(cert) == signer_sha == meta['signerSha256'], 'Signing certificate identity changed')
    x509.load_der_x509_certificate(cert).public_key().verify(signature, raw, padding.PKCS1v15(), hashes.SHA256())
    return meta


def payload_material(root, label, abi, plain_sha, guard=None):
    material = f'{PACKAGE}|own-plugin-v1|{label}|{abi}|{plain_sha}'.encode()
    aad = f'{PACKAGE}|plugin-v2|{label}|{abi}|{sha(root)}'
    if guard is not None:
        aad += '|' + guard
    return hmac.digest(root, material, 'sha256'), aad.encode()


def decrypt_payload(root, label, cipher, payload, abi, table, guard=None):
    require(len(cipher) == payload['size'] and sha(cipher) == payload['sha256'], 'Cipher integrity: ' + label)
    key, aad = payload_material(root, label, abi, payload['plainSha256'], guard)
    iv = base64.b64decode(payload['iv'], validate=True)
    require(len(iv) == 12, 'Unexpected AES-GCM IV')
    plain = AESGCM(key).decrypt(iv, cipher, aad)
    require(sha(plain) == payload['plainSha256'], 'Plaintext integrity: ' + label)
    members = zip_members(plain)
    verify_members(members, table)
    return plain, members


def inspect_apk(path, root, signer_sha, expected_sha=None):
    if expected_sha is not None:
        with path.open('rb') as stream:
            require(hashlib.file_digest(stream, 'sha256').hexdigest() == expected_sha, 'Authenticated baseline identity changed')
    blobs = zip_members(path.read_bytes())
    host = authenticated(blobs[MANIFEST], blobs[SIGNATURE], signer_sha)
    verify_members({n: d for n, d in blobs.items() if protected(n)}, host['files'])
    require(host['pluginSystem']['keyId'] == sha(root), 'Host payload key identity changed')
    core = host['corePayload']
    plain, members = decrypt_payload(root, 'core', blobs[core['path']], core, 'core-payload', core['files'])
    result = {'blobs': blobs, 'host': host, 'plains': {'core': plain},
              'members': {'core': members}, 'plugins': {}, 'pluginRaw': {}}
    for name, data in blobs.items():
        if not (name.startswith('assets/kore-own/plugins/') and name.endswith('.koreplugin')):
            continue
        container = zip_members(data)
        require(set(container) == {'plugin.json', 'plugin.sig', 'payload.kpg'}, 'Unexpected plugin container')
        meta = authenticated(container['plugin.json'], container['plugin.sig'], signer_sha)
        label = meta['pluginId']
        require(label not in result['plugins'], 'Duplicate bundled plugin ID')
        require(meta['compatibility']['keyId'] == sha(root), 'Plugin key identity changed')
        require(meta['abis'] == ['arm64-v8a'], 'Unexpected plugin ABI')
        result['plugins'][label] = meta
        result['pluginRaw'][label] = container['plugin.json']
        if label in ('ui', 'mpv'):
            plain, members = decrypt_payload(root, label, container['payload.kpg'], meta['payload'],
                                             'arm64-v8a', meta['files'], meta['guardSha256'])
            require(meta['contentSha256'] == sha(plain), 'Plugin content identity changed')
            result['plains'][label], result['members'][label] = plain, members
    require({'ui', 'mpv'} <= result['plugins'].keys(), 'Required bundled plugins missing')
    return result


def verify_prepared(baseline, work=WORK):
    for label, plain in baseline['plains'].items():
        target = work / 'input' / label
        require((target / 'plain.zip').read_bytes() == plain, 'Prepared plaintext drift: ' + label)
        for name, data in baseline['members'][label].items():
            if name.endswith('.dex'):
                require((target / name).read_bytes() == data, 'Prepared DEX drift: ' + label + '/' + name)
        if label in baseline['pluginRaw']:
            require((target / 'plugin.json').read_bytes() == baseline['pluginRaw'][label], 'Prepared plugin metadata drift')
    for name in ('classes.dex', 'classes2.dex', 'protection.json'):
        source = MANIFEST if name == 'protection.json' else name
        require((work / 'input/host' / name).read_bytes() == baseline['blobs'][source], 'Prepared host drift: ' + name)


def summary(baseline, baseline_sha=BASE_SHA):
    return {'baselineSha256': baseline_sha, 'hostDex': {
        name: {'sha256': sha(baseline['blobs'][name]), 'size': len(baseline['blobs'][name])}
        for name in ('classes.dex', 'classes2.dex')}, 'payloads': {
        label: {'plainSha256': sha(plain), 'members': len(baseline['members'][label]),
                'dex': {name: {'sha256': sha(data), 'size': len(data)}
                        for name, data in baseline['members'][label].items() if name.endswith('.dex')},
                **({'version': baseline['plugins'][label]['pluginVersion']} if label != 'core' else {})}
        for label, plain in baseline['plains'].items()}}


def prepare(base=BASE, baseline_sha=BASE_SHA, work=WORK):
    root = (ARCHIVE / 'payload-root.key').read_bytes()
    signer = json.loads((ARCHIVE / 'signer-public.json').read_text())
    baseline = inspect_apk(base, root, signer['certificate_sha256'], baseline_sha)
    for label, plain in baseline['plains'].items():
        target = work / 'input' / label
        target.mkdir(parents=True, exist_ok=True)
        (target / 'plain.zip').write_bytes(plain)
        for name, data in baseline['members'][label].items():
            if name.endswith('.dex'):
                dest = target / name
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(data)
        if label in baseline['pluginRaw']:
            (target / 'plugin.json').write_bytes(baseline['pluginRaw'][label])
    target = work / 'input/host'
    target.mkdir(parents=True, exist_ok=True)
    for name in ('classes.dex', 'classes2.dex', 'protection.json'):
        (target / name).write_bytes(baseline['blobs'][MANIFEST if name == 'protection.json' else name])
    verify_prepared(baseline, work)
    result = summary(baseline, baseline_sha)
    (work / 'input/index.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, ensure_ascii=False))
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['prepare', 'verify'])
    args = parser.parse_args()
    if args.action == 'prepare':
        prepare()
    else:
        baseline = inspect_apk(BASE, (ARCHIVE / 'payload-root.key').read_bytes(),
                               json.loads((ARCHIVE / 'signer-public.json').read_text())['certificate_sha256'], BASE_SHA)
        verify_prepared(baseline)
        print(json.dumps(summary(baseline), ensure_ascii=False))
