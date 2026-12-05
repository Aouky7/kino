#!/usr/bin/env python3
"""Reseal the authenticated v8 subtitle candidate after the lead supplies DEX inputs.

Inputs: /tmp/rev-kore-subtitles/build/{core,ui,mpv}/classes.dex;
        build/host2/classes.dex is optional. No compiler or native rebuild runs here.
Use --check-only to validate ready inputs without signing or writing artifacts.
"""
import argparse
import base64
import copy
from datetime import datetime, timezone
import fcntl
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import zipfile

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.serialization import Encoding, pkcs12

from subtitle_candidate import (ARCHIVE, BASE, BASE_SHA, MANIFEST, PACKAGE, PROJECT, SIGNATURE,
                                WORK, APK_SIGNATURE, decrypt_payload, inspect_apk,
                                payload_material, protected, require, sha, verify_prepared)
from package_channel import member_table, packed_symbols, raw_json, unpacked_symbols, zip_members
sys.path.insert(0, str(PROJECT.parent))
from binary_patch import valid_dex
from verify_dex_order import violations

OUT = PROJECT / 'out/subtitles-candidate'
DELIVERY = Path('/sdcard/Download/DSH-Go/kore-own-mpv-subtitles/out')
SEED_MARKER = 'kore-own-v9-mpv-subtitles'


def symbol_id(row):
    return '|'.join(row.split('|')[:2])


def public_abi(symbols):
    owners = {row.split('|')[1] for row in symbols if row.startswith('C|')
              and int(row.split('|')[2]) & 5 and not int(row.split('|')[2]) & 0x1000}
    return {row for row in symbols if row.split('|')[1].split('->')[0] in owners
            and (row.startswith('C|') or int(row.rsplit('|', 1)[1]) & 5)
            and not (not row.startswith('C|') and int(row.rsplit('|', 1)[1]) & 0x1000)}


def preserved_declarations(label, before, after):
    if label == 'mpv':
        # D8 synthetic classes/private lambda bodies are compiler details, not the bridge ABI.
        classes = {row for row in before if row.startswith('C|') and not int(row.split('|')[2]) & 0x1000}
        required = classes | public_abi(before)
    else:
        required = before
    require(required <= after, f'{label} declarations changed/removed: {sorted(required - after)[:8]}')
    return after - before


def dex_facts(data, label):
    require(valid_dex(data), 'DEX header/checksum: ' + label)
    order = violations(data)
    require(order['violations'] == 0, 'DEX string order: ' + label)
    require(struct.unpack_from('<I', data, 36)[0] == 112
            and struct.unpack_from('<I', data, 40)[0] == 0x12345678, 'DEX header structure: ' + label)
    # ART requires these identifier tables sorted independently of string_ids.
    for count_at, width, fmt, key in ((64, 4, '<I', lambda r: r),
                                    (80, 8, '<HHI', lambda r: (r[0], r[2], r[1])),
                                    (88, 8, '<HHI', lambda r: (r[0], r[2], r[1])),
                                    (96, 32, '<I', lambda r: r)):
        count, start = struct.unpack_from('<II', data, count_at)
        require(start + count * width <= len(data), 'DEX table bounds: ' + label)
        rows = [key(struct.unpack_from(fmt, data, start + i * width)) for i in range(count)]
        if count_at == 96:
            # class_defs follow dependency order, unlike the sorted identifier tables.
            require(len(set(rows)) == len(rows), 'Duplicate DEX class definition: ' + label)
        else:
            require(all(a < b for a, b in zip(rows, rows[1:])), 'DEX identifier order: ' + label)
    from loguru import logger
    logger.remove()
    from androguard.core.dex import DEX
    dex = DEX(data)
    symbols = set()
    for cls in dex.get_classes():
        owner = cls.get_name()
        symbols.add(f"C|{owner}|{cls.get_access_flags()}|{cls.get_superclassname()}|{','.join(sorted(cls.get_interfaces()))}")
        for method in cls.get_methods():
            symbols.add(f"M|{owner}->{method.get_name()}{method.get_descriptor().replace(' ', '')}|{method.get_access_flags()}")
        for field in cls.get_fields():
            symbols.add(f'F|{owner}->{field.get_name()}:{field.get_descriptor()}|{field.get_access_flags()}')
    type_count = struct.unpack_from('<I', data, 64)[0]
    references = {'C|' + dex.get_cm_type(i).lstrip('[') for i in range(type_count)}
    references.update(f"M|{m.get_class_name()}->{m.get_name()}{m.get_descriptor().replace(' ', '')}" for m in dex.get_methods())
    references.update(f'F|{f.get_class_name()}->{f.get_name()}:{f.get_descriptor()}' for f in dex.get_fields())
    return {'symbols': symbols, 'references': references, 'strings': order['strings']}


