#!/usr/bin/env python3
"""Gate fixed build.13 inputs against Hotfix2 Own using static package evidence.

This tool does not import the production build entry points or their input manifest.
PASS verifies the pinned snapshot and expected deltas, not runtime compatibility.
"""
from __future__ import annotations

import argparse
import base64
import binascii
import gzip
import hashlib
from importlib.metadata import version
import io
import json
from pathlib import Path
import re
import struct
import sys
import warnings
import zipfile
import zlib

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / 'out/upstream-build13-20261207'
INPUTS = {
    'currentHost': (ROOT / 'mpv-channel/out/open-plugins/host/Kore-Own-Open-Hotfix2-arm64-20261205-120535-529249.apk',
                    '9828a8c5a9bdbde42c76e844aeb1ac3cd9c5186ed65ecf192fe8cbc5136f89e5'),
    'currentUi': (ROOT / 'out/progress-controls/ui-arm64-v8a-own-1.0.26.koreplugin',
                  '632f5983fcf5bb2e3abf41493b52257d97db9f01310037812447a9d9a7a32774'),
    'upstreamHost': (OUTPUT / 'Koreplay-mobile-universal-v1.0.10.apk',
                     '7579635d411e4713425cf6743a51459ee45254d8994977c3963291dde1fa35a4'),
    'upstreamUi': (OUTPUT / 'ui-arm64-v8a-v1.0.12.koreplugin',
                   '79a8a82fcdc95c7f48995c40057405c67db74db0e4088794376bb370e117d868'),
}
SIGNERS = {
    'current': 'dc00781f56d0d448d54a156594604a5866a254cd06b0a31bcf7164c2c504579d',
    'upstream': 'ce52c0dd685aca367dfaff9d372de688760a72a38f13e895e9bcbde431326bf9',
}
# SHA-256, class definitions, method references in the four actual DEX containers.
DEX_PINS = {
    'currentHost': {
        'classes.dex': ('0108c099252d322f5fc647c92b0bad1e3d9f840dbe3d3fb4754804b730c50d8d', 10727, 65531),
        'classes2.dex': ('9acf693b318dce9a5f499a38c3d969b02351fa7ff1db306d297d6484bc9ddbbc', 7566, 51970),
    },
    'upstreamHost': {
        'classes.dex': ('05422baae095444349fdd8084ffb72b07a4fafac9a6cf22398f9fa2e4680c0ad', 10713, 65535),
        'classes2.dex': ('47da1258f224491bc9f3224ee3be3840fc6ee72afd4ff330ec4d9c076e19fb06', 7613, 52015),
    },
}
NATIVE_PINS = {
    'lib/arm64-v8a/libc++_shared.so': 'cd61762848882a16c8244c964a6f396c0caa0b440588a210ce9cc4ab0e6d9f0c',
    'lib/arm64-v8a/libconceal.so': '9bc3cc06192654d1377df0061e85b9c3abb993dcb85ae972edfec4ec9c296f59',
    'lib/arm64-v8a/libmobile_guard.so': '48e4270aab1f5072823e8766065991354a0c989897869ac71089eb519e5fd442',
    'lib/arm64-v8a/libpython3.10.so': 'c2729103a41a7929b6c0d3feefe318da0f6eded54923ea88fab01bd1eaf7256c',
    'lib/armeabi-v7a/libc++_shared.so': 'e7e20f6e0f3f181e853cea50373ecee2ccfe95c668dce72d0999b2469c92d0e1',
    'lib/armeabi-v7a/libconceal.so': 'f5c5e80209e60419ccfa3f12cab874a706c4ff2a394a29981af18b13baa6c2ac',
    'lib/armeabi-v7a/libmobile_guard.so': '64d031085c71f267507ef10d8d34c7b97306a537746cb25c68abfc6679c024a4',
    'lib/armeabi-v7a/libpython3.10.so': '46295435df27e39356161137e25e212dd6dca559dfc141afa35da815a9ea84a7',
}
RESOURCE_ADDED = ['res/BR.ttf', 'res/JL.ttf', 'res/Kl.ttf', 'res/YN.ttf', 'res/yA.ttf']
ANDROID_NS = '{http://schemas.android.com/apk/res/android}'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def file_sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def check(report, name, actual, expected):
    report['checks'].append(dict(name=name, status='PASS' if actual == expected else 'FAIL',
                                 actual=actual, expected=expected))


