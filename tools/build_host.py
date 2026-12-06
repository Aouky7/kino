#!/usr/bin/env python3
"""Rebuild the Hotfix2 host bridge from the current OpenPlayers Java source."""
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


def _non_bridge_symbols(symbols: set[str]) -> set[str]:
    return {symbol for symbol in symbols if not _bridge_owner(_owner(symbol))}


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


def _compile_open_players(ctx, primary_dex: bytes, base_dex: bytes, work: Path,
                          android_jar: Path) -> tuple[bytes, list[str]]:
    root = Path(ctx.root)
    project = root / 'mpv-channel'
    plugin = project / 'open-plugins'
    source = plugin / 'player-src/com/koreplay/plugins/open/OpenPlayers.java'
    _require(source.is_file(), 'Current OpenPlayers Java source not found: ' + str(source))
    source_bytes = source.read_bytes()
    text = source_bytes.decode('utf-8')
    _require(_sha(source_bytes) == SOURCE_SHA, 'OpenPlayers source differs from the pinned Hotfix2 source snapshot')
    _require(_has_context_guard(text),
             'Current OpenPlayers source lacks the Hotfix2 null-Context early return')

    stub_root, stub_classes = work / 'java/stubs', work / 'java/stub-classes'
    stub_classes.mkdir(parents=True, exist_ok=True)
    stub_sources = _write_stubs(stub_root)
    _run(ctx, [_tool(ctx, 'javac'), '-source', '8', '-target', '8', '-encoding', 'UTF-8',
               '-classpath', str(android_jar), '-d', str(stub_classes), *stub_sources], 'host-javac-api-stubs')
    stub_jar = work / 'java/host-api-stubs.jar'
    with zipfile.ZipFile(stub_jar, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(stub_classes.rglob('*.class')):
            archive.write(path, path.relative_to(stub_classes).as_posix())

    classes = work / 'java/classes'
    classes.mkdir(parents=True, exist_ok=True)
    classpath = os.pathsep.join((str(stub_classes), str(android_jar)))
    _run(ctx, [_tool(ctx, 'javac'), '-source', '8', '-target', '8', '-encoding', 'UTF-8',
               '-classpath', classpath, '-d', str(classes), str(source)], 'host-javac-openplayers')
    class_files = sorted(classes.rglob('*.class'))
    names = [path.relative_to(classes).as_posix() for path in class_files]
    _require(any(name == 'com/koreplay/plugins/open/OpenPlayers.class' for name in names),
             'javac did not produce OpenPlayers.class')
    _require(all(name.startswith('com/koreplay/plugins/open/OpenPlayers') for name in names),
             'OpenPlayers compilation unexpectedly emitted unrelated classes')

    bridge_jar = work / 'java/openplayers.jar'
    with zipfile.ZipFile(bridge_jar, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
        for path in class_files:
            archive.write(path, path.relative_to(classes).as_posix())
    bridge_dir = work / 'dex/bridge'
    bridge_dir.mkdir(parents=True, exist_ok=True)
    _run(ctx, [_tool(ctx, 'd8'), '--min-api', '26', '--lib', str(android_jar),
               '--classpath', str(stub_jar), '--output', str(bridge_dir), str(bridge_jar)],
         'host-d8-openplayers')
    bridge_dex = bridge_dir / 'classes.dex'
    _require(bridge_dex.is_file(), 'D8 did not produce the OpenPlayers bridge DEX')

    primary_path = work / 'input/host/classes.dex'
    base_dex_path = work / 'input/host2/classes2.dex'
    primary_path.parent.mkdir(parents=True, exist_ok=True)
    base_dex_path.parent.mkdir(parents=True, exist_ok=True)
    primary_path.write_bytes(primary_dex)
    base_dex_path.write_bytes(base_dex)
    base_smali = work / 'smali/host2'
    bridge_smali = work / 'smali/openplayers'
    _run(ctx, [_tool(ctx, 'baksmali'), 'disassemble', str(base_dex_path), '-o', str(base_smali), '-j', '2'],
         'host-baksmali-base-host2')
    _run(ctx, [_tool(ctx, 'baksmali'), 'disassemble', str(bridge_dex), '-o', str(bridge_smali), '-j', '2'],
         'host-baksmali-openplayers')

    bridge_files = sorted(path for path in bridge_smali.rglob('*.smali')
                          if path.name.startswith('OpenPlayers'))
    _require(bridge_files and all(path.parent == bridge_smali / 'com/koreplay/plugins/open'
                                  for path in bridge_files),
             'D8 bridge DEX contains an unexpected class set')
    original_bridge = [path for path in base_smali.rglob('*.smali')
                       if path.parent == base_smali / 'com/koreplay/plugins/open'
                       and path.name.startswith('OpenPlayers')]
    _require(original_bridge, 'Hotfix1 host2 DEX has no OpenPlayers classes to replace')
    def relative_owner(path):
        return 'L' + path.relative_to(base_smali).with_suffix('').as_posix() + ';'
    keep_hashes = {path.relative_to(base_smali).as_posix(): _sha(path.read_bytes())
                   for path in base_smali.rglob('*.smali') if not _bridge_owner(relative_owner(path))}
    for path in original_bridge:
        path.unlink()
    destination = base_smali / 'com/koreplay/plugins/open'
    destination.mkdir(parents=True, exist_ok=True)
    emitted = []
    for path in bridge_files:
        target = destination / path.name
        shutil.copyfile(path, target)
        emitted.append(path.relative_to(bridge_smali).with_suffix('').as_posix())
    after_hashes = {path.relative_to(base_smali).as_posix(): _sha(path.read_bytes())
                    for path in base_smali.rglob('*.smali') if not _bridge_owner(relative_owner(path))}
    _require(keep_hashes == after_hashes, 'Rebuild changed smali outside OpenPlayers classes')

    output = work / 'build/host2/classes.dex'
    output.parent.mkdir(parents=True, exist_ok=True)
    _run(ctx, [_tool(ctx, 'smali'), 'assemble', str(base_smali), '-o', str(output), '-j', '2'],
         'host-smali-assemble-host2')
    _require(output.is_file(), 'smali did not produce rebuilt host2 DEX')
    return output.read_bytes(), emitted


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


def build(ctx) -> dict:
    """Build a Hotfix2 host APK from Hotfix1 plus the current OpenPlayers source."""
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
    allowed = {'classes2.dex', pack.MANIFEST, pack.SIGNATURE}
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
    rebuilt_dex, rebuilt_classes = _compile_open_players(
        ctx, base_blobs['classes.dex'], base_blobs['classes2.dex'], work, android_jar)
    before = pack.dex_facts(base_blobs['classes2.dex'], 'hotfix1-host2')
    after = pack.dex_facts(rebuilt_dex, 'source-rebuilt-host2')
    _require(_non_bridge_symbols(before['symbols']) == _non_bridge_symbols(after['symbols']),
             'Source rebuild changed declarations outside OpenPlayers classes')
    from package_subtitles import public_abi
    _require(public_abi(before['symbols']) == public_abi(after['symbols']),
             'Source rebuild changed the host2 public ABI')
    primary_facts = pack.dex_facts(base_blobs['classes.dex'], 'hotfix1-host-primary')
    core_facts = pack.dex_facts(base_core['classes.dex'], 'hotfix1-core')
    from package_channel import unpacked_symbols
    exported_symbols = unpacked_symbols(base_meta['pluginSystem']['exports'])
    reference_facts = pack.dex_facts(reference_blobs['classes2.dex'], 'issued-hotfix2-host2')
    common_symbols = primary_facts['symbols'] | core_facts['symbols']
    export_check = _verify_export_declarations(
        exported_symbols, common_symbols | reference_facts['symbols'], common_symbols | after['symbols'])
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
    for offset in (64, 80, 88, 96):
        _require(struct.unpack_from('<I', rebuilt_dex, offset)[0] <= 65536,
                 'Source-rebuilt host2 DEX exceeds a 16-bit identifier limit')

    key, cert, _ = pkcs12.load_key_and_certificates(
        keystore_path.read_bytes(), password_path.read_bytes().strip())
    _require(key is not None and cert is not None, 'Could not load the archived APK signing identity')
    _require(_sha(cert.public_bytes(Encoding.DER)) == signer_sha, 'Archived signing identity changed')
    blobs = {name: data for name, data in base_blobs.items() if not pack.APK_SIGNATURE.match(name)}
    blobs['classes2.dex'] = rebuilt_dex
    host_meta = copy.deepcopy(base_meta)
    host_meta['ownBuild']['hotfix'] = reference_meta['ownBuild']['hotfix']
    rows = [row for row in host_meta['files'] if row['path'] == 'classes2.dex']
    _require(len(rows) == 1, 'Hotfix1 protection manifest lacks one classes2.dex row')
    rows[0].update(size=len(rebuilt_dex), sha256=_sha(rebuilt_dex))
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
        'jvmRegressions': {'registryAssertions': 46, 'contextAssertions': sum(context_counts),
                           'contextScenarios': len(context_counts), 'deviceTestsExecuted': False},
        'rebuiltDexSha256': _sha(rebuilt_dex),
        'rebuiltDexBytes': len(rebuilt_dex),
        'compiledClasses': rebuilt_classes,
        'pluginSystem': contract_record,
        'scope': 'Recompiled the current OpenPlayers Java bridge with javac/D8 and reassembled it into Hotfix1 host2. Other host code is carried from Hotfix1; this is not a full host source rebuild.',
        'apkSignaturesVerified': [2, 3],
        'signerSha256': signer_sha,
        'changedArchiveMembers': sorted(allowed),
        'otherSmaliUnchanged': True,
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
                   'registryAssertions': 46, 'contextAssertions': sum(context_counts),
                   'otherSmaliUnchanged': True, 'publicAbiUnchanged': True,
                   'exportedDeclarationsMatchIssuedReference': True,
                   'inheritedMissingPrivateExportCount': len(export_check['inheritedMissingPrivateExports']),
                   'corePayloadUnchanged': True,
                   'pluginSystemUnchanged': True},
        'compatibility': contract_record,
        'report': str(report_path),
        'scope': report['scope'],
    }
