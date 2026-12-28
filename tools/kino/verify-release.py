#!/usr/bin/env python3
"""Check the exact signed host and plugin set before a Kino market release."""
import json
import runpy
import sys
from pathlib import Path


TOOLS = Path(__file__).resolve().parents[1]


def verify(apk, packages, certificate):
    checks = runpy.run_path(str(TOOLS / 'ci/verify-protection.py'))
    versions = json.loads((TOOLS / 'plugin-api/versions.json').read_text(encoding='utf-8'))
    host = checks['verify_protection'](apk, certificate)
    if host['releaseVersion'] != versions['hostVersion'] or host['versionName'] != versions['hostVersion']:
        raise ValueError('Host package and release versions do not match')
    expected = {
        (name, abi): version
        for name, info in (versions['plugins'] | versions['extensions']).items()
        for abi, version in info['versions'].items()
    }
    hashes = {item['path']: item['sha256'] for item in host['files']}
    for path in sorted(packages.rglob('*.koreplugin')):
        plugin = checks['verify_plugin_package'](path, certificate)
        name, abi = plugin['pluginId'], plugin['abis'][0]
        if path.name != f'{name}-{abi}.koreplugin' or expected.pop((name, abi), None) != plugin['pluginVersion']:
            raise ValueError(f'Unexpected plugin or version: {path}')
        if plugin['guardSha256'] != hashes[f'lib/{abi}/libmobile_guard.so']:
            raise ValueError(f'Plugin does not match the host native library: {path}')
        if name in versions['plugins']:
            checks['match_plugin_catalog'](plugin, host)
        else:
            checks['check_plugin_compatibility'](plugin, host)
        print(f"Verified {name} {plugin['pluginVersion']} ({abi})")
    if expected:
        raise ValueError(f'Missing plugins: {sorted(expected)}')
    print(f"Verified Kino {host['versionName']} and all companion plugins")


if __name__ == '__main__':
    verify(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3])
