#!/usr/bin/env python3
"""Seal the reviewed build.13 DEX migration using the existing Own identity.

The normal caller is build_release13.build(ctx). The optional CLI packages the
frozen migration outputs only; it never installs a package or edits user data.
"""
from __future__ import annotations

import argparse
import base64
import copy
import gc
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile
import zipfile

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'out/upstream-build13-20261207'
sys.path[:0] = [str(ROOT), str(ROOT / 'tools'), str(ROOT / 'mpv-channel'),
                str(ROOT / 'mpv-channel/open-plugins')]
import build as driver
import package_split as pack
from binary_patch import patch_identity
from build13_static_gate import android_identity
from package_channel import member_table, packed_symbols, raw_json, unpacked_symbols, zip_members
from package_subtitles import dex_facts, seal, symbol_id, update_imports, verify_contracts
from prepare_build13 import official_payload

PACKAGE = 'com.koreplay.ownapp'
SIGNER_SHA = 'dc00781f56d0d448d54a156594604a5866a254cd06b0a31bcf7164c2c504579d'
VERSION_CODE = 10010
PINS = {
    'host_upstream': (BASE / 'Koreplay-mobile-universal-v1.0.10.apk', '7579635d411e4713425cf6743a51459ee45254d8994977c3963291dde1fa35a4'),
    'ui_upstream': (BASE / 'ui-arm64-v8a-v1.0.12.koreplugin', '79a8a82fcdc95c7f48995c40057405c67db74db0e4088794376bb370e117d868'),
    'media3_upstream': (BASE / 'media3/media3-arm64-v8a-v1.0.6.koreplugin', 'faa976fcbd2733acc01fc407b858491c9bbacafeba88707d2974bae269649190'),
    'host': (ROOT / 'mpv-channel/out/open-plugins/host/Kore-Own-Open-Hotfix2-arm64-20261205-120535-529249.apk', '9828a8c5a9bdbde42c76e844aeb1ac3cd9c5186ed65ecf192fe8cbc5136f89e5'),
    'ui': (ROOT / 'out/progress-controls/ui-arm64-v8a-own-1.0.26.koreplugin', '632f5983fcf5bb2e3abf41493b52257d97db9f01310037812447a9d9a7a32774'),
    'mpv': (ROOT / 'out/portrait-subtitles/mpv-arm64-v8a-own-1.0.9.koreplugin', '853eb5075f8d4cb4db211e2e4ef73110ad092eaf96d04f785f9fbbfd51f78401'),
    'media3_base': (ROOT / 'mpv-channel/out/open-plugins/plugins/media3-arm64-v8a-own-1.0.6.koreplugin', '2fa0506378207b8d27d27140b4c0dbe33e3190aede6e6be89de27caf4ad7d6ff'),
    'provider_ijk': (ROOT / 'mpv-channel/out/open-plugins/plugins/ijk-arm64-v8a-own-1.0.3.koreplugin', '12c73b8a07db4d67287d2a7be97bed8c17f2b0a10bb01baee4eec9fbe2b68f9e'),
    'provider_java': (ROOT / 'mpv-channel/out/open-plugins/plugins/java-arm64-v8a-own-1.0.2.koreplugin', '3f4c11a2b212238826d42147c7ffe7228944a79761b0e1a748d82d57940528d8'),
    'provider_node': (ROOT / 'mpv-channel/out/open-plugins/plugins/node-arm64-v8a-own-1.0.2.koreplugin', '3e8e9a59ccda4d7743fef208577d9435992c5962f78c8d76d5cdaaf716c637e7'),
    'provider_nodeprojects': (ROOT / 'mpv-channel/out/open-plugins/plugins/nodeprojects-arm64-v8a-own-1.0.2.koreplugin', '917820285081735a6f5eb9fd8574faf6c602b0de89844dad04413f156b5cd75e'),
    'provider_python': (ROOT / 'mpv-channel/out/open-plugins/plugins/python-arm64-v8a-own-1.0.3.koreplugin', 'a777ae737d3903b2b499fee6b77b9d00c196ac41c8c463448fbbf5ae7187bed9'),
    'provider_quickjs': (ROOT / 'mpv-channel/out/open-plugins/plugins/quickjs-arm64-v8a-own-1.0.2.koreplugin', '02a6bc8fbdb54589f66020af74c041fa6cc802f7ddfa057e25e880a202cb4e44'),
    'provider_zhuiju': (ROOT / 'mpv-channel/out/open-plugins/plugins/zhuiju-arm64-v8a-own-1.0.7.koreplugin', '27c65ae45069513e0bfe0d8f46df418fbfd19e7a317c88b118c714fdbfd5dece'),
}
FROZEN_DEX = {
    'primary': (BASE / 'host13/second-build/classes.dex', '2379b8a8744ef24d77c971bd7746845f035b7f1d97df4a3749ea4263c35295de'),
    'secondary': (BASE / 'host13/second-build/classes2.dex', '5cacd926722bc0260ba60a75f57bd732699184aa46f9199f444be23cbcb56537'),
    'core': (BASE / 'core13/classes.dex', '80da15c283b0c2cd4a4dd19f3a049986d06abb5ff55096fe9069cfb0c86079fa'),
    'ui': (BASE / 'ui13/classes-compat.dex', '598e174edb73067dc730526c04b50cbe025a52a73008b59d51e153e013004329'),
}
DISPLAY_FIELDS = ('category', 'title', 'description', 'displayOrder', 'requires', 'player')


