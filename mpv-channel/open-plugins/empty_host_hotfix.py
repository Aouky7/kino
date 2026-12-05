#!/usr/bin/env python3
"""Seal the one-method empty-host Context repair on the signed Hotfix1 APK."""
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
from catalog_hotfix import method_code
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives.serialization import Encoding, pkcs12

BASE = pack.OUT / 'host/Kore-Own-Open-Hotfix1-arm64-20261205-112409-851274.apk'
BASE_SHA = 'de54c7b1c7eadfd8575e8cce1d99ae0969974e1a7574127b02e5981acc6706c7'
OWNER = 'Lcom/koreplay/plugins/open/OpenPlayers;'
METHOD = 'installed'


def verify_dex_change(before, after):
    old_facts = pack.dex_facts(before, 'hotfix1-host2')
    new_facts = pack.dex_facts(after, 'context-fixed-host2')
    pack.require(old_facts['symbols'] == new_facts['symbols'], 'Host declarations changed')
    pack.require(old_facts['references'] == new_facts['references'], 'Host references changed')
    old, new = method_code(before), method_code(after)
    pack.require(old.keys() == new.keys(), 'Host method collection changed')
    changed = [key for key in old if old[key] != new[key]]
    pack.require(len(changed) == 1 and changed[0][:2] == (OWNER, METHOD),
                 'Unexpected method changes: ' + str(changed[:8]))
    delta = (len(new[changed[0]]) - len(old[changed[0]])) // 2
    pack.require(delta == 8, 'Expected the eight-code-unit null-context branch, got ' + str(delta))
    pack.verify_no_seed(after)
    return {'changedMethod': list(changed[0]), 'addedCodeUnits': delta,
            'allOtherMethodInstructionsUnchanged': True, 'declarationsAndReferencesUnchanged': True,
            'sha256': pack.sha(after), 'bytes': len(after)}


def build(args):
    raw = args.base.read_bytes()
    pack.require(pack.sha(raw) == BASE_SHA, 'Unexpected Hotfix1 input')
    signer = json.loads((pack.ARCHIVE / 'signer-public.json').read_text())
    signer_sha = signer['certificate_sha256']
    pack.signature_check(args.base, signer_sha)
    root = (pack.ARCHIVE / 'payload-root.key').read_bytes()
    original, host, core = pack.verify_host(raw, root, signer_sha)
    fixed = args.dex.read_bytes()
    facts = verify_dex_change(original['classes2.dex'], fixed)
    regression = json.loads(args.entry_report.read_text())
    pack.require(regression.get('status') == 'PASS'
                 and regression.get('fixedDexSha256') == facts['sha256'],
                 'Entry regression does not cover this exact DEX')
    key, cert, _ = pkcs12.load_key_and_certificates(
        (pack.ARCHIVE / 'kore-own.keystore').read_bytes(),
        (pack.ARCHIVE / 'keystore-password.txt').read_bytes().strip())
    pack.require(pack.sha(cert.public_bytes(Encoding.DER)) == signer_sha, 'Signing identity changed')
    blobs = {n: d for n, d in original.items() if not pack.APK_SIGNATURE.match(n)}
    blobs['classes2.dex'] = fixed
    host['ownBuild']['hotfix'] = 'plugin-manager-and-empty-context-v2'
    rows = [row for row in host['files'] if row['path'] == 'classes2.dex']
    pack.require(len(rows) == 1, 'Missing protected host2 row')
    rows[0].update(size=len(fixed), sha256=pack.sha(fixed))
    manifest = pack.raw_json(host)
    signature = key.sign(manifest, padding.PKCS1v15(), hashes.SHA256())
    cert.public_key().verify(signature, manifest, padding.PKCS1v15(), hashes.SHA256())
    blobs[pack.MANIFEST], blobs[pack.SIGNATURE] = manifest, signature
    allowed = {'classes2.dex', pack.MANIFEST, pack.SIGNATURE}
    pack.require(all(d == original[n] for n, d in blobs.items() if n not in allowed),
                 'Unrelated host content changed')
    args.work.mkdir(parents=True, exist_ok=True)
    stem = 'Kore-Own-Open-Hotfix2-arm64-' + datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f')
    with tempfile.TemporaryDirectory(prefix='sign-', dir=args.work) as temporary:
        stage = Path(temporary)
        unsigned, aligned, signed = (stage / n for n in ('unsigned.apk', 'aligned.apk', stem + '.apk'))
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
        apk_signature = pack.signature_check(signed, signer_sha)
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
                  'binaryAndroidManifestUnchanged': actual['AndroidManifest.xml'] == original['AndroidManifest.xml'],
                  'pluginUpdatesRequiredForHotfix': False, 'deviceCandidateTestExecuted': False,
                  'entryRegression': regression}
        record = json.dumps(result, ensure_ascii=False, indent=2) + '\n'
        for folder in (args.out, args.delivery):
            folder.mkdir(parents=True, exist_ok=True)
            for name, data in ((signed.name, signed.read_bytes()), (stem + '.build-record.json', record.encode()),
                               (stem + '.apk-signature.txt', apk_signature.encode())):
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
    parser.add_argument('--work', type=Path, default=Path('/tmp/rev-kore-empty-host/packaging'))
    parser.add_argument('--out', type=Path, default=pack.OUT / 'host')
    parser.add_argument('--delivery', type=Path, default=pack.HOST_DELIVERY)
    result = build(parser.parse_args())
    (pack.HERE / 'reports/empty-host-build.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
