"""Offline, same-version Chaquopy XML rebuild: NDK 29/API 24, both ARM ABIs."""

import argparse
import base64
import hashlib
import json
import os
import platform
import re
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from pathlib import Path, PurePosixPath


HERE = Path(__file__).resolve().parent
MANIFEST = HERE / 'xml-sources.json'
BUILD = '3kino1'
NDK_VERSION = '29.0.14206865'
ABIS = {'armeabi-v7a': ('armv7a-linux-androideabi', 'arm-linux-androideabi', 1, 40),
        'arm64-v8a': ('aarch64-linux-android', 'aarch64-linux-android', 2, 183)}
PACKAGES = {'libxml2-2.9.8': ('libxml2.so',),
            'libxslt-1.1.32': ('libxslt.so', 'libexslt.so')}
SYSTEM = {'libc.so', 'libm.so', 'libdl.so', 'libz.so'}
NEEDED = {'libxml2.so': SYSTEM,
          'libxslt.so': {'libc.so', 'libm.so', 'libdl.so', 'libxml2.so'},
          'libexslt.so': {'libc.so', 'libm.so', 'libdl.so', 'libxml2.so', 'libxslt.so'}}
LXML = ('_elementpath.so', 'builder.so', 'etree.so', 'objectify.so', 'sax.so', 'html/diff.so')
GNU_BOUNDARIES = {'_edata', '__bss_start', '_end', '__bss_start__', '__bss_end__', '__end__', '_bss_end__'}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def verify_inputs(paths):
    entries = json.loads(MANIFEST.read_text())['inputs']
    expected = {item['sha256']: item['name'] for item in entries}
    if len(expected) != len(entries) or len(set(expected.values())) != len(entries):
        raise ValueError('Duplicate XML manifest name or SHA-256')
    if len(paths) != len(expected):
        raise ValueError(f'Unexpected or duplicate XML inputs: {[path.name for path in paths]}')
    files = {}
    for path in paths:
        # Ivy caches add the module revision to filenames. Pinned bytes, not a cache
        # basename, identify the canonical source/wheel used by the build recipe.
        name = expected.get(digest(path.read_bytes()))
        if name is None:
            raise ValueError(f'SHA-256 mismatch: {path.name}')
        if name in files:
            raise ValueError(f'Unexpected or duplicate XML inputs: {name}')
        files[name] = path
    return files


def safe_name(name):
    path = PurePosixPath(name)
    if not name or path.is_absolute() or '..' in path.parts or '\\' in name:
        raise ValueError(f'Unsafe archive path: {name}')
    return path


def unpack(path, dest):
    with tarfile.open(path) as archive:
        members = archive.getmembers()
        for item in members:
            safe_name(item.name)
            if not (item.isfile() or item.isdir()):
                raise ValueError(f'Unsupported archive entry: {item.name}')
        for item in members:
            target = dest / item.name
            if item.isdir():
                target.mkdir(parents=True, exist_ok=True)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(archive.extractfile(item).read())
                target.chmod(item.mode & 0o777)
                # Keep release-generated configure/Makefile.in newer than their inputs.
                os.utime(target, (item.mtime, item.mtime))


def wheel_files(path):
    with zipfile.ZipFile(path) as archive:
        result = {}
        for item in archive.infolist():
            safe_name(item.filename)
            if item.is_dir():
                continue
            if item.filename in result or (item.external_attr >> 16) & 0o170000 == 0o120000:
                raise ValueError(f'Duplicate/link wheel entry: {item.filename}')
            result[item.filename] = archive.read(item)
        return result


def tools_for(ndk):
    if platform.system() != 'Linux' or platform.machine() != 'x86_64':
        raise ValueError('Build XML wheels on Linux x86_64 GitHub Actions, not this device')
    if not re.search(r'^Pkg.Revision\s*=\s*' + re.escape(NDK_VERSION) + r'\s*$',
                     (ndk / 'source.properties').read_text(), re.M):
        raise ValueError(f'XML build requires NDK {NDK_VERSION}')
    return ndk.resolve() / 'toolchains/llvm/prebuilt/linux-x86_64/bin'


def report_elf(tools, path):
    return subprocess.check_output([tools / 'llvm-readelf', '--wide', '--program-headers',
                                    '--dynamic', '--dyn-syms', '--version-info', path], text=True,
                                    env={**os.environ, 'LC_ALL': 'C'})


