#!/usr/bin/env python3
"""Seal UI 1.0.26 only; verify and replay the decrypted final payload before delivery."""
import copy
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
sys.path.extend([str(PROJECT / 'open-plugins'), str(PROJECT)])
from prepare import ARCHIVE, BASE, BASE_SHA, DEX_SHA, WORK, REPORTS, sha, verify_plugin
from package_channel import member_table, raw_json, zip_members
from package_split import validate_metadata
from package_subtitles import seal
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives.serialization import Encoding, pkcs12

VERSION = '1.0.26'
OUT = Path(os.environ.get('KORE_PROGRESS_OUT', PROJECT.parent / 'out/progress-controls'))
DELIVERY = (None if os.environ.get('KORE_PROGRESS_NO_DELIVERY') == '1'
            else Path('/sdcard/Download/DSH-Go/kore插件'))


def main():
    reports = {name: json.loads((REPORTS / name).read_text())
               for name in ('inputs.json', 'patch.json', 'isolation.json', 'path-red.json', 'path-green.json')}
    raw = BASE.read_bytes()
    assert sha(raw) == BASE_SHA
    root = (ARCHIVE / 'payload-root.key').read_bytes()
    signer = reports['inputs.json']['signerSha256']
    metadata, original = verify_plugin(raw, root, signer)
    before, candidate = original['classes.dex'], (WORK / 'build/ui/classes.dex').read_bytes()
    assert sha(before) == DEX_SHA
    isolation, patch = reports['isolation.json'], reports['patch.json']
    assert isolation['baselineDexSha256'] == DEX_SHA
    assert isolation['candidateDexSha256'] == patch['candidateDexSha256'] == sha(candidate)
    assert isolation['harnessSha256'] == sha((HERE / 'verify.py').read_bytes())
    assert patch['patcherSha256'] == sha((HERE / 'patch.py').read_bytes())
    red, green = reports['path-red.json'], reports['path-green.json']
    assert red['exitCode'] == 1 and 'checks=84 failures=2' in red['output']
    assert 'classicFullscreen mode=1' in red['output'] and 'cinemaFullscreen mode=1' in red['output']
    assert green['exitCode'] == 0 and 'VISIBILITY_PASS checks=84 failures=0' in green['output']
    for report in (red, green):
        assert report['harnessSha256'] == sha((HERE / 'path_check.py').read_bytes())
    meta = copy.deepcopy(metadata)
    meta['pluginVersion'] = VERSION
    updated = dict(original, **{'classes.dex': candidate})
    assert {name for name in original if updated[name] != original[name]} == {'classes.dex'}
    plain = zip_members(updated)
    meta.update(contentSha256=sha(plain), files=member_table(updated))
    cipher, info = seal(root, plain, 'ui', 'arm64-v8a', meta['guardSha256'])
    meta['payload'].update(info)
    assert meta['compatibility'] == metadata['compatibility']
    validate_metadata(meta)
    key, cert, _ = pkcs12.load_key_and_certificates((ARCHIVE / 'kore-own.keystore').read_bytes(), (ARCHIVE / 'keystore-password.txt').read_bytes().strip())
    assert sha(cert.public_bytes(Encoding.DER)) == signer
    raw_meta = raw_json(meta)
    sealed = zip_members({'plugin.json': raw_meta, 'plugin.sig': key.sign(raw_meta, padding.PKCS1v15(), hashes.SHA256()), 'payload.kpg': cipher})
    decoded, files = verify_plugin(sealed, root, signer)
    assert decoded == meta and files == updated
    # Replay branches extracted from the decrypted final bytes, not the edited source tree.
    readback = WORK / 'build/sealed'
    readback.mkdir(exist_ok=True)
    (readback / 'ui.dex').write_bytes(files['classes.dex'])
    classes = ','.join('Lcom/github/tvbox/osc/mobile/ui/player/' + name + ';' for name in ('PlayerHostKt', 'PlayerChromeCinemaKt', 'PlayerOverlayLayoutKt'))
    subprocess.run(['baksmali', 'd', '--jobs', '2', '--classes', classes, str(readback / 'ui.dex'), '-o', str(readback / 'smali')], check=True)
    subprocess.run([sys.executable, str(HERE / 'path_check.py'), '--tree', str(readback / 'smali'), '--label', 'sealed'], check=True)
    reports['path-sealed.json'] = json.loads((REPORTS / 'path-sealed.json').read_text())
    assert reports['path-sealed.json']['exitCode'] == 0
    OUT.mkdir(parents=True, exist_ok=True)
    name = 'ui-arm64-v8a-own-' + VERSION + '.koreplugin'
    target = OUT / name
    assert not target.exists(), 'Existing output; inspect before replacing'
    target.write_bytes(sealed)
    assert sha(target.read_bytes()) == sha(sealed)
    delivered = None
    if DELIVERY is not None:
        DELIVERY.mkdir(parents=True, exist_ok=True)
        delivered = DELIVERY / name
        assert not delivered.exists(), 'Existing delivery; inspect before replacing'
        delivered.write_bytes(sealed)
        assert delivered.read_bytes() == target.read_bytes()
        delivered_meta, delivered_files = verify_plugin(delivered.read_bytes(), root, signer)
        assert delivered_meta == meta and delivered_files == updated
    report = {'plugin': 'ui', 'version': VERSION,
              'status': 'engineering-rebuild-only' if DELIVERY is None else 'candidate-awaiting-device-acceptance',
              'filename': name, 'path': str(target.resolve()), 'deliveryPath': str(delivered) if delivered else None,
              'bytes': len(sealed), 'sha256': sha(sealed), 'dexSha256': sha(candidate),
              'baselineVersion': '1.0.25', 'baselineContainerSha256': BASE_SHA, 'signerSha256': signer,
              'changedMembers': ['classes.dex'], 'changedMethodCount': 2,
              'unchangedMethodCount': isolation['unchangedMethods'],
              'pluginCompatibilityUnchanged': True, 'hostApkChanged': False, 'mpvPluginChanged': False,
              'subtitleCodeChanged': False, 'audioCodeChanged': False, 'resumeCodeChanged': False,
              'userDataChanged': False, 'deviceTestsExecuted': False, 'installedAutomatically': False,
              'branchChecks': {'before': '84 checks, 2 expected failures', 'after': '84 checks passed', 'finalDecryptedPayload': '84 checks passed'},
              'testReportSha256': {name: sha((REPORTS / name).read_bytes()) for name in reports},
              'verification': 'Original certificate RSA signature, AES-GCM, all payload members, unchanged ABI, full resolved DEX isolation, JVM replay of final decrypted branch slices; no Android/Compose device rendering.'}
    text = json.dumps(report, ensure_ascii=False, indent=2) + '\n'
    (OUT / 'build-record.json').write_text(text)
    (REPORTS / 'build-record.json').write_text(text)
    print(text, end='')


if __name__ == '__main__':
    main()
