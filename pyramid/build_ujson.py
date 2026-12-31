"""Build the two missing Android cp311 wheels from Gradle's pinned inputs, without pip."""

import argparse
import base64
import hashlib
import os
import re
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from pathlib import Path


PACKAGE = 'ujson-5.11.0'
TARGET = 'target-3.11.17-0'
# https://pypi.org/pypi/ujson/5.11.0/json (sdist)
# https://repo.maven.apache.org/maven2/com/chaquo/python/target/3.11.17-0/ (SHA-256 of the zips)
SHA256 = {
    f'{PACKAGE}.tar.gz': 'e204ae6f909f099ba6b6b942131cee359ddda2b6e4ea39c12eb8b991fe2010e0',
    f'{TARGET}-armeabi-v7a.zip': '7516b90fcb8a5a2df70e5f9899aab7e63fa43efa0455c3ba7b846ae54d70ee2c',
    f'{TARGET}-arm64-v8a.zip': '399b58d04898f2c7d5f0044e141bdf3818552e538e5f36d06d7fe0bebc298582',
}
# Clang target, ELF class and e_machine.
ABIS = {'armeabi-v7a': ('armv7a-linux-androideabi24', 1, 40),
        'arm64-v8a': ('aarch64-linux-android24', 2, 183)}


def verify_inputs(paths):
    files = {path.name: path for path in paths}
    if files.keys() != SHA256.keys() or len(files) != len(paths):
        raise ValueError(f'Unexpected ujson inputs: {list(files)}')
    for name, path in files.items():
        with path.open('rb') as stream:
            if hashlib.file_digest(stream, 'sha256').hexdigest() != SHA256[name]:
                raise ValueError(f'SHA-256 mismatch: {name}')
    return files


def check_elf(abi, data, report):
    _, elf_class, machine = ABIS[abi]
    if (data[:6] != b'\x7fELF' + bytes([elf_class, 1]) or
            int.from_bytes(data[18:20], 'little') != machine):
        raise ValueError(f'Wrong ELF architecture for {abi}')
    needed = set(re.findall(r'\(NEEDED\).*?\[([^]]+)\]', report))
    python = 'libpython3.11.so'
    if python not in needed or needed - {python, 'libc.so', 'libm.so', 'libdl.so', 'liblog.so'}:
        raise ValueError(f'Unexpected ujson dependencies for {abi}: {sorted(needed)}')
    if not re.search(r'\bFUNC\s+GLOBAL\s+DEFAULT\s+\d+\s+PyInit_ujson\s*$', report, re.M):
        raise ValueError(f'Missing PyInit_ujson export for {abi}')
    loads = [line.split()[-1] for line in report.splitlines() if line.lstrip().startswith('LOAD ')]
    if not loads or any(int(align, 0) < 16384 for align in loads):
        raise ValueError(f'Invalid ELF alignment for {abi}: {loads}')


def build_extension(tools, work, abi, target_zip):
    work.mkdir()
    with zipfile.ZipFile(target_zip) as archive:
        for name in archive.namelist():
            if name.startswith('include/python3.11/') or name == f'jniLibs/{abi}/libpython3.11.so':
                archive.extract(name, work)

    # Mirror the sdist's setup.py, including its bundled double-conversion and generated version.h.
    src = Path('..') / PACKAGE / 'src/ujson'
    dconv = src / 'deps/double-conversion/double-conversion'
    sources = [src / name for name in ('python/ujson.c', 'python/objToJSON.c', 'python/JSONtoObj.c',
                                        'lib/ultrajsonenc.c', 'lib/ultrajsondec.c', 'lib/dconv_wrapper.cc')]
    sources += sorted(dconv / file.name for file in (work / dconv).glob('*.cc'))
    target = '--target=' + ABIS[abi][0]
    exe = '.exe' if os.name == 'nt' else ''
    subprocess.run([tools / ('clang' + exe), target, '-O2', '-DNDEBUG', '-fPIC', '-fno-strict-aliasing',
                    '-D_GNU_SOURCE', '-Iinclude/python3.11', '-I', src / 'python', '-I', src / 'lib',
                    '-I', dconv, '-c', *sources], cwd=work, check=True)
    # No C++ objects cross the Python C API. Keep the static runtime private to this DSO.
    (work / 'exports.map').write_text('{ global: PyInit_ujson; local: *; };\n', encoding='ascii')
    subprocess.run([tools / ('clang++' + exe), target, '-shared', '-static-libstdc++',
                    '-Wl,--version-script=exports.map,--no-undefined,--strip-all,-z,max-page-size=16384',
                    *(file.with_suffix('.o').name for file in sources), f'-LjniLibs/{abi}',
                    '-lpython3.11', '-lm', '-o', 'ujson.so'], cwd=work, check=True)
    report = subprocess.check_output([tools / ('llvm-readelf' + exe), '--wide', '--program-headers',
                                      '--dynamic', '--dyn-syms', 'ujson.so'], cwd=work, text=True)
    data = (work / 'ujson.so').read_bytes()
    check_elf(abi, data, report)
    return data


