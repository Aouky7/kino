#!/usr/bin/env python3
"""Preserve sources, patches and the exact inputs needed to repackage this release."""
import argparse
from datetime import datetime
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent
BUILD = Path('/tmp/rev-kore-mpv-channel/build')


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def main():
    global BUILD
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--tracks-candidate', action='store_true')
    args = parser.parse_args()
    assert not args.output.exists(), 'Existing deliverables are never overwritten'
    reports = ROOT/('reports/tracks' if args.tracks_candidate else 'reports')
    out = ROOT/('out/tracks-candidate' if args.tracks_candidate else 'out')
    if args.tracks_candidate:
        BUILD = Path('/tmp/rev-kore-mpv-channel/tracks/build')
    build = json.loads((reports/'build-record.json').read_text())
    plugin = json.loads((reports/'plugin-build.json').read_text())
    routing = json.loads((ROOT/'reports/host-routing.json').read_text())
    native = json.loads((ROOT/'reports/native-aliases.json').read_text())
    files = {}
    def add(name, path, expected=None):
        assert name not in files and path.is_file() and not path.is_symlink(), name
        assert not Path(name).is_absolute() and '..' not in Path(name).parts
        if expected:
            assert sha(path) == expected, name
        files[name] = path
    for name in ['binary_patch.py', 'verify_dex_order.py', 'verify_build.py']:
        add(name, REPO/name)
    for path in sorted(ROOT.rglob('*')):
        relative = path.relative_to(ROOT)
        if path.is_file() and relative.parts[0] not in {'out', '__pycache__'} and '__pycache__' not in relative.parts:
            if path.suffix in {'.py', '.java', '.smali', '.md', '.json', '.txt'} and path.name != 'materials-export.json':
                add('mpv-channel/'+relative.as_posix(), path)
    add('mpv-channel/out/static-verification.json', out/'static-verification.json')
    if not args.tracks_candidate:
        add('mpv-channel/reports/adapter-check.json', Path('/tmp/rev-kore-mpv-channel/adapter-worker/adapter-check.json'))
        expected_dex = {'host': build['hostDex']['sha256'], 'host2': build['seedMigrationDex']['sha256'],
                        'mpv': plugin['sha256'],
                        'core': routing['dexVerification']['core']['outputSha256'],
                        'ui': routing['dexVerification']['ui']['outputSha256']}
    else:
        expected_dex = {'host': build['hostDex']['sha256'], 'host2': build['seedMigrationDex']['sha256'],
                        'mpv': plugin['sha256'],
                        'core': sha(BUILD/'core/classes.dex'), 'ui': sha(BUILD/'ui/classes.dex')}
    for label, digest in expected_dex.items():
        add('build-inputs/'+label+'/classes.dex', BUILD/label/'classes.dex', digest)
    for name, info in native['libraries'].items():
        add('build-inputs/native/arm64-v8a/'+name, BUILD/'native/arm64-v8a'/name, info['sha256'])
    for relative, digest in plugin['sources'].items():
        assert sha(ROOT/relative) == digest
    manifest = {'format': 'kore-mpv-materials-v1',
                'createdAt': datetime.now(ZoneInfo('Asia/Shanghai')).isoformat(),
                'releaseApkSha256': build['apkSha256'], 'baselineApkSha256': build['baselineSha256'],
                 'packageBaseSha256': build.get('packageBaseSha256'),
                'scope': 'MPV audio/video tracks candidate sources, smali patches, regression checks and pinned compiled inputs; not recovered full upstream source',
                'externalPrerequisites': ['matching accepted package base APK', 'local private signing archive', 'documented SDK and Python tools'],
                'privateSigningFilesIncluded': False, 'userDataIncluded': False,
                'files': [{'path': name, 'bytes': path.stat().st_size, 'sha256': sha(path)} for name, path in sorted(files.items())]}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(args.output, 'x', zipfile.ZIP_DEFLATED, compresslevel=3) as package:
        for name, path in sorted(files.items()):
            package.write(path, name)
        package.writestr('MATERIALS.json', json.dumps(manifest, ensure_ascii=False, indent=2)+'\n')
    with zipfile.ZipFile(args.output) as package:
        assert set(package.namelist()) == set(files) | {'MATERIALS.json'}
        assert package.testzip() is None
        for row in manifest['files']:
            with package.open(row['path']) as stream:
                assert hashlib.file_digest(stream, 'sha256').hexdigest() == row['sha256'], row['path']
        with tempfile.TemporaryDirectory(prefix='rev-kore-materials-check-') as folder:
            package.extractall(folder)
            restored = Path(folder)/'restored-build'
            subprocess.run([sys.executable, str(Path(folder)/'mpv-channel/verify_materials.py'),
                            '--root', folder, '--restore-build', str(restored)], check=True)
            for name, path in files.items():
                if name.startswith('build-inputs/'):
                    assert sha(restored/Path(name).relative_to('build-inputs')) == sha(path)
    result = {'materials': str(args.output.resolve()), 'sha256': sha(args.output), 'bytes': args.output.stat().st_size,
              'members': len(files)+1, 'allMemberHashesVerified': True, 'extractedVerifierAndNineInputRestorePassed': True,
              'releaseApkSha256': build['apkSha256'], 'hostOrPluginUpdated': False,
              'notEstablished': ['fresh full-source rebuild', 'bit-identical signed APK repack', 'new on-device feature verification']}
    (reports/'materials-export.json').write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n')
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
