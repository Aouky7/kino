#!/usr/bin/env python3
"""Rebuild the Hotfix2 host with source-owned open-plugin and compatibility modules."""
from __future__ import annotations

import copy
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import struct
import sys
import zipfile

BASE_SHA = 'de54c7b1c7eadfd8575e8cce1d99ae0969974e1a7574127b02e5981acc6706c7'
REFERENCE_SHA = '9828a8c5a9bdbde42c76e844aeb1ac3cd9c5186ed65ecf192fe8cbc5136f89e5'
SNAPSHOT_SHA = '3d115f7a5b699731aa7472d139cfe530e3ae8b7cfc5f44b9032aecd41a00ac40'
REFERENCE_DEX_SHA = '9acf693b318dce9a5f499a38c3d969b02351fa7ff1db306d297d6484bc9ddbbc'
SOURCE_SHA = '3fb6025504197d65fe63f1f96d939954c96d46c095a134681919c9809ebfcdac'
SOURCE_MEMBER = 'sources/player-src/com/koreplay/plugins/open/OpenPlayers.java'
DEX_MEMBER = 'build/host2/classes.dex'
ENTRY_MEMBER = 'hotfix2/empty-host-entry.json'
OWNER = 'Lcom/koreplay/plugins/open/OpenPlayers;'
OWNER_PREFIX = OWNER[:-1] + '$'
COMPAT_OWNER = 'Lcom/github/tvbox/osc/mobile/plugins/manager/PluginCompatibility;'
CACHE_OWNER = COMPAT_OWNER[:-1] + '$decoded$1;'
COMPAT_SOURCE = 'host/src/com/github/tvbox/osc/mobile/plugins/manager/PluginCompatibility.java'
CACHE_SOURCE = 'host/smali/com/github/tvbox/osc/mobile/plugins/manager/PluginCompatibility$decoded$1.smali'
LOADER_OWNER = 'Lcom/koreplay/plugins/open/OpenPluginLoader;'
CATALOG_OWNER = 'Lcom/koreplay/plugins/open/OpenPluginCatalog;'
INSTALLER_OWNER = 'Lcom/github/tvbox/osc/mobile/plugins/PluginPackageInstaller;'
INSTALLER_SOURCE = 'host/src/com/github/tvbox/osc/mobile/plugins/PluginPackageInstaller.java'
INSTALLER_OWNERS = {INSTALLER_OWNER, INSTALLER_OWNER[:-1] + '$Validated;',
                    INSTALLER_OWNER[:-1] + '$InstalledPlugin;'}
RUNTIME_OWNERS = {'Lcom/github/tvbox/osc/mobile/plugins/MobileUiPlugins;',
                  'Lcom/github/tvbox/osc/mobile/extension/MobileExtensions;'}
BOOTSTRAP_OWNER = 'Lcom/github/tvbox/osc/mobile/bootstrap/CapabilityBootstrap;'
BOOTSTRAP_OWNERS = {BOOTSTRAP_OWNER} | {
    BOOTSTRAP_OWNER[:-1] + '$' + name + ';' for name in ('CountingStream', 'Entry', 'PackWriter', 'Staged')}
BOOTSTRAP_METHOD_NAMES = {identity.replace('-', '_'): identity for identity in (
    '$r8$lambda$9ZwwciB_92st3qDkldTZWfk-jNg(Ljava/io/File;Ljava/lang/String;)Z',
    '$r8$lambda$gY9orqSmdf4GSA4dbu-X8v1CDh0(Ljava/lang/String;Ljava/lang/UnsatisfiedLinkError;)V',
    '$r8$lambda$rLuglw76-tDpt8ZKPvi53CiVjHw(Lorg/json/JSONObject;Ljava/lang/String;Ljava/lang/String;[B'
    'Ljava/io/File;Ljava/lang/String;Ljava/lang/String;Landroid/content/Context;Ljava/io/File;'
    'Ljava/io/File;Ljava/io/File;[B)' + BOOTSTRAP_OWNER[:-1] + '$Staged;',
    '$r8$lambda$vXljcVHW-FBp-AIhl9zw841fcCs(Ljava/util/List;)V',
)}
BOOTSTRAP_IA_ALIAS = BOOTSTRAP_OWNER[:-1] + '_IA;'
BOOTSTRAP_IA_OWNER = BOOTSTRAP_OWNER[:-1] + '-IA;'
BOOTSTRAP_STAGED_OWNER = BOOTSTRAP_OWNER[:-1] + '$Staged;'
PRIMARY_OWNERS = INSTALLER_OWNERS | RUNTIME_OWNERS | BOOTSTRAP_OWNERS
PRIMARY_SOURCES = {
    'pluginInstaller': INSTALLER_SOURCE,
    'uiRuntimeEntry': 'host/src/com/github/tvbox/osc/mobile/plugins/MobileUiPlugins.java',
    'extensionRuntimeEntry': 'host/src/com/github/tvbox/osc/mobile/extension/MobileExtensions.java',
    'capabilityBootstrap': 'host/src/com/github/tvbox/osc/mobile/bootstrap/CapabilityBootstrap.java',
}
SOURCE_MODULES = {
    'playerBridge': 'mpv-channel/open-plugins/player-src/com/koreplay/plugins/open/OpenPlayers.java',
    'pluginCompatibility': COMPAT_SOURCE,
    'pluginDiscovery': 'mpv-channel/open-plugins/loader-src/com/koreplay/plugins/open/OpenPluginLoader.java',
    'pluginCatalog': 'mpv-channel/open-plugins/catalog-src/com/koreplay/plugins/open/OpenPluginCatalog.java',
    'compatibilityCache': CACHE_SOURCE,
}
JAVA_OWNERS = {OWNER, COMPAT_OWNER, LOADER_OWNER, CATALOG_OWNER}
COMPILED_OWNERS = JAVA_OWNERS | {
    OWNER[:-1] + '$1;', OWNER[:-1] + '$Registration;',
    CATALOG_OWNER[:-1] + '$1;', CATALOG_OWNER[:-1] + '$Entry;', CATALOG_OWNER[:-1] + '$Cached;',
}
MANAGER_PREFIX = 'Lcom/github/tvbox/osc/mobile/plugins/manager/'
MANAGER_COROUTINES = (
    'download$1', 'install$1', 'installAll$2', 'installAll$2$installed$1',
    'installPackage$1', 'installPackage$installed$1', 'perform$2', 'refresh$1',
    'refreshInstalled$1', 'refreshInstalled$installed$1', 'remove$1', 'remove$1$removed$1',
)
MANAGER_OWNERS = {MANAGER_PREFIX + name + ';' for name in
                  ('PluginManagerState', 'PluginManagerViewModel', 'PluginManagerViewModelKt')} | {
    MANAGER_PREFIX + 'PluginManagerViewModel$' + name + ';' for name in MANAGER_COROUTINES}
MANAGER_SOURCES = {'manager.' + owner[len(MANAGER_PREFIX):-1]: 'host/src/' + owner[1:-1] + '.java'
                   for owner in sorted(MANAGER_OWNERS)}
DOWNLOADER_OWNERS = {MANAGER_PREFIX + name + ';' for name in (
    'PluginDownloader', 'PluginDownloadProgress', 'PluginDownloader$download$1',
    'PluginDownloader$download$4$1', 'PluginDownloader$download$4$2', 'PluginDownloader$download$5',
)}
DOWNLOADER_SOURCES = {'downloader.' + owner[len(MANAGER_PREFIX):-1]: 'host/src/' + owner[1:-1] + '.java'
                      for owner in sorted(DOWNLOADER_OWNERS)}
MODELS_OWNERS = {MANAGER_PREFIX + name + ';' for name in ('PluginGroup', 'PluginSpec')}
MODELS_SOURCES = {'models.' + owner[len(MANAGER_PREFIX):-1]: 'host/src/' + owner[1:-1] + '.java'
                  for owner in sorted(MODELS_OWNERS)}
HOST2_JAVA_OWNERS = COMPILED_OWNERS | MANAGER_OWNERS | DOWNLOADER_OWNERS | MODELS_OWNERS
METADATA_OWNERS = MANAGER_OWNERS | DOWNLOADER_OWNERS | MODELS_OWNERS
MANAGER_DOWNLOAD_OWNER = MANAGER_PREFIX + 'PluginManagerViewModel$download$1;'
MANAGER_DOWNLOAD_METHOD = ('$r8$lambda$viFaIv-uGJtl18m2oTL1VJ5iMo4(' +
                           MANAGER_PREFIX + 'PluginManagerViewModel;' +
                           MANAGER_PREFIX + 'PluginDownloadProgress;)Lkotlin/Unit;')
MANAGER_DOWNLOAD_ALIAS = MANAGER_DOWNLOAD_METHOD.replace('-', '_')
MANAGER_TITLES_OWNER = MANAGER_PREFIX + 'PluginManagerViewModelKt;'
SCREEN_PRIMARY_OWNERS = {MANAGER_PREFIX + 'ComposableSingletons$PluginManagerScreenKt;'}
SCREEN_SECONDARY_OWNERS = {MANAGER_PREFIX + name + ';' for name in (
    'PluginManagerScreenKt', 'PluginManagerScreenKt$PluginManagerScreen$1$1',
    'PluginManagerScreenKt$PluginManagerScreen$2$1$1$1$1$1$1', 'PluginManagerScreenKt$WhenMappings',
)}
SCREEN_PRIMARY_SOURCES = {'screen.primary.' + owner[len(MANAGER_PREFIX):-1]:
                          'host/smali-screen/primary/' + owner[1:-1] + '.smali'
                          for owner in sorted(SCREEN_PRIMARY_OWNERS)}
SCREEN_SECONDARY_SOURCES = {'screen.secondary.' + owner[len(MANAGER_PREFIX):-1]:
                            'host/smali-screen/secondary/' + owner[1:-1] + '.smali'
                            for owner in sorted(SCREEN_SECONDARY_OWNERS)}