def write_wheel(out, source, abi, extension):
    tag = 'cp311-cp311-android_24_' + abi.replace('-', '_')
    wheel = out / f'{PACKAGE}-0-{tag}.whl'
    info = f'{PACKAGE}.dist-info'
    license_path = 'src/ujson/deps/double-conversion/LICENSE'
    metadata = (source / 'PKG-INFO').read_bytes().replace(
        b'License-File: LICENSE.txt\n', f'License-File: LICENSE.txt\nLicense-File: {license_path}\n'.encode(), 1)
    contents = {
        'ujson.so': extension,
        'ujson-stubs/__init__.pyi': (source / 'ujson-stubs/__init__.pyi').read_bytes(),
        f'{info}/licenses/LICENSE.txt': (source / 'LICENSE.txt').read_bytes(),
        f'{info}/licenses/{license_path}': (source / license_path).read_bytes(),
        f'{info}/METADATA': metadata,
        f'{info}/WHEEL': (f'Wheel-Version: 1.0\nGenerator: kino\nRoot-Is-Purelib: false\n'
                          f'Build: 0\nTag: {tag}\n\n').encode(),
    }
    record = []
    for name, content in contents.items():
        digest = base64.urlsafe_b64encode(hashlib.sha256(content).digest()).decode().rstrip('=')
        record.append(f'{name},sha256={digest},{len(content)}\n')
    record.append(f'{info}/RECORD,,\n')
    contents[f'{info}/RECORD'] = ''.join(record).encode()
    with zipfile.ZipFile(wheel, 'w') as archive:
        for name, content in contents.items():
            # ZipInfo defaults to the same 1980 timestamp on every build.
            archive.writestr(zipfile.ZipInfo(name), content, compress_type=zipfile.ZIP_DEFLATED)
    return wheel


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path)
    parser.add_argument('ndk', type=Path)
    parser.add_argument('archives', type=Path, nargs=3)
    args = parser.parse_args()
    if sys.version_info[:2] != (3, 11):
        parser.error('Use the same Python 3.11 interpreter as Chaquopy')
    files = verify_inputs(args.archives)
    host = {'win32': 'windows', 'darwin': 'darwin', 'linux': 'linux'}[sys.platform]
    tools = args.ndk.resolve() / 'toolchains/llvm/prebuilt' / f'{host}-x86_64' / 'bin'
    args.out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='ujson-') as temp:
        root = Path(temp)
        with tarfile.open(files[f'{PACKAGE}.tar.gz']) as archive:
            for item in archive:
                if item.isfile() and item.name.endswith(('.c', '.cc', '.h', '.pyi', 'LICENSE', 'LICENSE.txt', 'PKG-INFO')):
                    path = root / item.name
                    if not path.resolve().is_relative_to(root.resolve() / PACKAGE):
                        raise ValueError(f'Invalid sdist entry: {item.name}')
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(archive.extractfile(item).read())
        for abi in ABIS:
            data = build_extension(tools, root / abi, abi, files[f'{TARGET}-{abi}.zip'])
            wheel = write_wheel(args.out, root / PACKAGE, abi, data)
            print(f'Built and verified {wheel.name}: ujson.so SHA-256 {hashlib.sha256(data).hexdigest()}')


if __name__ == '__main__':
    main()