def require(value, message):
    if not value:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def pinned(path, expected):
    path = Path(path)
    require(path.is_file() and driver.sha(path) == expected, 'Pinned input differs: ' + str(path))
    return path


def normalized_declaration(row):
    """Use the existing contract's reflection mask, retaining its public ABI bits."""
    pieces = row.split('|')
    if pieces[0] in ('M', 'F'):
        mask = 0x41f if pieces[0] == 'M' else 0x1f
        pieces[-1] = str(int(pieces[-1]) & mask)
    return '|'.join(pieces)


def actual_exports(symbols):
    # Both spellings describe the same existing member. No old manifest union is used.
    return symbols | {normalized_declaration(row) for row in symbols}


def read_metadata(path):
    """Authenticate an unchanged provider's manifest and encrypted member, without running it."""
    container = pack.read_zip(Path(path).read_bytes())
    require(set(container) == {'plugin.json', 'plugin.sig', 'payload.kpg'}, 'Unexpected provider container')
    meta = pack.authenticated(container['plugin.json'], container['plugin.sig'], SIGNER_SHA)
    entry = meta['payload']
    require(entry['path'] == 'payload.kpg' and len(container['payload.kpg']) == entry['size']
            and sha(container['payload.kpg']) == entry['sha256'], 'Provider cipher digest differs')
    pack.validate_metadata(meta)
    return meta


def merge_imports(contract, providers, references):
    for provider, exports in providers.items():
        update_imports(contract, provider, exports, references)


def own_metadata(previous, upstream, exports, root, certificate, version):
    meta = copy.deepcopy(upstream)
    for name in DISPLAY_FIELDS:
        if name in previous:
            meta[name] = copy.deepcopy(previous[name])
    meta.update(applicationId=PACKAGE, signerSha256=SIGNER_SHA,
                signingCertificate=base64.b64encode(certificate).decode(),
                builtWithHostVersion=VERSION_CODE, pluginVersion=version)
    meta['compatibility']['keyId'] = sha(root)
    meta['compatibility']['exports'] = packed_symbols(exports)
    # Preserve the established MPV bridge obligations beside the new UI's own imports.
    if meta['pluginId'] == 'ui':
        meta['compatibility']['imports']['mpv'] = previous['compatibility']['imports']['mpv']
    pack.validate_metadata(meta)
    return meta


def seal_plugin(meta, members, root, sign):
    plain = zip_members(members)
    cipher, info = seal(root, plain, meta['pluginId'], 'arm64-v8a', meta['guardSha256'])
    meta['payload'].update(info)
    meta.update(files=member_table(members), contentSha256=sha(plain))
    raw = raw_json(meta)
    artifact = zip_members({'plugin.json': raw, 'plugin.sig': sign(raw), 'payload.kpg': cipher})
    checked, actual = pack.verify_plugin(artifact, root, SIGNER_SHA)
    require(checked == meta and actual == members, 'Sealed plugin readback differs: ' + meta['pluginId'])
    return artifact