def json_object(data):
    def unique(pairs):
        value = {}
        for key, item in pairs:
            require(key not in value, 'Duplicate JSON key: ' + key)
            value[key] = item
        return value
    value = json.loads(data, object_pairs_hook=unique)
    require(isinstance(value, dict), 'Expected a JSON object')
    return value


def archive_members(archive):
    entries = archive.infolist()
    names = [row.filename for row in entries]
    require(len(names) == len(set(names)), 'Duplicate ZIP member')
    return [row for row in entries if not row.is_dir()]


def android_identity(data):
    from androguard.core.axml import AXMLPrinter
    document = AXMLPrinter(data)
    require(document.is_valid(), 'Invalid binary AndroidManifest.xml')
    node = document.get_xml_obj()
    require(node is not None and node.tag == 'manifest', 'Missing manifest root')
    return dict(applicationId=node.get('package'),
                versionCode=int(node.get(ANDROID_NS + 'versionCode'), 0),
                versionName=node.get(ANDROID_NS + 'versionName'))


def dex_facts(data):
    require(len(data) >= 112 and re.fullmatch(rb'dex\n0(?:3[5-9]|40)\x00', data[:8]), 'Unsupported DEX header')
    uint = lambda offset: struct.unpack_from('<I', data, offset)[0]
    require(uint(32) == len(data) and uint(36) == 112 and uint(40) == 0x12345678, 'DEX size/header/endian mismatch')
    require(data[12:32] == hashlib.sha1(data[32:]).digest(), 'DEX SHA-1 mismatch')
    require(uint(8) == zlib.adler32(data[12:]) & 0xffffffff, 'DEX Adler-32 mismatch')
    for count_at, offset_at, width in ((56, 60, 4), (64, 68, 4), (72, 76, 12),
                                       (80, 84, 8), (88, 92, 8), (96, 100, 32)):
        count, offset = uint(count_at), uint(offset_at)
        require((count == 0 and offset == 0) or
                (offset >= 112 and offset % 4 == 0 and offset + count * width <= len(data)), 'DEX table bounds mismatch')
    require(uint(88) <= 65535, 'DEX method reference limit exceeded')
    return dict(sha256=sha(data), bytes=len(data), format=data[:7].decode('ascii'),
                classCount=uint(96), methodReferenceCount=uint(88), methodReferenceLimit=65535,
                methodReferenceHeadroom=65535 - uint(88), internalChecksumsVerified=True)


def decode_symbols(encoded, *, char_limit=0x4000000, entry_limit=1000000, encoded_limit=0x800000):
    """Compare optional declarations using Java BufferedReader CR/LF line semantics."""
    if encoded is None or encoded == '':
        return set()
    require(isinstance(encoded, str) and len(encoded) <= encoded_limit, 'Encoded symbol declaration exceeds limit')
    # Java's basic Base64 decoder accepts omitted final padding, but no whitespace.
    padded = encoded if '=' in encoded else encoded + '=' * (-len(encoded) % 4)
    compressed = base64.b64decode(padded, validate=True)
    result, characters = set(), 0
    with io.TextIOWrapper(gzip.GzipFile(fileobj=io.BytesIO(compressed)), encoding='utf-8',
                          errors='replace', newline=None) as reader:
        while True:
            line = reader.readline(char_limit + 2)
            if not line:
                break
            if line.endswith('\n'):
                line = line[:-1]
            characters += len(line.encode('utf-16-le')) // 2 + 1
            require(characters <= char_limit and len(result) < entry_limit, 'Decoded symbol declaration exceeds limit')
            if line:
                result.add(line)
    return result