def check_search_paths(args, roots):
    for index, arg in enumerate(args):
        for flag in ('-idirafter', '-isystem', '-iquote', '-I', '-L'):
            if arg.startswith(flag):
                value = arg[len(flag):] or args[index + 1]
                if not any(Path(value).resolve().is_relative_to(root) for root in roots):
                    raise ValueError(f'Host include/library path is forbidden: {value}')
                break


def compiler_wrapper(tools, work, name):
    wrapper = work / 'wrappers' / name
    wrapper.parent.mkdir(exist_ok=True)
    roots = [str(work.resolve()), str(tools.parents[4].resolve())]
    # Old configure scripts probe -lpthread, but Bionic provides pthread in
    # libc. Translate to Clang's Android-aware flag, keeping the real probe.
    wrapper.write_text(f'#!{sys.executable} -B\nimport os, sys\nfrom pathlib import Path\n'
                       f'sys.path.insert(0, {str(HERE)!r})\n'
                       'from build_xml import check_search_paths\n'
                       "args = ['-pthread' if arg == '-lpthread' else arg for arg in sys.argv[1:]]\n"
                       f'check_search_paths(args, [Path(p) for p in {roots!r}])\n'
                       f'os.execv({str(tools / name)!r}, [{str(tools / name)!r}, *args])\n')
    wrapper.chmod(0o755)
    return str(wrapper)


def symbols(report):
    exports, imports = {}, set()
    version_nodes = version_definitions(report, include_base=True)
    for line in report.splitlines():
        fields = line.split()
        if len(fields) < 8 or not fields[0].rstrip(':').isdigit():
            continue
        # Keep @/@@: a same-name export with a different ELF version is not ABI-compatible.
        name = fields[7]
        if fields[6] == 'UND':
            imports.add(name)
        elif fields[4] in ('GLOBAL', 'WEAK') and fields[5] in ('DEFAULT', 'PROTECTED'):
            # GNU ld's zero-sized absolute section-boundary markers are linker
            # implementation details, not XML API. Do not fabricate them in LLD.
            if name in GNU_BOUNDARIES and fields[6] == 'ABS' and fields[3] == 'NOTYPE' and int(fields[2], 0) == 0:
                continue
            # GNU ld also exports VERDEF nodes as zero-valued absolute OBJECTs;
            # LLD keeps the version definitions without these redundant dynsyms.
            node = name.split('@@')[0]
            if (node in version_nodes and name in (node, f'{node}@@{node}') and fields[6] == 'ABS' and
                    fields[3] == 'OBJECT' and int(fields[1], 16) == 0 and int(fields[2], 0) == 0):
                continue
            exports[name] = [fields[3], int(fields[2], 0)]
    return exports, imports


def _version_entries(report):
    section = re.search(r'Version definition section[^\n]*\n(.*?)(?=\nVersion |\Z)', report, re.S)
    entries = []
    for line in section[1].splitlines() if section else ():
        entry = re.search(r'\bFlags:\s+(\S+).*?\bName:\s+(\S+)', line)
        if entry:
            entries.append(entry.groups())
    return entries


def version_definitions(report, *, include_base=False):
    """Named VERDEF nodes; BASE is linker metadata whose presence LLD makes optional."""
    return {name for flags, name in _version_entries(report) if include_base or flags != 'BASE'}