def bump_version(baseline, requested=None):
    def parts(value):
        require(isinstance(value, str) and len(value.split('.')) == 3
                and all(p.isdecimal() for p in value.split('.')), 'Expected numeric major.minor.patch version')
        return tuple(map(int, value.split('.')))
    current = parts(baseline)
    result = requested or '.'.join(map(str, (*current[:2], current[2] + 1)))
    require(parts(result) > current, 'Candidate plugin version must exceed baseline')
    return result


def update_imports(contract, provider, exports, references):
    previous = unpacked_symbols(contract['imports'][provider]) if provider in contract['imports'] else set()
    require(previous <= exports, f'Required {provider} imports lost: {sorted(previous - exports)[:8]}')
    own = {symbol_id(row) for row in unpacked_symbols(contract['exports'])}
    external = references - own
    additions = {row for row in exports if symbol_id(row) in external}
    if previous or additions:
        contract['imports'][provider] = packed_symbols(previous | additions)
    return additions - previous


def verify_contracts(host, plugins):
    contracts = {'host': host['pluginSystem'], **{n: m['compatibility'] for n, m in plugins.items()}}
    exports = {name: unpacked_symbols(c['exports']) for name, c in contracts.items()}
    for consumer, contract in contracts.items():
        for provider, packed in contract['imports'].items():
            require(provider in exports, f'Missing contract provider {consumer}->{provider}')
            missing = unpacked_symbols(packed) - exports[provider]
            require(not missing, f'Unresolved contract {consumer}->{provider}: {sorted(missing)[:8]}')


def verify_unchanged(before, after, allowed, label):
    require(set(before) == set(after), label + ' member set changed')
    changed = {name for name in before if before[name] != after[name]}
    require(changed <= allowed, label + ' unexpected changes: ' + ', '.join(sorted(changed - allowed)))
    return sorted(changed)


def seal(root, plain, label, abi, guard=None):
    key, aad = payload_material(root, label, abi, sha(plain), guard)
    iv = os.urandom(12)
    cipher = AESGCM(key).encrypt(iv, plain, aad)
    info = {'size': len(cipher), 'sha256': sha(cipher), 'plainSha256': sha(plain),
            'iv': base64.b64encode(iv).decode()}
    return cipher, info


def signature_check(apk, certificate_sha):
    result = subprocess.run(['apksigner', 'verify', '--verbose', '--print-certs', str(apk)],
                            check=True, capture_output=True, text=True).stdout
    for scheme in (2, 3):
        require(any(line.startswith(f'Verified using v{scheme} scheme') and line.endswith(': true')
                    for line in result.splitlines()), f'APK v{scheme} signature not verified')
    digests = [line.split(': ', 1)[1].strip().lower() for line in result.splitlines()
               if line.startswith('Signer #') and 'certificate SHA-256 digest: ' in line]
    require(digests == [certificate_sha], 'APK signing identity changed')
    return result


