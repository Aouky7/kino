#!/usr/bin/env python3
"""Freeze the accepted stage-one build materials without exporting private signing files."""
from datetime import datetime, timezone
import hashlib
from importlib import metadata
import json
import os
from pathlib import Path
import platform
import shutil
import sys
import zipfile

PROJECT = Path(__file__).resolve().parent
ROOT = Path('/tmp/rev-kore-stage1')
OUT = Path('/sdcard/Download/DSH-Go/kore-own-stage1/out')
ARCHIVE = Path('/root/archive/kore-own-stage1')
APK_NAME = 'Kore-Own-stage1-arm64-20261203-105344.apk'
ACCEPTED_SHA = 'a2768dbb3645f97cb2af6934088d458233ed0c00737a37eb3b8c5a0ef535207a'
MATERIALS = OUT / 'Kore-Own-stage1-materials-105344-final.zip'


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def encoded(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode()


def copy_same(source, destination):
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        assert sha(destination) == sha(source), f'Existing copy differs: {destination}'
    else:
        temporary = destination.with_suffix(destination.suffix + '.part')
        with source.open('rb') as src, temporary.open('xb') as dst:
            shutil.copyfileobj(src, dst)
            dst.flush()
            os.fsync(dst.fileno())
        assert sha(temporary) == sha(source)
        temporary.replace(destination)


def main():
    record = json.loads((OUT / 'build-record.json').read_text())
    static = json.loads((OUT / 'static-verification.json').read_text())
    device = json.loads((OUT / 'device-verification.json').read_text())
    apk = OUT / APK_NAME
    assert sha(apk) == record['apk_sha256'] == static['apk_sha256'] == device['apk_sha256'] == ACCEPTED_SHA
    assert apk.stat().st_size == record['apk_bytes'] == 82161245
    assert static['apk_v2_v3_valid'] and static['dex_string_ids_strictly_sorted']
    assert static['dex'] == 12 and len(static['plugins']) == 9
    cert = ARCHIVE / 'signer.der'
    assert sha(cert) == record['certificate_sha256'] == static['signer_sha256']
    for name in ['kore-own.keystore', 'keystore-password.txt', 'payload-root.key']:
        assert (ARCHIVE / name).is_file()
        assert (ARCHIVE / name).stat().st_mode & 0o077 == 0
    copy_same(apk, ARCHIVE / 'releases' / APK_NAME)
    for name in ['signer.der', 'signer-public.json']:
        copy_same(ARCHIVE / name, OUT / name)

    environment = {
        'scope': 'same-host reproducible workflow; not a portable Gradle source project',
        'python': sys.version.split()[0], 'platform': platform.platform(),
        'packages': {name: metadata.version(name) for name in ['cryptography', 'pycryptodome', 'androguard', 'loguru']},
        'commands': {name: shutil.which(name) for name in ['java', 'javac', 'apktool', 'smali', 'baksmali',
                     'dalvik-exchange', 'apksigner', 'zipalign', 'aapt', 'keep-latest']},
        'android_class_library': '/usr/share/java/com.android.android-23.jar',
        'work_root': str(ROOT), 'private_archive_required_for_updates': str(ARCHIVE),
        'original_rar_sha256': 'e8114277bd8ea5c96d4ec3c3192c7348fc31606030f2c9846936db181ddbbe50',
        'new_build_requires_new_static_and_device_results': True,
    }
    assert all(environment['commands'].values()), 'Required build command is missing'
    (OUT / 'BUILD-ENVIRONMENT.json').write_bytes(encoded(environment))

    sources = ['README.md', 'GOAL.md', 'rebuild.py', 'export_stage1.py', 'extract_input.py', 'init_signer.py',
               'build_identity.py', 'NativeIdentity.java.in', 'build_host_dex.py', 'binary_patch.py',
               'rewrite_dex.py', 'verify_dex_order.py', 'build_stage1.py', 'verify_build.py',
               'record_dex_regression.py', 'playback_fixture.py', 'native-recovery/recover_kore.py',
               'native-recovery/README.md', 'native-recovery/seed-check/Context.java',
               'native-recovery/seed-check/AssetManager.java', 'native-recovery/seed-check/SeedCheck.java',
               'native-recovery/seed-check/run_seed_check.py', 'native-recovery/seed-check/README.md',
               'native-recovery/seed-check/result.json', 'contract-analysis/host-plugin-contract.md',
               'contract-analysis/payload-coexist-addendum.md']
    files = {'project/' + name: PROJECT / name for name in sources}
    reports = ['build-record.json', 'static-verification.json', 'device-verification.json', 'apk-signature.txt',
               'apk-badging.txt', 'dex-regression.json', 'player-architecture.md',
               'ROLLBACK.md', 'BUILD-ENVIRONMENT.json', 'FINAL-ACCEPTANCE.md', 'space-cleanup.json']
    files.update({'reports/' + name: OUT / name for name in reports})
    files['MANUAL-ACCEPTANCE.md'] = OUT / 'MANUAL-ACCEPTANCE.md'
    files['manual-test.srt'] = OUT / 'manual-test.srt'
    files['README.md'] = OUT / 'DELIVERY-README.md'
    files['public/signer.der'] = OUT / 'signer.der'
    files['public/signer-public.json'] = OUT / 'signer-public.json'
    for label, path in [('identity-check', ROOT / 'identity-build/identity-check.json'),
                        ('host-code-check', ROOT / 'host-code-build/host-code-check.json'),
                        ('original-payload-verification', ROOT / 'native-worker/verification.json')]:
        snapshot = OUT / (label + '.json')
        if path.is_file():
            copy_same(path, snapshot)
        assert snapshot.is_file(), f'Missing validation snapshot: {snapshot}'
        files['reports/' + label + '.json'] = snapshot
    plugin_rows = {p['id']: p for p in static['plugins']}
    for pid, entry in record['payloads'].items():
        if pid == 'core':
            continue
        path = Path(entry['output'])
        assert path.parent == OUT / 'plugins' and path.suffix == '.koreplugin'
        assert sha(path) == entry['container_sha256'] == plugin_rows[pid]['container_sha256']
        files['plugins/' + path.name] = path
    assert len([n for n in files if n.startswith('plugins/')]) == 9
    assert all(p.is_file() and not p.is_symlink() for p in files.values())
    assert all(not any(word in n.lower() for word in ['.keystore', '.jks', 'password', 'payload-root']) for n in files)
    entries = {name: {'size': path.stat().st_size, 'sha256': sha(path)} for name, path in sorted(files.items())}
    manifest = {'apk': {'name': APK_NAME, 'size': apk.stat().st_size, 'sha256': ACCEPTED_SHA},
                'signer_sha256': sha(cert), 'private_signing_material_included': False, 'entries': entries}
    extra = {'MANIFEST.json': encoded(manifest),
             'SHA256SUMS.txt': ''.join(f"{row['sha256']}  {name}\n" for name, row in entries.items()).encode()}
    checks = {**entries, **{n: {'size': len(b), 'sha256': hashlib.sha256(b).hexdigest()} for n, b in extra.items()}}
    if not MATERIALS.exists():
        staged = MATERIALS.with_suffix('.zip.part')
        with staged.open('xb') as dest:
            with zipfile.ZipFile(dest, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as packed:
                for name, path in sorted(files.items()):
                    packed.write(path, name, compress_type=zipfile.ZIP_STORED if name.startswith('plugins/') else zipfile.ZIP_DEFLATED)
                for name, content in extra.items():
                    packed.writestr(name, content)
            dest.flush()
            os.fsync(dest.fileno())
        staged.replace(MATERIALS)
    # Check every member, including an already exported archive, before reporting success.
    with zipfile.ZipFile(MATERIALS) as packed:
        assert len(packed.namelist()) == len(set(packed.namelist())) == len(checks)
        assert set(packed.namelist()) == set(checks)
        assert packed.testzip() is None
        for name, row in checks.items():
            with packed.open(name) as stream:
                assert hashlib.file_digest(stream, 'sha256').hexdigest() == row['sha256'], name
            assert packed.getinfo(name).file_size == row['size'], name
    result = {'checked_at_utc': datetime.now(timezone.utc).isoformat(),
              'apk': manifest['apk'], 'materials': {'path': str(MATERIALS), 'sha256': sha(MATERIALS), 'size': MATERIALS.stat().st_size},
              'all_archive_members_verified': True, 'archive_members': len(checks), 'matching_plugins': 9,
              'public_certificate_verified': True, 'private_signing_files_excluded_by_allowlist': True,
              'durable_baseline_copy': str(ARCHIVE / 'releases' / APK_NAME),
              'stage_complete': device['stage_complete'], 'pending': device['pending']}
    (OUT / 'delivery-verification.json').write_bytes(encoded(result))
    print(encoded(result).decode(), end='')


if __name__ == '__main__':
    main()
