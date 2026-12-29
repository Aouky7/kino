#!/usr/bin/env python3
"""Import or check the isolated arm64 MPV package. Requires GNU readelf."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[2]
META = ROOT / 'third_party/kino-mpv-native'
LIBS = ROOT / 'app-mobile/src/main/jniLibs/arm64-v8a'
ALIASES = {
    'libc++_shared.so': 'libmpv_cxx_rt.so',
    'libffmpeg.so': 'libmpvffm.so',
    'libmpv.so': 'libmpv.so',
    'libplayer.so': 'libmpvjni.so',
}
SYSTEM = set('libc.so libdl.so libm.so libz.so libandroid.so libmediandk.so liblog.so '
             'libjnigraphics.so libEGL.so libGLESv2.so libOpenSLES.so'.split())


def sha(data):
    return hashlib.sha256(data).hexdigest()


def inspect(path, expected, dependencies):
    info = subprocess.check_output(['readelf', '-WShld', path], text=True,
                                   env={**os.environ, 'LC_ALL': 'C'})
    sonames = re.findall(r'\(SONAME\).*?\[(.*?)\]', info)
    needed = set(re.findall(r'\(NEEDED\).*?\[(.*?)\]', info))
    if sonames != [expected] or needed - SYSTEM != dependencies or re.search(r'\(R(?:UN)?PATH\)', info):
        raise ValueError(f'{path}: unexpected linkage: {sonames}, {needed}')
    loads = [line.split() for line in info.splitlines() if line.lstrip().startswith('LOAD ')]
    if not re.search(r'Machine:\s+AArch64', info) or not re.search(r'Class:\s+ELF64', info):
        raise ValueError(f'{path}: not ARM64')
    if not loads or any(int(row[-1], 16) < 16384 or (int(row[1], 16) - int(row[2], 16)) % 16384
                        for row in loads):
        raise ValueError(f'{path}: invalid 16 KiB LOAD alignment')
    section = re.search(r'\] \.dynstr\s+STRTAB\s+\w+\s+(\w+)\s+(\w+)', info)
    if not section:
        raise ValueError(f'{path}: no dynamic string table')
    return tuple(int(v, 16) for v in section.groups())


def translate(path, names, dependencies):
    # Each library depends on all earlier entries, not another plugin's C++ or FFmpeg.
    start, size = inspect(path, path.name, dependencies)
    data = bytearray(path.read_bytes())
    for name in dependencies | {path.name}:
        old, new = name.encode(), names[name].encode()
        key = b'\0' + old + b'\0'
        if len(old) != len(new) or data.count(key, start, start + size) != 1:
            raise ValueError(f'{path}: expected a unique, equal-length .dynstr alias for {name}')
        index = data.index(key, start, start + size) + 1
        data[index:index + len(old)] = new
    return data


def package(inputs=None, run=None, output=LIBS):
    manifest = META / 'bundled.json'
    pins = (META / 'sources.json').read_bytes()
    if inputs and (inputs / 'sources.json').read_bytes() != pins:
        raise ValueError('artifact source revisions do not match sources.json')
    expected = None if inputs else json.loads(manifest.read_text())
    receipt = {'run': run if inputs else expected['run'], 'sourcesSha256': sha(pins), 'files': {}}
    reverse = {v: k for k, v in ALIASES.items()}
    for name, alias in ALIASES.items():
        target = output / alias
        if inputs:
            target.write_bytes(translate(inputs / name, ALIASES, {reverse[k] for k in receipt['files']}))
        upstream = sha(translate(target, reverse, set(receipt['files'])))
        if inputs and upstream != sha((inputs / name).read_bytes()):
            raise ValueError(f'{name}: alias round trip failed')
        receipt['files'][alias] = dict(input=name, inputSha256=upstream, bytes=target.stat().st_size,
                                       sha256=sha(target.read_bytes()))
    if inputs:
        # Do not touch the working tree until all four inputs pass in staging.
        for alias in ALIASES.values():
            shutil.copyfile(output / alias, LIBS / alias)
        manifest.write_text(json.dumps(receipt, indent=2) + '\n')
    elif receipt != expected:
        raise ValueError('MPV binaries or source pins differ from bundled.json')
    print(f"MPV native: {len(ALIASES)} ARM64 libraries, 16 KiB LOADs, isolated names, run {receipt['run']}")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--import-from', type=Path, help='replace the bundled libraries from this artifact')
    parser.add_argument('--run', type=int, help='GitHub Actions run ID for import')
    args = parser.parse_args()
    if bool(args.import_from) != bool(args.run):
        parser.error('use --import-from together with --run, or neither to check')
    if args.import_from:
        with TemporaryDirectory() as stage:
            package(args.import_from, args.run, Path(stage))
    else:
        package()
