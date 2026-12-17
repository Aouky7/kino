#!/usr/bin/env python3
"""Build.20 package gates and Own archive sealing.

The release orchestrator supplies only the four DEX blobs built in this run.
Static evidence is bound to those bytes; Android/ART execution is out of scope.
"""
from __future__ import annotations

import hashlib
import base64
import copy
import json
from pathlib import Path
import struct
import sys
import tempfile
import zipfile

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives.serialization import Encoding, pkcs12

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'tools'), str(ROOT / 'mpv-channel'),
                str(ROOT / 'mpv-channel/open-plugins'), str(ROOT / 'native-recovery')]
import build20_config as cfg
import package_build13 as previous
import package_split as pack
from binary_patch import patch_identity
from build13_static_gate import android_identity
from package_channel import member_table, packed_symbols, raw_json, unpacked_symbols, zip_members
from package_subtitles import dex_facts, seal, symbol_id, verify_contracts
from prepare_build13 import official_payload

PACKAGE = 'com.koreplay.ownapp'
SIGNER_SHA = cfg.IDENTITY['signerSha256']
VERSION_CODE = cfg.OWN_VERSION_CODE
DEX_PARTS = ('primary', 'secondary', 'core', 'ui')
DISPLAY_FIELDS = ('category', 'title', 'description', 'displayOrder', 'requires', 'player')
PLUGIN_IDS = {'ui', 'media3', 'mpv', 'ijk', 'java', 'node', 'nodeprojects', 'python', 'quickjs', 'zhuiju'}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def actual_exports(symbols):
    """Derive contracts from this DEX only; never union with a stale manifest."""
    return previous.actual_exports(set(symbols))


def check_member_preservation(original, candidate, allowed):
    """Reuse the build.13 exact-inventory/allowed-change gate."""
    return previous.check_member_preservation(original, candidate, set(allowed))


def verify_report_bytes(label, data, report, digest_field='dexSha256'):
    """Bind component evidence to the exact bytes handed to packaging."""
    digest = sha(data)
    require(report.get('status') == 'PASS', label + ' component report did not pass')
    require(report.get(digest_field) == digest, label + ' report does not bind packaged bytes')
    return {'sha256': digest, 'bytes': len(data), 'reportBound': True}


def validate_dex_set(dex):
    require(set(dex) == set(DEX_PARTS), 'Expected exactly primary, secondary, core and ui DEX')
    facts = {}
    for name in DEX_PARTS:
        data = dex[name]
        require(isinstance(data, bytes) and data, 'Missing actual DEX bytes: ' + name)
        facts[name] = previous.dex_facts(data, 'release20/' + name)
    previous.check_class_uniqueness({name: facts[name] for name in ('primary', 'secondary')})
    return facts


def patch_version_code(data, old, new):
    """Change only manifest/[@android:versionCode]'s typed integer data word."""
    from androguard.core.axml import AXMLParser
    from loguru import logger
    logger.remove()
    parser = AXMLParser(data)
    strings = parser.sb
    output = bytearray(data)
    matches = []
    offset = 8
    while offset < len(data):
        kind, header_size, chunk_size = struct.unpack_from('<HHI', data, offset)
        require(header_size >= 8 and chunk_size >= header_size and offset + chunk_size <= len(data),
                'Malformed binary XML chunk')
        if kind == 0x0102:
            require(header_size == 16, 'Unexpected binary XML start-tag header')
            _namespace, tag, attributes_start, attribute_size, count = struct.unpack_from(
                '<IIHHH', data, offset + header_size)
            tag_name = strings.getString(tag)
            if tag_name == 'manifest':
                require(attribute_size >= 20, 'Unexpected binary XML attribute size')
                attributes = offset + header_size + attributes_start
                for index in range(count):
                    pos = attributes + index * attribute_size
                    ns, name, _raw = struct.unpack_from('<III', data, pos)
                    value_size, _reserved, value_type = struct.unpack_from('<HBB', data, pos + 12)
                    value = struct.unpack_from('<I', data, pos + 16)[0]
                    if ns != 0xFFFFFFFF and strings.getString(name) == 'versionCode' and strings.getString(ns) == \
                            'http://schemas.android.com/apk/res/android':
                        require(value_size == 8 and value_type in (0x10, 0x11) and value == old,
                                'Binary manifest versionCode encoding/value changed')
                        matches.append(pos + 16)
        offset += chunk_size
    require(len(matches) == 1, 'Expected one Android manifest versionCode attribute')
    struct.pack_into('<I', output, matches[0], new)
    result = bytes(output)
    require(len(result) == len(data), 'Manifest version rewrite changed resource size')
    return result