def ready_inputs(baseline, args):
    build_dir = args.work / 'build'
    dex = {label: (build_dir / label / 'classes.dex').read_bytes() for label in ('core', 'ui', 'mpv')}
    original = {label: baseline['members'][label]['classes.dex'] for label in dex}
    host2 = build_dir / 'host2/classes.dex'
    dex['host2'] = host2.read_bytes() if host2.exists() else baseline['blobs']['classes2.dex']
    original['host2'] = baseline['blobs']['classes2.dex']
    dex['host'] = original['host'] = baseline['blobs']['classes.dex']
    before, after, added = {}, {}, {}
    for label, data in dex.items():
        before[label] = dex_facts(original[label], 'baseline/' + label)
        after[label] = before[label] if data == original[label] else dex_facts(data, 'candidate/' + label)
        after[label]['newReferences'] = after[label]['references'] - before[label]['references']
        added[label] = preserved_declarations(label, before[label]['symbols'], after[label]['symbols'])
    require(before['host2']['symbols'] == after['host2']['symbols'], 'Host2 declarations changed')
    if dex['host2'] != original['host2']:
        require(args.seed_marker.encode() + b'\0' in dex['host2'], 'Host2 seed marker missing')
    for label, members in baseline['members'].items():
        for name, data in members.items():
            if name.endswith('.dex') and name != 'classes.dex':
                dex_facts(data, label + '/' + name)
    versions = {label: bump_version(baseline['plugins'][label]['pluginVersion'], getattr(args, label + '_version'))
                for label in ('ui', 'mpv')}
    return dex, after, added, versions


