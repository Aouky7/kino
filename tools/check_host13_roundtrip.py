#!/usr/bin/env python3
"""Compile the current host source modules into a real DEX pair and verify Smali round-trips."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile
import zipfile

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import build as driver
import build_host as host
import build_host13 as host13

TOOLS = ('java', 'javac', 'd8', 'smali', 'baksmali', 'android')
LIBRARIES = ('d8', 'smali', 'baksmali', 'dexlib2')
INPUTS = ('host_base', 'host')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def lexical_absolute(raw, root):
    path = Path(raw).expanduser()
    return Path(os.path.abspath(path if path.is_absolute() else root / path))


def validate_paths(source, config, out):
    source, config, out = Path(source), Path(config), Path(out)
    require(source.is_absolute() and source.resolve() == ROOT,
            '--source must be the absolute checkout containing this script: ' + str(ROOT))
    require(config.is_absolute(), '--config must be an absolute path')
    require(out.is_absolute(), '--out must be an absolute path')
    require(not out.exists(), '--out must name a new directory: ' + str(out))
    return source.resolve(), config, out


def configured_path(local, settings, group, name):
    raw = local.get(group, {}).get(name, settings['manifest'][group][name]['path'])
    return lexical_absolute(raw, settings['root'])


def read_apk_pair(path):
    with zipfile.ZipFile(path) as archive:
        names = [row.filename for row in archive.infolist()]
        require(len(names) == len(set(names)), 'Duplicate APK member: ' + str(path))
        dex_names = {name for name in names if '/' not in name and name.endswith('.dex')}
        require(dex_names == {'classes.dex', 'classes2.dex'},
                'Expected exactly top-level classes.dex/classes2.dex in ' + str(path))
        return {name: archive.read(name) for name in sorted(dex_names)}


def sha_bytes(data):
    return hashlib.sha256(data).hexdigest()


def dependency_snapshot(settings, local):
    checked = {}
    for group, names in (('inputs', INPUTS), ('tools', TOOLS), ('libraries', LIBRARIES)):
        checked[group] = {}
        for name in names:
            path = settings[group][name]
            row = settings['manifest'][group][name]
            require(path.is_file(), 'Missing ' + group + '/' + name + ': ' + str(path))
            digest = driver.sha(path)
            require(digest == row['sha256'], 'SHA-256 mismatch for ' + group + '/' + name + ': ' + str(path))
            checked[group][name] = {'path': str(configured_path(local, settings, group, name)),
                                    'sha256': digest, 'bytes': path.stat().st_size}
    python = sys.version.split()[0]
    require(python == settings['manifest']['pythonVersion'], 'Python version changed: ' + python)
    checked['python'] = {'version': python}
    return checked


def source_snapshot(root):
    paths = {root / 'tools' / name for name in
             ('build.py', 'build_host.py', 'build_host13.py', 'build-inputs.json', 'check_host13_roundtrip.py')}
    for mapping in (host.SOURCE_MODULES, host.MANAGER_SOURCES, host.DOWNLOADER_SOURCES,
                    host.MODELS_SOURCES, host.PRIMARY_SOURCES, host.SCREEN_SOURCES):
        paths.update(root / value for value in mapping.values())
    paths.update((root / 'host/compile-stubs').rglob('*.java'))
    return {path.relative_to(root).as_posix(): driver.sha(path)
            for path in sorted(paths) if path.is_file()}


def mutation_negative_control(text):
    pattern = re.compile(r'(?m)^([ \t]*\.registers[ \t]+)(\d+)([ \t]*)$')
    changed, count = pattern.subn(lambda match: match.group(1) + str(int(match.group(2)) + 1) + match.group(3),
                                  text, count=1)
    require(count == 1, 'Mutation fixture has no .registers declaration')
    require(not host13.smali_semantics_equal(text, changed),
            'Canonical gate accepted the semantic register-count mutation')
    return changed


def owner_file(root, owner):
    return root / (owner.replace('.', '/') + '.smali')


def source_owners(names, descriptors=()):
    result = set(names)
    result.update(owner[1:-1] for owner in descriptors)
    return result


def prefer_jdk_bin(env):
    result = dict(env)
    jdk_bin = str(Path(result['JAVA_HOME']) / 'bin')
    result['PATH'] = os.pathsep.join(
        [jdk_bin, *(entry for entry in result['PATH'].split(os.pathsep) if entry != jdk_bin)])
    return result


def run(args):
    stage = 'arguments'
    report = {'schemaVersion': 1, 'status': 'FAIL', 'stage': stage, 'commands': []}
    out = None
    ctx = None
    temp = None
    try:
        source, config, out = validate_paths(args.source, args.config, args.out)
        stage = report['stage'] = 'configuration'
        local = json.loads(config.read_text(encoding='utf-8'))
        settings = driver.load_settings(config, root=source, manifest=source / 'tools/build-inputs.json')

        stage = report['stage'] = 'preflight-before-output'
        before = dependency_snapshot(settings, local)
        pairs = {name: read_apk_pair(settings['inputs'][name]) for name in INPUTS}
        require(pairs['host_base']['classes.dex'] == pairs['host']['classes.dex'],
                'host reference primary DEX differs from host_base compile input')
        source_before = source_snapshot(source)
        input_rows = {}
        for name in INPUTS:
            path = settings['inputs'][name]
            input_rows[name] = {'path': str(configured_path(local, settings, 'inputs', name)),
                                'sha256': before['inputs'][name]['sha256'],
                                'bytes': before['inputs'][name]['bytes'],
                                'dex': {member: {'sha256': sha_bytes(data), 'bytes': len(data)}
                                        for member, data in pairs[name].items()}}
        report.update(source=str(source), config=str(config), dependenciesBefore=before,
                      inputs=input_rows,
                      compileInput={'apk': input_rows['host_base']['path'],
                                    'primaryDex': input_rows['host_base']['dex']['classes.dex'],
                                    'secondaryDex': input_rows['host_base']['dex']['classes2.dex']},
                      referenceIdentity={'apk': input_rows['host']['path'],
                                         'apkSha256': input_rows['host']['sha256'],
                                         'primaryDexMatchesCompileInput': True})

        require(not out.exists(), '--out must still be new before creation: ' + str(out))
        stage = report['stage'] = 'create-output-and-context'
        out.mkdir(parents=True)
        temp = tempfile.TemporaryDirectory(prefix='rev-kore-host-roundtrip-')
        work = Path(temp.name) / 'work'
        work.mkdir()
        ctx = driver.Context(settings, work, out)
        # d8 invokes `java` through PATH; select the real JDK ELF before its /usr/bin symlink.
        ctx.env.update(prefer_jdk_bin(ctx.env))
        jdk_bin = Path(ctx.env['JAVA_HOME']) / 'bin'
        report['effectiveRuntime'] = {'javaWrapperConfiguredPath': before['tools']['java']['path'],
                                      'javaWrapperSha256': before['tools']['java']['sha256'],
                                      'javaHome': ctx.env['JAVA_HOME'],
                                      'javaBin': str(jdk_bin),
                                      'javaToolOptions': ctx.env['JAVA_TOOL_OPTIONS']}

        stage = report['stage'] = 'source-compilation'
        compile_work = work / 'compile'
        compile_work.mkdir()
        android_jar = settings['tools']['android']
        base_pair = pairs['host_base']
        secondary, secondary_classes, secondary_sources = host._compile_host_sources(
            ctx, base_pair['classes.dex'], base_pair['classes2.dex'], compile_work, android_jar)
        primary, primary_classes, primary_sources, primary_flags = host._compile_primary_sources(
            ctx, base_pair['classes.dex'], compile_work, android_jar)
        pair_data = {'classes.dex': primary, 'classes2.dex': secondary}
        pair_sources = {'classes.dex': {'apk': input_rows['host_base']['path'],
                                        'member': 'classes.dex',
                                        'sha256': input_rows['host_base']['dex']['classes.dex']['sha256']},
                        'classes2.dex': {'apk': input_rows['host_base']['path'],
                                         'member': 'classes2.dex',
                                         'sha256': input_rows['host_base']['dex']['classes2.dex']['sha256']}}
        primary_owners = source_owners(primary_classes, host.SCREEN_PRIMARY_OWNERS)
        secondary_owners = source_owners(secondary_classes, host.SCREEN_SECONDARY_OWNERS)
        require(primary_owners and secondary_owners, 'Compilation returned an empty source-owner set')

        stage = report['stage'] = 'dex-smali-roundtrip'
        readback = work / 'readback'
        readback.mkdir()
        staged = {'classes.dex': compile_work / 'smali/primary',
                  'classes2.dex': compile_work / 'smali/host2'}
        owners = {'classes.dex': primary_owners, 'classes2.dex': secondary_owners}
        for member in ('classes.dex', 'classes2.dex'):
            dex_path = work / member
            dex_path.write_bytes(pair_data[member])
            destination = readback / member.replace('.dex', '')
            host._run(ctx, [ctx.tools['baksmali'], 'disassemble', dex_path, '-o', destination, '-j', '2'],
                      'roundtrip-baksmali-' + member.replace('.', '-'))
            for owner in sorted(owners[member]):
                expected = owner_file(staged[member], owner)
                actual = owner_file(destination, owner)
                require(expected.is_file(), 'Staged source Smali missing: ' + owner)
                require(actual.is_file(), 'DEX readback Smali missing: ' + owner + ' from ' + member)
                require(host13.smali_semantics_equal(expected.read_text(encoding='utf-8'),
                                                     actual.read_text(encoding='utf-8')),
                        'Canonical Smali round-trip differs: ' + owner + ' in ' + member)

        stage = report['stage'] = 'mutation-negative-control'
        fixture_owner = host.OWNER[1:-1]
        fixture = owner_file(staged['classes2.dex'], fixture_owner)
        original_fixture = fixture.read_text(encoding='utf-8')
        mutated_fixture = mutation_negative_control(original_fixture)
        report['mutation'] = {'owner': 'L' + fixture_owner + ';',
                              'operation': 'increment first .registers declaration by one',
                              'originalSha256': sha_bytes(original_fixture.encode()),
                              'mutatedSha256': sha_bytes(mutated_fixture.encode()),
                              'canonicalGateRejected': True}

        stage = report['stage'] = 'postflight-stability'
        after = dependency_snapshot(settings, local)
        source_after = source_snapshot(source)
        require(before == after, 'Input/tool dependency snapshot changed during compilation')
        require(source_before == source_after, 'Host source snapshot changed during compilation')
        report['dependenciesAfter'] = after
        report['sourceHashesBefore'] = source_before
        report['sourceHashesAfter'] = source_after
        report['sourceHashesStable'] = True

        stage = report['stage'] = 'publish'
        for member, data in pair_data.items():
            target = out / member
            target.write_bytes(data)
            report.setdefault('pair', {})[member] = {
                'path': str(target), 'sha256': sha_bytes(data), 'bytes': len(data),
                'source': pair_sources[member], 'sourceOwnerCount': len(owners[member]),
                'sourceOwners': sorted('L' + name + ';' for name in owners[member]),
                'roundtripOwnerCount': len(owners[member]), 'canonicalRoundtrip': True}
        report['sourceCompilation'] = {'backendFunctions': ['build_host._compile_host_sources',
                                                            'build_host._compile_primary_sources'],
                                       'sourceHashes': dict(secondary_sources, **primary_sources),
                                       'primaryFlagsRestored': primary_flags,
                                       'allSourceOwnersCoveredAcrossPair': True}
        report.update(status='PASS', stage='complete', output=str(out),
                      limitations=['DEX source assembly and canonical Smali round-trip only; no APK packaging/signing or Android runtime test.'])
    except Exception as error:
        report.update(status='FAIL', stage=stage,
                      error=type(error).__name__ + ': ' + str(error))
    finally:
        if ctx is not None and out is not None and out.exists():
            try:
                logs = out / 'logs'
                logs.mkdir(exist_ok=True)
                commands = []
                for row in ctx.commands:
                    copied = dict(row)
                    log = Path(row['log'])
                    if log.is_file():
                        destination = logs / log.name
                        shutil.copy2(log, destination)
                        copied['log'] = str(destination)
                    commands.append(copied)
                report['commands'] = commands
            except Exception as error:
                report['logCopyError'] = type(error).__name__ + ': ' + str(error)
        if out is not None and out.exists():
            try:
                (out / 'host13-roundtrip.json').write_text(
                    json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
                report['report'] = str(out / 'host13-roundtrip.json')
            except Exception as error:
                report['reportWriteError'] = type(error).__name__ + ': ' + str(error)
        if temp is not None:
            temp.cleanup()
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report['status'] == 'PASS' else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True,
                        help='Absolute checkout root containing this script and the sources being compiled')
    parser.add_argument('--config', type=Path, required=True,
                        help='Absolute path-only build config; only host_base/host and consumed tools are checked')
    parser.add_argument('--out', type=Path, required=True,
                        help='Absolute path to a new directory for the DEX pair, logs and JSON report')
    return run(parser.parse_args(argv))


if __name__ == '__main__':
    raise SystemExit(main())
