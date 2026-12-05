#!/usr/bin/env python3
"""Build and verify a detached host APK and independently installable plugins."""
import argparse
import copy
from datetime import datetime, timezone
import fcntl
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
sys.path.insert(0, str(PROJECT))
from subtitle_candidate import (ARCHIVE, APK_SIGNATURE, MANIFEST, PACKAGE, SIGNATURE,
                                authenticated, decrypt_payload, inspect_apk, protected,
                                require, sha, verify_members, zip_members as read_zip)
from package_channel import member_table, packed_symbols, raw_json, unpacked_symbols, zip_members
from package_subtitles import (bump_version, dex_facts,
                               preserved_declarations as strict_preserved_declarations, seal,
                               signature_check, update_imports, verify_contracts)
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives.serialization import Encoding, pkcs12

BASE = PROJECT / 'out/audio-candidate/Kore-Own-MPV-Audio-arm64-20261205-084805-365324.apk'
BASE_SHA = '3da37746040b8f96224b737cd4867affde06c36a7655b48f2ffd5919c205cec8'
WORK = Path('/tmp/rev-kore-open-plugins')
OUT = PROJECT / 'out/open-plugins'
HOST_DELIVERY = Path('/sdcard/Download/DSH-Go/kore')
PLUGIN_DELIVERY = Path('/sdcard/Download/DSH-Go/kore插件')
BUNDLED = 'assets/kore-own/plugins/'
LEGACY = 'assets/koreplay/plugins/'
INFO = {
    'ui': ('ui', '界面插件', '首页、设置与播放界面', 10),
    'java': ('runtime', 'Java', '运行 Jar 爬虫与 Java 扩展', 10),
    'python': ('runtime', 'Python', '运行 Python 脚本', 20),
    'node': ('runtime', 'Node.js', '运行 Node.js 扩展与服务', 30),
    'quickjs': ('runtime', 'QuickJS', '运行 JavaScript 爬虫', 40),
    'media3': ('player', 'Exo / Media3', 'Exo / Media3 播放引擎', 10),
    'ijk': ('player', 'IJK', 'IJK 播放引擎', 20),
    'mpv': ('player', 'MPV', 'MPV 播放引擎，支持已接入的音轨与字幕功能', 30),
    'nodeprojects': ('extension', 'Node.js 项目管理器', '导入 Node.js 项目、安装依赖和管理服务', 10),
    'zhuiju': ('extension', '追剧', '追剧推荐、周历、追更与剧评', 20),
}
FACTORIES = {
    'media3': (2, 'com.github.tvbox.osc.player.ExoMediaPlayerFactory'),
    'mpv': (3, 'com.koreplay.player.mpv.MpvPlayerFactory'),
}


CATALOG_FIELDS = {'F|Lcom/github/tvbox/osc/mobile/plugins/manager/PluginManagerScreenKt;->'
                  + name + ':Ljava/util/List;' for name in ('allPlugins', 'pluginGroups')}


def preserved_declarations(label, before, after):
    allowed = set()
    if label == 'host2':
        for field in CATALOG_FIELDS:
            old, new = field + '|26', field + '|10'
            if old in before and old not in after:
                require(new in after, 'Dynamic catalog field changed unexpectedly: ' + field)
                allowed.add(old)
    return strict_preserved_declarations(label, before - allowed, after)


def separate_blobs(blobs):
    return {n: d for n, d in blobs.items() if not APK_SIGNATURE.match(n)
            and not n.startswith((BUNDLED, LEGACY)) and not n.endswith('.koreplugin')}


def verify_no_seed(data):
    from loguru import logger
    logger.remove()
    from androguard.core.dex import DEX
    dex = DEX(data)
    classes = [c for c in dex.get_classes()
               if c.get_name() == 'Lcom/github/tvbox/osc/mobile/security/NativeIdentity;']
    require(len(classes) == 1, 'Identity class missing or duplicated')
    seeds = [m for m in classes[0].get_methods() if m.get_name() == 'seedBundled']
    require(len(seeds) == 1 and seeds[0].get_code().get_bc().get_raw() == b'\x0e\x00',
            'Startup seeding implementation remains active')
    for method in classes[0].get_methods():
        if not method.get_code():
            continue
        require(not any('seedBundled' in instruction.get_output()
                        for instruction in method.get_instructions()
                        if instruction.get_name().startswith('invoke-')),
                'Identity still calls seedBundled')