def own_metadata20(old, upstream, exports, root, certificate, version):
    meta = copy.deepcopy(upstream)
    for name in DISPLAY_FIELDS:
        if name in old:
            meta[name] = copy.deepcopy(old[name])
    meta.update(applicationId=PACKAGE, signerSha256=SIGNER_SHA,
                signingCertificate=base64.b64encode(certificate).decode(),
                builtWithHostVersion=VERSION_CODE, pluginVersion=version)
    meta['compatibility']['keyId'] = previous.sha(root)
    meta['compatibility']['exports'] = packed_symbols(exports)
    pack.validate_metadata(meta)
    return meta


def compiled_resources(data, package):
    import xml.etree.ElementTree as ET
    from androguard.core.axml import ARSCParser
    table = ARSCParser(data)
    require(table.get_packages_names() == [package], 'Compiled resource package differs')
    public = ET.fromstring(table.get_public_resources(package))
    return {row.attrib['type'] + '/' + row.attrib['name'].replace('.', '_') + '=' + row.attrib['id']
            for row in public}



def _manifest_input(ctx, name):
    require(name in ctx.inputs and name in ctx.manifest['inputs'], 'Missing release20 input: ' + name)
    path = Path(ctx.inputs[name]).resolve()
    expected = ctx.manifest['inputs'][name]['sha256']
    require(path.is_file() and previous.driver.sha(path) == expected, 'Pinned input differs: ' + name)
    return path


def verify_actual_imports(contracts, facts):
    actual = {name: actual_exports(row['symbols']) for name, row in facts.items()}
    counts = {}
    for consumer, contract in contracts.items():
        checked = 0
        for provider, encoded in contract.get('imports', {}).items():
            require(provider in actual, 'Missing actual DEX provider: ' + consumer + '->' + provider)
            requested = unpacked_symbols(encoded)
            missing = requested - actual[provider]
            require(not missing, 'Import is not an actual provider export: ' +
                    consumer + '->' + provider + ': ' + repr(sorted(missing)[:8]))
            checked += len(requested)
        counts[consumer] = checked
    return {'status': 'PASS', 'importsChecked': counts,
            'scope': 'Declared imports matched to actual provider DEX declarations, including access flags.'}


def _load_plugin_input(ctx, name, plugin_id, root):
    path = _manifest_input(ctx, name)
    meta, members = pack.verify_plugin(path.read_bytes(), root, SIGNER_SHA)
    require(meta.get('pluginId') == plugin_id, 'Pinned plugin id differs: ' + name)
    return path, meta, members


def _facts(data, name):
    return dex_facts(data, 'release20/' + name)


def _host_facts(facts):
    return {key: set().union(*(facts[name][key] for name in ('primary', 'secondary', 'core')))
            for key in ('symbols', 'references')}