def read_package(path, digest, host):
    require(file_sha(path) == digest, 'Pinned input SHA-256 mismatch: ' + path.name)
    members, retained = {}, {}
    keep = {'AndroidManifest.xml', 'assets/koreplay/protection.json'} if host else {'plugin.json'}
    with zipfile.ZipFile(path) as archive:
        for entry in archive_members(archive):
            data = archive.read(entry)  # Reading the bytes also verifies each ZIP CRC.
            row = dict(bytes=len(data), sha256=sha(data))
            require(len(data) == entry.file_size, 'ZIP member size mismatch: ' + entry.filename)
            if host and re.fullmatch(r'classes(?:[2-9]|[1-9][0-9]+)?\.dex', entry.filename):
                row.update(dex=dex_facts(data))
            members[entry.filename] = row
            if entry.filename in keep:
                retained[entry.filename] = data
    manifest = json_object(retained['assets/koreplay/protection.json' if host else 'plugin.json'])
    identity = android_identity(retained['AndroidManifest.xml']) if host else {
        key: manifest.get(key) for key in ('applicationId', 'schema', 'pluginId', 'pluginVersion',
                                         'builtWithHostVersion', 'abis', 'variant')}
    return dict(path=str(path), sha256=digest, bytes=path.stat().st_size,
                memberCount=len(members), identity=identity, members=members, manifest=manifest)


def member_delta(current, upstream):
    a, b = set(current), set(upstream)
    changed = sorted(name for name in a & b if current[name]['sha256'] != upstream[name]['sha256'])
    return dict(currentCount=len(a), upstreamCount=len(b),
                added=[dict(path=n, **upstream[n]) for n in sorted(b - a)],
                removed=[dict(path=n, **current[n]) for n in sorted(a - b)],
                changed=[dict(path=n, current=current[n], upstream=upstream[n]) for n in changed],
                unchangedCount=len(a & b) - len(changed))


def symbol_delta(current, upstream):
    added, removed = sorted(upstream - current), sorted(current - upstream)
    return dict(currentCount=len(current), upstreamCount=len(upstream),
                addedCount=len(added), removedCount=len(removed), added=added, removed=removed)


def declaration_matrix(hosts, uis):
    matrix = {}
    for host_label, host in hosts.items():
        system = host['pluginSystem']
        exports, resources = decode_symbols(system['exports']), decode_symbols(system.get('resources'))
        for ui_label, ui in uis.items():
            compat = ui['compatibility']
            missing_host = decode_symbols(compat['imports'].get('host')) - exports
            missing_ui = decode_symbols(system['imports'].get(ui['pluginId'])) - decode_symbols(compat['exports'])
            missing_resources = decode_symbols(compat.get('resources')) - resources
            matrix[host_label + 'Host_' + ui_label + 'Ui'] = dict(
                applicationIdMatches=host['applicationId'] == ui['applicationId'],
                signerMatches=host['signerSha256'] == ui['signerSha256'],
                keyIdMatches=system['keyId'] == compat['keyId'],
                hostApiInRange=compat['hostApiMin'] <= system['hostApi'] <= compat['hostApiMax'],
                pluginApiMatches=system['apis'].get(ui['pluginId']) == compat['pluginApi'],
                missingHostSymbolCount=len(missing_host), missingUiSymbolCount=len(missing_ui),
                missingResourceCount=len(missing_resources), missingHostSymbols=sorted(missing_host),
                missingUiSymbols=sorted(missing_ui), missingResources=sorted(missing_resources))
    return matrix


