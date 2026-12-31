"""Offline XML-wheel safety contracts; never compiles or loads native code."""

import base64
import csv
import hashlib
import importlib.util
import io
import json
import tarfile
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[2] / 'pyramid/build_xml.py'
spec = importlib.util.spec_from_file_location('build_xml', SCRIPT)
xml = importlib.util.module_from_spec(spec)
spec.loader.exec_module(xml)


def elf(abi):
    data = bytearray(256)
    data[:6] = b'\x7fELF' + bytes([xml.ABIS[abi][2], 1])
    data[16:18] = (3).to_bytes(2, 'little')
    data[18:20] = xml.ABIS[abi][3].to_bytes(2, 'little')
    return bytes(data)


def report(name='libxml2.so', imports=()):
    needed = xml.NEEDED.get(name, {'libpython3.11.so', 'libxml2.so'})
    result = 'LOAD 0x000000 0x000000 0x000000 0x000040 0x000080 R E 0x4000\n'
    result += ''.join(f' 0x01 (NEEDED) Shared library: [{item}]\n' for item in sorted(needed))
    if name in xml.NEEDED:
        result += f' 0x0e (SONAME) Library soname: [{name}]\n'
    result += '1: 00000100 8 OBJECT GLOBAL DEFAULT 7 xmlMemory\n'
    result += '2: 00000108 16 FUNC GLOBAL DEFAULT 7 xmlTest\n'
    result += ''.join(f'{i + 3}: 00000000 0 NOTYPE GLOBAL DEFAULT UND {item}\n' for i, item in enumerate(imports))
    return result


class XmlWheelTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def test_gradle_tracks_both_wheel_directories_with_supported_api(self):
        # Source contract only: the full Gradle/Chaquopy configuration runs in CI.
        gradle = SCRIPT.with_name('build.gradle').read_text()
        requirements = gradle.split("if (task.name.endsWith('PythonRequirements')) {", 1)[1].split('doLast {', 1)[0]
        self.assertNotIn('inputs.dirs(', requirements)  # TaskInputs has dir(), not dirs().
        for directory in ('ujsonWheelDir', 'xmlWheelDir'):
            self.assertIn(f'inputs.dir({directory})', requirements)
        # verify-release.py checks this late in release CI; fail locally on version skew.
        versions = json.loads((SCRIPT.parents[1] / 'tools/plugin-api/versions.json').read_text())
        gradle_app = (SCRIPT.parents[1] / 'app-mobile/build.gradle').read_text()
        self.assertEqual(versions['hostVersion'], xml.re.search(r"versionName '([^']+)'", gradle_app)[1])

    def template(self, package):
        path = self.root / f'{package}-template.whl'
        info = f'chaquopy_{package}.dist-info'
        contents = {f'{info}/METADATA': b'Metadata-Version: 1.2\nVersion: unchanged\n',
                    f'{info}/COPYING': b'original license\n', f'{info}/WHEEL': b'Build: 2\n',
                    f'{info}/RECORD': b'old record', 'chaquopy/include/test.h': b'old header'}
        contents.update({f'chaquopy/lib/{name}': b'old 4K library' for name in xml.PACKAGES[package]})
        with zipfile.ZipFile(path, 'w') as archive:
            for name, data in contents.items():
                archive.writestr(name, data)
        return path, contents

    def test_inputs_reject_bad_hash_duplicate_and_missing_before_build(self):
        path = self.root / 'source.tar.xz'
        path.write_bytes(b'pinned')
        manifest = self.root / 'manifest.json'
        manifest.write_text(json.dumps({'inputs': [{'name': path.name, 'sha256': xml.digest(b'pinned')}]}))
        with patch.object(xml, 'MANIFEST', manifest), patch.object(xml, 'compile_abi') as compile_abi:
            self.assertEqual(xml.verify_inputs([path]), {path.name: path})
            for files in ([], [path, path]):
                with self.assertRaisesRegex(ValueError, 'inputs'):
                    xml.verify_inputs(files)
            path.write_bytes(b'corrupt')
            with self.assertRaisesRegex(ValueError, 'SHA-256'):
                xml.build(self.root / 'out', self.root / 'ndk', [path])
            compile_abi.assert_not_called()

    def test_input_identity_survives_gradle_cache_renaming(self):
        # Gradle adds the module revision even when the Ivy URL pattern omits it.
        names = ('libxml2-2.9.8.tar.xz', 'chaquopy_libxml2-2.9.8-2-py3-none-android_21_arm64_v8a.whl')
        paths = [self.root / (Path(name).stem + '-1' + Path(name).suffix) for name in names]
        for name, path in zip(names, paths):
            path.write_bytes(name.encode())
        manifest = self.root / 'manifest.json'
        manifest.write_text(json.dumps({'inputs': [
            {'name': name, 'sha256': xml.digest(name.encode())} for name in names
        ]}))
        with patch.object(xml, 'MANIFEST', manifest):
            self.assertEqual(xml.verify_inputs(paths), dict(zip(names, paths)))
            with self.assertRaisesRegex(ValueError, 'duplicate'):
                xml.verify_inputs([paths[0], paths[0]])
            same_names = [self.root / str(index) / 'download' for index in range(2)]
            for source, target in zip(paths, same_names):
                target.parent.mkdir()
                target.write_bytes(source.read_bytes())
            self.assertEqual(xml.verify_inputs(same_names), dict(zip(names, same_names)))
            paths[1].write_bytes(b'corrupt renamed artifact')
            with self.assertRaisesRegex(ValueError, 'SHA-256'):
                xml.verify_inputs(paths)
            manifest.write_text(json.dumps({'inputs': [
                {'name': name, 'sha256': xml.digest(b'duplicate digest')} for name in names
            ]}))
            with self.assertRaisesRegex(ValueError, 'manifest'):
                xml.verify_inputs(paths)

    def test_archive_traversal_and_links_rejected(self):
        for name in ('../escape', '/absolute', 'nested/../../escape', 'windows\\escape'):
            with self.subTest(name=name), self.assertRaises(ValueError):
                xml.safe_name(name)
        path = self.root / 'bad.tar'
        with tarfile.open(path, 'w') as archive:
            item = tarfile.TarInfo('source/link')
            item.type = tarfile.SYMTYPE
            item.linkname = '/etc/passwd'
            archive.addfile(item)
        with self.assertRaisesRegex(ValueError, 'Unsupported'):
            xml.unpack(path, self.root / 'unpacked')
        self.assertFalse((self.root / 'unpacked').exists())
        with zipfile.ZipFile(self.root / 'bad.whl', 'w') as archive:
            archive.writestr('../escape', b'bad')
        with self.assertRaisesRegex(ValueError, 'Unsafe'):
            xml.wheel_files(self.root / 'bad.whl')
        with tarfile.open(self.root / 'safe.tar', 'w') as archive:
            item = tarfile.TarInfo('source/configure')
            item.size, item.mode, item.mtime = 2, 0o755, 1512345678
            archive.addfile(item, io.BytesIO(b'#!'))
        xml.unpack(self.root / 'safe.tar', self.root / 'source')
        configure = self.root / 'source/source/configure'
        self.assertEqual(configure.stat().st_mtime, item.mtime)
        self.assertEqual(configure.stat().st_mode & 0o777, item.mode)

    def test_elf_abi_alignment_layout_soname_dependency_and_symbols(self):
        for abi in xml.ABIS:
            good = report()
            baseline = {'xmlMemory': ['OBJECT', 8], 'xmlTest': ['FUNC', 16]}
            xml.check_elf(abi, elf(abi), good, 'libxml2.so', baseline)
            other = next(item for item in xml.ABIS if item != abi)
            with self.assertRaisesRegex(ValueError, 'ABI'):
                xml.check_elf(abi, elf(other), good, 'libxml2.so')
            cases = [(good.replace('0x4000', '0x1000'), 'alignment'),
                     (good.replace('0x000000 0x000000 0x000000', '0x000001 0x000000 0x000000'), 'layout'),
                     (good.replace('0x000040 0x000080', '0x001000 0x002000'), 'layout'),
                     (good.replace('(SONAME) Library soname: [libxml2.so]', '(SONAME) Library soname: [libxml2.so.2]'), 'SONAME'),
                     (good + '1 (NEEDED) [libhost.so]\n', 'dependencies'),
                     (good + '1 (RUNPATH) [/tmp/build]\n', 'search path'),
                     (good.replace('xmlTest', 'removed'), 'symbol'),
                     (good.replace('8 OBJECT', '4 OBJECT'), 'symbol')]
            for broken, message in cases:
                with self.subTest(abi=abi, message=message), self.assertRaisesRegex(ValueError, message):
                    xml.check_elf(abi, elf(abi), broken, 'libxml2.so', baseline)

    def test_repack_preserves_metadata_license_layout_and_complete_record(self):
        package = 'libxslt-1.1.32'
        template, original = self.template(package)
        libraries = {name: elf('armeabi-v7a') for name in xml.PACKAGES[package]}
        licenses = {'COPYING': b'liblzma public domain', 'AUTHORS': b'XZ authors'}
        path = xml.write_wheel(self.root, template, package, 'armeabi-v7a', libraries, licenses)
        first = path.read_bytes()
        contents = xml.wheel_files(path)
        for name, data in original.items():
            if not name.endswith(('.so', '/WHEEL', '/RECORD')):
                self.assertEqual(contents[name], data)
        self.assertIn(b'Build: 3kino1', contents[f'chaquopy_{package}.dist-info/WHEEL'])
        self.assertIn(b'android_24_armeabi_v7a', contents[f'chaquopy_{package}.dist-info/WHEEL'])
        self.assertEqual(contents[f'chaquopy_{package}.dist-info/licenses/xz-5.2.4/COPYING'], licenses['COPYING'])
        record = f'chaquopy_{package}.dist-info/RECORD'
        rows = list(csv.reader(io.StringIO(contents[record].decode())))
        self.assertEqual({row[0] for row in rows}, set(contents))
        for name, hashed, size in rows:
            if name == record:
                self.assertEqual((hashed, size), ('', ''))
            else:
                expected = base64.urlsafe_b64encode(hashlib.sha256(contents[name]).digest()).decode().rstrip('=')
                self.assertEqual((hashed, size), ('sha256=' + expected, str(len(contents[name]))))
        xml.write_wheel(self.root, template, package, 'armeabi-v7a', libraries, licenses)
        self.assertEqual(first, path.read_bytes())

    def test_compiler_forbids_host_include_and_library_paths(self):
        xml.check_search_paths(['-I', str(self.root / 'include'), '-L' + str(self.root / 'lib')], [self.root])
        for flags in (['-I/usr/include'], ['-L', '/usr/lib'], ['-isystem', '/opt/host/include']):
            with self.assertRaisesRegex(ValueError, 'Host include/library'):
                xml.check_search_paths(flags, [self.root])

    def test_android_pthread_mapping_keeps_real_probes_and_path_guard(self):
        tools = self.root / 'ndk/toolchains/llvm/prebuilt/linux-x86_64/bin'
        tools.mkdir(parents=True)
        for abi, (clang, _, _, _) in xml.ABIS.items():
            work = self.root / abi
            work.mkdir()
            name = f'{clang}24-clang'
            compiler = tools / name
            # A lightweight argv recorder, not a native compiler. The wrapper
            # must still invoke it, so configure's actual link probe is kept.
            compiler.write_text(f'#!{xml.sys.executable}\nimport json, sys\nprint(json.dumps(sys.argv[1:]))\n')
            compiler.chmod(0o755)
            wrapper = xml.compiler_wrapper(tools, work, name)
            args = ['conftest.c', '-lpthread', '-lm', '-Wl,--no-undefined']
            result = xml.subprocess.run([wrapper, *args], text=True, capture_output=True, check=True)
            self.assertEqual(json.loads(result.stdout), ['conftest.c', '-pthread', '-lm', '-Wl,--no-undefined'])
            result = xml.subprocess.run([wrapper, '-lpthread', '-L/chaquopy/lib'], text=True, capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('Host include/library path is forbidden', result.stderr)

    def test_legacy_version_script_flags_keep_link_and_alignment_guards(self):
        files = {f'{name}.tar.xz': self.root / name for name in ('xz-5.2.4', *xml.PACKAGES)}
        for abi in xml.ABIS:
            with patch.object(xml, 'unpack'), patch.object(xml, 'compiler_wrapper', return_value='target-clang'), \
                    patch.object(xml.subprocess, 'run', side_effect=RuntimeError('configure probe')) as run:
                with self.assertRaisesRegex(RuntimeError, 'configure probe'):
                    xml.compile_abi(self.root / 'tools', self.root / abi, abi, files)
            flags = run.call_args.kwargs['env']['LDFLAGS']
            for flag in ('--undefined-version', '--no-undefined', 'max-page-size=16384', 'common-page-size=16384'):
                self.assertIn(flag, flags)

    def test_build_selects_all_packaged_libraries_without_unshipped_cli(self):
        files = {f'{name}.tar.xz': self.root / name for name in ('xz-5.2.4', *xml.PACKAGES)}

        def unpack(archive, work):
            source = work / archive.name
            source.mkdir()
            if archive.name == 'libxml2-2.9.8':
                (source / '.libs').mkdir()
                (source / '.libs/libxml2.so').write_bytes(b'target library')
                (source / 'include/libxml').mkdir(parents=True)

        def run_command(command, *, cwd, env, check):
            prefix = self.root / abi / 'stage/chaquopy'
            if command[:2] == ['sh', 'configure']:
                # libtool records this libdir in .la files and propagates it to
                # dependent links (libexslt -> libxslt). DESTDIR cannot fix it.
                configured = Path(next(arg.split('=', 1)[1] for arg in command if arg.startswith('--prefix=')))
                xml.check_search_paths(['-L' + str(configured / 'lib')], [self.root / abi])
                self.assertEqual(configured, prefix)
                if cwd.name == 'libxml2-2.9.8':
                    (cwd / 'xml2-config').write_text(f'prefix={configured}\n')
                if cwd.name == 'libxslt-1.1.32':
                    # Direct libxml2 flags only: transitive -lz must not enter libxslt or
                    # propagate via libxslt.la to libexslt under LLD's default no-as-needed.
                    self.assertEqual(env['LIBXML_LIBS'], f'-L{prefix}/lib -lxml2')
                    self.assertEqual(env['LIBXML_CFLAGS'], f'-I{prefix}/include/libxml2')
            elif command[:2] == ['make', 'install']:
                self.assertEqual(command, ['make', 'install'])
                (prefix / 'lib').mkdir(parents=True)

        for abi in xml.ABIS:
            with patch.object(xml, 'unpack', side_effect=unpack), \
                    patch.object(xml, 'compiler_wrapper', return_value='target-clang'), \
                    patch.object(xml.subprocess, 'run', side_effect=run_command) as run:
                libraries = xml.compile_abi(self.root / 'tools', self.root / abi, abi, files)
            builds = {call.kwargs['cwd'].name: call.args[0] for call in run.call_args_list
                      if call.args[0][:2] == ['make', '-j4']}
            self.assertEqual(builds['libxml2-2.9.8'], ['make', '-j4', 'libxml2.la'])
            self.assertEqual(builds['libxslt-1.1.32'], ['make', '-j4', 'SUBDIRS=libxslt libexslt'])
            self.assertEqual(set(libraries), {'libxml2.so', 'libxslt.so', 'libexslt.so'})
            prefix = self.root / abi / 'stage/chaquopy'
            self.assertEqual((prefix / 'bin/xml2-config').read_text(), f'prefix={prefix}\n')

    def test_public_symbol_versions_are_not_erased(self):
        previous = {'xmlTest@@LIBXML2_2.4.30': ['FUNC', 16]}
        good = report().replace('xmlTest', 'xmlTest@@LIBXML2_2.4.30')
        xml.check_elf('arm64-v8a', elf('arm64-v8a'), good, 'libxml2.so', previous)
        with self.assertRaisesRegex(ValueError, 'symbol'):
            xml.check_elf('arm64-v8a', elf('arm64-v8a'), good.replace('LIBXML2_2.4.30', 'LIBXML2_2.6.0'), 'libxml2.so', previous)

    def test_gnu_linker_boundary_markers_are_not_library_api(self):
        markers = ('_edata', '__bss_start', '_end', '__bss_start__', '__bss_end__', '__end__', '_bss_end__')
        old = report() + ''.join(f'{i + 20}: 00001000 0 NOTYPE GLOBAL DEFAULT ABS {name}\n'
                                 for i, name in enumerate(markers))
        baseline, _ = xml.symbols(old)
        self.assertFalse(set(markers) & baseline.keys())
        xml.check_elf('arm64-v8a', elf('arm64-v8a'), report(), 'libxml2.so', baseline)
        # Exclude only the exact GNU marker shape, never same-name source API,
        # versioned names, or unrelated absolute symbols.
        for name, kind, size, section in [('_end', 'FUNC', 0, 'ABS'), ('_end', 'OBJECT', 8, 'ABS'),
                                           ('_end', 'TLS', 4, 'ABS'), ('_end', 'NOTYPE', 1, 'ABS'),
                                           ('_end', 'NOTYPE', 0, '7'), ('_end@@XML_1', 'NOTYPE', 0, 'ABS'),
                                           ('xmlAbsolute', 'NOTYPE', 0, 'ABS')]:
            exports, _ = xml.symbols(f'1: 00001000 {size} {kind} GLOBAL DEFAULT {section} {name}\n')
            self.assertIn(name, exports)
            with self.assertRaisesRegex(ValueError, 'public symbol'):
                xml.check_elf('arm64-v8a', elf('arm64-v8a'), report(), 'libxml2.so', exports)

    def test_version_definition_nodes_are_metadata_not_data_api(self):
        version = 'LIBXML2_2.5.0'
        definitions = ("Version definition section '.gnu.version_d' contains 2 entries:\n"
                       '  0x0000: Rev: 1 Flags: BASE Index: 1 Cnt: 1 Name: libxml2.so\n'
                       f'  0x001c: Rev: 1 Flags: none Index: 2 Cnt: 1 Name: {version}\n')
        api = report().replace('xmlTest', f'xmlTest@@{version}')
        for node in (version, f'{version}@@{version}'):
            old = api + f'3: 00000000 0 OBJECT GLOBAL DEFAULT ABS {node}\n' + definitions
            baseline, _ = xml.symbols(old)
            self.assertNotIn(node, baseline)
            self.assertIn(f'xmlTest@@{version}', baseline)
            xml.check_elf('arm64-v8a', elf('arm64-v8a'), api + definitions, 'libxml2.so', baseline)
            with self.assertRaisesRegex(ValueError, 'public symbol'):
                xml.check_elf('arm64-v8a', elf('arm64-v8a'), api.replace(version, 'WRONG') + definitions,
                              'libxml2.so', baseline)
        for value, size, kind, section, node in [('1', 0, 'OBJECT', 'ABS', version),
                                                ('0', 8, 'OBJECT', 'ABS', version),
                                                ('0', 0, 'FUNC', 'ABS', version),
                                                ('0', 0, 'OBJECT', '7', version),
                                                ('0', 0, 'OBJECT', 'ABS', version + '@@OTHER'),
                                                ('0', 0, 'OBJECT', 'ABS', 'xmlConstant')]:
            exports, _ = xml.symbols(f'3: {value} {size} {kind} GLOBAL DEFAULT {section} {node}\n' + definitions)
            self.assertIn(node, exports)
        # A required version from another library is not one of our definitions.
        needs = f"Version needs section '.gnu.version_r' contains 1 entry:\n Name: {version}\n"
        self.assertIn(version, xml.symbols(f'3: 0 0 OBJECT GLOBAL DEFAULT ABS {version}\n' + needs)[0])
        combined = f'3: 0 0 OBJECT GLOBAL DEFAULT ABS {version}\n' + definitions.replace(version, 'OUR_VERSION') + '\n' + needs
        self.assertIn(version, xml.symbols(combined)[0])
        with patch.object(xml.subprocess, 'check_output', return_value='') as readelf:
            xml.report_elf(self.root, self.root / 'library.so')
        self.assertIn('--version-info', readelf.call_args.args[0])

    def test_named_version_definitions_gate_ignores_optional_base_only(self):
        version = 'LIBXML2_2.6.29'
        old = ("Version definition section '.gnu.version_d' contains 3 entries:\n"
               '  0x0000: Rev: 1 Flags: BASE Index: 1 Cnt: 1 Name: libxml2.so\n'
               f'  0x001c: Rev: 1 Flags: none Index: 2 Cnt: 2 Name: {version}\n')
        baseline = xml.version_definitions(old)
        self.assertEqual(baseline, {version})
        self.assertEqual(xml.version_definitions(old, include_base=True), {version, 'libxml2.so'})
        # An empty named version node (no non-ABS API bound to it) is still ABI surface.
        xml.check_elf('arm64-v8a', elf('arm64-v8a'), report() + old, 'libxml2.so', previous_versions=baseline)
        for broken in (report(), report() + old + '  0x0038: Rev: 1 Flags: none Index: 3 Cnt: 1 Name: EXTRA_1\n',
                       report() + old.replace(version, 'LIBXML2_2.6.28')):
            with self.assertRaisesRegex(ValueError, 'version definitions'):
                xml.check_elf('arm64-v8a', elf('arm64-v8a'), broken, 'libxml2.so', previous_versions=baseline)
        # Empty baseline (exslt) must still reject newly added named version nodes.
        with self.assertRaisesRegex(ValueError, 'version definitions'):
            xml.check_elf('arm64-v8a', elf('arm64-v8a'), report() + old, 'libxml2.so', previous_versions=[])
        # BASE-only VERDEF in GNU ld vs absent VERDEF section in LLD are equivalent.
        base_only = ("Version definition section '.gnu.version_d' contains 1 entry:\n"
                     '  0x0000: Rev: 1 Flags: BASE Index: 1 Cnt: 1 Name: libexslt.so\n')
        self.assertEqual(xml.version_definitions(base_only), set())
        xml.check_elf('armeabi-v7a', elf('armeabi-v7a'), report('libexslt.so'),
                      'libexslt.so', previous_versions=xml.version_definitions(base_only))
        for bad_base in (base_only.replace('libexslt.so', 'wrong.so'),
                         base_only + '  0x001c: Rev: 1 Flags: BASE Index: 2 Cnt: 1 Name: libexslt.so\n'):
            with self.assertRaisesRegex(ValueError, 'BASE version'):
                xml.check_elf('armeabi-v7a', elf('armeabi-v7a'), report('libexslt.so') + bad_base, 'libexslt.so')

    def installed_fixture(self):
        installed, out = self.root / 'installed', self.root / 'out'
        out.mkdir()
        proof = {'script': xml.digest(SCRIPT.read_bytes()), 'manifest': xml.digest(xml.MANIFEST.read_bytes()), 'abis': {}}
        for abi in xml.ABIS:
            baseline, wheels = {}, {}
            versions = {}
            for package, names in xml.PACKAGES.items():
                template, _ = self.template(package)
                libraries = {name: elf(abi) for name in names}
                wheel = xml.write_wheel(out, template, package, abi, libraries)
                wheels[package] = xml.digest(wheel.read_bytes())
                for name in names:
                    path = installed / abi / 'chaquopy/lib' / name
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(elf(abi))
                    baseline[name] = xml.symbols(report(name))[0]
                    versions[name] = sorted(xml.version_definitions(report(name)))
            for name in xml.LXML:
                path = installed / abi / 'lxml' / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(elf(abi))
            proof['abis'][abi] = {'exports': baseline, 'version_definitions': versions, 'wheels': wheels}
        (out / 'xml-verified.json').write_text(json.dumps(proof))
        return installed, out

    def test_installed_fallback_tampering_and_lxml_alignment_rejected(self):
        installed, out = self.installed_fixture()
        def good_report(tools, path):
            return report(path.name, () if path.name in xml.NEEDED else ('xmlTest',))
        with patch.object(xml, 'tools_for', return_value=self.root), patch.object(xml, 'report_elf', side_effect=good_report):
            xml.verify(installed, out, self.root)
            path = installed / 'arm64-v8a/chaquopy/lib/libxml2.so'
            path.write_bytes(b'old official 4K wheel fallback')
            with self.assertRaisesRegex(ValueError, 'fell back'):
                xml.verify(installed, out, self.root)
            path.write_bytes(elf('arm64-v8a'))
            with patch.object(xml, 'report_elf', side_effect=lambda tools, path: good_report(tools, path).replace('0x4000', '0x1000') if path.name == 'etree.so' else good_report(tools, path)):
                with self.assertRaisesRegex(ValueError, 'alignment'):
                    xml.verify(installed, out, self.root)
            with patch.object(xml, 'report_elf', side_effect=lambda tools, path: report(path.name, ('xmlMissing',))):
                with self.assertRaisesRegex(ValueError, 'Unresolved'):
                    xml.verify(installed, out, self.root)
            extra_node = ("Version definition section '.gnu.version_d' contains 2 entries:\n"
                          '  0x0000: Rev: 1 Flags: BASE Index: 1 Cnt: 1 Name: libxml2.so\n'
                          '  0x001c: Rev: 1 Flags: none Index: 2 Cnt: 1 Name: LIBXML2_EXTRA\n')
            with patch.object(xml, 'report_elf', side_effect=lambda tools, path:
                              good_report(tools, path) + (extra_node if path.name == 'libxml2.so' else '')):
                with self.assertRaisesRegex(ValueError, 'version definitions'):
                    xml.verify(installed, out, self.root)
            wheel = out / xml.wheel_name('libxml2-2.9.8', 'arm64-v8a')
            wheel.write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError, 'differs'):
                xml.verify(installed, out, self.root)

    def test_ndk_version_must_match(self):
        (self.root / 'source.properties').write_text('Pkg.Revision = 28.0.0\n')
        with patch.object(xml.platform, 'system', return_value='Linux'), patch.object(xml.platform, 'machine', return_value='x86_64'):
            with self.assertRaisesRegex(ValueError, 'NDK'):
                xml.tools_for(self.root)


if __name__ == '__main__':
    unittest.main()