def check_elf(abi, data, report, soname=None, previous=None, aligned=True, *, previous_versions=None):
    _, _, elf_class, machine = ABIS[abi]
    if (data[:6] != b'\x7fELF' + bytes([elf_class, 1]) or
            int.from_bytes(data[16:18], 'little') != 3 or
            int.from_bytes(data[18:20], 'little') != machine):
        raise ValueError(f'Wrong ELF ABI/type: {abi}')
    loads = [line.split() for line in report.splitlines() if line.lstrip().startswith('LOAD ')]
    if not loads:
        raise ValueError('ELF has no LOAD segments')
    for fields in loads:
        offset, address, _, size, memory = map(lambda x: int(x, 0), fields[1:6])
        align = int(fields[-1], 0)
        if (size > memory or offset + size > len(data) or align == 0 or align & (align - 1) or
                (aligned and (align < 16384 or offset % 16384 != address % 16384))):
            raise ValueError(f'Invalid ELF LOAD alignment/layout: {abi}')
    needed = set(re.findall(r'\(NEEDED\).*?\[([^]]+)\]', report))
    if re.search(r'\((?:RPATH|RUNPATH)\)', report):
        raise ValueError('Build-machine library search path in ELF')
    if soname:
        if re.findall(r'\(SONAME\).*?\[([^]]+)\]', report) != [soname]:
            raise ValueError(f'Wrong SONAME: {soname}')
        if needed != NEEDED[soname]:
            raise ValueError(f'Unexpected dependencies for {soname}: {sorted(needed)}')
        bases = [name for flags, name in _version_entries(report) if flags == 'BASE']
        if bases and bases != [soname]:
            raise ValueError(f'Wrong ELF BASE version definition: {soname}')
    elif needed - (SYSTEM | set(NEEDED) | {'libpython3.11.so'}):
        raise ValueError(f'Unexpected lxml dependencies: {sorted(needed)}')
    exports, imports = symbols(report)
    for name, (kind, size) in (previous or {}).items():
        if name not in exports or exports[name][0] != kind or (kind in ('OBJECT', 'TLS') and exports[name][1] != size):
            raise ValueError(f'Missing/changed public symbol: {name}')
    if previous_versions is not None and version_definitions(report) != set(previous_versions):
        raise ValueError(f'Changed ELF version definitions: {soname}')
    return exports, imports


def wheel_name(package, abi):
    return f'chaquopy_{package}-{BUILD}-py3-none-android_24_{abi.replace("-", "_")}.whl'


def write_wheel(out, template, package, abi, libraries, licenses=None):
    contents = wheel_files(template)
    info = f'chaquopy_{package}.dist-info'
    expected = {f'chaquopy/lib/{name}' for name in PACKAGES[package]}
    if {name for name in contents if name.endswith('.so')} != expected:
        raise ValueError('Unexpected template native layout')
    for name in expected:
        contents[name] = libraries[Path(name).name]
    for name, data in (licenses or {}).items():
        contents[f'{info}/licenses/xz-5.2.4/{name}'] = data
    tag = f'py3-none-android_24_{abi.replace("-", "_")}'
    contents[f'{info}/WHEEL'] = (f'Wheel-Version: 1.0\nRoot-Is-Purelib: false\n'
                                f'Generator: kino\nBuild: {BUILD}\nTag: {tag}\n\n').encode()
    record = []
    for name in sorted(contents.keys() - {f'{info}/RECORD'}):
        data = contents[name]
        hashed = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).decode().rstrip('=')
        record.append(f'{name},sha256={hashed},{len(data)}\n')
    contents[f'{info}/RECORD'] = (''.join(record) + f'{info}/RECORD,,\n').encode()
    path = out / wheel_name(package, abi)
    with zipfile.ZipFile(path, 'w') as archive:
        for name, data in sorted(contents.items()):
            archive.writestr(zipfile.ZipInfo(name), data, compress_type=zipfile.ZIP_DEFLATED)
    return path