def build(args):
    root = (ARCHIVE / 'payload-root.key').read_bytes()
    signer = json.loads((ARCHIVE / 'signer-public.json').read_text())
    signer_sha = signer['certificate_sha256']
    baseline = inspect_apk(args.base, root, signer_sha, args.baseline_sha)
    verify_prepared(baseline, args.work)
    signature_check(args.base, signer_sha)
    dex, facts, added, versions = ready_inputs(baseline, args)
    host, plugins = copy.deepcopy(baseline['host']), copy.deepcopy(baseline['plugins'])
    host_contract = host['pluginSystem']
    host_exports = unpacked_symbols(host_contract['exports']) | added['core']
    host_contract['exports'] = packed_symbols(host_exports)
    ui_contract = plugins['ui']['compatibility']
    ui_exports = unpacked_symbols(ui_contract['exports']) | added['ui']
    ui_contract['exports'] = packed_symbols(ui_exports)
    # Export actual current declarations: stale private compiler symbols are not promised ABI.
    mpv_exports = facts['mpv']['symbols']
    plugins['mpv']['compatibility']['exports'] = packed_symbols(mpv_exports)
    exports = {'host': host_exports, 'ui': ui_exports, 'mpv': mpv_exports}
    references = {'host': facts['host']['newReferences'] | facts['host2']['newReferences'] | facts['core']['newReferences'],
                  'ui': facts['ui']['newReferences'], 'mpv': facts['mpv']['newReferences']}
    bridge_refs = {ref for ref in references['host'] | references['ui']
                   if ref.startswith('M|Lcom/koreplay/player/mpv/MpvPlayer;->')}
    missing_bridges = bridge_refs - {symbol_id(row) for row in mpv_exports}
    require(not missing_bridges, 'New MPV bridges missing: ' + ', '.join(sorted(missing_bridges)))
    contracts = {'host': host_contract, 'ui': ui_contract, 'mpv': plugins['mpv']['compatibility']}
    contract_additions = {}
    for consumer, contract in contracts.items():
        for provider, available in exports.items():
            if consumer != provider:
                additions = update_imports(contract, provider, available, references[consumer])
                contract_additions[consumer + '->' + provider] = sorted(additions)
    # Host preflight also covers UI-to-MPV bridges, matching the established package contract.
    ui_mpv = unpacked_symbols(ui_contract['imports'].get('mpv', packed_symbols([])))
    host_contract['imports']['mpv'] = packed_symbols(unpacked_symbols(host_contract['imports']['mpv']) | ui_mpv)
    verify_contracts(host, plugins)
    report = {'baseline': str(args.base), 'baselineSha256': args.baseline_sha, 'package': PACKAGE,
              'signerSha256': signer_sha, 'versions': versions, 'seedMarker': args.seed_marker,
              'dex': {n: {'sha256': sha(d), 'bytes': len(d), 'strings': facts[n]['strings']} for n, d in dex.items()},
              'contractAdditions': contract_additions, 'deviceTestsExecuted': False}
    if args.check_only:
        report['checkOnly'] = True
        return report
    key, cert, _ = pkcs12.load_key_and_certificates((ARCHIVE / 'kore-own.keystore').read_bytes(),
                                                  (ARCHIVE / 'keystore-password.txt').read_bytes().strip())
    require(sha(cert.public_bytes(Encoding.DER)) == signer_sha, 'Archive signing identity changed')

    def sign(data):
        signature = key.sign(data, padding.PKCS1v15(), hashes.SHA256())
        cert.public_key().verify(signature, data, padding.PKCS1v15(), hashes.SHA256())
        return signature

    blobs = {n: d for n, d in baseline['blobs'].items() if not APK_SIGNATURE.match(n)}
    blobs['classes2.dex'] = dex['host2']
    artifacts, payload_report = {}, {}
    for label in ('core', 'ui', 'mpv'):
        members = dict(baseline['members'][label])
        members['classes.dex'] = dex[label]
        verify_unchanged(baseline['members'][label], members, {'classes.dex'}, label)
        plain = zip_members(members)
        files = member_table(members)
        if label == 'core':
            cipher, info = seal(root, plain, label, 'core-payload')
            host['corePayload'].update(info, files=files)
            blobs[host['corePayload']['path']] = cipher
            decrypt_payload(root, label, cipher, host['corePayload'], 'core-payload', files)
        else:
            meta = plugins[label]
            meta['pluginVersion'], meta['contentSha256'], meta['files'] = versions[label], sha(plain), files
            cipher, info = seal(root, plain, label, 'arm64-v8a', meta['guardSha256'])
            meta['payload'].update(info)
            raw = raw_json(meta)
            plugin = zip_members({'plugin.json': raw, 'plugin.sig': sign(raw), 'payload.kpg': cipher})
            blobs[f'assets/kore-own/plugins/{label}-arm64-v8a.koreplugin'] = plugin
            artifacts[f'{label}-arm64-v8a-own-{versions[label]}.koreplugin'] = plugin
        payload_report[label] = {'plainSha256': sha(plain), 'members': len(members),
                                 'addedDeclarations': sorted(added[label])}
    host['ownBuild'].update(feature=args.feature, pluginSeed=args.seed_marker)
    original_rows = {row['path']: row for row in host['files']}
    host['files'] = [{**original_rows[row['path']], **row} for row in member_table({n: d for n, d in blobs.items() if protected(n)})]
    raw = raw_json(host)
    blobs[MANIFEST], blobs[SIGNATURE] = raw, sign(raw)
    allowed = {MANIFEST, SIGNATURE, 'classes2.dex', host['corePayload']['path'],
               'assets/kore-own/plugins/ui-arm64-v8a.koreplugin', 'assets/kore-own/plugins/mpv-arm64-v8a.koreplugin'}
    original_blobs = {n: d for n, d in baseline['blobs'].items() if not APK_SIGNATURE.match(n)}
    changed = verify_unchanged(original_blobs, blobs, allowed, 'APK')
    stamp = datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f')
    stem = args.artifact_prefix + stamp
    packaging = args.work / 'packaging'
    with tempfile.TemporaryDirectory(prefix='stage-', dir=packaging) as stage:
        stage = Path(stage)
        unsigned, aligned, signed = (stage / name for name in ('unsigned.apk', 'aligned.apk', stem + '.apk'))
        with zipfile.ZipFile(args.base) as source, zipfile.ZipFile(unsigned, 'w') as target:
            for info in source.infolist():
                if info.is_dir() or APK_SIGNATURE.match(info.filename):
                    continue
                target.writestr(copy.copy(info), blobs[info.filename])
        subprocess.run(['zipalign', '-f', '-p', '4', str(unsigned), str(aligned)], check=True)
        subprocess.run(['apksigner', 'sign', '--ks', str(ARCHIVE / 'kore-own.keystore'), '--ks-type', 'PKCS12',
                        '--ks-pass', 'file:' + str(ARCHIVE / 'keystore-password.txt'), '--ks-key-alias', signer['alias'],
                        '--v1-signing-enabled', 'true', '--v2-signing-enabled', 'true', '--v3-signing-enabled', 'true',
                        '--v4-signing-enabled', 'false', '--out', str(signed), str(aligned)], check=True)
        signature = signature_check(signed, signer_sha)
        subprocess.run(['zipalign', '-c', '-p', '4', str(signed)], check=True, capture_output=True)
        checked = inspect_apk(signed, root, signer_sha)
        actual = {n: d for n, d in checked['blobs'].items() if not APK_SIGNATURE.match(n)}
        verify_unchanged(blobs, actual, set(), 'Signed APK')
        verify_unchanged(original_blobs, actual, allowed, 'Baseline APK')
        require(checked['blobs']['classes.dex'] == baseline['blobs']['classes.dex'], 'Original host DEX changed')
        for label in ('core', 'ui', 'mpv'):
            verify_unchanged(baseline['members'][label], checked['members'][label], {'classes.dex'}, label)
            require(checked['members'][label]['classes.dex'] == dex[label], 'Packaged DEX mismatch: ' + label)
        verify_contracts(checked['host'], checked['plugins'])
        native = {n: sha(d) for n, d in checked['members']['mpv'].items() if n.endswith('.so')}
        require(native, 'MPV native libraries missing')
        report.update({'apk': str(args.out / signed.name), 'apkSha256': sha(signed.read_bytes()),
                       'bytes': signed.stat().st_size, 'payloads': payload_report, 'changedPackageMembers': changed,
                       'nativeLibraries': native, 'hostClassesDexUnchanged': True,
                       'untouchedMembersEqual': True, 'aesAndMemberHashesVerified': True,
                       'apkSignaturesVerified': [2, 3], 'privateSigningMaterialInArtifacts': False})
        record = json.dumps(report, ensure_ascii=False, indent=2).encode() + b'\n'
        for destination in (args.out, args.delivery):
            destination.mkdir(parents=True, exist_ok=True)
            copies = {signed.name: signed.read_bytes(), stem + '.build-record.json': record,
                      stem + '.apk-signature.txt': signature.encode()}
            copies.update({stem + '-plugins/' + n: d for n, d in artifacts.items()})
            for name, data in copies.items():
                output = destination / name
                output.parent.mkdir(parents=True, exist_ok=True)
                with output.open('xb') as stream:
                    stream.write(data)
                require(sha(output.read_bytes()) == sha(data), 'Delivery copy changed: ' + name)
        cache = packaging / 'build'
        cache.mkdir(exist_ok=True)
        shutil.copy2(signed, cache / signed.name)
    # Only this packager's cached APKs; never the shared DEX input build directory.
    subprocess.run(['keep-latest', 'build', '*.apk', '2'], cwd=packaging, check=True)
    return report


def main(*, base=BASE, baseline_sha=BASE_SHA, work=WORK, out=OUT, delivery=DELIVERY,
         seed_marker=SEED_MARKER, feature='mpv-subtitles-candidate',
         artifact_prefix='Kore-Own-MPV-Subtitles-arm64-', description=__doc__,
         ui_version=None, mpv_version=None):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument('--seed-marker', default=seed_marker)
    parser.add_argument('--ui-version', default=ui_version)
    parser.add_argument('--mpv-version', default=mpv_version)
    parser.add_argument('--check-only', action='store_true')
    parser.set_defaults(base=base, baseline_sha=baseline_sha, work=work, out=out,
                        delivery=delivery, feature=feature, artifact_prefix=artifact_prefix)
    args = parser.parse_args()
    require(args.seed_marker and args.seed_marker.isascii() and '\0' not in args.seed_marker, 'Invalid seed marker')
    # Serialize builds while keeping all other workers' input directories untouched.
    packaging = args.work / 'packaging'
    packaging.mkdir(parents=True, exist_ok=True)
    with (packaging / '.lock').open('w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        result = build(args)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