def compiled_resources(data, package):
    import xml.etree.ElementTree as ET
    from androguard.core.axml import ARSCParser
    table = ARSCParser(data)
    require(table.get_packages_names() == [package], 'Compiled resource package differs')
    public = ET.fromstring(table.get_public_resources(package))
    return {row.attrib['type'] + '/' + row.attrib['name'].replace('.', '_') + '=' + row.attrib['id']
            for row in public}


def check_member_preservation(original, candidate, allowed):
    require(original.keys() == candidate.keys(), 'Archive member inventory changed')
    changes = {name for name in original if original[name] != candidate[name]}
    require(changes <= set(allowed), 'Unreviewed archive change: ' + repr(sorted(changes - set(allowed))[:8]))
    return sorted(changes)


def check_class_uniqueness(facts):
    seen = set()
    counts = {}
    for label, info in facts.items():
        owners = {symbol_id(row) for row in info['symbols'] if row.startswith('C|')}
        require(not seen & owners, 'Duplicate class across host/core: ' + repr(sorted(seen & owners)[:5]))
        seen.update(owners)
        counts[label] = len(owners)
    return counts


def check_reference_closure(providers):
    """Resolve actual cross-provider member IDs, independently of import metadata."""
    classes, members, ownership = {}, set(), {}
    for provider, facts in providers.items():
        for row in facts['symbols']:
            pieces = row.split('|')
            if pieces[0] == 'C':
                owner = pieces[1]
                classes[owner] = [pieces[3], *filter(None, pieces[4].split(','))]
                ownership.setdefault(owner, set()).add(provider)
            else:
                members.add(symbol_id(row))
    object_methods = {'getClass()Ljava/lang/Class;', 'hashCode()I', 'equals(Ljava/lang/Object;)Z',
                      'toString()Ljava/lang/String;', 'notify()V', 'notifyAll()V',
                      'wait()V', 'wait(J)V', 'wait(JI)V', 'clone()Ljava/lang/Object;', 'finalize()V'}
    platform_boundaries, missing, counts, platform_counts = [], [], {}, {}
    for consumer, facts in providers.items():
        checked, delegated = 0, 0
        for reference in sorted(facts['references']):
            if not reference.startswith(('M|', 'F|')):
                continue
            kind, target = reference.split('|', 1)
            owner, member = target.split('->', 1)
            if owner.startswith(('Landroid/', 'Ljava/', 'Ljavax/', 'Ldalvik/')):
                delegated += 1
                continue
            if owner not in ownership or consumer in ownership[owner]:
                continue
            checked += 1
            pending, seen, resolved, boundary = [owner], set(), False, []
            while pending:
                current = pending.pop()
                if current in seen:
                    continue
                seen.add(current)
                if kind + '|' + current + '->' + member in members:
                    resolved = True
                    break
                if member.startswith('<init>('):
                    continue
                if current == 'Ljava/lang/Object;':
                    resolved = kind == 'M' and member in object_methods
                    if resolved:
                        break
                elif current in classes:
                    pending.extend(classes[current])
                elif current.startswith(('Landroid/', 'Ljava/', 'Ljavax/', 'Ldalvik/')):
                    boundary.append(current)
            if not resolved:
                if boundary:
                    platform_boundaries.append({'consumer': consumer, 'reference': reference,
                                                'platformParents': sorted(boundary)})
                else:
                    missing.append({'consumer': consumer, 'reference': reference})
        counts[consumer] = checked
        platform_counts[consumer] = delegated
    require(not missing, 'Unresolved actual cross-provider member: ' + repr(missing[:8]))
    return {'actualCrossProviderMemberIdsChecked': counts, 'missingMembers': [],
            'platformMemberIdsDelegatedToAndroidBootClasspath': platform_counts,
            'platformInheritedMembersNotResolvedByThisDexOnlyGate': platform_boundaries,
            'scope': 'Final host/core/UI/Media3/MPV DEX member IDs; platform parent APIs remain an explicit boundary.'}