def verify_host(raw, root, signer_sha):
    blobs = read_zip(raw)
    require(not any(n.endswith('.koreplugin') or n.startswith((BUNDLED, LEGACY)) for n in blobs),
            'Host still contains bundled plugins')
    verify_no_seed(blobs['classes2.dex'])
    host = authenticated(blobs[MANIFEST], blobs[SIGNATURE], signer_sha)
    verify_members({n: d for n, d in blobs.items() if protected(n)}, host['files'])
    require(host['plugins'] == [] and host['ownBuild'].get('pluginSeed') is None,
            'Bundled plugin catalog or seeding declaration remains')
    core = host['corePayload']
    _, members = decrypt_payload(root, 'core', blobs[core['path']], core, 'core-payload', core['files'])
    return blobs, host, members


def verify_plugin(raw, root, signer_sha):
    container = read_zip(raw)
    require(set(container) == {'plugin.json', 'plugin.sig', 'payload.kpg'}, 'Plugin container members changed')
    meta = authenticated(container['plugin.json'], container['plugin.sig'], signer_sha)
    require(meta['abis'] == ['arm64-v8a'] and meta['compatibility']['keyId'] == sha(root), 'Plugin identity mismatch')
    plain, members = decrypt_payload(root, meta['pluginId'], container['payload.kpg'], meta['payload'],
                                     'arm64-v8a', meta['files'], meta['guardSha256'])
    require(meta['contentSha256'] == sha(plain), 'Plugin content identity mismatch')
    return meta, members


def decorate(meta):
    label = meta['pluginId']
    require(label in INFO, 'Unexpected baseline plugin: ' + label)
    category, title, description, order = INFO[label]
    meta.update(category=category, title=title, description=description, displayOrder=order)
    meta['pluginVersion'] = bump_version(meta['pluginVersion'])
    if label in FACTORIES:
        engine, factory = FACTORIES[label]
        meta['player'] = {'engineId': engine, 'factoryClass': factory}
    # Existing IJK factory lives in the authenticated core; legacy dispatch retains it.
    if label == 'ijk':
        meta['player'] = {'engineId': 1, 'factoryClass': 'com.github.tvbox.osc.util.PlayerHelper$3'}
    meta.setdefault('requires', [])
    if label == 'zhuiju' and 'ui' not in meta['requires']:
        meta['requires'].append('ui')
    return meta


def validate_metadata(meta):
    require(meta.get('category') in ('ui', 'runtime', 'player', 'extension'), 'Unknown plugin category')
    require(isinstance(meta.get('displayOrder'), int) and not isinstance(meta['displayOrder'], bool), 'Invalid displayOrder')
    require(isinstance(meta.get('title'), str) and 0 < len(meta['title']) <= 40, 'Invalid plugin title')
    require(isinstance(meta.get('description'), str) and len(meta['description']) <= 200, 'Invalid description')
    require(isinstance(meta.get('requires', []), list), 'Invalid dependencies')
    if meta['category'] == 'player':
        player = meta.get('player', {})
        engine = player.get('engineId')
        require(isinstance(engine, int) and not isinstance(engine, bool), 'Invalid player engine number')
        require(engine >= 100 or (meta['pluginId'], engine) in [('ijk', 1), ('media3', 2), ('mpv', 3)],
                'Reserved engine number')
        require(isinstance(player.get('factoryClass'), str) and player['factoryClass'], 'Missing player factory')


def prepare_contracts(baseline, dex):
    before, facts, added = {}, {}, {}
    original = {'host': baseline['blobs']['classes.dex'], 'host2': baseline['blobs']['classes2.dex'],
                'core': baseline['members']['core']['classes.dex'], 'ui': baseline['members']['ui']['classes.dex']}
    for label, data in dex.items():
        before[label] = dex_facts(original[label], 'baseline/' + label)
        facts[label] = dex_facts(data, 'candidate/' + label)
        added[label] = preserved_declarations(label, before[label]['symbols'], facts[label]['symbols'])
        facts[label]['newReferences'] = facts[label]['references'] - before[label]['references']
    host = copy.deepcopy(baseline['host'])
    plugins = copy.deepcopy(baseline['plugins'])
    removed = before['host2']['symbols'] - facts['host2']['symbols']
    host_exports = ((unpacked_symbols(host['pluginSystem']['exports']) - removed)
                    | added['host'] | added['host2'] | added['core'])
    host['pluginSystem']['exports'] = packed_symbols(host_exports)
    host['pluginSystem']['categoryApis'] = dict.fromkeys(('ui', 'runtime', 'player', 'extension'), 1)
    host['pluginSystem']['openPlugins'] = 1
    plugins['ui']['compatibility']['exports'] = packed_symbols(
        unpacked_symbols(plugins['ui']['compatibility']['exports']) | added['ui'])
    host_refs = facts['host']['newReferences'] | facts['host2']['newReferences'] | facts['core']['newReferences']
    ui_exports = unpacked_symbols(plugins['ui']['compatibility']['exports'])
    update_imports(host['pluginSystem'], 'ui', ui_exports, host_refs)
    update_imports(plugins['ui']['compatibility'], 'host', host_exports, facts['ui']['newReferences'])
    # Preserve all existing provider contracts; absence is governed by requires at runtime.
    verify_contracts(host, plugins)
    return host, plugins, facts, added


