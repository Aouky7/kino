#!/usr/bin/env python3
"""Check the exact signed host and plugin set before a Kino market release."""
import hashlib
import json
import runpy
import sys
from pathlib import Path


TOOLS = Path(__file__).resolve().parents[1]


def verify_python_migration(checks, current, host, previous, market, certificate):
    if previous['pythonVersion'] == host['pythonVersion']:
        return
    abi = current['abis'][0]
    installed = checks['verify_plugin_package'](market / f'python-{abi}.koreplugin', certificate)
    checks['match_plugin_catalog'](installed, previous)
    for candidate, target in ((installed, host), (current, previous)):
        try:
            checks['check_plugin_compatibility'](candidate, target)
        except ValueError as error:
            if str(error) != 'Incompatible plugin API':
                raise
        else:
            raise ValueError(f'Python plugin accepted across incompatible interpreter versions: {abi}')
    print(f"Verified Python {previous['pythonVersion']} and {host['pythonVersion']} reject cross-installation ({abi})")


def verify(apk, packages, certificate, market=None):
    checks = runpy.run_path(str(TOOLS / 'ci/verify-protection.py'))
    versions = json.loads((TOOLS / 'plugin-api/versions.json').read_text(encoding='utf-8'))
    host = checks['verify_protection'](apk, certificate)
    previous = checks['verify_protection'](market / 'Koreplay_Mobile_release-universal.apk', certificate) if market else None
    runpy.run_path(str(TOOLS / 'ci/package-apk.py'))['verify_apk_contents'](apk, 'universal')
    if host['releaseVersion'] != versions['hostVersion'] or host['versionName'] != versions['hostVersion']:
        raise ValueError('Host package and release versions do not match')
    expected = {
        (name, abi): version
        for name, info in (versions['plugins'] | versions['extensions']).items()
        for abi, version in info['versions'].items()
    }
    hashes = {item['path']: item['sha256'] for item in host['files']}
    node_assets = ['icu-78.3.zip', 'npm.tgz', 'npm-package.json', 'LICENSE-node.txt']
    expected_assets = {f'assets/nodejs/{name}': hashlib.sha256(
        (TOOLS.parent / 'app-mobile/src/main/assets/nodejs' / name).read_bytes()).hexdigest()
        for name in node_assets}
    if any(Path(path).name in ('libnode.so', 'libquickjs-android-wrapper.so', 'libchaquopy_java.so') for path in hashes):
        raise ValueError('Optional runtime JNI library leaked into the host')
    mpv_libs = set(json.loads((TOOLS.parent / 'third_party/kino-mpv-native/bundled.json').read_text())['files'])
    if any(Path(path).name in mpv_libs for path in hashes):
        raise ValueError('MPV library in signed host APK')
    for path in sorted(packages.rglob('*.koreplugin')):
        plugin = checks['verify_plugin_package'](path, certificate)
        name, abi = plugin['pluginId'], plugin['abis'][0]
        libs = {item['path'] for item in plugin['files'] if item['path'].startswith('lib/')}
        if name == 'node':
            files = {item['path']: item['sha256'] for item in plugin['files']}
            if not expected_assets.items() <= files.items() or f'lib/{abi}/libnode.so' not in libs:
                raise ValueError(f'Incomplete or unexpected Node runtime for {abi}')
        if name == 'quickjs' and f'lib/{abi}/libquickjs-android-wrapper.so' not in libs:
            raise ValueError(f'Missing QuickJS JNI library for {abi}')
        if name == 'python' and any(Path(lib).name.startswith('libpython3') for lib in libs):
            raise ValueError(f'Python interpreter must remain in host: {abi}')
        if name == 'mpv':
            if libs != {f'lib/{abi}/{lib}' for lib in mpv_libs}:
                raise ValueError(f'Unexpected MPV native files: {libs}')
            print(f'MPV isolated from host: {sorted(libs)}')
        elif any(Path(lib).name in mpv_libs for lib in libs):
            raise ValueError(f'MPV library in {path}')
        if path.name != f'{name}-{abi}.koreplugin' or expected.pop((name, abi), None) != plugin['pluginVersion']:
            raise ValueError(f'Unexpected plugin or version: {path}')
        if plugin['guardSha256'] != hashes[f'lib/{abi}/libmobile_guard.so']:
            raise ValueError(f'Plugin does not match the host native library: {path}')
        if name in versions['plugins']:
            checks['match_plugin_catalog'](plugin, host)
            if name == 'python' and previous:
                verify_python_migration(checks, plugin, host, previous, market, certificate)
        else:
            checks['check_plugin_compatibility'](plugin, host)
        print(f"Verified {name} {plugin['pluginVersion']} ({abi})")
    if expected:
        raise ValueError(f'Missing plugins: {sorted(expected)}')
    print(f"Verified Python {host['pythonVersion']} host ABI, Node ICU/npm assets and QuickJS JNI for {host['abis']}")
    print(f"Verified Kino {host['versionName']} and all companion plugins")


if __name__ == '__main__':
    verify(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], Path(sys.argv[4]) if len(sys.argv) > 4 else None)
