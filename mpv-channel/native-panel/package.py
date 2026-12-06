#!/usr/bin/env python3
"""Seal just the UI plugin; the accepted Hotfix2 APK and other plugins stay unchanged."""
import argparse
import copy
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
sys.path[:0] = [str(PROJECT / 'open-plugins'), str(PROJECT)]
from package_split import ARCHIVE, validate_metadata, verify_plugin
from package_channel import member_table, packed_symbols, raw_json, unpacked_symbols, zip_members
from package_subtitles import bump_version, dex_facts, preserved_declarations, seal, sha
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives.serialization import Encoding, pkcs12

BASE_SHA = 'c896499f429a95f3908d8a5b50827724efa34c80c931e9c9a85f9a40e4733010'
DEX_SHA = '23432797d0b42b16b7484ae88d10acb74b47b4e89632e46aeeef0df77a6b050b'


def build(base, dex, out, version):
    source = base.read_bytes()
    if sha(source) != BASE_SHA: raise ValueError('Not authenticated standalone UI 1.0.22 container')
    root = (ARCHIVE / 'payload-root.key').read_bytes()
    signer = json.loads((ARCHIVE / 'signer-public.json').read_text())['certificate_sha256']
    meta, original = verify_plugin(source, root, signer)
    if sha(original['classes.dex']) != DEX_SHA: raise ValueError('UI DEX identity drift')
    candidate = dex.read_bytes()
    before, after = dex_facts(original['classes.dex'], 'ui/baseline'), dex_facts(candidate, 'ui/native-audio')
    added = preserved_declarations('ui', before['symbols'], after['symbols'])
    # Existing audio helpers, subtitles, playback, and all old UI declarations remain present.
    exports = unpacked_symbols(meta['compatibility']['exports'])
    metadata = copy.deepcopy(meta)
    metadata['compatibility']['exports'] = packed_symbols(exports | added)
    metadata['pluginVersion'] = bump_version(meta['pluginVersion'], version)
    members = dict(original, **{'classes.dex': candidate})
    plain = zip_members(members)
    metadata.update(contentSha256=sha(plain), files=member_table(members))
    cipher, payload = seal(root, plain, 'ui', 'arm64-v8a', meta['guardSha256'])
    metadata['payload'].update(payload)
    validate_metadata(metadata)
    key, cert, _ = pkcs12.load_key_and_certificates((ARCHIVE / 'kore-own.keystore').read_bytes(),
        (ARCHIVE / 'keystore-password.txt').read_bytes().strip())
    if sha(cert.public_bytes(Encoding.DER)) != signer: raise ValueError('Signing identity drift')
    raw = raw_json(metadata)
    signature = key.sign(raw, padding.PKCS1v15(), hashes.SHA256())
    plugin = zip_members({'plugin.json': raw, 'plugin.sig': signature, 'payload.kpg': cipher})
    checked, decoded = verify_plugin(plugin, root, signer)
    assert checked == metadata and decoded == members
    assert metadata['compatibility']['imports'] == meta['compatibility']['imports']
    assert metadata['compatibility']['resources'] == meta['compatibility']['resources']
    assert {n for n in members if members[n] != original[n]} == {'classes.dex'}
    assert set(members) == set(original)
    out.mkdir(parents=True, exist_ok=True)
    target = out / ('ui-arm64-v8a-own-' + metadata['pluginVersion'] + '.koreplugin')
    if target.exists(): raise FileExistsError(target)
    target.write_bytes(plugin)
    report = {
        'baseline': str(base), 'baselineVersion': meta['pluginVersion'], 'baselineSha256': BASE_SHA,
        'plugin': str(target), 'pluginVersion': metadata['pluginVersion'], 'sha256': sha(plugin),
        'bytes': len(plugin), 'dexSha256': sha(candidate), 'signerSha256': signer,
        'payloadMembers': len(members), 'changedPayloadMembers': ['classes.dex'],
        'existingDeclarationsPreserved': True, 'newDeclarations': sorted(added),
        'newReferences': sorted(after['references'] - before['references']),
        'importsUnchanged': True, 'resourcesUnchanged': True, 'apkChanged': False,
        'mpvPluginChanged': False, 'audioBackendChanged': False, 'deviceTestsExecuted': False,
        'verification': 'Plugin RSA signature, authenticated GCM, complete members, DEX header/identifier order, declaration preservation',
    }
    (out / 'build-record.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', type=Path, default=Path('/sdcard/Download/DSH-Go/kore插件/ui-arm64-v8a-own-1.0.22.koreplugin'))
    parser.add_argument('--dex', type=Path, default=Path('/tmp/rev-kore-native-panel/build/ui/classes.dex'))
    parser.add_argument('--out', type=Path, default=PROJECT / 'out/native-panel')
    parser.add_argument('--version', default='1.0.23')
    args = parser.parse_args()
    report = build(args.base, args.dex, args.out, args.version)
    print(json.dumps({k: v for k, v in report.items() if k not in ('newDeclarations', 'newReferences')}, ensure_ascii=False, indent=2))


if __name__ == '__main__': main()