def compile_abi(tools, work, abi, files):
    work.mkdir()
    for source in ('xz-5.2.4', *PACKAGES):
        unpack(files[f'{source}.tar.xz'], work)
    stage = work / 'stage'
    prefix = stage / 'chaquopy'
    clang, host, _, _ = ABIS[abi]
    flags = (f'-O2 -fPIC -D_REENTRANT -D__BIONIC_NO_PAGE_SIZE_MACRO '
             f'-ffile-prefix-map={work}=. -fdebug-prefix-map={work}=. '
             '-Wno-error=implicit-function-declaration -Wno-error=incompatible-pointer-types')
    if abi == 'armeabi-v7a':
        flags += ' -march=armv7-a -mthumb'
    env = {'PATH': f'{tools}:{os.defpath}', 'HOME': str(work), 'LANG': 'C', 'LC_ALL': 'C',
           'TZ': 'UTC', 'SOURCE_DATE_EPOCH': '0', 'CONFIG_SITE': '/dev/null',
           'CC': compiler_wrapper(tools, work, f'{clang}24-clang'),
           'CXX': compiler_wrapper(tools, work, f'{clang}24-clang++'),
           'AR': str(tools / 'llvm-ar'), 'RANLIB': str(tools / 'llvm-ranlib'),
           'NM': str(tools / 'llvm-nm'), 'STRIP': str(tools / 'llvm-strip'),
           'CFLAGS': flags, 'CPPFLAGS': f'-I{prefix}/include', 'CXXFLAGS': flags,
           # Old version scripts list disabled/platform-only symbols. Keep actual
           # undefined references fatal, while allowing unused version entries.
            'LDFLAGS': f'-L{prefix}/lib -Wl,--no-undefined,--undefined-version,--build-id=sha1,--no-rosegment '
                       '-Wl,-z,max-page-size=16384,-z,common-page-size=16384',
           'LIBS': '-lm -ldl', 'PKG_CONFIG': 'false', 'PKG_CONFIG_LIBDIR': str(prefix / 'lib/pkgconfig')}

    def make(source, options, install=False, targets=()):
        cwd = work / source
        # Android libtool propagates libdir as -L when linking dependent .la
        # libraries. Use the real staging prefix, not an unstaged install path.
        subprocess.run(['sh', 'configure', '--build=x86_64-pc-linux-gnu', f'--host={host}',
                        f'--prefix={prefix}', '--disable-dependency-tracking', *options], cwd=cwd, env=env, check=True)
        subprocess.run(['make', '-j4', *targets], cwd=cwd, env=env, check=True)
        if install:
            subprocess.run(['make', 'install'], cwd=cwd, env=env, check=True)

    # Original target/build-xz.sh: 5.2.4, static PIC. No libiconv or host pkg-config.
    make('xz-5.2.4', ['--disable-shared', '--with-pic', '--disable-xz', '--disable-xzdec',
                     '--disable-lzmadec', '--disable-lzmainfo', '--disable-scripts', '--disable-doc'], True)
    # Wheels contain libraries, not CLI tools which cause libtool to relink
    # against unstaged /chaquopy paths. Keep the compiler's path guard strict.
    make('libxml2-2.9.8', ['--without-python', '--without-iconv', '--without-icu',
                          f'--with-lzma={prefix}', '--with-zlib', '--disable-static'], targets=('libxml2.la',))
    # Stage only required target artifacts for the next library's configure/link.
    xml = work / 'libxml2-2.9.8'
    (prefix / 'lib/libxml2.so').write_bytes((xml / '.libs/libxml2.so').read_bytes())
    includes = prefix / 'include/libxml2/libxml'
    includes.mkdir(parents=True)
    for path in (xml / 'include/libxml').glob('*.h'):
        (includes / path.name).write_bytes(path.read_bytes())
    config = prefix / 'bin/xml2-config'
    config.parent.mkdir(exist_ok=True)
    config.write_bytes((xml / 'xml2-config').read_bytes())
    config.chmod(0o755)
    env['XML_CONFIG'] = str(config)
    # libxslt and libexslt use no zlib symbols directly. xml2-config --libs adds
    # transitive -lz (and this libtool puts -Wl flags after -l in compiler_flags),
    # which LLD records as an extra libz.so DT_NEEDED entry on libxslt. Supply the
    # direct link flags explicitly; libxslt.la then propagates clean flags to libexslt.
    env['LIBXML_CFLAGS'] = f'-I{prefix}/include/libxml2'
    env['LIBXML_LIBS'] = f'-L{prefix}/lib -lxml2'
    make('libxslt-1.1.32', ['--without-crypto', '--without-python', '--disable-static',
                           f'--with-libxml-prefix={prefix}'], targets=('SUBDIRS=libxslt libexslt',))
    return {'libxml2.so': xml / '.libs/libxml2.so',
            'libxslt.so': work / 'libxslt-1.1.32/libxslt/.libs/libxslt.so',
            'libexslt.so': work / 'libxslt-1.1.32/libexslt/.libs/libexslt.so'}