SCREEN_SOURCES = {**SCREEN_PRIMARY_SOURCES, **SCREEN_SECONDARY_SOURCES}


def _require(ok: bool, message: str) -> None:
    if not ok:
        raise ValueError(message)


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _file_sha(path: Path) -> str:
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def _input(ctx, name: str) -> Path:
    value = ctx.inputs.get(name)
    if value is None:
        raise ValueError('Missing host input: ' + name)
    path = Path(value)
    return path if path.is_absolute() else Path(ctx.root) / path


def _tool(ctx, name: str) -> str:
    value = ctx.tools.get(name)
    if value is None:
        raise ValueError('Missing host build tool: ' + name)
    return str(value)


def _run(ctx, args, label: str) -> str:
    return ctx.run([str(value) for value in args], label, expected=0)


def _android_jar(ctx) -> Path:
    path = Path(_tool(ctx, 'android'))
    _require(path.is_file(), 'ctx.tools["android"] must be the pinned android.jar: ' + str(path))
    return path


def _snapshot_members(path: Path, names: set[str]) -> dict[str, bytes]:
    with zipfile.ZipFile(path) as archive:
        entries = archive.infolist()
        filenames = [entry.filename for entry in entries]
        _require(len(filenames) == len(set(filenames)), 'Host snapshot contains duplicate ZIP entries')
        for name in filenames:
            parsed = PurePosixPath(name)
            _require(name and not parsed.is_absolute() and '..' not in parsed.parts and '\\' not in name,
                     'Unsafe host snapshot entry: ' + name)
        found = {name: archive.read(name) for name in names if name in filenames}
    missing = names - found.keys()
    _require(not missing, 'Host snapshot entries missing: ' + ', '.join(sorted(missing)))
    return found


def _has_context_guard(source: str) -> bool:
    return re.search(r'if\s*\(\s*context\s*==\s*null\s*\)\s*return\s+Collections\.emptyList\s*\(\s*\)\s*;', source) is not None


def _owner(symbol: str) -> str:
    if not symbol.startswith(('C|', 'M|', 'F|')):
        return ''
    value = symbol.split('|', 2)[1]
    return value.split('->', 1)[0]


def _bridge_owner(owner: str) -> bool:
    return owner == OWNER or owner.startswith(OWNER_PREFIX)


def _source_owner(owner: str) -> bool:
    return owner in HOST2_JAVA_OWNERS or owner == CACHE_OWNER


def _non_source_symbols(symbols: set[str]) -> set[str]:
    return {symbol for symbol in symbols if not _source_owner(_owner(symbol))}


def _verify_export_declarations(exports: set[str], reference: set[str], rebuilt: set[str]) -> dict:
    def indexed(rows):
        result = {'|'.join(row.split('|')[:2]): row for row in rows}
        _require(len(result) == len(rows), 'Ambiguous host export declaration identity')
        return result

    expected, before, after = map(indexed, (exports, reference, rebuilt))
    absent = expected.keys() - before.keys()
    _require(all(expected[name].startswith(('F|', 'M|')) and
                 int(expected[name].rsplit('|', 1)[1]) & 7 == 2 for name in absent),
             'Issued host reference lacks a non-private export declaration')
    changed = sorted(name for name in expected if before.get(name) != after.get(name))
    _require(not changed, 'Rebuilt host export declarations differ from issued reference: ' +
             ', '.join(changed[:8]))
    # Old metadata carries JVM-style flags and eight absent private NativeIdentity members.
    return {'exportedDeclarationsMatchIssuedReference': True,
            'resolvedExportedDeclarationCount': len(expected) - len(absent),
            'inheritedMetadataDeclarationDifferenceCount': sum(
                expected[name] != before[name] for name in expected if name not in absent),
            'inheritedMissingPrivateExports': sorted(expected[name] for name in absent)}


JAVA_STUBS = {
    'android/util/Log.java': 'package android.util; public class Log { public static int e(String t,String m){return 0;} }',
    'com/github/tvbox/osc/base/App.java': '''package com.github.tvbox.osc.base;
public abstract class App extends android.content.Context { public static App getInstance(){return null;} }''',
    'com/github/tvbox/osc/mobile/bootstrap/CapabilityBootstrap.java': '''package com.github.tvbox.osc.mobile.bootstrap;
public class CapabilityBootstrap { public static boolean hasCapability(String id){return false;} }''',
    'com/github/tvbox/osc/mobile/plugins/manager/PluginCompatibility.java': '''package com.github.tvbox.osc.mobile.plugins.manager;
public class PluginCompatibility { public static final PluginCompatibility INSTANCE=new PluginCompatibility();
public java.util.Set<String> symbols(String value){return java.util.Collections.emptySet();} }''',
    'com/koreplay/plugins/open/OpenPluginLoader.java': '''package com.koreplay.plugins.open;
public class OpenPluginLoader { public static java.util.Map<String,org.json.JSONObject> installedManifests(
android.content.Context context){return java.util.Collections.emptyMap();} }''',
    'kotlin/Pair.java': '''package kotlin;
public final class Pair<A,B> { public Pair(A a,B b){} }''',
    'xyz/doikki/videoplayer/player/AbstractPlayer.java': '''package xyz.doikki.videoplayer.player;
public abstract class AbstractPlayer {}''',
    'xyz/doikki/videoplayer/player/PlayerFactory.java': '''package xyz.doikki.videoplayer.player;
public abstract class PlayerFactory { public abstract AbstractPlayer createPlayer(android.content.Context context); }''',
}


def _write_stubs(root: Path) -> list[Path]:
    result = []
    for name, text in JAVA_STUBS.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text + '\n', encoding='utf-8')
        result.append(path)
    return result


def _screen_contract(text: str, owner: str) -> dict:
    """Keep complete declarations and their annotations; method instructions stay editable."""
    classes = re.findall(r'^\.class[ \t]+([^\n]+)$', text, re.M)
    _require(len(classes) == 1 and classes[0].split()[-1] == owner,
             'Screen source declares the wrong or duplicate class: ' + owner)
    annotations = re.compile(r'^[ \t]*\.annotation[^\n]*\n.*?^[ \t]*\.end annotation[ \t]*$', re.M | re.S)
    parts = re.split(r'(?=^\.(?:field|method) )', text, flags=re.M)
    contract = {'class': tuple(re.findall(r'^\.(?:class|super|implements) [^\n]+$', parts[0], re.M)),
                'classAnnotations': tuple(annotations.findall(parts[0])), 'fields': {}, 'methods': {}}
    for part in parts[1:]:
        declaration = part.splitlines()[0]
        kind = 'fields' if declaration.startswith('.field ') else 'methods'
        identity = declaration.split(' = ', 1)[0].split()[-1]
        _require(identity not in contract[kind], 'Duplicate Screen member: ' + owner + '->' + identity)
        contract[kind][identity] = (declaration, tuple(annotations.findall(part)))
    return contract


def _screen_source_files(root: Path) -> dict[str, dict[str, Path]]:
    groups = {'primary': SCREEN_PRIMARY_OWNERS, 'secondary': SCREEN_SECONDARY_OWNERS}
    base = root / 'host/smali-screen'
    expected = {group + '/' + owner[1:-1] + '.smali' for group, owners in groups.items() for owner in owners}
    actual = {path.relative_to(base).as_posix() for path in base.rglob('*.smali')}
    _require(actual == expected, 'Screen source file set differs (missing or extra): ' +
             ', '.join(sorted(actual ^ expected)))
    result = {}
    for group, owners in groups.items():
        result[group] = {}
        for owner in sorted(owners):
            path = base / group / (owner[1:-1] + '.smali')
            _require(path.is_file() and not path.is_symlink(), 'Screen source must be a regular file: ' + str(path))
            _screen_contract(path.read_text(encoding='utf-8'), owner)
            result[group][owner] = path
    return result


def _stage_screen_sources(root: Path, tree: Path, group: str) -> dict:
    """Replace only the owned Smali from current files, with no binary/source fallback."""
    sources = _screen_source_files(root)
    _require(group in sources, 'Unknown Screen DEX partition: ' + group)
    all_owners = SCREEN_PRIMARY_OWNERS | SCREEN_SECONDARY_OWNERS
    found = {owner for owner in all_owners if (tree / (owner[1:-1] + '.smali')).is_file()}
    _require(found == set(sources[group]), 'Screen class is missing or in the wrong DEX: ' + group)
    paths = {owner[1:-1] + '.smali' for owner in sources[group]}
    keep = {path.relative_to(tree).as_posix(): _file_sha(path) for path in tree.rglob('*.smali')
            if path.relative_to(tree).as_posix() not in paths}
    staged, records = {}, {}
    for owner, path in sources[group].items():
        data = path.read_bytes()
        target = tree / (owner[1:-1] + '.smali')
        shape = _screen_contract(data.decode('utf-8'), owner)
        _require(shape == _screen_contract(target.read_text(encoding='utf-8'), owner),
                 'Screen declaration or annotation differs from the original: ' + owner)
        staged[target] = data
        records[path.relative_to(root).as_posix()] = {
            'owner': owner, 'sha256': _sha(data), 'bytes': len(data),
            'fields': len(shape['fields']), 'methods': len(shape['methods']),
        }
    for path, data in staged.items():
        path.write_bytes(data)
        _require(path.read_bytes() == data, 'Screen source copy differs: ' + str(path))
    after = {path.relative_to(tree).as_posix(): _file_sha(path) for path in tree.rglob('*.smali')
             if path.relative_to(tree).as_posix() not in paths}
    _require(keep == after, 'Screen staging changed a non-target Smali class')
    return {'dex': group, 'classes': sorted(sources[group]), 'sources': records,
            'currentSourceBytesStaged': True, 'otherSmaliUnchanged': True}