def build(args):
    root = (ARCHIVE / 'payload-root.key').read_bytes()
    signer = json.loads((ARCHIVE / 'signer-public.json').read_text())
    signer_sha = signer['certificate_sha256']
    baseline = inspect_apk(args.base, root, signer_sha, BASE_SHA)
    signature_check(args.base, signer_sha)
    dex = {name: (args.work / 'build' / name / 'classes.dex').read_bytes()
           for name in ('host', 'host2', 'core', 'ui')}
    host, plugins, facts, added = prepare_contracts(baseline, dex)
    for meta in plugins.values():
        decorate(meta)
        validate_metadata(meta)
    require(set(plugins) == set(INFO), 'Baseline plugin collection changed')
    verify_no_seed(dex['host2'])
    report = {'baseline': str(args.base), 'baselineSha256': BASE_SHA, 'package': PACKAGE,
              'signerSha256': signer_sha, 'feature': 'open-detached-plugins-v1',
              'deviceTestsExecuted': False, 'bundledPlugins': 0, 'startupSeeding': False,
              'categories': ['ui', 'runtime', 'player', 'extension'],
              'versions': {n: m['pluginVersion'] for n, m in plugins.items()},
              'dex': {n: {'sha256': sha(d), 'bytes': len(d), 'strings': facts[n]['strings']} for n, d in dex.items()}}
    if args.check_only:
        report['checkOnly'] = True
        return report
    key, cert, _ = pkcs12.load_key_and_certificates((ARCHIVE / 'kore-own.keystore').read_bytes(),
                                                  (ARCHIVE / 'keystore-password.txt').read_bytes().strip())
    require(sha(cert.public_bytes(Encoding.DER)) == signer_sha, 'Archive signing identity mismatch')
    def sign(raw):
        signature = key.sign(raw, padding.PKCS1v15(), hashes.SHA256())
        cert.public_key().verify(signature, raw, padding.PKCS1v15(), hashes.SHA256())
        return signature
    blobs = separate_blobs(baseline['blobs'])
    blobs['classes.dex'], blobs['classes2.dex'] = dex['host'], dex['host2']
    core_members = dict(baseline['members']['core'], **{'classes.dex': dex['core']})
    cipher, payload = seal(root, zip_members(core_members), 'core', 'core-payload')
    host['corePayload'].update(payload, files=member_table(core_members))
    blobs[host['corePayload']['path']] = cipher
    artifacts, plugin_reports = {}, {}
    for label, meta in plugins.items():
        source = baseline['blobs'][BUNDLED + label + '-arm64-v8a.koreplugin']
        container = read_zip(source)
        if label == 'ui':
            members = dict(baseline['members']['ui'], **{'classes.dex': dex['ui']})
            plain = zip_members(members)
            cipher, payload = seal(root, plain, label, 'arm64-v8a', meta['guardSha256'])
            meta['payload'].update(payload)
            meta['contentSha256'], meta['files'] = sha(plain), member_table(members)
            container['payload.kpg'] = cipher
        raw = raw_json(meta)
        container['plugin.json'], container['plugin.sig'] = raw, sign(raw)
        artifact = zip_members(container)
        checked, members = verify_plugin(artifact, root, signer_sha)
        original_meta, original_members = verify_plugin(source, root, signer_sha)
        changed = {n for n in members if members[n] != original_members.get(n)}
        require(set(members) == set(original_members) and changed <= ({'classes.dex'} if label == 'ui' else set()),
                'Unexpected payload change: ' + label)
        if label == 'ui':
            require(members['classes.dex'] == dex['ui'], 'Detached UI DEX changed')
        name = label + '-arm64-v8a-own-' + checked['pluginVersion'] + '.koreplugin'
        artifacts[name] = artifact
        plugin_reports[label] = {'file': name, 'sha256': sha(artifact), 'bytes': len(artifact),
                                 'category': checked['category'], 'version': checked['pluginVersion'],
                                 'payloadUnchanged': not changed, 'nativeMembersUnchanged': True,
                                 'requires': checked.get('requires', [])}
    host['plugins'] = []
    host['ownBuild'].pop('pluginSeed', None)
    host['ownBuild'].update(stage=3, feature='open-detached-plugins-v1', bundledPlugins=False)
    original_rows = {r['path']: r for r in host['files']}
    host['files'] = [{**original_rows.get(r['path'], {'capability': 'host'}), **r}
                     for r in member_table({n: d for n, d in blobs.items() if protected(n)})]
    raw = raw_json(host)
    blobs[MANIFEST], blobs[SIGNATURE] = raw, sign(raw)
    unchanged = set(blobs) - {'classes.dex', 'classes2.dex', MANIFEST, SIGNATURE, host['corePayload']['path']}
    require(all(blobs[n] == baseline['blobs'][n] for n in unchanged), 'Unrelated host member changed')
    stamp = datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f')
    stem = 'Kore-Own-Open-arm64-' + stamp
    packaging = args.work / 'packaging'
    packaging.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='stage-', dir=packaging) as stage:
        stage = Path(stage)
        unsigned, aligned, signed = (stage / n for n in ('unsigned.apk', 'aligned.apk', stem + '.apk'))
        with zipfile.ZipFile(args.base) as source, zipfile.ZipFile(unsigned, 'w') as target:
            for info in source.infolist():
                if info.filename in blobs:
                    target.writestr(copy.copy(info), blobs[info.filename])
        subprocess.run(['zipalign', '-f', '-p', '4', str(unsigned), str(aligned)], check=True)
        subprocess.run(['apksigner', 'sign', '--ks', str(ARCHIVE / 'kore-own.keystore'), '--ks-type', 'PKCS12',
                        '--ks-pass', 'file:' + str(ARCHIVE / 'keystore-password.txt'), '--ks-key-alias', signer['alias'],
                        '--v1-signing-enabled', 'true', '--v2-signing-enabled', 'true', '--v3-signing-enabled', 'true',
                        '--v4-signing-enabled', 'false', '--out', str(signed), str(aligned)], check=True)
        signature = signature_check(signed, signer_sha)
        subprocess.run(['zipalign', '-c', '-p', '4', str(signed)], check=True, capture_output=True)
        actual, actual_host, actual_core = verify_host(signed.read_bytes(), root, signer_sha)
        require({n: d for n, d in actual.items() if not APK_SIGNATURE.match(n)} == blobs, 'Signed host differs')
        require(actual_core == core_members, 'Core payload differs')
        verify_contracts(actual_host, plugins)
        report.update(apk=stem + '.apk', apkSha256=sha(signed.read_bytes()), bytes=signed.stat().st_size,
                      plugins=plugin_reports, apkSignaturesVerified=[2, 3],
                      coreMemberCount=len(core_members), hostProtectedMembers=len(actual_host['files']),
                      nativeLibrariesPreserved=True, originalPluginPayloadsPreservedExceptUiDex=True)
        record = json.dumps(report, ensure_ascii=False, indent=2).encode() + b'\n'
        for destination in (args.out / 'plugins', args.plugin_delivery):
            for name, data in artifacts.items():
                existing = destination / name
                require(not existing.exists() or existing.read_bytes() == data,
                        'Plugin destination already has different bytes; bump its release version: ' + str(existing))
        for destination in (args.out / 'host', args.host_delivery):
            destination.mkdir(parents=True, exist_ok=True)
            for name, data in {signed.name: signed.read_bytes(), stem + '.build-record.json': record,
                               stem + '.apk-signature.txt': signature.encode()}.items():
                with (destination / name).open('xb') as out:
                    out.write(data)
                require(sha((destination / name).read_bytes()) == sha(data), 'Host delivery changed')
        for destination in (args.out / 'plugins', args.plugin_delivery):
            destination.mkdir(parents=True, exist_ok=True)
            for name, data in artifacts.items():
                path = destination / name
                if path.exists():
                    require(path.read_bytes() == data, 'Refusing to overwrite different plugin: ' + str(path))
                else:
                    path.write_bytes(data)
                require(sha(path.read_bytes()) == sha(data), 'Plugin delivery changed')
            manifest = destination / (stem + '.plugins.json')
            manifest.write_bytes(json.dumps(plugin_reports, ensure_ascii=False, indent=2).encode() + b'\n')
        cache = packaging / 'build'
        cache.mkdir(exist_ok=True)
        shutil.copy2(signed, cache / signed.name)
    subprocess.run(['keep-latest', 'build', '*.apk', '2'], cwd=packaging, check=True)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check-only', action='store_true')
    parser.add_argument('--base', type=Path, default=BASE)
    parser.add_argument('--work', type=Path, default=WORK)
    parser.add_argument('--out', type=Path, default=OUT)
    parser.add_argument('--host-delivery', type=Path, default=HOST_DELIVERY)
    parser.add_argument('--plugin-delivery', type=Path, default=PLUGIN_DELIVERY)
    args = parser.parse_args()
    packaging = args.work / 'packaging'
    packaging.mkdir(parents=True, exist_ok=True)
    with (packaging / '.lock').open('w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        report = build(args)
    (HERE / 'reports').mkdir(parents=True, exist_ok=True)
    (HERE / 'reports' / ('package-check.json' if args.check_only else 'package-build.json')).write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