def self_checks():
    checks = []
    def passed(name, action):
        action()
        checks.append(dict(name=name, status='PASS'))
    def equals(actual, expected):
        require(actual == expected, 'Self-check result mismatch')
    def rejected(action):
        try:
            action()
        except (ValueError, OSError, EOFError, binascii.Error, zipfile.BadZipFile):
            return
        raise ValueError('Negative self-check was accepted')
    pack = lambda raw: base64.b64encode(gzip.compress(raw, mtime=0)).decode('ascii')
    passed('declarations-java-lines-spaces-and-unicode', lambda: equals(
        decode_symbols(pack('A\r\nB\rC\n A \n\t\n\nΩ\u2028X\n'.encode())), {'A', 'B', 'C', ' A ', '\t', 'Ω\u2028X'}))
    passed('declarations-missing-padding-and-invalid-utf8', lambda: equals(
        decode_symbols(pack(b'\xff\n').rstrip('=')), {'\ufffd'}))
    passed('declarations-empty-optional', lambda: equals(decode_symbols(''), set()))
    for name, action in (
        ('declarations-malformed-base64', lambda: decode_symbols('!')),
        ('declarations-not-gzip', lambda: decode_symbols(base64.b64encode(b'plain').decode())),
        ('declarations-truncated-gzip', lambda: decode_symbols(pack(b'A\n')[:-4])),
        ('declarations-encoded-limit', lambda: decode_symbols(pack(b'A\n'), encoded_limit=1)),
        ('declarations-utf16-character-limit', lambda: decode_symbols(pack('😀\n'.encode()), char_limit=2)),
        ('declarations-duplicate-after-entry-limit', lambda: decode_symbols(pack(b'A\nA\n'), entry_limit=1)),
        ('duplicate-json-key', lambda: json_object(b'{"a":1,"a":2}')),
    ):
        passed(name, lambda action=action: rejected(action))
    def duplicate_zip():
        stream = io.BytesIO()
        with warnings.catch_warnings():
            warnings.simplefilter('ignore', UserWarning)
            with zipfile.ZipFile(stream, 'w') as archive:
                archive.writestr('same', b'a')
                archive.writestr('same', b'b')
        with zipfile.ZipFile(io.BytesIO(stream.getvalue())) as archive:
            archive_members(archive)
    passed('duplicate-zip-member', lambda: rejected(duplicate_zip))
    dex = bytearray(112)
    dex[:8] = b'dex\n035\0'
    struct.pack_into('<III', dex, 32, len(dex), 112, 0x12345678)
    dex[12:32] = hashlib.sha1(dex[32:]).digest()
    struct.pack_into('<I', dex, 8, zlib.adler32(dex[12:]) & 0xffffffff)
    passed('dex-valid-minimal-header', lambda: equals(dex_facts(dex)['methodReferenceCount'], 0))
    tampered = bytearray(dex)
    tampered[-1] ^= 1
    passed('dex-tampered-body', lambda: rejected(lambda: dex_facts(tampered)))
    bad_table = bytearray(dex)
    struct.pack_into('<II', bad_table, 88, 65536, 112)
    bad_table[12:32] = hashlib.sha1(bad_table[32:]).digest()
    struct.pack_into('<I', bad_table, 8, zlib.adler32(bad_table[12:]) & 0xffffffff)
    passed('dex-invalid-table-bounds', lambda: rejected(lambda: dex_facts(bad_table)))
    example = {'a': {'sha256': sha(b'a'), 'bytes': 1}}
    changed = {'a': {'sha256': sha(b'b'), 'bytes': 1}, 'b': {'sha256': sha(b'c'), 'bytes': 1}}
    passed('resource-delta-detects-added-and-same-size-change', lambda: equals(
        [len(member_delta(example, changed)[k]) for k in ('added', 'removed', 'changed')], [1, 0, 1]))
    record = {'checks': []}
    check(record, 'negative', 'changed-sha', 'pinned-sha')
    passed('gate-reports-failed-pin', lambda: equals(record['checks'][0]['status'], 'FAIL'))
    return checks