def _write_new(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as stream:
        stream.write(data)
    require(path.read_bytes() == data, 'Artifact write readback differs: ' + path.name)


def verify_apk_signature_output(output):
    for scheme in (2, 3):
        require(any(row.startswith(f'Verified using v{scheme} scheme') and row.endswith(': true')
                    for row in output.splitlines()), 'APK signature scheme did not verify')
    digests = [row.split(': ', 1)[1].strip().lower() for row in output.splitlines()
               if row.startswith('Signer #') and 'certificate SHA-256 digest:' in row]
    require(digests == [SIGNER_SHA], 'Final APK signer differs')


def verify_shared_classes(official_host, official_core, facts):
    def owners(info):
        return {row.split('|')[1] for row in info['symbols'] if row.startswith('C|')}
    expected = owners(official_host) & owners(official_core)
    actual = (owners(facts['primary']) | owners(facts['secondary'])) & owners(facts['core'])
    require(actual == expected, 'Official host/core shared-class boundary changed')
    return sorted(actual)


def own_build_feature(s1_batches=None):
    """Host ownBuild.feature label for the phase-one or phase-two build."""
    selected = s1_batches or {}
    if selected.get('core') or selected.get('ui'):
        return 'build20-phase2-s1'
    return 'build20-phase1'


def package_release(ctx, dex, s1_batches=None):
    """Create Own build.20 APK and detached plugins from this run's actual DEX."""
    work, out = Path(ctx.work), Path(ctx.out)
    require(Path(ctx.archive).resolve() == Path('/root/archive/kore-own-stage1'),
            'Signing material must remain in the approved archive')
    out.mkdir(parents=True, exist_ok=True)
    apk_name = 'Kore-Own-build20-arm64.apk'
    require(not any((out / name).exists() for name in
                    (apk_name, 'package-record.json', 'SHA256SUMS')),
            'Final build20 outputs must be new')
    dex_facts_by_part = validate_dex_set(dex)
    root = (Path(ctx.archive) / 'payload-root.key').read_bytes()
    signer = json.loads((Path(ctx.archive) / 'signer-public.json').read_text(encoding='utf-8'))
    key, certificate, _ = pkcs12.load_key_and_certificates(
        (Path(ctx.archive) / 'kore-own.keystore').read_bytes(),
        (Path(ctx.archive) / 'keystore-password.txt').read_bytes().strip())
    require(key is not None and certificate is not None, 'Own signing identity unavailable')
    certificate_der = certificate.public_bytes(Encoding.DER)
    require(sha(certificate_der) == SIGNER_SHA == signer.get('certificate_sha256'),
            'Own signing certificate identity differs')

    def sign(raw):
        signature = key.sign(raw, padding.PKCS1v15(), hashes.SHA256())
        certificate.public_key().verify(signature, raw, padding.PKCS1v15(), hashes.SHA256())
        return signature

    host_path = _manifest_input(ctx, 'host')
    official_host_path = _manifest_input(ctx, 'host_upstream')
    official_ui_path = _manifest_input(ctx, 'ui_upstream')
    official_media_path = _manifest_input(ctx, 'media3_upstream')
    official_zhuiju_path = _manifest_input(ctx, 'provider_zhuiju_upstream')
    _, old_host, _ = pack.verify_host(host_path.read_bytes(), root, SIGNER_SHA)
    old_ui_path, old_ui, _ = _load_plugin_input(ctx, 'ui', 'ui', root)
    _, old_media, _ = _load_plugin_input(ctx, 'media3_base', 'media3', root)
    mpv_path, mpv_meta, mpv_members = _load_plugin_input(ctx, 'mpv', 'mpv', root)

    host_meta, _, core_members, host_auth = official_payload(official_host_path, 'core')
    ui_meta, _, ui_members, ui_auth = official_payload(official_ui_path, 'ui')
    media_meta, _, media_members, media_auth = official_payload(official_media_path, 'media3')
    zhuiju_meta, _, zhuiju_members, zhuiju_auth = official_payload(official_zhuiju_path, 'zhuiju')
    require(host_meta.get('versionCode') == cfg.UPSTREAM_VERSION_CODE
            and ui_meta.get('pluginVersion') == '1.0.19'
            and media_meta.get('pluginVersion') == '1.0.8'
            and zhuiju_meta.get('pluginVersion') == '1.0.11',
            'Authenticated build.20 asset versions differ')
    require(all('classes.dex' in members for members in
                (core_members, ui_members, media_members, zhuiju_members, mpv_members)),
            'A final plugin/core is missing classes.dex')
    for name, members in (('media3', media_members), ('zhuiju', zhuiju_members)):
        require(b'com.koreplay.mobile' not in members['classes.dex'] and
                b'ce52c0dd685aca367dfaff9d372de688760a72a38f13e895e9bcbde431326bf9' not in members['classes.dex'],
                'Provider requires a reviewed DEX identity rewrite: ' + name)

    provider_meta, provider_members, provider_paths = {}, {}, {}
    for plugin_id in ('ijk', 'java', 'node', 'nodeprojects', 'python', 'quickjs'):
        name = 'provider_' + plugin_id
        path, meta, members = _load_plugin_input(ctx, name, plugin_id, root)
        provider_paths[plugin_id] = path
        provider_meta[plugin_id], provider_members[plugin_id] = meta, members

    facts = {name: dex_facts_by_part[name] for name in ('primary', 'secondary', 'core', 'ui')}
    facts['media3'] = _facts(media_members['classes.dex'], 'media3-1.0.8')
    facts['mpv'] = _facts(mpv_members['classes.dex'], 'mpv-1.0.9')
    facts['zhuiju'] = _facts(zhuiju_members['classes.dex'], 'zhuiju-1.0.11')
    for plugin_id, members in provider_members.items():
        facts[plugin_id] = _facts(members['classes.dex'], plugin_id)
    host_facts = _host_facts(facts)
    facts['host'] = host_facts
    with zipfile.ZipFile(official_host_path) as source:
        official_host_facts = {key: set().union(*(
            _facts(source.read(member), 'official-' + member)[key]
            for member in ('classes.dex', 'classes2.dex'))) for key in ('symbols',)}
    shared_classes = verify_shared_classes(
        official_host_facts, _facts(core_members['classes.dex'], 'official-core'), facts)
    host_exports = actual_exports(host_facts['symbols'])
    ui_exports = actual_exports(facts['ui']['symbols'])
    media_exports = actual_exports(facts['media3']['symbols'])
    zhuiju_exports = actual_exports(facts['zhuiju']['symbols'])
    for plugin_id, meta in provider_meta.items():
        require(unpacked_symbols(meta['compatibility']['exports']) <= actual_exports(facts[plugin_id]['symbols']),
                'Pinned provider declares an export absent from actual DEX: ' + plugin_id)
    require(unpacked_symbols(mpv_meta['compatibility']['exports']) <= actual_exports(facts['mpv']['symbols']),
            'MPV declares an export absent from actual DEX')

    ui = own_metadata20(old_ui, ui_meta, ui_exports, root, certificate_der, cfg.UI_VERSION)
    media = own_metadata20(old_media, media_meta, media_exports, root, certificate_der, cfg.MEDIA3_VERSION)
    old_zhuiju_path = _manifest_input(ctx, 'zhuiju_previous')
    _, old_zhuiju, _ = _load_plugin_input(ctx, 'zhuiju_previous', 'zhuiju', root)
    zhuiju = own_metadata20(old_zhuiju, zhuiju_meta, zhuiju_exports, root, certificate_der,
                            cfg.ZHUIJU_VERSION)
    ui['compatibility']['imports']['mpv'] = old_ui['compatibility']['imports']['mpv']
    providers = {'ui': ui, 'media3': media, 'mpv': mpv_meta, **provider_meta, 'zhuiju': zhuiju}

    provider_exports = {'host': host_exports}
    provider_exports.update({name: unpacked_symbols(meta['compatibility']['exports'])
                             for name, meta in providers.items()})
    for consumer in ('ui', 'media3', 'zhuiju'):
        previous.merge_imports(providers[consumer]['compatibility'],
                               {name: exports for name, exports in provider_exports.items()
                                if name != consumer}, facts[consumer]['references'])

    host = copy.deepcopy(host_meta)
    host.update(applicationId=PACKAGE, signerSha256=SIGNER_SHA,
                signingCertificate=base64.b64encode(certificate_der).decode(),
                versionCode=VERSION_CODE, uiEntry=old_host.get('uiEntry'), plugins=[])
    system = host['pluginSystem']
    system.update(keyId=sha(root), exports=packed_symbols(host_exports),
                  categoryApis=copy.deepcopy(old_host['pluginSystem']['categoryApis']), openPlugins=1)
    system['apis']['mpv'] = 1
    system['imports']['mpv'] = old_host['pluginSystem']['imports']['mpv']
    own_build = copy.deepcopy(old_host.get('ownBuild', {}))
    feature = own_build_feature(s1_batches)
    own_build.update(feature=feature, upstream=cfg.TAG, bundledPlugins=False)
    own_build.pop('pluginSeed', None)
    host['ownBuild'] = own_build
    host_refs = host_facts['references']
    previous.merge_imports(system, {name: exports for name, exports in provider_exports.items()
                                    if name != 'host'}, host_refs)
    system['imports']['mpv'] = packed_symbols(
        unpacked_symbols(system['imports']['mpv']) |
        unpacked_symbols(ui['compatibility']['imports']['mpv']))
    verify_contracts(host, providers)
    contract_evidence = verify_actual_imports(
        {'host': system, **{name: meta['compatibility'] for name, meta in providers.items()}},
        {**{name: facts[name] for name in ('host', 'ui', 'media3', 'mpv', 'ijk', 'java',
                                            'node', 'nodeprojects', 'python', 'quickjs', 'zhuiju')}})
    reference_evidence = previous.check_reference_closure({
        'host': host_facts,
        **{name: facts[name] for name in PLUGIN_IDS}})
    resources = unpacked_symbols(system['resources'])
    for name, meta in providers.items():
        require(unpacked_symbols(meta['compatibility'].get('resources', packed_symbols([]))) <= resources,
                'Unresolved actual resource contract: ' + name)
        require(meta['compatibility']['keyId'] == sha(root), 'Provider key identity differs: ' + name)

    official_archive = pack.read_zip(official_host_path.read_bytes())
    blobs = pack.separate_blobs(official_archive)
    require(blobs.keys() == {name for name in official_archive
                             if not pack.APK_SIGNATURE.match(name)
                             and not name.startswith((pack.BUNDLED, pack.LEGACY))
                             and not name.endswith('.koreplugin')},
            'Official APK member policy changed')
    blobs['classes.dex'], blobs['classes2.dex'] = dex['primary'], dex['secondary']
    identity_edits = {}
    for name in ('AndroidManifest.xml', 'resources.arsc'):
        blobs[name], identity_edits[name] = patch_identity(
            official_archive[name], SIGNER_SHA, label=name == 'resources.arsc')
        require(len(blobs[name]) == len(official_archive[name]), 'Identity rewrite changed resource size')
    blobs['AndroidManifest.xml'] = patch_version_code(
        blobs['AndroidManifest.xml'], cfg.UPSTREAM_VERSION_CODE, VERSION_CODE)
    require(android_identity(blobs['AndroidManifest.xml']) ==
            dict(applicationId=PACKAGE, versionCode=VERSION_CODE, versionName='1.6.0'),
            'Final binary manifest identity differs')
    require(compiled_resources(blobs['resources.arsc'], PACKAGE) == resources,
            'Final compiled resource IDs differ from declared host resources')

    core_after = dict(core_members, **{'classes.dex': dex['core']})
    core_plain = zip_members(core_after)
    core_cipher, core_info = seal(root, core_plain, 'core', 'core-payload')
    host['corePayload'].update(core_info, files=member_table(core_after))
    blobs[host['corePayload']['path']] = core_cipher
    source_rows = {row['path']: row for row in host_meta['files']}
    host['files'] = [{**source_rows.get(row['path'], {'capability': 'host'}), **row}
                     for row in member_table({name: data for name, data in blobs.items()
                                              if pack.protected(name)})]
    raw = raw_json(host)
    blobs[pack.MANIFEST], blobs[pack.SIGNATURE] = raw, sign(raw)
    preserved_original = {name: data for name, data in official_archive.items()
                          if not pack.APK_SIGNATURE.match(name)
                          and not name.startswith((pack.BUNDLED, pack.LEGACY))
                          and not name.endswith('.koreplugin')}
    allowed = {'classes.dex', 'classes2.dex', 'AndroidManifest.xml', 'resources.arsc',
               host['corePayload']['path'], pack.MANIFEST, pack.SIGNATURE}
    changed_members = check_member_preservation(preserved_original, blobs, allowed)

    ui_after = dict(ui_members, **{'classes.dex': dex['ui']})
    check_member_preservation(ui_members, ui_after, {'classes.dex'})
    plugin_bytes = {
        'ui': previous.seal_plugin(ui, ui_after, root, sign),
        'media3': previous.seal_plugin(media, media_members, root, sign),
        'zhuiju': previous.seal_plugin(zhuiju, zhuiju_members, root, sign),
    }
    plugin_bytes['mpv'] = mpv_path.read_bytes()
    for plugin_id, path in provider_paths.items():
        plugin_bytes[plugin_id] = path.read_bytes()
    require(set(plugin_bytes) == PLUGIN_IDS, 'Final provider package set differs')
    guard = sha(blobs['lib/arm64-v8a/libmobile_guard.so'])
    require(all(meta['guardSha256'] == guard for meta in providers.values()),
            'A plugin guard binding differs from final host')

    build_dir = work / 'build'
    build_dir.mkdir(parents=True, exist_ok=True)
    signed = build_dir / apk_name
    require(not signed.exists(), 'Signed APK output already exists')
    with tempfile.TemporaryDirectory(prefix='rev-kore-sign20-', dir=work) as temporary:
        stage = Path(temporary)
        unsigned, aligned = stage / 'unsigned.apk', stage / 'aligned.apk'
        with zipfile.ZipFile(official_host_path) as source, zipfile.ZipFile(unsigned, 'w') as target:
            for entry in source.infolist():
                if entry.filename in blobs:
                    target.writestr(copy.copy(entry), blobs[entry.filename])
        ctx.run([ctx.tools['zipalign'], '-f', '-p', '4', unsigned, aligned], 'release20-zipalign')
        ctx.run([ctx.tools['apksigner'], 'sign', '--ks', Path(ctx.archive) / 'kore-own.keystore',
                 '--ks-type', 'PKCS12', '--ks-pass', 'file:' + str(Path(ctx.archive) / 'keystore-password.txt'),
                 '--ks-key-alias', signer['alias'], '--v1-signing-enabled', 'true',
                 '--v2-signing-enabled', 'true', '--v3-signing-enabled', 'true',
                 '--v4-signing-enabled', 'false', '--out', signed, aligned], 'release20-sign')
    signature = ctx.run([ctx.tools['apksigner'], 'verify', '--verbose', '--print-certs', signed],
                        'release20-verify-signature')
    verify_apk_signature_output(signature)
    ctx.run([ctx.tools['zipalign'], '-c', '-p', '4', signed], 'release20-verify-alignment')
    final_blobs, final_host, final_core = pack.verify_host(signed.read_bytes(), root, SIGNER_SHA)
    require({name: data for name, data in final_blobs.items() if not pack.APK_SIGNATURE.match(name)} == blobs
            and final_host == host and final_core == core_after, 'Signed APK authenticated readback differs')
    verify_contracts(final_host, providers)
    ctx.run(['keep-latest', build_dir, '*.apk', '2'], 'release20-keep-latest')

    artifact_data = {apk_name: signed.read_bytes()}
    plugin_metas = {'ui': ui, 'media3': media, 'zhuiju': zhuiju, **provider_meta, 'mpv': mpv_meta}
    for plugin_id, data in plugin_bytes.items():
        meta = plugin_metas[plugin_id]
        filename = f"{plugin_id}-arm64-v8a-own-{meta['pluginVersion']}.koreplugin"
        artifact_data[filename] = data
    for name, data in artifact_data.items():
        _write_new(out / name, data)
    expected_members = dict(provider_members, ui=ui_after, media3=media_members,
                            zhuiju=zhuiju_members, mpv=mpv_members)
    for plugin_id, meta in plugin_metas.items():
        filename = f"{plugin_id}-arm64-v8a-own-{meta['pluginVersion']}.koreplugin"
        checked, members = pack.verify_plugin((out / filename).read_bytes(), root, SIGNER_SHA)
        require(checked == meta and members == expected_members[plugin_id],
                'Published plugin authenticated readback differs: ' + plugin_id)
    published_blobs, published_host, published_core = pack.verify_host(
        (out / apk_name).read_bytes(), root, SIGNER_SHA)
    require(published_host == final_host and published_core == final_core and
            published_blobs == final_blobs, 'Published APK authenticated readback differs')
    artifact_rows = {name: {'path': str(out / name), 'bytes': len(data), 'sha256': sha(data)}
                     for name, data in artifact_data.items()}
    report = {
        'status': 'PASS', 'applicationId': PACKAGE, 'versionName': '1.6.0',
        'versionCode': VERSION_CODE, 'signerSha256': SIGNER_SHA,
        'ownBuildFeature': feature,
        'phase1Only': feature == 'build20-phase1',
        's1SourcesUsed': feature != 'build20-phase1',
        's1Batches': ({name: list(batches) for name, batches in (s1_batches or {}).items() if batches}
                      if feature != 'build20-phase1' else None),
        'artifacts': artifact_rows,
        'inputs': {name: {'path': str(path), 'sha256': previous.driver.sha(path)} for name, path in {
            'officialHost': official_host_path, 'officialUi': official_ui_path,
            'officialMedia3': official_media_path, 'officialZhuiju': official_zhuiju_path,
            'ownHost': host_path, 'ownUi': old_ui_path, 'ownMedia3': _manifest_input(ctx, 'media3_base'),
            'mpv': mpv_path, 'oldZhuiju': old_zhuiju_path, **provider_paths}.items()},
        'dexSha256': {name: sha(data) for name, data in dex.items()},
        'dexBytes': {name: len(data) for name, data in dex.items()},
        'actualContracts': contract_evidence,
        'actualCrossProviderReferences': reference_evidence,
        'officialHostCoreSharedClassesPreserved': shared_classes,
        'actualReferenceClosureScope': 'Cross-provider member references whose owner is present in the supplied DEX set; platform and absent-owner boundary is explicit.',
        'classCounts': {name: sum(row.startswith('C|') for row in facts[name]['symbols'])
                        for name in ('primary', 'secondary', 'core', 'ui', 'media3', 'mpv',
                                     'ijk', 'java', 'node', 'nodeprojects', 'python', 'quickjs', 'zhuiju')},
        'versions': {'host': '1.6.0 / 1006001', 'ui': cfg.UI_VERSION,
                     'media3': cfg.MEDIA3_VERSION, 'zhuiju': cfg.ZHUIJU_VERSION,
                     'mpv': mpv_meta['pluginVersion']},
        'authentication': {'officialHost': host_auth, 'officialUi': ui_auth,
                            'officialMedia3': media_auth, 'officialZhuiju': zhuiju_auth,
                            'finalHostAndCore': True, 'finalUiMedia3Zhuiju': True,
                            'unchangedMpvAndPinnedProviders': True},
        'identityEdits': identity_edits, 'changedApkMembers': changed_members,
        'apkSignaturesVerified': [2, 3], 'zipalignVerified': True,
        'bundledPlugins': 0, 'startupSeeding': False,
        'privateSigningMaterialInArtifacts': False, 'deviceTestsExecuted': False,
        'limitations': ['Static DEX, archive, declared-contract and signature gates only; Android/ART install, playback and UI behavior are not established.']}
    (out / 'package-record.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n',
                                             encoding='utf-8')
    (out / 'SHA256SUMS').write_text(''.join(f'{row["sha256"]}  {name}\n'
                                            for name, row in artifact_rows.items()), encoding='utf-8')
    return report