def package_release(ctx, dex):
    """Return the final signed artifact record; all outputs are under ctx.out."""
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import padding
    from cryptography.hazmat.primitives.serialization import Encoding, pkcs12
    from loguru import logger
    logger.remove()
    work, out = Path(ctx.work), Path(ctx.out)
    out.mkdir(parents=True, exist_ok=True)
    names = ('Kore-Own-build13-arm64.apk', 'ui-arm64-v8a-own-1.0.27.koreplugin',
             'media3-arm64-v8a-own-1.0.7.koreplugin', 'mpv-arm64-v8a-own-1.0.9.koreplugin',
             'package-record.json', 'SHA256SUMS')
    require(not any((out / name).exists() for name in names), 'Final outputs must be new')
    sources = {name: pinned(ctx.inputs.get(name, default), digest) for name, (default, digest) in PINS.items()}
    root = (ctx.archive / 'payload-root.key').read_bytes()
    signer = json.loads((ctx.archive / 'signer-public.json').read_text())
    key, cert, _ = pkcs12.load_key_and_certificates((ctx.archive / 'kore-own.keystore').read_bytes(),
                                                  (ctx.archive / 'keystore-password.txt').read_bytes().strip())
    certificate = cert.public_bytes(Encoding.DER)
    require(key is not None and sha(certificate) == SIGNER_SHA == signer['certificate_sha256'], 'Own signing identity differs')

    def sign(raw):
        signature = key.sign(raw, padding.PKCS1v15(), hashes.SHA256())
        cert.public_key().verify(signature, raw, padding.PKCS1v15(), hashes.SHA256())
        return signature

    _, old_host, _ = pack.verify_host(sources['host'].read_bytes(), root, SIGNER_SHA)
    old_ui = read_metadata(sources['ui'])
    old_media = read_metadata(sources['media3_base'])
    mpv_meta, mpv_members = pack.verify_plugin(sources['mpv'].read_bytes(), root, SIGNER_SHA)
    host_meta, _, core_members, core_auth = official_payload(sources['host_upstream'], 'core')
    ui_meta, _, ui_members, ui_auth = official_payload(sources['ui_upstream'], 'ui')
    media_meta, _, media_members, media_auth = official_payload(sources['media3_upstream'], 'media3')
    require(host_meta['versionCode'] == VERSION_CODE and len(core_members) == 1 and len(ui_members) == 28
            and len(media_members) == 10, 'Official payload identity/inventory differs')
    require(sha(media_members['classes.dex']) == '657c678f6cf36610e8862bb88dc7171d6a0af405dc4abeb4ad02d838045d7a7a',
            'Official Media3 DEX differs')
    # The fixed Media3 DEX contains none of the Own identity strings that need rewriting.
    require(b'com.koreplay.mobile' not in media_members['classes.dex']
            and b'ce52c0dd685aca367dfaff9d372de688760a72a38f13e895e9bcbde431326bf9' not in media_members['classes.dex'],
            'Media3 now requires a reviewed identity rewrite')

    facts = {}
    for label in ('primary', 'secondary', 'core', 'ui'):
        facts[label] = dex_facts(dex[label], label)
        gc.collect()
    class_counts = check_class_uniqueness({k: facts[k] for k in ('primary', 'secondary')})
    class_counts['core'] = sum(row.startswith('C|') for row in facts['core']['symbols'])
    from androguard.core.dex import DEX
    def class_names(data):
        parsed = DEX(data)
        return {cls.get_name() for cls in parsed.get_classes()}
    with zipfile.ZipFile(sources['host_upstream']) as upstream:
        official_host_owners = set().union(*(class_names(upstream.read(name)) for name in ('classes.dex', 'classes2.dex')))
    original_shared = official_host_owners & class_names(core_members['classes.dex'])
    actual_host_owners = {row.split('|')[1] for name in ('primary', 'secondary')
                          for row in facts[name]['symbols'] if row.startswith('C|')}
    actual_shared = actual_host_owners & {row.split('|')[1] for row in facts['core']['symbols'] if row.startswith('C|')}
    require(actual_shared == original_shared, 'Official cross-payload shared-class boundary changed')
    gc.collect()
    facts['media3'] = dex_facts(media_members['classes.dex'], 'media3')
    facts['mpv'] = dex_facts(mpv_members['classes.dex'], 'mpv')
    host_facts = {part: set().union(*(facts[name][part] for name in ('primary', 'secondary', 'core')))
                  for part in ('symbols', 'references')}
    closure = check_reference_closure({'host': host_facts, **{name: facts[name] for name in ('ui', 'media3', 'mpv')}})
    host_symbols = host_facts['symbols']
    host_exports = actual_exports(host_symbols)
    ui_exports = actual_exports(facts['ui']['symbols'])
    media_exports = actual_exports(facts['media3']['symbols'])
    require(unpacked_symbols(mpv_meta['compatibility']['exports']) <= actual_exports(facts['mpv']['symbols']),
            'Unchanged MPV declares an unsupported export')

    providers = {}
    for name, path in sources.items():
        if name.startswith('provider_'):
            meta = read_metadata(path)
            require(meta['pluginId'] == name.removeprefix('provider_'), 'Pinned provider identity differs')
            providers[meta['pluginId']] = meta
    ui = own_metadata(old_ui, ui_meta, ui_exports, root, certificate, '1.0.27')
    media = own_metadata(old_media, media_meta, media_exports, root, certificate, '1.0.7')
    providers.update(ui=ui, media3=media, mpv=mpv_meta)
    exports = {'host': host_exports, **{name: unpacked_symbols(meta['compatibility']['exports'])
                                     for name, meta in providers.items()}}
    for name in ('ui', 'media3'):
        merge_imports(providers[name]['compatibility'], {p: e for p, e in exports.items() if p != name},
                      facts[name]['references'])

    host = copy.deepcopy(host_meta)
    host.update(applicationId=PACKAGE, signerSha256=SIGNER_SHA,
                signingCertificate=base64.b64encode(certificate).decode(),
                uiEntry=old_host['uiEntry'], plugins=[])
    system = host['pluginSystem']
    system.update(keyId=sha(root), exports=packed_symbols(host_exports),
                  categoryApis=copy.deepcopy(old_host['pluginSystem']['categoryApis']), openPlugins=1)
    system['apis']['mpv'] = 1
    system['imports']['mpv'] = old_host['pluginSystem']['imports']['mpv']
    host_refs = set().union(*(facts[k]['references'] for k in ('primary', 'secondary', 'core')))
    merge_imports(system, {name: value for name, value in exports.items() if name != 'host'}, host_refs)
    # Existing bootstrap preflight includes the UI's optional MPV bridge, as before.
    system['imports']['mpv'] = packed_symbols(unpacked_symbols(system['imports']['mpv']) |
                                            unpacked_symbols(ui['compatibility']['imports']['mpv']))
    host['ownBuild'] = dict(old_host['ownBuild'], feature='build13-host-ui-mpv', upstream='v1.6.0-build.13',
                            bundledPlugins=False, hotfix='build13-migration')
    host['ownBuild'].pop('pluginSeed', None)
    verify_contracts(host, providers)
    resources = unpacked_symbols(system['resources'])
    for name, meta in providers.items():
        require(unpacked_symbols(meta['compatibility'].get('resources', packed_symbols([]))) <= resources,
                'Unresolved resource contract: ' + name)
        require(meta['compatibility']['keyId'] == sha(root), 'Provider key identity differs: ' + name)

    before = pack.read_zip(sources['host_upstream'].read_bytes())
    blobs = pack.separate_blobs(before)
    require(blobs.keys() == {n for n in before if not pack.APK_SIGNATURE.match(n)}, 'Unexpected bundled official archive member')
    blobs['classes.dex'], blobs['classes2.dex'] = dex['primary'], dex['secondary']
    identity_edits = {}
    for name in ('AndroidManifest.xml', 'resources.arsc'):
        blobs[name], identity_edits[name] = patch_identity(before[name], SIGNER_SHA, label=name == 'resources.arsc')
        require(len(blobs[name]) == len(before[name]), 'Compiled identity rewrite changed resource size')
    require(identity_edits['AndroidManifest.xml'].get('package:utf-16le') == 7
            and identity_edits['resources.arsc'].get('label') == 1, 'Identity resource anchors differ')
    require(android_identity(blobs['AndroidManifest.xml']) == dict(applicationId=PACKAGE, versionCode=10010, versionName='1.6.0'),
            'Final binary manifest identity differs')
    actual_resources = compiled_resources(blobs['resources.arsc'], PACKAGE)
    require(actual_resources == resources, 'Final compiled resource IDs differ from the declared contract')
    core_after = dict(core_members, **{'classes.dex': dex['core']})
    core_plain = zip_members(core_after)
    cipher, info = seal(root, core_plain, 'core', 'core-payload')
    host['corePayload'].update(info, files=member_table(core_after))
    blobs[host['corePayload']['path']] = cipher
    old_file_rows = {row['path']: row for row in host_meta['files']}
    host['files'] = [{**old_file_rows.get(row['path'], {'capability': 'host'}), **row}
                     for row in member_table({n: data for n, data in blobs.items() if pack.protected(n)})]
    raw = raw_json(host)
    blobs[pack.MANIFEST], blobs[pack.SIGNATURE] = raw, sign(raw)
    original = {n: d for n, d in before.items() if not pack.APK_SIGNATURE.match(n)}
    changed = check_member_preservation(original, blobs, {'classes.dex', 'classes2.dex', 'AndroidManifest.xml',
                                                         'resources.arsc', host['corePayload']['path'], pack.MANIFEST, pack.SIGNATURE})
    ui_after = dict(ui_members, **{'classes.dex': dex['ui']})
    check_member_preservation(ui_members, ui_after, {'classes.dex'})
    ui_container = seal_plugin(ui, ui_after, root, sign)
    media_container = seal_plugin(media, media_members, root, sign)
    guard = sha(blobs['lib/arm64-v8a/libmobile_guard.so'])
    require(all(meta['guardSha256'] == guard for meta in providers.values()), 'A provider guard pin differs')

    build_dir = work / 'build'
    build_dir.mkdir(parents=True, exist_ok=True)
    signed = build_dir / names[0]
    require(not signed.exists(), 'Signed APK output exists')
    with tempfile.TemporaryDirectory(prefix='rev-kore-sign13-', dir=work) as temporary:
        signing = Path(temporary)
        unsigned, aligned = signing / 'unsigned.apk', signing / 'aligned.apk'
        with zipfile.ZipFile(sources['host_upstream']) as source, zipfile.ZipFile(unsigned, 'w') as target:
            for entry in source.infolist():
                if entry.filename in blobs:
                    target.writestr(copy.copy(entry), blobs[entry.filename])
        ctx.run([ctx.tools['zipalign'], '-f', '-p', '4', unsigned, aligned], 'release13-zipalign')
        ctx.run([ctx.tools['apksigner'], 'sign', '--ks', ctx.archive / 'kore-own.keystore', '--ks-type', 'PKCS12',
                 '--ks-pass', 'file:' + str(ctx.archive / 'keystore-password.txt'), '--ks-key-alias', signer['alias'],
                 '--v1-signing-enabled', 'true', '--v2-signing-enabled', 'true', '--v3-signing-enabled', 'true',
                 '--v4-signing-enabled', 'false', '--out', signed, aligned], 'release13-sign')
    signature = ctx.run([ctx.tools['apksigner'], 'verify', '--verbose', '--print-certs', signed], 'release13-verify-signature')
    for scheme in (2, 3):
        require(any(row.startswith(f'Verified using v{scheme} scheme') and row.endswith(': true')
                    for row in signature.splitlines()), 'APK signature scheme did not verify')
    digests = [row.split(': ', 1)[1].strip().lower() for row in signature.splitlines()
               if row.startswith('Signer #') and 'certificate SHA-256 digest:' in row]
    require(digests == [SIGNER_SHA], 'APK signer differs')
    ctx.run([ctx.tools['zipalign'], '-c', '-p', '4', signed], 'release13-verify-alignment')
    final_blobs, final_host, final_core = pack.verify_host(signed.read_bytes(), root, SIGNER_SHA)
    require({n: d for n, d in final_blobs.items() if not pack.APK_SIGNATURE.match(n)} == blobs
            and final_host == host and final_core == core_after, 'Signed APK readback differs')
    verify_contracts(final_host, providers)
    ctx.run(['keep-latest', build_dir, '*.apk', '2'], 'release13-keep-latest')

    artifacts = {names[0]: signed.read_bytes(), names[1]: ui_container, names[2]: media_container,
                 names[3]: sources['mpv'].read_bytes()}
    for name, data in artifacts.items():
        with (out / name).open('xb') as stream:
            stream.write(data)
    required_media = unpacked_symbols(ui_meta['compatibility']['imports']['media3'])
    media_index = {symbol_id(row): row for row in facts['media3']['symbols']}
    require({symbol_id(row) for row in required_media} <= media_index.keys(), 'UI-to-Media3 actual member is missing')
    imports = {consumer: {provider: len(unpacked_symbols(rows)) for provider, rows in contract['imports'].items()}
               for consumer, contract in {'host': system, **{n: m['compatibility'] for n, m in providers.items()}}.items()}
    report = {
        'status': 'PASS', 'applicationId': PACKAGE, 'versionName': '1.6.0', 'versionCode': 10010,
        'signerSha256': SIGNER_SHA, 'artifact': str(out / names[0]),
        'artifacts': {name: {'path': str(out / name), 'bytes': len(data), 'sha256': sha(data)} for name, data in artifacts.items()},
        'inputs': {name: {'path': str(path), 'sha256': driver.sha(path)} for name, path in sources.items()},
        'dexSha256': {name: sha(data) for name, data in dex.items()}, 'classCounts': class_counts,
        'versions': {'host': 'build.13 / 1.6.0 (10010)', 'ui': '1.0.27', 'media3': '1.0.7', 'mpv': '1.0.9'},
        'authentication': {'officialCore': core_auth, 'officialUi': ui_auth, 'officialMedia3': media_auth,
                           'finalHostAndCore': True, 'finalUiAndMedia3': True, 'unchangedMpv': True},
        'officialCrossPayloadSharedClassesPreserved': sorted(actual_shared),
        'actualReferenceClosure': closure,
        'imports': imports, 'exports': {'host': len(host_exports), 'ui': len(ui_exports), 'media3': len(media_exports)},
        'actualExportRule': 'Actual DEX declarations plus reflection-mask aliases (M & 0x41f; F & 0x1f); no stale manifest union.',
        'uiMedia3ActualMemberCount': len(required_media),
        'uiMedia3FlagAliases': [{'contract': row, 'actual': media_index[symbol_id(row)]} for row in sorted(required_media)
                               if row != media_index[symbol_id(row)]],
        'identityEdits': identity_edits, 'changedApkMembers': changed,
        'apkResourceMembersPreserved': sum(n.startswith('res/') for n in blobs),
        'uiNonDexMembersPreserved': len(ui_members) - 1, 'media3MembersPreserved': len(media_members),
        'mpvContainerUnchanged': True, 'bundledPlugins': 0, 'startupSeeding': False,
        'apkSignaturesVerified': [2, 3], 'zipalignVerified': True,
        'deviceTestsExecuted': False, 'installedAutomatically': False, 'privateSigningMaterialInArtifacts': False,
        'limitations': ['Static DEX, archive, signature and declared-contract gates; Android/ART rendering and playback remain unexecuted.',
                        'Original-size inline subtitle issue remains paused; no new fix or device acceptance is claimed.'],
    }
    (out / 'package-record.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    (out / 'SHA256SUMS').write_text(''.join(f'{sha(data)}  {name}\n' for name, data in artifacts.items()))
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=BASE / 'candidate')
    parser.add_argument('--work', type=Path)
    parser.add_argument('--delivery', type=Path)
    args = parser.parse_args(argv)
    require(not args.out.exists(), 'Output directory must be new')
    dex = {name: pinned(path, digest).read_bytes() for name, (path, digest) in FROZEN_DEX.items()}
    settings = driver.load_settings()
    driver.preflight(settings, ['host'])
    if args.work:
        require(not args.work.exists(), 'Work directory must be new')
        ctx = driver.Context(settings, args.work.resolve(), args.out.resolve())
        result = package_release(ctx, dex)
    else:
        with tempfile.TemporaryDirectory(prefix='rev-kore-package13-') as directory:
            ctx = driver.Context(settings, Path(directory) / 'work', args.out.resolve())
            result = package_release(ctx, dex)
            shutil.copytree(ctx.work / 'logs', args.out / 'logs')
    if args.delivery:
        args.delivery.mkdir(parents=True, exist_ok=True)
        for name in [*result['artifacts'], 'package-record.json', 'SHA256SUMS']:
            destination = args.delivery / name
            require(not destination.exists(), 'Delivery destination exists: ' + str(destination))
            shutil.copy2(args.out / name, destination)
    print(json.dumps({k: result[k] for k in ('status', 'versions', 'artifacts')}, ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