def build(out, ndk, archives):
    files = verify_inputs(archives)  # Authenticate every input before extracting any of them.
    tools = tools_for(ndk)
    out.mkdir(parents=True, exist_ok=True)
    proof = {'script': digest(Path(__file__).read_bytes()), 'manifest': digest(MANIFEST.read_bytes()), 'abis': {}}
    with tempfile.TemporaryDirectory(prefix='kino-xml-') as temp:
        root = Path(temp)
        for abi in ABIS:
            paths = compile_abi(tools, root / abi, abi, files)
            libraries, baseline, versions = {}, {}, {}
            for package, names in PACKAGES.items():
                template = next(path for name, path in files.items() if name.startswith(f'chaquopy_{package}-')
                                and name.endswith(abi.replace('-', '_') + '.whl'))
                original = wheel_files(template)
                for name in names:
                    old = root / ('old-' + name)
                    old.write_bytes(original[f'chaquopy/lib/{name}'])
                    old_report = report_elf(tools, old)
                    previous, _ = check_elf(abi, old.read_bytes(), old_report, name, aligned=False)
                    old_versions = version_definitions(old_report)
                    subprocess.run([tools / 'llvm-strip', '--strip-unneeded', paths[name]], check=True)
                    libraries[name] = paths[name].read_bytes()
                    check_elf(abi, libraries[name], report_elf(tools, paths[name]), name, previous,
                              previous_versions=old_versions)
                    baseline[name] = previous
                    versions[name] = sorted(old_versions)
                if package.startswith('libxml2'):
                    header = 'chaquopy/include/libxml2/libxml/xmlversion.h'
                    if original[header] != (root / abi / 'stage' / header).read_bytes():
                        raise ValueError('libxml2 feature configuration changed')
                # Only liblzma is linked: COPYING explicitly places it in the public domain.
                licenses = {name: (root / abi / 'xz-5.2.4' / name).read_bytes()
                            for name in ('COPYING', 'AUTHORS')} if package.startswith('libxml2') else {}
                wheel = write_wheel(out, template, package, abi, libraries, licenses)
                print(f'Built and verified {wheel.name}: {digest(wheel.read_bytes())}', flush=True)
            proof['abis'][abi] = {'exports': baseline, 'version_definitions': versions,
                                 'wheels': {package: digest((out / wheel_name(package, abi)).read_bytes()) for package in PACKAGES}}
    (out / 'xml-verified.json').write_text(json.dumps(proof, sort_keys=True) + '\n')


def verify(installed, out, ndk):
    tools = tools_for(ndk)
    proof = json.loads((out / 'xml-verified.json').read_text())
    if proof['script'] != digest(Path(__file__).read_bytes()) or proof['manifest'] != digest(MANIFEST.read_bytes()):
        raise ValueError('Stale XML build: rebuild with current script and manifest')
    for abi in ABIS:
        available = set()
        for package, names in PACKAGES.items():
            wheel = out / wheel_name(package, abi)
            if digest(wheel.read_bytes()) != proof['abis'][abi]['wheels'][package]:
                raise ValueError('XML wheel differs from verified build')
            contents = wheel_files(wheel)
            for name in names:
                path = installed / abi / 'chaquopy/lib' / name
                data = path.read_bytes()
                if data != contents[f'chaquopy/lib/{name}']:
                    raise ValueError(f'Installed XML library fell back or changed: {abi}/{name}')
                exports, _ = check_elf(abi, data, report_elf(tools, path), name, proof['abis'][abi]['exports'][name],
                                       previous_versions=proof['abis'][abi]['version_definitions'][name])
                available.update(name.replace('@@', '@') for name in exports)
                available.update(name.split('@@')[0] for name in exports if '@' not in name or '@@' in name)
        for name in LXML:
            path = installed / abi / 'lxml' / name
            _, imports = check_elf(abi, path.read_bytes(), report_elf(tools, path))
            missing = {name for name in imports if name.startswith(('xml', '__xml', 'html', 'xslt', 'exslt'))} - available
            if missing:
                raise ValueError(f'Unresolved lxml XML symbols: {sorted(missing)}')
        print(f'Verified installed XML and all six lxml extensions: {abi}, 16 KiB', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    compile_parser = commands.add_parser('build')
    compile_parser.add_argument('out', type=Path)
    compile_parser.add_argument('ndk', type=Path)
    compile_parser.add_argument('archives', type=Path, nargs='+')
    verify_parser = commands.add_parser('verify')
    verify_parser.add_argument('installed', type=Path)
    verify_parser.add_argument('out', type=Path)
    verify_parser.add_argument('ndk', type=Path)
    args = parser.parse_args()
    if args.command == 'build':
        build(args.out.resolve(), args.ndk.resolve(), args.archives)
    else:
        verify(args.installed.resolve(), args.out.resolve(), args.ndk.resolve())


if __name__ == '__main__':
    main()
