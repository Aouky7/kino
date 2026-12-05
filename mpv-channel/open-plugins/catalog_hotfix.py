#!/usr/bin/env python3
"""Resign only the detached host after restoring the plugin-page null marker."""
import argparse
import copy
from datetime import datetime, timezone
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import zipfile

import package_split as pack
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives.serialization import Encoding, pkcs12

BASE = pack.OUT / 'host/Kore-Own-Open-arm64-20261205-104121-835914.apk'
BASE_SHA = '952ff71f078303b138923d4d40539ab6f4a5e070cc08f4866248b6f7c8f63e8b'
OWNER = 'Lcom/github/tvbox/osc/mobile/plugins/manager/PluginManagerScreenKt;'
METHOD = '$r8$lambda$0xoomyUPxj9aOPGcJt-EbnMkk5c'


def method_code(data):
    from loguru import logger
    logger.remove()
    from androguard.core.dex import DEX
    result = {}
    for cls in DEX(data).get_classes():
        for method in cls.get_methods():
            key = (cls.get_name(), method.get_name(), method.get_descriptor())
            result[key] = method.get_code().get_bc().get_raw() if method.get_code() else None
    return result


def verify_dex_change(before, after):
    previous = pack.dex_facts(before, 'open-host2')
    current = pack.dex_facts(after, 'fixed-host2')
    pack.require(previous['symbols'] == current['symbols'], 'Host declarations changed')
    pack.require(previous['references'] == current['references'], 'Host references changed')
    old, new = method_code(before), method_code(after)
    pack.require(old.keys() == new.keys(), 'Host method collection changed')
    changed = [key for key in old if old[key] != new[key]]
    pack.require(len(changed) == 1 and changed[0][:2] == (OWNER, METHOD),
                 'Unexpected method changes: ' + str(changed[:8]))
    pack.require(len(new[changed[0]]) == len(old[changed[0]]) + 2,
                 'Expected exactly one added DEX code unit')
    pack.verify_no_seed(after)
    return {'changedMethod': list(changed[0]), 'addedCodeUnits': 1,
            'allOtherMethodInstructionsUnchanged': True,
            'declarationsAndReferencesUnchanged': True,
            'sha256': pack.sha(after), 'bytes': len(after)}