def evaluate(report):
    from loguru import logger
    logger.disable('androguard')
    parser_version = version('androguard')
    report['tools'] = dict(python=sys.version.split()[0], androguard=parser_version)
    check(report, 'androguard-version', parser_version, '4.1.4')
    report['selfChecks'] = self_checks()
    packages = {}
    for label, (path, digest) in INPUTS.items():
        package = read_package(path, digest, label.endswith('Host'))
        packages[label] = package
        report['inputs'][label] = {k: package[k] for k in ('path', 'sha256', 'bytes', 'memberCount', 'identity')}
        check(report, label + '-sha256', file_sha(path), digest)
        manifest = package['manifest']
        branch = 'current' if label.startswith('current') else 'upstream'
        check(report, label + '-declared-signer', manifest['signerSha256'], SIGNERS[branch])
        certificate = base64.b64decode(manifest['signingCertificate'], validate=True)
        check(report, label + '-certificate-digest', sha(certificate), SIGNERS[branch])
    for branch, code in (('current', 10009), ('upstream', 10010)):
        label = branch + 'Host'
        package, ui = packages[label], packages[branch + 'Ui']
        application = 'com.koreplay.ownapp' if branch == 'current' else 'com.koreplay.mobile'
        expected_identity = dict(applicationId=application, versionCode=code, versionName='1.6.0')
        check(report, label + '-binary-identity', package['identity'], expected_identity)
        check(report, label + '-protection-identity', {k: package['manifest'][k] for k in expected_identity}, expected_identity)
        check(report, label + '-declared-abis', sorted(package['manifest']['abis']), ['arm64-v8a', 'armeabi-v7a'])
        check(report, branch + 'Ui-identity', ui['identity'], dict(applicationId=application, schema=2, pluginId='ui',
              pluginVersion='1.0.26' if branch == 'current' else '1.0.12', builtWithHostVersion=code,
              abis=['arm64-v8a'], variant='universal'))
        check(report, branch + 'Ui-archive-members', sorted(ui['members']), ['payload.kpg', 'plugin.json', 'plugin.sig'])
        payload = ui['manifest']['payload']
        check(report, branch + 'Ui-payload-integrity', ui['members'][payload['path']],
              dict(bytes=payload['size'], sha256=payload['sha256']))
        check(report, branch + 'Ui-guard-digest', ui['manifest']['guardSha256'], NATIVE_PINS['lib/arm64-v8a/libmobile_guard.so'])
        dexes = {name: row['dex'] for name, row in package['members'].items() if 'dex' in row}
        report['dex'][label] = dexes
        check(report, label + '-dex-members', sorted(dexes), sorted(DEX_PINS[label]))
        for name, (digest, classes, methods) in DEX_PINS[label].items():
            facts = dexes[name]
            check(report, label + '-' + name, [facts['sha256'], facts['classCount'], facts['methodReferenceCount']],
                  [digest, classes, methods])
        native = {name: row for name, row in package['members'].items() if name.startswith('lib/') and name.endswith('.so')}
        report['native'][label] = native
        check(report, label + '-native-members', {name: row['sha256'] for name, row in native.items()}, NATIVE_PINS)
        listed = {row['path']: row for row in package['manifest']['files']}
        check(report, label + '-native-protection-records',
              {name: dict(bytes=listed[name]['size'], sha256=listed[name]['sha256']) for name in native}, native)
    check(report, 'upstream-asset-sizes', [packages['upstreamHost']['bytes'], packages['upstreamUi']['bytes']], [16566374, 5121321])
    old, new = packages['currentHost']['members'], packages['upstreamHost']['members']
    report['archiveDelta'] = member_delta(old, new)
    resource = lambda name: name == 'resources.arsc' or name.startswith('res/')
    report['resourceDelta'] = member_delta({n: r for n, r in old.items() if resource(n)},
                                         {n: r for n, r in new.items() if resource(n)})
    delta = report['resourceDelta']
    check(report, 'resource-member-delta', {k: [r['path'] for r in delta[k]] for k in ('added', 'removed', 'changed')},
          dict(added=RESOURCE_ADDED, removed=[], changed=['resources.arsc']))
    check(report, 'resource-member-counts', [delta['currentCount'], delta['upstreamCount'], delta['unchangedCount']], [651, 656, 650])
    delta = report['archiveDelta']
    check(report, 'archive-member-delta-counts', [len(delta[k]) for k in ('added', 'removed', 'changed')] + [delta['unchangedCount']], [7, 2, 8, 794])
    hosts = {b: packages[b + 'Host']['manifest'] for b in ('current', 'upstream')}
    uis = {b: packages[b + 'Ui']['manifest'] for b in ('current', 'upstream')}
    matrix = declaration_matrix(hosts, uis)
    old_imports, new_imports = (uis[b]['compatibility']['imports'] for b in ('current', 'upstream'))
    imports = {provider: symbol_delta(decode_symbols(old_imports.get(provider)), decode_symbols(new_imports.get(provider)))
               for provider in sorted(set(old_imports) | set(new_imports))}
    resources = symbol_delta(*(decode_symbols(hosts[b]['pluginSystem'].get('resources')) for b in ('current', 'upstream')))
    report['declarations'] = dict(matrix=matrix, uiImports=imports, hostResources=resources,
                                format='Base64 + GZIP UTF-8; CR/LF readLine, exact nonempty lines, no trimming')
    for left in ('current', 'upstream'):
        for right in ('current', 'upstream'):
            name = left + 'Host_' + right + 'Ui'
            row = matrix[name]
            same = left == right
            check(report, name + '-identity-and-api', [row[k] for k in ('applicationIdMatches', 'signerMatches', 'keyIdMatches', 'hostApiInRange', 'pluginApiMatches')],
                  [same, same, same, True, True])
            count = 0 if same else (42 if left == 'current' else 7)
            check(report, name + '-declared-gaps', [row[k] for k in ('missingHostSymbolCount', 'missingUiSymbolCount', 'missingResourceCount')], [count, 0, 0])
    check(report, 'media3-import-delta', [imports['media3'][k] for k in ('currentCount', 'upstreamCount', 'addedCount', 'removedCount')], [27, 35, 8, 0])
    check(report, 'own-mpv-import-delta', [imports['mpv'][k] for k in ('currentCount', 'upstreamCount', 'addedCount', 'removedCount')], [22, 0, 0, 22])
    report['notes'] = [
        'The upstream primary DEX has 65535 method references and zero headroom; this is an accepted pinned input fact, not spare capacity for merging.',
        'Own-to-upstream differences include the existing Own changes; this is not a clean two-official-release delta.',
        'Cross-branch 42/7 missing host symbols and identity differences are expected migration work, not a compatible combination.',
        'Resource comparison covers archive paths/bytes and declared resource sets, not resource-table ID or rendering semantics.',
    ]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report', type=Path, default=OUTPUT / 'static-gate.json', help='New JSON report under the build.13 evidence directory')
    parser.add_argument('--self-test', action='store_true', help='Run only in-memory parser/gate self-checks; write no files')
    args = parser.parse_args(argv)
    if args.self_test:
        tests = self_checks()
        print(json.dumps(dict(status='PASS', selfCheckCount=len(tests), checks=tests), ensure_ascii=False, indent=2))
        return 0
    destination = args.report.resolve()
    require(OUTPUT.resolve() in destination.parents and destination.suffix == '.json', 'Report must be a JSON file under ' + str(OUTPUT))
    require(not destination.exists(), 'Report must be new: ' + str(destination))
    report = dict(schemaVersion=1, status='FAIL', scope='Fixed-input static gate; PASS means expected snapshot/deltas verified, not runtime compatibility.',
                  deviceTestsExecuted=False, payloadDecrypted=False, signaturesVerified=False,
                  scriptSha256=file_sha(Path(__file__)), inputs={}, dex={}, native={}, checks=[])
    try:
        evaluate(report)
        report['status'] = 'PASS' if all(row['status'] == 'PASS' for row in report['checks']) else 'FAIL'
    except Exception as error:
        report['error'] = dict(type=type(error).__name__, message=str(error))
    report['checkCount'] = len(report['checks'])
    report['selfCheckCount'] = len(report.get('selfChecks', []))
    report['failedChecks'] = [row['name'] for row in report['checks'] if row['status'] != 'PASS']
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open('x', encoding='utf-8') as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2)
        stream.write('\n')
    print(json.dumps(dict(status=report['status'], checkCount=report['checkCount'], selfCheckCount=report['selfCheckCount'],
                          failedChecks=report['failedChecks'], error=report.get('error'), report=str(destination)), ensure_ascii=False))
    return 0 if report['status'] == 'PASS' else 1


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (ValueError, OSError) as error:
        print('BUILD13_STATIC_GATE_FAILED: ' + str(error), file=sys.stderr)
        raise SystemExit(1)
