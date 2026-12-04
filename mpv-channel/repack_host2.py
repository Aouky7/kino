#!/usr/bin/env python3
"""Replace the host2 DEX of an already-packaged candidate and re-sign it.

The v5 UI and MPV payloads are correct; only the seed migration DEX needs the
v5 marker. Rewriting just that member keeps every other payload byte-identical
and updates the protection manifest entry it is covered by.
"""
import argparse
import hashlib
import json
import os
import re
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.serialization import pkcs12
from cryptography.hazmat.primitives.asymmetric import padding

PROJECT = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT.parent))
sys.path.insert(0, str(PROJECT))
from binary_patch import valid_dex
from package_channel import dex_symbols

ARCHIVE = Path('/root/archive/kore-own-stage1')
MANIFEST = 'assets/koreplay/protection.json'
SIGNATURE = 'assets/koreplay/protection.sig'
HOST2 = 'classes2.dex'
SIGNATURE_ENTRY = re.compile(r'^META-INF/(MANIFEST\.MF|[^/]*\.(SF|RSA|DSA|EC))$', re.I)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def rebuild(source, output, new_dex):
    signer = json.loads((ARCHIVE/'signer-public.json').read_text())
    key, cert, _ = pkcs12.load_key_and_certificates(
        (ARCHIVE/'kore-own.keystore').read_bytes(),
        (ARCHIVE/'keystore-password.txt').read_bytes().strip())
    certificate = cert.public_bytes(serialization.Encoding.DER)
    assert sha(certificate) == signer['certificate_sha256']

    with zipfile.ZipFile(source) as src:
        original = {i.filename: src.read(i) for i in src.infolist() if not i.is_dir()}
        infos = [i for i in src.infolist() if not i.is_dir()]

    old_dex = original[HOST2]
    assert dex_symbols(old_dex) == dex_symbols(new_dex), 'Host2 declarations changed'
    assert valid_dex(new_dex)

    manifest = json.loads(original[MANIFEST])
    matches = [e for e in manifest['files'] if e['path'] == HOST2]
    assert len(matches) == 1, 'Expected one host2 manifest entry'
    entry = matches[0]
    assert entry['sha256'] == sha(old_dex), 'Manifest does not describe the current host2 DEX'
    entry['sha256'] = sha(new_dex)
    entry['size'] = len(new_dex)

    raw_manifest = json.dumps(manifest, ensure_ascii=False, separators=(',', ':')).encode()
    signature = key.sign(raw_manifest, padding.PKCS1v15(), hashes.SHA256())
    cert.public_key().verify(signature, raw_manifest, padding.PKCS1v15(), hashes.SHA256())

    replaced = {HOST2: new_dex, MANIFEST: raw_manifest, SIGNATURE: signature}
    unsigned = output.with_suffix('.unsigned.apk')
    with zipfile.ZipFile(unsigned, 'w') as dst:
        for info in infos:
            name = info.filename
            if SIGNATURE_ENTRY.match(name):
                continue
            data = replaced.get(name, original[name])
            fresh = zipfile.ZipInfo(name, info.date_time)
            fresh.compress_type = info.compress_type
            fresh.external_attr = info.external_attr
            fresh.internal_attr = info.internal_attr
            fresh.create_system = info.create_system
            dst.writestr(fresh, data)

    aligned = output.with_suffix('.aligned.apk')
    subprocess.run(['zipalign', '-f', '-p', '4', str(unsigned), str(aligned)], check=True)
    subprocess.run(['apksigner', 'sign',
                    '--ks', str(ARCHIVE/'kore-own.keystore'), '--ks-type', 'PKCS12',
                    '--ks-pass', 'file:' + str(ARCHIVE/'keystore-password.txt'),
                    '--ks-key-alias', signer['alias'],
                    '--v1-signing-enabled', 'true', '--v2-signing-enabled', 'true',
                    '--v3-signing-enabled', 'true', '--v4-signing-enabled', 'false',
                    '--out', str(output), str(aligned)], check=True)
    unsigned.unlink(missing_ok=True)
    aligned.unlink(missing_ok=True)
    return {
        'source': str(source),
        'output': str(output),
        'host2BeforeSha256': sha(old_dex),
        'host2AfterSha256': sha(new_dex),
        'manifestSha256': sha(raw_manifest),
        'signatureSha256': sha(signature),
        'apkSha256': sha(output.read_bytes()),
        'apkBytes': output.stat().st_size,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', required=True, type=Path)
    parser.add_argument('--host2', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    result = rebuild(args.source, args.output, args.host2.read_bytes())
    text = json.dumps(result, indent=2) + '\n'
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(text)
    print(text, end='')


if __name__ == '__main__':
    main()
