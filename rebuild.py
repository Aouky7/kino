#!/usr/bin/env python3
"""Recreate the owner build from the fixed original attachment and archived signer."""
from pathlib import Path
import subprocess

PROJECT = Path(__file__).resolve().parent
ROOT = Path('/tmp/rev-kore-stage1')
HOST = ROOT / 'input/KORE-1201/Koreplay-mobile-universal-v1.0.9.apk'


def run(args):
    subprocess.run([str(a) for a in args], cwd=PROJECT, check=True)


def main():
    scripts = ['extract_input.py', 'init_signer.py', 'build_identity.py', 'build_host_dex.py',
               'build_stage1.py', 'verify_build.py', 'native-recovery/recover_kore.py']
    assert all((PROJECT / name).is_file() for name in scripts), 'Build material is incomplete'
    run(['python3', PROJECT / 'extract_input.py'])
    run(['python3', PROJECT / 'init_signer.py'])
    if not (ROOT / 'host-smali/smali_classes2').is_dir():
        run(['apktool', 'd', '-f', '-r', '-o', ROOT / 'host-smali', HOST])
    run(['python3', PROJECT / 'native-recovery/recover_kore.py'])
    for name in ['build_identity.py', 'build_host_dex.py', 'build_stage1.py', 'verify_build.py']:
        print('RUN', name, flush=True)
        run(['python3', PROJECT / name])
    subprocess.run(['keep-latest', 'build', '*.apk', '2'], cwd=ROOT, check=True)

if __name__ == '__main__':
    main()
