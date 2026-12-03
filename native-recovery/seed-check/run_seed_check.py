#!/usr/bin/env python3
"""Exercise the actual compiled NativeIdentity seeding methods in a JVM, without Android/JNI.

Only writes native-recovery/seed-check and native-worker/seed-check. No private keys.
"""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import zipfile

SOURCE = Path(__file__).resolve().parent
WORK = Path('/tmp/rev-kore-stage1/native-worker/seed-check')
CLASS = Path('/tmp/rev-kore-stage1/identity-build/classes/com/github/tvbox/osc/mobile/security/NativeIdentity.class')
APK = Path('/sdcard/Download/DSH-Go/kore-own-stage1/out/Kore-Own-stage1-arm64-20261203-105344.apk')
OLD = Path('/sdcard/Download/DSH-Go/kore-own-stage1/out/Kore-Own-stage1-arm64-20261203-102424.apk')
ANDROID = Path('/usr/share/java/com.android.android-23.jar')
CLASS_NAME = 'com/github/tvbox/osc/mobile/security/NativeIdentity.class'
BAD_UI = '8ae72952818b5aedeab081b8dc5efab82f8bbcb2ac3b094741d8d9f25df5b124'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    identity = WORK / 'identity' / CLASS_NAME
    identity.parent.mkdir(parents=True, exist_ok=True)
    compiled = CLASS.read_bytes()
    assert b'.own-baseline-v2' in compiled and BAD_UI.encode() in compiled
    for value in ['5344d131fbcd4f168d5bc46f56cddb5862debffef4d2e97f94f22b0e01730087',
                  'c156506e7ebacbb117e4c2bfa4b4973428de360f68fb29c9d95a384c6c716c4c']:
        assert value.encode() in compiled, 'Compiled class does not contain all migration hashes'
    identity.write_bytes(compiled)
    with zipfile.ZipFile(OLD) as archive:
        historical = archive.read('assets/kore-own/plugins/ui-arm64-v8a.koreplugin')
    assert sha(historical) == BAD_UI
    fixture = WORK / (BAD_UI + '.bad')
    fixture.write_bytes(historical)
    stubs = WORK / 'stub-classes'
    stubs.mkdir(exist_ok=True)
    classpath = f'{stubs}:{WORK}/identity:{ANDROID}'
    compile_args = ['javac', '--release', '8', '-cp', classpath, '-d', str(stubs)]
    compile_args += [str(SOURCE / name) for name in ['Context.java', 'AssetManager.java', 'SeedCheck.java']]
    subprocess.run(compile_args, check=True)
    run = subprocess.run(['java', '-Xmx256m', '-cp', classpath, 'SeedCheck', str(WORK / 'case'),
                          str(APK), str(fixture)], capture_output=True, text=True)
    output = run.stdout + run.stderr
    print(output, end='')
    (SOURCE / 'run.log').write_text(output)
    report = {'compiled_class': str(CLASS), 'compiled_class_sha256': sha(compiled),
              'snapshot_class': str(identity), 'android_jar': str(ANDROID), 'classpath': classpath,
              'bundled_apk': str(APK), 'historical_apk': str(OLD), 'fixture_ui_sha256': sha(historical),
              'javac_exit': 0, 'jvm_exit': run.returncode,
              'cases': [line.removeprefix('PASS ') for line in run.stdout.splitlines() if line.startswith('PASS ')],
              'production_methods_executed': ['seedBundled(Context)', 'brokenTrial(File)'],
              'device_or_jni_used': False}
    (SOURCE / 'result.json').write_text(json.dumps(report, indent=2) + '\n')
    assert run.returncode == 0, 'Actual compiled class regression failed'
    assert len(report['cases']) == 12


if __name__ == '__main__':
    main()
