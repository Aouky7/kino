#!/usr/bin/env python3
"""Check an exported materials tree; optionally restore its pinned build inputs."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--restore-build', type=Path)
    args = parser.parse_args()
    root = args.root.resolve()
    manifest = json.loads((root/'MATERIALS.json').read_text())
    assert manifest['format'] == 'kore-mpv-materials-v1'
    rows = manifest['files']
    names = [row['path'] for row in rows]
    assert len(names) == len(set(names))
    inputs = []
    for row in rows:
        relative = Path(row['path'])
        assert not relative.is_absolute() and '..' not in relative.parts
        source = root/relative
        assert source.is_file() and not source.is_symlink()
        assert source.resolve().is_relative_to(root)
        assert source.stat().st_size == row['bytes'] and sha(source) == row['sha256'], row['path']
        if relative.parts[0] == 'build-inputs':
            inputs.append((source, Path(*relative.parts[1:])))
    assert len(inputs) == 9, 'Expected five DEX files and four native libraries'
    if args.restore_build:
        destination = args.restore_build.resolve()
        # Preflight every destination before copying; never replace differing inputs.
        for source, relative in inputs:
            target = destination/relative
            assert not target.is_symlink()
            assert target.resolve().is_relative_to(destination)
            assert not target.exists() or (target.is_file() and sha(target) == sha(source)), str(target)
        for source, relative in inputs:
            target = destination/relative
            target.parent.mkdir(parents=True, exist_ok=True)
            if not target.exists():
                shutil.copy2(source, target)
            assert sha(target) == sha(source)
    print(json.dumps({'status': 'MATERIALS_CHECK_PASS', 'verifiedFiles': len(rows),
                      'pinnedBuildInputs': len(inputs), 'restoreBuild': str(args.restore_build) if args.restore_build else None,
                      'limitation': 'Hash consistency, not an independent signature or a playback test'}, ensure_ascii=False))


if __name__ == '__main__':
    main()