def build(args):
    raw = args.base.read_bytes()
    pack.require(pack.sha(raw) == BASE_SHA, 'Unexpected hotfix input APK')
    signer = json.loads((pack.ARCHIVE / 'signer-public.json').read_text())
    signer_sha = signer['certificate_sha256']
    pack.signature_check(args.base, signer_sha)
    root = (pack.ARCHIVE / 'payload-root.key').read_bytes()
    original, host, core = pack.verify_host(raw, root, signer_sha)
    fixed = args.dex.read_bytes()
    facts = verify_dex_change(original['classes2.dex'], fixed)
    entry_check = json.loads(args.entry_report.read_text())
    pack.require(entry_check.get('fixedDexSha256') == facts['sha256']
                 and entry_check.get('status') == 'PASS', 'Entry regression does not cover this DEX')
    key, cert, _ = pkcs12.load_key_and_certificates(
        (pack.ARCHIVE / 'kore-own.keystore').read_bytes(),
        (pack.ARCHIVE / 'keystore-password.txt').read_bytes().strip())
    pack.require(pack.sha(cert.public_bytes(Encoding.DER)) == signer_sha, 'Signing identity changed')
    blobs = {name: data for name, data in original.items() if not pack.APK_SIGNATURE.match(name)}
    blobs['classes2.dex'] = fixed
    host['ownBuild']['hotfix'] = 'plugin-manager-null-marker-v1'
    rows = [row for row in host['files'] if row['path'] == 'classes2.dex']
    pack.require(len(rows) == 1, 'Missing protected host2 row')
    rows[0].update(size=len(fixed), sha256=pack.sha(fixed))
    manifest = pack.raw_json(host)
    signature = key.sign(manifest, padding.PKCS1v15(), hashes.SHA256())
    cert.public_key().verify(signature, manifest, padding.PKCS1v15(), hashes.SHA256())
    blobs[pack.MANIFEST], blobs[pack.SIGNATURE] = manifest, signature
    allowed = {'classes2.dex', pack.MANIFEST, pack.SIGNATURE}
    pack.require(all(data == original[name] for name, data in blobs.items() if name not in allowed),
                 'Unrelated host content changed')
    args.work.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f')
    stem = 'Kore-Own-Open-Hotfix1-arm64-' + stamp
    with tempfile.TemporaryDirectory(prefix='sign-', dir=args.work) as temporary:
        stage = Path(temporary)
        unsigned, aligned, signed = (stage / name for name in ('unsigned.apk', 'aligned.apk', stem + '.apk'))
        with zipfile.ZipFile(args.base) as source, zipfile.ZipFile(unsigned, 'w') as target:
            for info in source.infolist():
                if info.filename in blobs:
                    target.writestr(copy.copy(info), blobs[info.filename])
        subprocess.run(['zipalign', '-f', '-p', '4', str(unsigned), str(aligned)], check=True)
        subprocess.run(['apksigner', 'sign', '--ks', str(pack.ARCHIVE / 'kore-own.keystore'),
                        '--ks-type', 'PKCS12', '--ks-pass', 'file:' + str(pack.ARCHIVE / 'keystore-password.txt'),
                        '--ks-key-alias', signer['alias'], '--v1-signing-enabled', 'true',
                        '--v2-signing-enabled', 'true', '--v3-signing-enabled', 'true',
                        '--v4-signing-enabled', 'false', '--out', str(signed), str(aligned)], check=True)
        signature_output = pack.signature_check(signed, signer_sha)
        subprocess.run(['zipalign', '-c', '-p', '4', str(signed)], capture_output=True, check=True)
        actual, actual_host, actual_core = pack.verify_host(signed.read_bytes(), root, signer_sha)
        pack.require({n: d for n, d in actual.items() if not pack.APK_SIGNATURE.match(n)} == blobs,
                     'Signed host members differ')
        pack.require(actual_core == core and actual_host['pluginSystem'] == host['pluginSystem'],
                     'Core payload or plugin contract changed')
        result = {'status': 'PASS', 'baseApkSha256': BASE_SHA, 'apk': signed.name,
                  'apkSha256': pack.sha(signed.read_bytes()), 'bytes': signed.stat().st_size,
                  'package': pack.PACKAGE, 'signerSha256': signer_sha, 'apkSignaturesVerified': [2, 3],
                  'host2': facts, 'changedArchiveMembers': sorted(allowed), 'bundledPlugins': 0,
                  'startupSeeding': False, 'pluginSystemUnchanged': True, 'corePayloadUnchanged': True,
                  'pluginUpdatesRequiredForHotfix': False, 'deviceTestsExecuted': False,
                  'entryRegression': entry_check}
        record = json.dumps(result, ensure_ascii=False, indent=2) + '\n'
        for folder in (args.out, args.delivery):
            folder.mkdir(parents=True, exist_ok=True)
            for name, data in ((signed.name, signed.read_bytes()), (stem + '.build-record.json', record.encode()),
                               (stem + '.apk-signature.txt', signature_output.encode())):
                with (folder / name).open('xb') as output:
                    output.write(data)
                pack.require((folder / name).read_bytes() == data, 'Delivery differs')
        cache = args.work / 'build'
        cache.mkdir(exist_ok=True)
        shutil.copy2(args.base, cache / args.base.name)
        shutil.copy2(signed, cache / signed.name)
    subprocess.run(['keep-latest', 'build', '*.apk', '2'], cwd=args.work, check=True)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', type=Path, default=BASE)
    parser.add_argument('--dex', type=Path, required=True)
    parser.add_argument('--entry-report', type=Path, required=True)
    parser.add_argument('--work', type=Path, default=Path('/tmp/rev-kore-plugin-crash/packaging'))
    parser.add_argument('--out', type=Path, default=pack.OUT / 'host')
    parser.add_argument('--delivery', type=Path, default=pack.HOST_DELIVERY)
    args = parser.parse_args()
    report = build(args)
    (pack.HERE / 'reports/catalog-hotfix-build.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