def _verify_screen_declarations(primary_before: dict, primary_after: dict,
                                secondary_before: dict, secondary_after: dict) -> dict:
    all_owners = SCREEN_PRIMARY_OWNERS | SCREEN_SECONDARY_OWNERS
    record = {}
    for group, expected, before, after in (
            ('primary', SCREEN_PRIMARY_OWNERS, primary_before, primary_after),
            ('secondary', SCREEN_SECONDARY_OWNERS, secondary_before, secondary_after)):
        for facts in (before, after):
            found = {_owner(row) for row in facts['symbols'] if row.startswith('C|')} & all_owners
            _require(found == expected, 'Screen actual DEX class partition differs: ' + group)
        original = {row for row in before['symbols'] if _owner(row) in expected}
        rebuilt = {row for row in after['symbols'] if _owner(row) in expected}
        _require(original == rebuilt, 'Screen actual DEX declarations differ: ' + group)
        record[group] = {'classes': sorted(expected), 'fields': sum(row.startswith('F|') for row in rebuilt),
                         'methods': sum(row.startswith('M|') for row in rebuilt)}
    return {'partitions': record, 'allDeclarationsUnchanged': True, 'originalDexPartitionsPreserved': True}


def _compile_host_sources(ctx, primary_dex: bytes, base_dex: bytes, work: Path,
                          android_jar: Path) -> tuple[bytes, list[str], dict]:
    root = Path(ctx.root)
    source = root / SOURCE_MODULES['playerBridge']
    cache = root / CACHE_SOURCE
    java_sources = [root / value for value in {**SOURCE_MODULES, **MANAGER_SOURCES, **DOWNLOADER_SOURCES, **MODELS_SOURCES}.values()
                    if value.endswith('.java')]
    for path in [*java_sources, cache]:
        _require(path.is_file(), 'Current host module source not found: ' + str(path))
    source_bytes = source.read_bytes()
    _require(_sha(source_bytes) == SOURCE_SHA, 'OpenPlayers source differs from the pinned Hotfix2 source snapshot')
    _require(_has_context_guard(source_bytes.decode('utf-8')),
             'Current OpenPlayers source lacks the Hotfix2 null-Context early return')
    _require(re.search(r'^\.class\s+public\s+final\s+' + re.escape(CACHE_OWNER) + r'\s*$',
                       cache.read_text(encoding='utf-8'), re.M) is not None,
             'Cache source must declare the existing compatibility helper class')
    source_files = [*java_sources, cache]

    stub_root, stub_classes = work / 'java/stubs', work / 'java/stub-classes'
    stub_classes.mkdir(parents=True, exist_ok=True)
    _write_stubs(stub_root)
    for path in sorted((root / 'host/compile-stubs').rglob('*.java')):
        destination = stub_root / path.relative_to(root / 'host/compile-stubs')
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, destination)
        source_files.append(path)
    stub_sources = sorted(stub_root.rglob('*.java'))
    _run(ctx, [_tool(ctx, 'javac'), '-source', '8', '-target', '8', '-encoding', 'UTF-8',
               '-classpath', str(android_jar), '-d', str(stub_classes), *stub_sources], 'host-javac-api-stubs')
    stub_jar = work / 'java/host-api-stubs.jar'
    with zipfile.ZipFile(stub_jar, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(stub_classes.rglob('*.class')):
            archive.write(path, path.relative_to(stub_classes).as_posix())

    classes = work / 'java/classes'
    classes.mkdir(parents=True, exist_ok=True)
    bootclasspath = os.pathsep.join((str(stub_jar), str(android_jar)))
    _run(ctx, [_tool(ctx, 'javac'), '-source', '8', '-target', '8', '-encoding', 'UTF-8',
               '-bootclasspath', bootclasspath, '-classpath', str(stub_jar), '-d', str(classes),
               *(root / source for source in MODELS_SOURCES.values())], 'host-javac-models-modules')
    # Keep the original Kotlin no-throws call site against the compile-only loader ABI.
    for names, classpath, label in (
            (('playerBridge', 'pluginCompatibility'), str(stub_jar), 'host-javac-core-modules'),
            (('pluginDiscovery', 'pluginCatalog'), os.pathsep.join((str(classes), str(stub_jar))),
             'host-javac-open-plugin-modules')):
        _run(ctx, [_tool(ctx, 'javac'), '-source', '8', '-target', '8', '-encoding', 'UTF-8',
                   '-bootclasspath', bootclasspath, '-classpath', classpath, '-d', str(classes),
                   *(root / SOURCE_MODULES[name] for name in names)], label)
    for sources, label in ((DOWNLOADER_SOURCES, 'host-javac-downloader-modules'),
                           (MANAGER_SOURCES, 'host-javac-manager-modules')):
        _run(ctx, [_tool(ctx, 'javac'), '-source', '8', '-target', '8', '-encoding', 'UTF-8',
                   '-bootclasspath', bootclasspath, '-classpath', os.pathsep.join((str(classes), str(stub_jar))),
                   '-d', str(classes), *(root / source for source in sources.values())], label)
    class_files = sorted(classes.rglob('*.class'))
    names = [path.relative_to(classes).as_posix() for path in class_files]
    owners = {'L' + name[:-6] + ';' for name in names}
    _require(owners == HOST2_JAVA_OWNERS,
             'Host source compilation class set differs from the owned production classes: ' +
             ', '.join(sorted(owners ^ HOST2_JAVA_OWNERS)))

    module_jar = work / 'java/host-source-modules.jar'
    with zipfile.ZipFile(module_jar, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
        for path in class_files:
            archive.write(path, path.relative_to(classes).as_posix())
    module_dir = work / 'dex/source-modules'
    module_dir.mkdir(parents=True, exist_ok=True)
    _run(ctx, [_tool(ctx, 'd8'), '--min-api', '26', '--lib', str(android_jar),
               '--classpath', str(stub_jar), '--output', str(module_dir), str(module_jar)],
         'host-d8-source-modules')
    module_dex = module_dir / 'classes.dex'
    _require(module_dex.is_file(), 'D8 did not produce the host source-module DEX')

    primary_path = work / 'input/host/classes.dex'
    base_dex_path = work / 'input/host2/classes2.dex'
    primary_path.parent.mkdir(parents=True, exist_ok=True)
    base_dex_path.parent.mkdir(parents=True, exist_ok=True)
    primary_path.write_bytes(primary_dex)
    base_dex_path.write_bytes(base_dex)
    base_smali, module_smali = work / 'smali/host2', work / 'smali/source-modules'
    _run(ctx, [_tool(ctx, 'baksmali'), 'disassemble', str(base_dex_path), '-o', str(base_smali), '-j', '2'],
         'host-baksmali-base-host2')
    _run(ctx, [_tool(ctx, 'baksmali'), 'disassemble', str(module_dex), '-o', str(module_smali), '-j', '2'],
         'host-baksmali-source-modules')

    def relative_owner(path, tree):
        return 'L' + path.relative_to(tree).with_suffix('').as_posix() + ';'

    module_files = sorted(module_smali.rglob('*.smali'))
    _require({relative_owner(path, module_smali) for path in module_files} == HOST2_JAVA_OWNERS,
             'D8 host modules contain a missing, unrelated or compile-only class')
    original_modules = [path for path in base_smali.rglob('*.smali')
                        if _source_owner(relative_owner(path, base_smali))]
    original_owners = {relative_owner(path, base_smali) for path in original_modules}
    _require(original_owners == HOST2_JAVA_OWNERS | {CACHE_OWNER},
             'Hotfix1 host2 DEX source-owned class set differs from the modules to replace')
    keep_hashes = {path.relative_to(base_smali).as_posix(): _sha(path.read_bytes())
                   for path in base_smali.rglob('*.smali')
                   if not _source_owner(relative_owner(path, base_smali))}
    original_texts = {relative_owner(path, base_smali): path.read_text(encoding='utf-8')
                      for path in original_modules if relative_owner(path, base_smali) in METADATA_OWNERS}
    for path in original_modules:
        path.unlink()
    emitted, manager_metadata = [], {}
    for path in module_files:
        relative = path.relative_to(module_smali)
        target = base_smali / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        class_owner = relative_owner(path, module_smali)
        if class_owner in METADATA_OWNERS:
            text, manager_metadata[class_owner] = _restore_manager_smali(
                path.read_text(encoding='utf-8'), original_texts[class_owner], class_owner)
            target.write_text(text, encoding='utf-8')
        else:
            shutil.copyfile(path, target)
        emitted.append(relative.with_suffix('').as_posix())
    cache_target = base_smali / (CACHE_OWNER[1:-1] + '.smali')
    cache_target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(cache, cache_target)
    emitted.append(CACHE_OWNER[1:-1])
    after_hashes = {path.relative_to(base_smali).as_posix(): _sha(path.read_bytes())
                    for path in base_smali.rglob('*.smali')
                    if not _source_owner(relative_owner(path, base_smali))}
    _require(keep_hashes == after_hashes, 'Rebuild changed smali outside the source-owned host modules')
    screen = _stage_screen_sources(root, base_smali, 'secondary')
    (work / 'screen-secondary.json').write_text(json.dumps(screen, indent=2) + '\n', encoding='utf-8')

    output = work / 'build/host2/classes.dex'
    output.parent.mkdir(parents=True, exist_ok=True)
    _run(ctx, [_tool(ctx, 'smali'), 'assemble', str(base_smali), '-o', str(output), '-j', '1'],
         'host-smali-assemble-host2')
    _require(output.is_file(), 'smali did not produce rebuilt host2 DEX')
    sources = {path.relative_to(root).as_posix(): _file_sha(path) for path in source_files}
    sources.update({path: row['sha256'] for path, row in screen['sources'].items()})
    (work / 'manager-metadata.json').write_text(json.dumps(manager_metadata, indent=2) + '\n', encoding='utf-8')
    return output.read_bytes(), sorted(emitted), sources


def _restore_bootstrap_names(candidate: str, owner: str) -> tuple[str, int]:
    # Match full identities so old R8 callers and unrelated descriptors stay untouched.
    _require(owner in BOOTSTRAP_OWNERS, 'Name restoration outside the five Bootstrap source classes')
    seen, count = {}, 0
    constructor_alias = '<init>(' + BOOTSTRAP_IA_ALIAS + ')V'
    constructor_issued = '<init>(' + BOOTSTRAP_IA_OWNER + ')V'

    def declaration(match):
        nonlocal count
        parts = match.group(1).split()
        identity = parts[-1]
        if owner == BOOTSTRAP_OWNER and identity in BOOTSTRAP_METHOD_NAMES:
            seen[identity] = seen.get(identity, 0) + 1
            parts[-1] = BOOTSTRAP_METHOD_NAMES[identity]
        elif owner == BOOTSTRAP_STAGED_OWNER and identity == constructor_alias:
            seen[identity] = seen.get(identity, 0) + 1
            parts[-1] = constructor_issued
        else:
            return match.group(0)
        count += 1
        return '.method ' + ' '.join(parts)

    candidate = re.sub(r'^\.method ([^\n]+)$', declaration, candidate, flags=re.M)
    expected = (BOOTSTRAP_METHOD_NAMES if owner == BOOTSTRAP_OWNER else
                {constructor_alias: constructor_issued} if owner == BOOTSTRAP_STAGED_OWNER else {})
    _require(seen == {identity: 1 for identity in expected},
             'Bootstrap source aliases are missing, duplicated or have unexpected descriptors')

    def invocation(match):
        nonlocal count
        target_owner, identity = match.group(2), match.group(3)
        replacement = (BOOTSTRAP_METHOD_NAMES.get(identity) if target_owner == BOOTSTRAP_OWNER else
                       constructor_issued if target_owner == BOOTSTRAP_STAGED_OWNER and
                       identity == constructor_alias else None)
        if replacement is None:
            return match.group(0)
        count += 1
        return match.group(1) + target_owner + '->' + replacement

    pattern = r'(^[ \t]*invoke-[^\n]*?)(L[^\s;]+;)->([^\s(]+\([^\s]+)'
    candidate = re.sub(pattern, invocation, candidate, flags=re.M)
    # D8 emits a separate null cast; restoring the constructor does not restore its type.
    cast = (r'(^[ \t]*check-cast[ \t]+[vp]\d+,[ \t]*)' + re.escape(BOOTSTRAP_IA_ALIAS) +
            r'(?=[ \t]*(?:#.*)?$)')
    candidate, casts = re.subn(cast, lambda match: match.group(1) + BOOTSTRAP_IA_OWNER,
                               candidate, flags=re.M)
    return candidate, count + casts


def _verify_bootstrap_type_references(primary: dict, secondary: dict) -> dict:
    _require('C|' + BOOTSTRAP_IA_ALIAS not in primary['references'] | secondary['references'],
             'Temporary Bootstrap IA alias remains in the actual DEX type references')
    definitions = [{_owner(row) for row in facts['symbols'] if row.startswith('C|')}
                   for facts in (primary, secondary)]
    _require(BOOTSTRAP_IA_OWNER in definitions[0] and BOOTSTRAP_IA_OWNER not in definitions[1],
             'Original Bootstrap IA marker must be defined exactly once in the primary DEX')
    return {'temporaryAlias': BOOTSTRAP_IA_ALIAS, 'originalMarker': BOOTSTRAP_IA_OWNER,
            'temporaryAliasAbsent': True, 'originalMarkerDefinedInPrimary': True}


def _restore_bootstrap_inner_flags(candidate: str, reference: str, owner: str) -> str:
    if owner == BOOTSTRAP_OWNER:
        return candidate
    _require(owner in BOOTSTRAP_OWNERS, 'InnerClass restoration outside the Bootstrap source classes')
    annotation = re.compile(r'^\.annotation system Ldalvik/annotation/InnerClass;\n.*?^\.end annotation$', re.M | re.S)
    original, compiled = [list(annotation.finditer(text)) for text in (reference, candidate)]
    _require(len(original) == len(compiled) == 1, 'Expected one Bootstrap nested InnerClass annotation')
    flags = re.compile(r'^    accessFlags = (0x[0-9a-f]+)$', re.M)
    before, after = [flags.findall(rows[0].group(0)) for rows in (original, compiled)]
    _require(before == ['0x19'] and after in (['0x18'], ['0x19']),
             'Unexpected Bootstrap nested InnerClass access flags')
    restored = flags.sub('    accessFlags = 0x19', compiled[0].group(0))
    _require(restored == original[0].group(0), 'Bootstrap nested metadata differs beyond its access marker')
    return candidate[:compiled[0].start()] + restored + candidate[compiled[0].end():]


def _restore_generated_flags(candidate: str, reference: str) -> tuple[str, int]:
    # Java source cannot express the original R8/Kotlin synthetic and bridge markers.
    pattern = re.compile(r'^\.method ([^\n]+)$', re.M)

    def declarations(text):
        rows = {}
        for match in pattern.finditer(text):
            parts = match.group(1).split()
            _require(parts[-1] not in rows, 'Duplicate primary source method declaration')
            rows[parts[-1]] = (set(parts[:-1]), match.group(0))
        return rows

    before, after = declarations(reference), declarations(candidate)
    _require(before.keys() == after.keys(), 'Primary source method identities differ from issued DEX')
    changed = 0
    for name, (flags, _) in after.items():
        difference = flags ^ before[name][0]
        _require(difference <= {'synthetic', 'bridge'},
                 'Primary source method access differs beyond generated markers: ' + name)
        changed += bool(difference)
    return pattern.sub(lambda match: before[match.group(1).split()[-1]][1], candidate), changed


def _restore_manager_smali(candidate: str, reference: str, owner: str) -> tuple[str, dict]:
    _require(owner in METADATA_OWNERS, 'Metadata restoration outside the owned manager/downloader/model classes')
    changes = {'methodAliasDeclarations': 0, 'implicitConstructorRemoved': False}
    if owner in DOWNLOADER_OWNERS:
        issued = 'Lkotlin/Result;->constructor-impl(Ljava/lang/Object;)Ljava/lang/Object;'
        alias = issued.replace('constructor-impl', 'constructor_impl')
        calls = re.compile(r'(^[ \t]*invoke-static(?:/range)?[^\n]*?\},[ \t]*)' +
                           re.escape(alias) + r'(?=\s|$)', re.M)
        candidate, changes['resultConstructorInvocationsRestored'] = calls.subn(
            lambda match: match.group(1) + issued, candidate)
    if owner == MANAGER_DOWNLOAD_OWNER:
        alias = re.compile(r'^(\.method [^\n]* )' + re.escape(MANAGER_DOWNLOAD_ALIAS) + r'$', re.M)
        candidate, count = alias.subn(lambda match: match.group(1) + MANAGER_DOWNLOAD_METHOD, candidate)
        _require(count == 1, 'Expected one exact manager download method alias')
        changes['methodAliasDeclarations'] = count
    calls = re.compile(r'(^[ \t]*invoke-[^\n]*?)' + re.escape(MANAGER_DOWNLOAD_OWNER + '->' +
                       MANAGER_DOWNLOAD_ALIAS) + r'(?=\s|$)', re.M)
    candidate = calls.sub(lambda match: match.group(1) + MANAGER_DOWNLOAD_OWNER + '->' +
                          MANAGER_DOWNLOAD_METHOD, candidate)
    methods = re.compile(r'^\.method ([^\n]+)\n(.*?)^\.end method$', re.M | re.S)
    if owner == MANAGER_TITLES_OWNER:
        _require(not re.search(r'^\.method [^\n]* <init>\(', reference, re.M),
                 'Issued manager title helper unexpectedly has a constructor')
        constructors = [match for match in methods.finditer(candidate) if
                        match.group(1).split()[-1].startswith('<init>(')]
        _require(len(constructors) == 1 and constructors[0].group(1).split()[-1] == '<init>()V',
                 'Expected only the implicit no-argument title-helper constructor')
        constructor = constructors[0]
        instructions = [line.strip() for line in constructor.group(2).splitlines()
                        if line.strip() and not line.strip().startswith(('.', '#'))]
        _require(instructions == ['invoke-direct {p0}, Ljava/lang/Object;-><init>()V', 'return-void'],
                 'Title-helper constructor is not a pure Object constructor')
        candidate = candidate[:constructor.start()] + candidate[constructor.end():]
        changes['implicitConstructorRemoved'] = True
    candidate, changes['generatedMethodMarkers'] = _restore_generated_flags(candidate, reference)
    fields = re.compile(r'^\.field ([^\n]+)$', re.M)
    def field_map(text):
        result = {}
        for match in fields.finditer(text):
            declaration, *value = match.group(1).split(' = ', 1)
            flags = declaration.split()
            identity = flags.pop()
            _require(identity not in result, 'Duplicate manager field identity')
            result[identity] = (set(flags), value, match.group(0))
        return result
    before, after = field_map(reference), field_map(candidate)
    _require(before.keys() == after.keys(), 'Manager field identities differ from issued DEX')
    for identity, (flags, value, _) in after.items():
        _require((flags ^ before[identity][0]) <= {'synthetic'} and value == before[identity][1],
                 'Manager field differs beyond a generated marker: ' + identity)
    changes['generatedFieldMarkers'] = sum(before[key][0] != after[key][0] for key in before)
    candidate = fields.sub(lambda match: before[match.group(1).split(' = ', 1)[0].split()[-1]][2], candidate)
    member_annotations = re.compile(r'^    \.annotation [^\n]+\n.*?^    \.end annotation\n?', re.M | re.S)
    old_methods = {match.group(1).split()[-1]: match.group(2) for match in methods.finditer(reference)}
    def method_metadata(match):
        original = ''.join(member_annotations.findall(old_methods[match.group(1).split()[-1]]))
        body = member_annotations.sub('', match.group(2))
        return '.method ' + match.group(1) + '\n' + original + body + '.end method'
    candidate = methods.sub(method_metadata, candidate)
    field_blocks = re.compile(r'^\.field ([^\n]+)(?:\n    \.annotation [^\n]+\n.*?^\.end field)?', re.M | re.S)
    original_fields = {match.group(1).split(' = ', 1)[0].split()[-1]:
                       ''.join(member_annotations.findall(match.group(0)))
                       for match in field_blocks.finditer(reference)}
    def field_metadata(match):
        original = original_fields[match.group(1).split(' = ', 1)[0].split()[-1]]
        return '.field ' + match.group(1) + ('\n' + original + '.end field' if original else '')
    candidate = field_blocks.sub(field_metadata, candidate)
    changes['memberAnnotationsRestored'] = sum(len(member_annotations.findall(text)) for text in old_methods.values()) + sum(
        len(member_annotations.findall(text)) for text in original_fields.values())
    header = re.compile(r'(?=^\.(?:field|method) )', re.M)
    old_header, new_header = [header.split(text, maxsplit=1)[0] for text in (reference, candidate)]
    for directive in ('class', 'super', 'implements'):
        pattern = r'^\.' + directive + r' [^\n]+$'
        _require(sorted(re.findall(pattern, old_header, re.M)) == sorted(re.findall(pattern, new_header, re.M)),
                 'Manager class hierarchy or access differs: ' + directive)
    annotations = re.compile(r'^\.annotation [^\n]+\n.*?^\.end annotation\n?', re.M | re.S)
    originals = annotations.findall(old_header)
    _require(all(block.startswith('.annotation system Ldalvik/annotation/') for block in originals),
             'Unexpected manager class annotation kind')
    candidate = annotations.sub('', new_header) + ''.join(originals) + candidate[len(new_header):]
    changes['classAnnotationsRestored'] = len(originals)
    if owner in DOWNLOADER_OWNERS | MODELS_OWNERS:
        invocation = re.compile(r'^[ \t]*invoke-[^\n]*?,[ \t]*(L[^\s;]+;->[^\s(]+\([^\s]+)', re.M)
        def method_calls(text):
            return {match.group(1).split()[-1]: set(invocation.findall(match.group(2)))
                    for match in methods.finditer(text)}
        _require(method_calls(candidate) == method_calls(reference),
                 'Host2 module per-method invocation identities differ from issued DEX: ' + owner)
        changes['methodInvocationIdentitiesUnchanged'] = True
    return candidate, changes


def _compile_primary_sources(ctx, primary_dex: bytes, work: Path,
                             android_jar: Path, *, synchronize_installer=False) -> tuple[bytes, list[str], dict, dict]:
    root = Path(ctx.root)
    sources = [root / name for name in PRIMARY_SOURCES.values()]
    for source in sources:
        _require(source.is_file(), 'Current primary module source not found: ' + str(source))
    stub_jar = work / 'java/host-api-stubs.jar'
    host_classes = work / 'java/classes'
    _require(stub_jar.is_file() and host_classes.is_dir(), 'Compile host2 modules before primary modules')
    classes = work / 'java/primary-classes'
    classes.mkdir(parents=True, exist_ok=True)
    _run(ctx, [_tool(ctx, 'javac'), '-source', '8', '-target', '8', '-encoding', 'UTF-8',
               '-bootclasspath', os.pathsep.join(map(str, (stub_jar, android_jar))),
               '-classpath', os.pathsep.join(map(str, (host_classes, stub_jar))),
               '-d', classes, *sources], 'host-javac-primary-modules')
    class_files = sorted(classes.rglob('*.class'))
    owners = {'L' + path.relative_to(classes).as_posix()[:-6] + ';' for path in class_files}
    _require(owners == PRIMARY_OWNERS, 'Primary compilation class set differs from the ten owned classes')
    module_jar = work / 'java/primary-source.jar'
    with zipfile.ZipFile(module_jar, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
        for path in class_files:
            archive.write(path, path.relative_to(classes).as_posix())
    module_dir = work / 'dex/primary-modules'
    module_dir.mkdir(parents=True, exist_ok=True)
    _run(ctx, [_tool(ctx, 'd8'), '--min-api', '26', '--lib', android_jar,
               '--classpath', work / 'java/host-source-modules.jar', '--classpath', stub_jar,
               '--output', module_dir, module_jar], 'host-d8-primary-modules')
    primary_path = work / 'input/host/classes.dex'
    _require(primary_path.read_bytes() == primary_dex, 'Primary input differs from the checked host')
    base_smali, module_smali = work / 'smali/primary', work / 'smali/primary-modules'
    _run(ctx, [_tool(ctx, 'baksmali'), 'disassemble', primary_path, '-o', base_smali, '-j', '2'],
         'host-baksmali-base-primary')
    _run(ctx, [_tool(ctx, 'baksmali'), 'disassemble', module_dir / 'classes.dex',
               '-o', module_smali, '-j', '2'], 'host-baksmali-primary-modules')

    def owner(path, tree):
        return 'L' + path.relative_to(tree).with_suffix('').as_posix() + ';'

    module_files = sorted(module_smali.rglob('*.smali'))
    _require({owner(path, module_smali) for path in module_files} == PRIMARY_OWNERS,
             'Primary module DEX contains a missing, unrelated or compile-only class')
    original = [path for path in base_smali.rglob('*.smali') if owner(path, base_smali) in PRIMARY_OWNERS]
    _require({owner(path, base_smali) for path in original} == PRIMARY_OWNERS,
             'Original primary DEX lacks a source-owned class')
    keep = {path.relative_to(base_smali).as_posix(): _file_sha(path)
            for path in base_smali.rglob('*.smali') if owner(path, base_smali) not in PRIMARY_OWNERS}
    flags = {}
    for path in module_files:
        destination = base_smali / path.relative_to(module_smali)
        class_owner = owner(path, module_smali)
        text, reference = path.read_text(encoding='utf-8'), destination.read_text(encoding='utf-8')
        if synchronize_installer and class_owner == INSTALLER_OWNER:
            for identity in ('install(Landroid/content/Context;Landroid/net/Uri;)' + INSTALLER_OWNER[:-1] + '$InstalledPlugin;',
                             'uninstall(Landroid/content/Context;Ljava/lang/String;)Z'):
                before = '.method public final ' + identity + '\n'
                _require(reference.count(before) == 1, 'Installer lock reference changed: ' + identity)
                reference = reference.replace(before, '.method public final declared-synchronized ' + identity + '\n', 1)
        if class_owner in BOOTSTRAP_OWNERS:
            text, _ = _restore_bootstrap_names(text, class_owner)
            text = _restore_bootstrap_inner_flags(text, reference, class_owner)
        text, count = _restore_generated_flags(text, reference)
        destination.write_text(text, encoding='utf-8')
        if count:
            flags[class_owner] = count
    after = {path.relative_to(base_smali).as_posix(): _file_sha(path)
             for path in base_smali.rglob('*.smali') if owner(path, base_smali) not in PRIMARY_OWNERS}
    _require(keep == after, 'Primary rebuild changed Smali outside the ten source-owned classes')
    screen = _stage_screen_sources(root, base_smali, 'primary')
    (work / 'screen-primary.json').write_text(json.dumps(screen, indent=2) + '\n', encoding='utf-8')
    output = work / 'build/host-primary/classes.dex'
    output.parent.mkdir(parents=True, exist_ok=True)
    _run(ctx, [_tool(ctx, 'smali'), 'assemble', base_smali, '-o', output, '-j', '1'],
         'host-smali-assemble-primary')
    source_hashes = {source.relative_to(root).as_posix(): _file_sha(source) for source in sources}
    source_hashes.update({path: row['sha256'] for path, row in screen['sources'].items()})
    return output.read_bytes(), sorted(name[1:-1] for name in owners), source_hashes, flags


def _verify_apk(ctx, apk: Path, signer_sha: str, label: str) -> str:
    output = _run(ctx, [_tool(ctx, 'apksigner'), 'verify', '--verbose', '--print-certs', str(apk)], label)
    lines = output.splitlines()
    for scheme in (2, 3):
        _require(any(line.startswith(f'Verified using v{scheme} scheme') and line.endswith(': true')
                     for line in lines), f'{label}: APK v{scheme} signature did not verify')
    fingerprints = [line.split(': ', 1)[1].strip().lower() for line in lines
                    if line.startswith('Signer #') and 'certificate SHA-256 digest: ' in line]
    _require(fingerprints == [signer_sha], f'{label}: signer certificate changed')
    return output


def _module_regression(ctx, reference_dex: bytes, candidate_dex: bytes, reports: Path, name: str,
                       *, reference_primary_dex: bytes | None = None,
                       candidate_primary_dex: bytes | None = None) -> dict:
    _require(name in {'compatibility', 'plugin-system', 'installer', 'runtime', 'bootstrap', 'manager', 'downloader', 'models', 'screen'},
             'Unknown host differential module: ' + name)
    _require((reference_primary_dex is not None and candidate_primary_dex is not None) if name == 'screen'
             else (reference_primary_dex is None and candidate_primary_dex is None),
             'Only Screen regression requires both primary DEX inputs')
    work = Path(ctx.work)
    reference, candidate = work / (name + '-reference.dex'), work / (name + '-candidate.dex')
    reference.write_bytes(reference_dex)
    candidate.write_bytes(candidate_dex)
    extra = []
    if name == 'screen':
        for label, data in (('reference', reference_primary_dex), ('candidate', candidate_primary_dex)):
            path = work / ('screen-' + label + '-primary.dex')
            path.write_bytes(data)
            extra.extend(['--' + label + '-primary-dex', path])
    config = work / (name + '-paths.json')
    paths = {group: {key: str(path) for key, path in getattr(ctx, group).items()}
             for group in ('inputs', 'tools', 'libraries')}
    paths.update(archive=str(ctx.archive), dex2jarLibraries=str(ctx.dex2jarLibraries))
    config.write_text(json.dumps(paths, indent=2) + '\n', encoding='utf-8')
    report = reports / (name + '.json')
    script = Path(ctx.root) / 'host/tests' / (name.replace('-', '_') + '_check.py')
    _run(ctx, [sys.executable, '-B', script,
               '--reference-dex', reference, '--candidate-dex', candidate,
               '--work', work / (name + '-regression'), '--report', report,
               '--config', config, *extra], 'host-' + name + '-regression')
    result = json.loads(report.read_text(encoding='utf-8'))
    _require(result.get('status') == 'PASS' and result.get('differentialMatch') is True and
             result.get('referenceExpectationsMatch') is True and result.get('caseCount', 0) > 0 and
             result.get('assertionCount', 0) > 0 and
             (name == 'compatibility' or result.get('targetOriginsVerified') is True),
             name + ' source differential regression did not pass')
    if name == 'screen':
        _require(result.get('fullClassSelectionVerified') is True and result.get('targetMethodsSliced') is False and
                 result.get('targetMethodCounts') == {'reference': 173, 'candidate': 173} and
                 result.get('targetFieldCounts') == {'reference': 28, 'candidate': 28} and
                 all(len(result.get('targetClassOrigins', {}).get(label, {})) == 5 for label in ('reference', 'candidate')),
                 'Screen regression must cover all five complete classes from both DEX files')
        _require(all(result.get(key) == _sha(data) for key, data in (
                     ('referenceDexSha256', reference_dex), ('candidateDexSha256', candidate_dex),
                     ('referencePrimaryDexSha256', reference_primary_dex),
                     ('candidatePrimaryDexSha256', candidate_primary_dex))),
                 'Screen regression report does not match the four actual DEX inputs')
    logs = reports / (name + '-logs')
    shutil.copytree(work / (name + '-regression/logs'), logs)
    for command in result['commands']:
        command['log'] = str(logs / Path(command['log']).name)
    report.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return result


def build(ctx) -> dict:
    """Build Hotfix2 with the open-plugin and compatibility modules from current source."""
    work, out, archive_root = Path(ctx.work), Path(ctx.out), Path(ctx.archive)
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    base_apk = _input(ctx, 'host_base')
    reference_apk = _input(ctx, 'host')
    snapshot = _input(ctx, 'host_snapshot')
    _require(_file_sha(base_apk) == BASE_SHA, 'host_base is not the pinned Hotfix1 APK')
    _require(_file_sha(reference_apk) == REFERENCE_SHA, 'host is not the pinned Hotfix2 reference APK')
    _require(_file_sha(snapshot) == SNAPSHOT_SHA, 'host_snapshot is not the pinned Hotfix2 rebuild snapshot')

    expected_snapshot = _snapshot_members(snapshot, {DEX_MEMBER, ENTRY_MEMBER, SOURCE_MEMBER})
    _require(_sha(expected_snapshot[DEX_MEMBER]) == REFERENCE_DEX_SHA,
             'Hotfix2 snapshot host2 DEX digest changed')
    entry = json.loads(expected_snapshot[ENTRY_MEMBER])
    _require(entry.get('status') == 'PASS' and entry.get('fixedDexSha256') == REFERENCE_DEX_SHA,
             'Hotfix2 DEX entry report does not match the snapshot DEX')
    _require(_sha(expected_snapshot[SOURCE_MEMBER]) == SOURCE_SHA,
             'OpenPlayers source snapshot digest changed')

    root_path = archive_root / 'payload-root.key'
    signer_path = archive_root / 'signer-public.json'
    keystore_path = archive_root / 'kore-own.keystore'
    password_path = archive_root / 'keystore-password.txt'
    for path in (root_path, signer_path, keystore_path, password_path):
        _require(path.is_file(), 'Missing archived signing input: ' + path.name)

    project = Path(ctx.root) / 'mpv-channel'
    sys.path.insert(0, str(project))
    sys.path.insert(0, str(project / 'open-plugins'))
    import package_split as pack
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import padding
    from cryptography.hazmat.primitives.serialization import Encoding, pkcs12

    pack.ARCHIVE = archive_root
    signer = json.loads(signer_path.read_text(encoding='utf-8'))
    signer_sha = signer['certificate_sha256']
    _verify_apk(ctx, base_apk, signer_sha, 'host-verify-hotfix1')
    _verify_apk(ctx, reference_apk, signer_sha, 'host-verify-hotfix2-reference')
    root_key = root_path.read_bytes()
    base_blobs, base_meta, base_core = pack.verify_host(base_apk.read_bytes(), root_key, signer_sha)
    reference_blobs, reference_meta, reference_core = pack.verify_host(
        reference_apk.read_bytes(), root_key, signer_sha)
    _require(base_core == reference_core, 'Hotfix1 and Hotfix2 reference core payloads differ')
    _require(base_meta['pluginSystem'] == reference_meta['pluginSystem'],
             'Hotfix1 and Hotfix2 reference plugin contracts differ')
    _require(base_blobs['classes.dex'] == reference_blobs['classes.dex'],
             'Hotfix1 and Hotfix2 reference primary DEX differs')
    stable_members = set(base_blobs) | set(reference_blobs)
    allowed = {'classes.dex', 'classes2.dex', pack.MANIFEST, pack.SIGNATURE}
    stable_members = {name for name in stable_members
                      if not pack.APK_SIGNATURE.match(name) and name not in allowed}
    _require(all(base_blobs.get(name) == reference_blobs.get(name) for name in stable_members),
             'Hotfix2 reference changed an unrelated APK member')
    _require(_sha(base_blobs['classes2.dex']) != REFERENCE_DEX_SHA,
             'Hotfix1 already contains the Hotfix2 reference DEX')

    android_jar = _android_jar(ctx)
    _require(android_jar.is_file(), 'Android API jar not found: ' + str(android_jar))
    reports = out / 'reports'
    reports.mkdir(parents=True, exist_ok=True)
    regression_env = {
        'KORE_PLAYERS_WORK': str(work / 'players'),
        'KORE_PLAYERS_REPORT': str(reports / 'players.json'),
        'KORE_ANDROID_JAR': str(android_jar),
        'KORE_D8': _tool(ctx, 'd8'),
        'KORE_JSON_JAR': str(ctx.libraries['json']),
    }
    registry = json.loads(ctx.run([sys.executable, '-B', project / 'open-plugins/tests/players_check.py',
                                   '--java-only'], 'host-players-regression', env=regression_env))
    context = json.loads(ctx.run([sys.executable, '-B', project / 'open-plugins/tests/players_context_check.py',
                                  '--report', reports / 'players-context.json'],
                                 'host-context-regression', env=regression_env))
    registry_counts = re.findall(r'PLAYERS_CHECKS=(\d+)', registry['jvm'])
    context_counts = [int(value) for row in context['scenarios']
                      for value in re.findall(r'PLAYERS_CONTEXT_CHECKS=(\d+)', row['stdout'])]
    _require(registry_counts == ['46'] and context['status'] == 'PASS' and
             len(context_counts) == 3 and sum(context_counts) == 53,
             'Host player/context regression markers changed')
    rebuilt_dex, rebuilt_classes, module_sources = _compile_host_sources(
        ctx, base_blobs['classes.dex'], base_blobs['classes2.dex'], work, android_jar)
    rebuilt_primary, primary_classes, primary_sources, primary_flags = _compile_primary_sources(
        ctx, base_blobs['classes.dex'], work, android_jar)
    module_sources.update(primary_sources)
    before = pack.dex_facts(base_blobs['classes2.dex'], 'hotfix1-host2')
    after = pack.dex_facts(rebuilt_dex, 'source-rebuilt-host2')
    _require('M|Lkotlin/Result;->constructor_impl(Ljava/lang/Object;)Ljava/lang/Object;' not in after['references'],
             'Compile-only Kotlin Result alias remains in the actual host2 DEX method references')
    _require(_non_source_symbols(before['symbols']) == _non_source_symbols(after['symbols']),
             'Source rebuild changed declarations outside the source-owned host modules')
    from package_subtitles import public_abi
    _require(public_abi(before['symbols']) == public_abi(after['symbols']),
             'Source rebuild changed the host2 public ABI')
    primary_facts = pack.dex_facts(base_blobs['classes.dex'], 'hotfix1-host-primary')
    rebuilt_primary_facts = pack.dex_facts(rebuilt_primary, 'source-rebuilt-host-primary')
    bootstrap_types = _verify_bootstrap_type_references(rebuilt_primary_facts, after)
    _require(primary_facts['symbols'] == rebuilt_primary_facts['symbols'],
             'Primary source rebuild changed a DEX declaration (including private members)')
    _require(public_abi(primary_facts['symbols']) == public_abi(rebuilt_primary_facts['symbols']),
             'Primary source rebuild changed the primary DEX public ABI')
    core_facts = pack.dex_facts(base_core['classes.dex'], 'hotfix1-core')
    from package_channel import unpacked_symbols
    exported_symbols = unpacked_symbols(base_meta['pluginSystem']['exports'])
    reference_facts = pack.dex_facts(reference_blobs['classes2.dex'], 'issued-hotfix2-host2')
    screen_declarations = _verify_screen_declarations(
        primary_facts, rebuilt_primary_facts, reference_facts, after)
    screen_staging = {group: json.loads((work / ('screen-' + group + '.json')).read_text(encoding='utf-8'))
                      for group in ('primary', 'secondary')}
    precise_owners = HOST2_JAVA_OWNERS - {OWNER, OWNER[:-1] + '$1;', OWNER[:-1] + '$Registration;'} | {CACHE_OWNER}
    expected_declarations = {row for row in reference_facts['symbols'] if _owner(row) in precise_owners}
    rebuilt_declarations = {row for row in after['symbols'] if _owner(row) in precise_owners}
    _require(expected_declarations == rebuilt_declarations,
             'Source-owned module changed a declaration (including private members): ' +
             ', '.join(sorted(expected_declarations ^ rebuilt_declarations)[:8]))
    export_check = _verify_export_declarations(
        exported_symbols, primary_facts['symbols'] | core_facts['symbols'] | reference_facts['symbols'],
        rebuilt_primary_facts['symbols'] | core_facts['symbols'] | after['symbols'])
    contract = base_meta['pluginSystem']
    contract_record = {
        'schema': contract['schema'],
        'hostApi': contract['hostApi'],
        'extensionApi': contract['extensionApi'],
        'categoryApis': contract['categoryApis'],
        'legacyApis': contract['apis'],
        'openPlugins': contract['openPlugins'],
        'importProviders': sorted(contract['imports']),
        'exportedSymbolCount': len(exported_symbols),
        'exportedSymbolsSha256': _sha(contract['exports'].encode('utf-8')),
        **export_check,
    }
    pack.verify_no_seed(rebuilt_dex)
    for name, data in (('host2', rebuilt_dex), ('primary', rebuilt_primary)):
        for offset in (64, 80, 88, 96):
            _require(struct.unpack_from('<I', data, offset)[0] <= 65536,
                     'Source-rebuilt ' + name + ' DEX exceeds a 16-bit identifier limit')

    compatibility = _module_regression(ctx, reference_blobs['classes2.dex'], rebuilt_dex, reports, 'compatibility')
    plugin_system = _module_regression(ctx, reference_blobs['classes2.dex'], rebuilt_dex, reports, 'plugin-system')
    installer = _module_regression(ctx, reference_blobs['classes.dex'], rebuilt_primary, reports, 'installer')
    runtime = _module_regression(ctx, reference_blobs['classes.dex'], rebuilt_primary, reports, 'runtime')
    bootstrap = _module_regression(ctx, reference_blobs['classes.dex'], rebuilt_primary, reports, 'bootstrap')
    manager = _module_regression(ctx, reference_blobs['classes2.dex'], rebuilt_dex, reports, 'manager')
    downloader = _module_regression(ctx, reference_blobs['classes2.dex'], rebuilt_dex, reports, 'downloader')
    models = _module_regression(ctx, reference_blobs['classes2.dex'], rebuilt_dex, reports, 'models')
    screen = _module_regression(ctx, reference_blobs['classes2.dex'], rebuilt_dex, reports, 'screen',
                                reference_primary_dex=reference_blobs['classes.dex'],
                                candidate_primary_dex=rebuilt_primary)

    key, cert, _ = pkcs12.load_key_and_certificates(
        keystore_path.read_bytes(), password_path.read_bytes().strip())
    _require(key is not None and cert is not None, 'Could not load the archived APK signing identity')
    _require(_sha(cert.public_bytes(Encoding.DER)) == signer_sha, 'Archived signing identity changed')
    blobs = {name: data for name, data in base_blobs.items() if not pack.APK_SIGNATURE.match(name)}
    blobs['classes.dex'], blobs['classes2.dex'] = rebuilt_primary, rebuilt_dex
    host_meta = copy.deepcopy(base_meta)
    host_meta['ownBuild']['hotfix'] = reference_meta['ownBuild']['hotfix']
    for name, data in (('classes.dex', rebuilt_primary), ('classes2.dex', rebuilt_dex)):
        rows = [row for row in host_meta['files'] if row['path'] == name]
        _require(len(rows) == 1, 'Hotfix1 protection manifest lacks one ' + name + ' row')
        rows[0].update(size=len(data), sha256=_sha(data))
    manifest = pack.raw_json(host_meta)
    manifest_signature = key.sign(manifest, padding.PKCS1v15(), hashes.SHA256())
    cert.public_key().verify(manifest_signature, manifest, padding.PKCS1v15(), hashes.SHA256())
    blobs[pack.MANIFEST], blobs[pack.SIGNATURE] = manifest, manifest_signature
    _require(all(data == base_blobs[name] for name, data in blobs.items()
                 if name not in allowed), 'Source rebuild changed unrelated Hotfix1 APK content')

    signing = work / 'signing'
    signing.mkdir(parents=True, exist_ok=True)
    unsigned, aligned, signed = (signing / name for name in
                                 ('host-unsigned.apk', 'host-aligned.apk', 'Kore-Own-Open-Hotfix2-source-rebuild.apk'))
    with zipfile.ZipFile(base_apk) as source_zip, zipfile.ZipFile(unsigned, 'w') as target_zip:
        for info in source_zip.infolist():
            if info.filename in blobs:
                target_zip.writestr(copy.copy(info), blobs[info.filename])
    _run(ctx, [_tool(ctx, 'zipalign'), '-f', '-p', '4', str(unsigned), str(aligned)], 'host-zipalign')
    _run(ctx, [_tool(ctx, 'apksigner'), 'sign', '--ks', str(keystore_path), '--ks-type', 'PKCS12',
               '--ks-pass', 'file:' + str(password_path), '--ks-key-alias', str(signer['alias']),
               '--v1-signing-enabled', 'true', '--v2-signing-enabled', 'true',
               '--v3-signing-enabled', 'true', '--v4-signing-enabled', 'false',
               '--out', str(signed), str(aligned)], 'host-apksigner-sign')
    signature_output = _verify_apk(ctx, signed, signer_sha, 'host-apksigner-verify')
    _run(ctx, [_tool(ctx, 'zipalign'), '-c', '-p', '4', str(signed)], 'host-zipalign-check')
    final_blobs, final_meta, final_core = pack.verify_host(signed.read_bytes(), root_key, signer_sha)
    _require({name: data for name, data in final_blobs.items() if not pack.APK_SIGNATURE.match(name)} == blobs,
             'Signed APK archive members differ from the built candidate')
    _require(final_core == base_core and final_meta['pluginSystem'] == base_meta['pluginSystem'],
             'Signed APK changed the core payload or plugin contract')

    output_apk = out / signed.name
    with output_apk.open('xb') as stream:
        stream.write(signed.read_bytes())
    report = {
        'status': 'PASS',
        'artifact': str(output_apk),
        'apkSha256': _file_sha(output_apk),
        'bytes': output_apk.stat().st_size,
        'baseApkSha256': BASE_SHA,
        'referenceApkSha256': REFERENCE_SHA,
        'snapshotSha256': SNAPSHOT_SHA,
        'referenceDexSha256': REFERENCE_DEX_SHA,
        'source': str(project / 'open-plugins/player-src/com/koreplay/plugins/open/OpenPlayers.java'),
        'sourceSha256': SOURCE_SHA,
        'sourceModules': {**SOURCE_MODULES, **MANAGER_SOURCES, **DOWNLOADER_SOURCES, **MODELS_SOURCES, **PRIMARY_SOURCES, **SCREEN_SOURCES},
        'moduleSourceSha256': module_sources,
        'jvmRegressions': {'registryAssertions': 46, 'contextAssertions': sum(context_counts),
                           'contextScenarios': len(context_counts),
                           'compatibilityCases': compatibility['caseCount'],
                           'compatibilityAssertions': compatibility['assertionCount'],
                           'compatibilityDifferentialMatch': compatibility['differentialMatch'],
                           'compatibilityReport': str(reports / 'compatibility.json'),
                           'pluginSystemCases': plugin_system['caseCount'],
                           'pluginSystemAssertions': plugin_system['assertionCount'],
                           'pluginSystemDifferentialMatch': plugin_system['differentialMatch'],
                           'pluginSystemReport': str(reports / 'plugin-system.json'),
                           'installerCases': installer['caseCount'],
                           'installerAssertions': installer['assertionCount'],
                           'installerDifferentialMatch': installer['differentialMatch'],
                           'installerTargetOriginsVerified': installer['targetOriginsVerified'],
                           'installerReport': str(reports / 'installer.json'),
                           'runtimeCases': runtime['caseCount'],
                           'runtimeAssertions': runtime['assertionCount'],
                           'runtimeDifferentialMatch': runtime['differentialMatch'],
                           'runtimeTargetOriginsVerified': runtime['targetOriginsVerified'],
                           'runtimeReport': str(reports / 'runtime.json'),
                           'bootstrapCases': bootstrap['caseCount'],
                           'bootstrapAssertions': bootstrap['assertionCount'],
                           'bootstrapDifferentialMatch': bootstrap['differentialMatch'],
                           'bootstrapTargetOriginsVerified': bootstrap['targetOriginsVerified'],
                           'bootstrapReport': str(reports / 'bootstrap.json'),
                           'managerCases': manager['caseCount'],
                           'managerAssertions': manager['assertionCount'],
                           'managerDifferentialMatch': manager['differentialMatch'],
                           'managerTargetOriginsVerified': manager['targetOriginsVerified'],
                           'managerReport': str(reports / 'manager.json'),
                           'downloaderCases': downloader['caseCount'],
                           'downloaderAssertions': downloader['assertionCount'],
                           'downloaderDifferentialMatch': downloader['differentialMatch'],
                           'downloaderTargetOriginsVerified': downloader['targetOriginsVerified'],
                           'downloaderReport': str(reports / 'downloader.json'),
                           'modelsCases': models['caseCount'],
                           'modelsAssertions': models['assertionCount'],
                           'modelsDifferentialMatch': models['differentialMatch'],
                           'modelsTargetOriginsVerified': models['targetOriginsVerified'],
                           'modelsReport': str(reports / 'models.json'),
                           'screenCases': screen['caseCount'],
                           'screenAssertions': screen['assertionCount'],
                           'screenDifferentialMatch': screen['differentialMatch'],
                           'screenTargetOriginsVerified': screen['targetOriginsVerified'],
                           'screenReport': str(reports / 'screen.json'),
                           'deviceTestsExecuted': False},
        'rebuiltDexSha256': _sha(rebuilt_dex),
        'rebuiltDexBytes': len(rebuilt_dex),
        'compiledClasses': rebuilt_classes,
        'compiledClassesScope': 'Thirty-two host2 Java classes plus the existing compatibility cache Smali; Screen classes are listed separately.',
        'screenSmaliClasses': {group: [owner[1:-1] for owner in row['classes']]
                               for group, row in screen_staging.items()},
        'screenSmaliSources': {path: row for partition in screen_staging.values()
                               for path, row in partition['sources'].items()},
        'screenSourceMethodCount': sum(row['methods'] for partition in screen_staging.values()
                                       for row in partition['sources'].values()),
        'screenSourceFieldCount': sum(row['fields'] for partition in screen_staging.values()
                                      for row in partition['sources'].values()),
        'screenDeclarations': screen_declarations,
        'screenCurrentSourceBytesStaged': all(row['currentSourceBytesStaged'] for row in screen_staging.values()),
        'compiledManagerClasses': sorted(owner[1:-1] for owner in MANAGER_OWNERS),
        'managerAllDeclarationsUnchanged': True,
        'managerMetadataRestored': {owner: value for owner, value in
                                    json.loads((work / 'manager-metadata.json').read_text(encoding='utf-8')).items()
                                    if owner in MANAGER_OWNERS},
        'compiledDownloaderClasses': sorted(owner[1:-1] for owner in DOWNLOADER_OWNERS),
        'downloaderAllDeclarationsUnchanged': True,
        'downloaderResultAliasAbsent': True,
        'downloaderMetadataRestored': {owner: value for owner, value in
                                       json.loads((work / 'manager-metadata.json').read_text(encoding='utf-8')).items()
                                       if owner in DOWNLOADER_OWNERS},
        'compiledModelClasses': sorted(owner[1:-1] for owner in MODELS_OWNERS),
        'modelsAllDeclarationsUnchanged': True,
        'modelsMetadataRestored': {owner: value for owner, value in
                                   json.loads((work / 'manager-metadata.json').read_text(encoding='utf-8')).items()
                                   if owner in MODELS_OWNERS},
        'host2MethodReferenceCount': struct.unpack_from('<I', rebuilt_dex, 88)[0],
        'referenceHost2MethodReferenceCount': struct.unpack_from('<I', reference_blobs['classes2.dex'], 88)[0],
        'introducedHost2MethodReferences': sorted(row for row in
            after['references'] - reference_facts['references'] if row.startswith('M|')),
        'compiledPrimaryClasses': primary_classes,
        'rebuiltPrimaryDexSha256': _sha(rebuilt_primary),
        'rebuiltPrimaryDexBytes': len(rebuilt_primary),
        'primaryMethodReferenceCount': struct.unpack_from('<I', rebuilt_primary, 88)[0],
        'referencePrimaryMethodReferenceCount': struct.unpack_from('<I', base_blobs['classes.dex'], 88)[0],
        'introducedPrimaryMethodReferences': sorted(row for row in
            rebuilt_primary_facts['references'] - primary_facts['references'] if row.startswith('M|')),
        'primaryGeneratedMarkersRestored': primary_flags,
        'installerGeneratedMarkersRestored': {owner: count for owner, count in primary_flags.items()
                                              if owner in INSTALLER_OWNERS},
        'runtimeGeneratedMarkersRestored': {owner: count for owner, count in primary_flags.items()
                                            if owner in RUNTIME_OWNERS},
        'runtimeAllDeclarationsUnchanged': True,
        'bootstrapAllDeclarationsUnchanged': True,
        'bootstrapGeneratedMarkersRestored': {owner: count for owner, count in primary_flags.items()
                                              if owner in BOOTSTRAP_OWNERS},
        'bootstrapMethodAliasesRestored': BOOTSTRAP_METHOD_NAMES,
        'bootstrapTypeAliasesRestored': {BOOTSTRAP_IA_ALIAS: BOOTSTRAP_IA_OWNER},
        'bootstrapTypeReferences': bootstrap_types,
        'bootstrapInnerClassMetadataRestored': True,
        'installerAllDeclarationsUnchanged': True,
        'otherPrimarySmaliUnchanged': True,
        'pluginSystem': contract_record,
        'scope': 'Compiled the four existing host2 Java modules and cache Smali, plus the complete PluginManagerState, PluginManagerViewModel, PluginManagerViewModelKt and twelve coroutine/continuation classes, followed by PluginDownloader, PluginDownloadProgress and four downloader coroutine/callback classes. PluginGroup and PluginSpec provide the complete two-class data-model boundary with original references and mutable List semantics. Exactly thirty-two Java classes and one cache Smali replace host2 implementations; manager/downloader/model field/method declarations, generated markers and original annotations are preserved after exact checks, the complete download method identity is restored, and only the verified implicit title-helper constructor is removed. PluginPackageInstaller and its two models, MobileUiPlugins, MobileExtensions, and CapabilityBootstrap with CountingStream, Entry, PackWriter and Staged replace ten primary DEX classes; prior Bootstrap aliases and metadata gates remain in effect. The complete five-class PluginManagerScreen module is assembled from current editable raw Smali in its original one-primary/four-secondary DEX partitions, preserving all 28 fields, 173 methods and attached annotations; this is not original Kotlin or a recovered Compose Gradle project. Compile-only stubs are excluded. Original external R8 caller classes and IA, remaining host code, core, native libraries and resources are carried unchanged; this is a partial host source rebuild.',
        'apkSignaturesVerified': [2, 3],
        'signerSha256': signer_sha,
        'changedArchiveMembers': sorted(allowed),
        'otherSmaliUnchanged': True,
        'compatibilityAllDeclarationsUnchanged': True,
        'openPluginAllDeclarationsUnchanged': True,
        'publicAbiUnchanged': True,
        'corePayloadUnchanged': True,
        'pluginSystemUnchanged': True,
        'entryReport': entry,
    }
    report_path = out / 'reports/host-build.json'
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    (report_path.parent / 'host-apk-signature.txt').write_text(signature_output, encoding='utf-8')
    return {
        'artifacts': [{'path': str(output_apk), 'sha256': report['apkSha256'],
                       'bytes': report['bytes'], 'version': final_meta['versionName'],
                       'package': final_meta['applicationId'], 'hotfix': 'Hotfix2'}],
        'checks': {'apkSignaturesVerified': [2, 3], 'sourceRebuilt': True,
                   'bootstrapTemporaryTypeAliasAbsent': bootstrap_types['temporaryAliasAbsent'],
                   'bootstrapOriginalMarkerDefinedInPrimary': bootstrap_types['originalMarkerDefinedInPrimary'],
                   'screenCases': screen['caseCount'],
                    'screenAssertions': screen['assertionCount'],
                    'screenDifferentialMatch': screen['differentialMatch'],
                    'screenTargetOriginsVerified': screen['targetOriginsVerified'],
                    'screenAllDeclarationsUnchanged': screen_declarations['allDeclarationsUnchanged'],
                    'screenCurrentSourceBytesStaged': True,
                    'modelsCases': models['caseCount'],
                   'modelsAssertions': models['assertionCount'],
                   'modelsDifferentialMatch': models['differentialMatch'],
                   'modelsTargetOriginsVerified': models['targetOriginsVerified'],
                   'modelsAllDeclarationsUnchanged': True,
                   'managerCases': manager['caseCount'],
                   'managerAssertions': manager['assertionCount'],
                   'managerDifferentialMatch': manager['differentialMatch'],
                   'managerTargetOriginsVerified': manager['targetOriginsVerified'],
                   'managerAllDeclarationsUnchanged': True,
                   'downloaderCases': downloader['caseCount'],
                   'downloaderAssertions': downloader['assertionCount'],
                   'downloaderDifferentialMatch': downloader['differentialMatch'],
                   'downloaderTargetOriginsVerified': downloader['targetOriginsVerified'],
                   'downloaderAllDeclarationsUnchanged': True,
                   'bootstrapCases': bootstrap['caseCount'],
                   'bootstrapAssertions': bootstrap['assertionCount'],
                   'bootstrapDifferentialMatch': bootstrap['differentialMatch'],
                   'bootstrapTargetOriginsVerified': bootstrap['targetOriginsVerified'],
                   'bootstrapAllDeclarationsUnchanged': True,
                   'runtimeCases': runtime['caseCount'],
                   'runtimeAssertions': runtime['assertionCount'],
                   'runtimeDifferentialMatch': runtime['differentialMatch'],
                   'runtimeTargetOriginsVerified': runtime['targetOriginsVerified'],
                   'runtimeAllDeclarationsUnchanged': True,
                   'installerCases': installer['caseCount'],
                   'installerAssertions': installer['assertionCount'],
                   'installerDifferentialMatch': installer['differentialMatch'],
                   'installerTargetOriginsVerified': installer['targetOriginsVerified'],
                   'installerAllDeclarationsUnchanged': True,
                   'otherPrimarySmaliUnchanged': True,
                   'registryAssertions': 46, 'contextAssertions': sum(context_counts),
                   'compatibilityCases': compatibility['caseCount'],
                   'compatibilityAssertions': compatibility['assertionCount'],
                   'compatibilityDifferentialMatch': compatibility['differentialMatch'],
                   'pluginSystemCases': plugin_system['caseCount'],
                   'pluginSystemAssertions': plugin_system['assertionCount'],
                   'pluginSystemDifferentialMatch': plugin_system['differentialMatch'],
                   'compatibilityAllDeclarationsUnchanged': True,
                   'openPluginAllDeclarationsUnchanged': True,
                   'otherSmaliUnchanged': True, 'publicAbiUnchanged': True,
                   'exportedDeclarationsMatchIssuedReference': True,
                   'inheritedMissingPrivateExportCount': len(export_check['inheritedMissingPrivateExports']),
                   'corePayloadUnchanged': True,
                   'pluginSystemUnchanged': True},
        'compatibility': contract_record,
        'report': str(report_path),
        'scope': report['scope'],
    }
