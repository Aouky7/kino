#!/usr/bin/env python3
"""Build two Own host13 DEX files from official build.13 plus current source overlays.

build_dex(ctx, inputs_dir) is the integration seam. APK resources, authenticated
core/plugin resealing and final APK signing belong to the caller.
"""
from __future__ import annotations

import argparse
from contextlib import redirect_stdout
import gc
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import build as driver
import build_host as host
import migrate_host13 as probe
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'mpv-channel'))
sys.path.insert(0, str(ROOT / 'mpv-channel/open-plugins'))
from rewrite_dex import patch_smali
from package_subtitles import public_abi
from patch_no_seed import patch_empty_startup

OWN_SIGNER = 'dc00781f56d0d448d54a156594604a5866a254cd06b0a31bcf7164c2c504579d'
OWN_PACKAGE = 'com.koreplay.ownapp'
UPSTREAM_PACKAGE = 'com.koreplay.mobile'
UPSTREAM_SIGNER = 'ce52c0dd685aca367dfaff9d372de688760a72a38f13e895e9bcbde431326bf9'
NATIVE = 'Lcom/github/tvbox/osc/mobile/security/NativeIdentity;'
GUARD = 'Lcom/github/tvbox/osc/security/ExecutionGuard;'
POLICY = GUARD[:-1] + '$Policy;'
MAIN = 'Lcom/github/tvbox/osc/mobile/MainActivity;'
MOBILE_APP = 'Lcom/github/tvbox/osc/mobile/MobileApp;'
VIDEO_VIEW = 'Lxyz/doikki/videoplayer/player/VideoView;'
RESTORED = {NATIVE, GUARD, POLICY}
OVERLAYS = probe.OVERLAYS | RESTORED
METHOD = re.compile(r'^\.method [^\n]* ([^ \n]+)\n.*?^\.end method[ \t]*$', re.M | re.S)
require = host._require


def method_block(text, identity):
    matches = [match for match in METHOD.finditer(text) if match.group(1) == identity]
    require(len(matches) == 1, 'Expected one method: ' + identity)
    return matches[0]


def patch_bootstrap_version(text):
    method = method_block(text, 'install(Landroid/content/Context;)V')
    body = method.group()
    pattern = r'(?m)^([ \t]*const-wide(?:/16|/32)?\s+[vp]\d+,\s*)(?:0x2719|10009)([ \t]*)$'
    body, wide = re.subn(pattern, r'\g<1>0x271a\2', body)
    stamp = body.count('":10009"')
    require(wide == 1 and stamp == 1, 'Expected exactly the old version check and hostStamp suffix')
    body = body.replace('\":10009\"', '\":10010\"', 1)
    require('10009' not in body and '0x2719' not in body, 'Old version remains in Bootstrap install')
    return text[:method.start()] + body + text[method.end():], {'versionCheck': wide, 'hostStamp': stamp}


def canonical_smali(text):
    """Canonicalize Smali while preserving executable and metadata semantics.

    Debug line/local directives and comment/whitespace placement are omitted.
    Catch directives, register/local-count declarations, labels and strings remain.
    Annotation payloads remain attached to class/field/method declarations; parameter
    annotations also retain their parameter register so binding changes are detected.
    """
    lines = text.splitlines()

    def clean(line):
        stripped = line.strip()
        if not stripped or stripped.startswith('#'):
            return None
        if (stripped.startswith(('.line ', '.local ', '.end local ', '.restart local ', '.source '))
                or stripped in {'.prologue', '.epilogue'}):
            return None
        parts = re.split(r'("(?:[^"\\]|\\.)*")', stripped)
        return ''.join(part if index % 2 else re.sub(r'\s+', ' ', part)
                       for index, part in enumerate(parts))

    def take_annotation(rows, index):
        require(rows[index].strip().startswith('.annotation '), 'Malformed Smali annotation')
        block = []
        while index < len(rows):
            row = clean(rows[index])
            require(row is not None, 'Blank/debug line inside annotation')
            block.append(row)
            index += 1
            if row == '.end annotation':
                return tuple(block), index
        raise ValueError('Unterminated Smali annotation')

    def annotations_and_body(rows):
        annotations, body, index = [], [], 0
        while index < len(rows):
            raw = rows[index]
            stripped = raw.strip()
            if stripped.startswith('.param '):
                parameter = re.match(r'^\.param\s+([vp]\d+)(?=,|\s|$)', stripped)
                register = parameter.group(1) if parameter else clean(raw)
                probe = index + 1
                while probe < len(rows) and (not rows[probe].strip() or rows[probe].lstrip().startswith('#')):
                    probe += 1
                if probe >= len(rows) or rows[probe].strip() != '.end param' and not rows[probe].strip().startswith('.annotation '):
                    index += 1
                    continue
                parameter_annotations, parameter_rows = [], []
                index = probe
                closed = False
                while index < len(rows):
                    parameter_row = rows[index]
                    if parameter_row.strip() == '.end param':
                        index += 1
                        closed = True
                        break
                    if parameter_row.strip().startswith('.annotation '):
                        annotation, index = take_annotation(rows, index)
                        parameter_annotations.append(annotation)
                    else:
                        value = clean(parameter_row)
                        if value is not None:
                            parameter_rows.append(value)
                        index += 1
                if parameter_annotations:
                    require(closed, 'Unterminated annotated Smali parameter')
                    body.append(('parameter', register, tuple(parameter_annotations), tuple(parameter_rows)))
                elif parameter_rows:
                    body.append(('parameter', register, (), tuple(parameter_rows)))
                continue
            if stripped.startswith('.annotation '):
                annotation, index = take_annotation(rows, index)
                annotations.append(annotation)
                continue
            row = clean(raw)
            if row is not None:
                body.append(row)
            index += 1
        return tuple(annotations), tuple(body)

    class_rows, fields, methods = [], [], []
    class_annotations = []
    index = 0
    while index < len(lines):
        raw = lines[index]
        stripped = raw.strip()
        if stripped.startswith('.field '):
            header = clean(raw)
            index += 1
            rows = []
            while index < len(lines) and not lines[index].strip().startswith(('.field ', '.method ')):
                if lines[index].strip() == '.end field':
                    index += 1
                    break
                rows.append(lines[index]); index += 1
            annotations, body = annotations_and_body(rows)
            require(not body, 'Unexpected executable content in field declaration')
            fields.append((header, annotations))
            continue
        if stripped.startswith('.method '):
            header = clean(raw)
            index += 1
            rows = []
            while index < len(lines):
                rows.append(lines[index])
                if lines[index].strip() == '.end method':
                    index += 1
                    break
                index += 1
            annotations, body = annotations_and_body(rows)
            methods.append((header, annotations, body))
            continue
        if stripped.startswith('.annotation '):
            annotation, index = take_annotation(lines, index)
            class_annotations.append(annotation)
            continue
        row = clean(raw)
        if row is not None and (row.startswith(('.class ', '.super ', '.implements '))):
            class_rows.append(row)
        index += 1
    return {'class': tuple(class_rows), 'annotations': tuple(class_annotations),
            'fields': tuple(fields), 'methods': tuple(methods)}


def smali_semantics_equal(left, right):
    return canonical_smali(left) == canonical_smali(right)


def declarations(text, owner):
    return host._screen_contract(text, owner)


def text_inventory(trees):
    result = {}
    for member, tree in trees.items():
        for path in sorted(tree.rglob('*.smali')):
            owner = 'L' + path.relative_to(tree).with_suffix('').as_posix() + ';'
            require(owner not in result, 'Duplicate owner in staged DEX files: ' + owner)
            result[owner] = (member, path, host._file_sha(path))
    return result


def disassemble(ctx, work, data, label, owners=None):
    dex = work / (label + '.dex')
    tree = work / (label + '-smali')
    dex.write_bytes(data)
    args = [ctx.tools['baksmali'], 'disassemble', dex, '-o', tree, '-j', '2']
    if owners:
        args += ['--classes', ','.join(sorted(owners))]
    host._run(ctx, args, 'host13-disassemble-' + label)
    return tree


def union_symbols(facts):
    return set().union(*(value['symbols'] for value in facts.values()))


def validate_public_abi(before, after):
    previous, current = public_abi(before), public_abi(after)
    missing = previous - current
    require(not missing, 'Official public ABI was removed or changed: ' + ', '.join(sorted(missing)[:8]))
    return {'officialPublicAbiPreserved': True, 'officialPublicSymbolCount': len(previous),
            'ownPublicSymbolAdditions': len(current - previous)}


def verify_own_identity(data):
    from loguru import logger
    logger.remove()
    from androguard.core.dex import DEX
    dex = DEX(data)
    cls = dex.get_class(NATIVE)
    require(cls is not None, 'Own NativeIdentity is absent')
    require(not any(method.get_access_flags() & 0x100 for method in cls.get_methods()),
            'NativeIdentity still declares a native method')
    seeds = [method for method in cls.get_methods() if method.get_name() == 'seedBundled']
    require(len(seeds) == 1 and seeds[0].get_code().get_bc().get_raw() == b'\x0e\x00',
            'NativeIdentity bundled seeding is active')
    require(not any('->seedBundled(' in instruction.get_output()
                    for method in cls.get_methods() for instruction in method.get_instructions()
                    if instruction.get_name().startswith('invoke-')), 'NativeIdentity still invokes bundled seeding')
    return {'nativeIdentityHasNoNativeMethods': True, 'bundledSeedingDisabled': True}


def inspect_versions(data, owner, method_name, expected_constants, expected_strings):
    from loguru import logger
    logger.remove()
    from androguard.core.dex import DEX
    dex = DEX(data)
    cls = dex.get_class(owner)
    require(cls is not None, 'Version owner is missing: ' + owner)
    methods = [method for method in cls.get_methods() if method.get_name() == method_name]
    require(len(methods) == 1, 'Version method is missing or ambiguous')
    rows = [(instruction.get_name(), instruction.get_output()) for instruction in methods[0].get_instructions()]
    numeric = [output.rsplit(', ', 1)[-1] for op, output in rows if op.startswith('const') and not op.startswith('const-string')]
    constants = sum(value in {'10010', '0x271a'} for value in numeric)
    old = any(value in {'10009', '0x2719'} for value in numeric)
    stamps = sum(':10010' in output for op, output in rows if op.startswith('const-string'))
    require(constants == expected_constants and stamps == expected_strings and not old,
            'Actual DEX version check/stamp differs from 10010: ' + owner)
    return {'numericVersionChecks': constants, 'hostStampSuffixes': stamps}


def prepared_inputs(inputs_dir, upstream, reference_path):
    directory = Path(inputs_dir).resolve()
    record_path = directory / 'input-record.json'
    record = json.loads(record_path.read_text())
    require(record['status'] == 'PASS', 'Prepared input record is not PASS')
    for member, data in upstream.items():
        require((directory / 'upstream-host' / member).read_bytes() == data,
                'Prepared host input differs from pinned official APK: ' + member)
    expected = {'upstream-core': '2d0d7e14d7c05a28355123b9f07d7fc409cbefab858f9ddcba3713bc6e197e29',
                'own-core': 'c33ce020779b18c1e95860dc74c84bf5c8c2f72cb208663247365086f0083fef'}
    checked = {}
    for name, sha in expected.items():
        row = record['payloads'][name]
        path = directory / name / 'classes.dex'
        require(row['dexSha256'] == sha == host._file_sha(path), 'Prepared core digest changed: ' + name)
        require(row.get('aesGcmVerified') is True, 'Prepared core lacks authenticated decryption evidence')
        source = probe.UPSTREAM_SHA if name == 'upstream-core' else host.REFERENCE_SHA
        require(host._file_sha(Path(row['source'])) == source, 'Prepared payload source changed: ' + name)
        checked[name] = {'path': str(path), 'sha256': sha}
    return {'directory': str(directory), 'recordSha256': host._file_sha(record_path),
            'cores': checked, 'referenceApk': str(reference_path)}


def build_dex(ctx, inputs_dir):
    """Return a JSON-compatible record and leave classes.dex/classes2.dex in ctx.out."""
    out = Path(ctx.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    targets = [out / name for name in (*probe.MEMBERS, 'host13-build.json')]
    require(not any(path.exists() for path in targets), 'Host13 DEX/report outputs must be new')
    settings = {name: getattr(ctx, name) for name in
                ('root', 'inputs', 'tools', 'libraries', 'archive', 'dex2jarLibraries', 'manifest')}
    reference_path = host._input(ctx, 'host')
    upstream_path = Path(ctx.inputs.get('host_upstream', ROOT / probe.UPSTREAM))
    report = {'schemaVersion': 1, 'status': 'building', 'versionCode': 10010,
              'applicationId': OWN_PACKAGE, 'signerSha256': OWN_SIGNER,
              'privateSigningKeysRead': False, 'apkProduced': False, 'deviceTestsExecuted': False,
              'limitations': ['DEX migration only; caller must rewrite resources and reseal the matching core/plugins.',
                              'Static DEX/ABI/readback gates are not Android or behavioral regression.']}
    command_start = len(ctx.commands)
    try:
        report['tools'] = probe.check_tools(settings)
        reference, ref_facts, ref_summary = probe.apk_input(reference_path, host.REFERENCE_SHA)
        upstream, up_facts, up_summary = probe.apk_input(upstream_path, probe.UPSTREAM_SHA)
        require(ref_summary['applicationId'] == OWN_PACKAGE and up_summary['versionCode'] == 10010,
                'Unexpected host identities')
        report['inputs'] = {'reference': ref_summary, 'official': up_summary,
                            'prepared': prepared_inputs(inputs_dir, upstream, reference_path)}
        sources = probe.source_inventory()
        report['sourceSha256'] = dict(sources, **{
            'tools/build_host13.py': host._file_sha(ROOT / 'tools/build_host13.py'),
            'rewrite_dex.py': host._file_sha(ROOT / 'rewrite_dex.py'),
            'mpv-channel/open-plugins/patch_no_seed.py': host._file_sha(ROOT / 'mpv-channel/open-plugins/patch_no_seed.py')})
        overlay, overlay_symbols = probe.compile_overlays(settings, reference, sources, report, log_dir=Path(ctx.work) / 'logs')
        overlay[host.BOOTSTRAP_OWNER], report['versionChanges'] = patch_bootstrap_version(overlay[host.BOOTSTRAP_OWNER])
        with tempfile.TemporaryDirectory(prefix='rev-kore-host13-final-') as temporary:
            work = Path(temporary).resolve()
            require(work.parent == Path(tempfile.gettempdir()).resolve(), 'Unexpected temporary root')
            with redirect_stdout(sys.stderr):
                own_tree = disassemble(ctx, work, reference['classes2.dex'], 'own-identity', RESTORED)
                trees = {member: disassemble(ctx, work, data, 'official-' + member.replace('.', '-'))
                         for member, data in upstream.items()}
            for owner in RESTORED:
                overlay[owner] = (own_tree / (owner[1:-1] + '.smali')).read_text()
            baseline = text_inventory(trees)
            mapping = probe.placement({owner: row[0] for owner, row in baseline.items()}, OVERLAYS, 'official')
            report['placement'] = mapping
            report['overlays'] = {owner: {'kind': 'currentSource' if owner in probe.OVERLAYS else 'fixedOwnIdentity',
                                         'sha256': probe.digest(text.encode()), 'member': mapping[owner]}
                                  for owner, text in sorted(overlay.items())}
            expected_symbols = overlay_symbols | {row for value in ref_facts.values() for row in value['symbols']
                                                  if host._owner(row) in RESTORED}
            changed = {}
            for owner, text in sorted(overlay.items()):
                if owner in baseline:
                    original = baseline[owner][1].read_text()
                    require(owner == NATIVE or declarations(original, owner)['class'] == declarations(text, owner)['class'],
                            'Overlay class hierarchy/access changed: ' + owner)
                path = trees[mapping[owner]] / (owner[1:-1] + '.smali')
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text)
                changed[owner] = 'overlay'
            main = baseline[MAIN][1]
            before = main.read_text()
            after = patch_empty_startup(before)
            require(declarations(before, MAIN) == declarations(after, MAIN), 'MainActivity declarations changed')
            main.write_text(after)
            changed[MAIN] = 'noUiPluginManager'
            literals = {}
            for owner, (_, path, _) in text_inventory(trees).items():
                before = path.read_text()
                after, counts = patch_smali(before, OWN_SIGNER)
                if counts:
                    require(declarations(before, owner) == declarations(after, owner),
                            'Identity literal rewrite changed a declaration: ' + owner)
                    path.write_text(after)
                    literals[owner] = counts
                    if owner not in changed:
                        changed[owner] = 'identityLiteralsOnly'
            final_tree = text_inventory(trees)
            untouched = set(baseline) - changed.keys()
            require(all(baseline[owner][2] == final_tree[owner][2] for owner in untouched),
                    'Non-target Smali changed')
            require(final_tree[MOBILE_APP][2] == baseline[MOBILE_APP][2]
                    and final_tree[VIDEO_VIEW][2] == baseline[VIDEO_VIEW][2], 'Official MobileApp/VideoView changed')
            report.update(identityLiteralChanges=literals, changedOwners=changed,
                          unchangedOfficialSmaliCount=len(untouched),
                          officialMobileAppPreserved=True, officialVideoViewPreserved=True)
            candidate = {}
            with redirect_stdout(sys.stderr):
                for member, tree in trees.items():
                    output = work / ('final-' + member)
                    host._run(ctx, [ctx.tools['smali'], 'assemble', tree, '-o', output, '-j', '2'],
                              'host13-final-' + member.replace('.', '-'))
                    candidate[member] = output.read_bytes()
            actual = {member: probe.facts(data, 'final/' + member) for member, data in candidate.items()}
            report['gates'] = probe.verify_candidate(up_facts, actual, OVERLAYS, expected_symbols, mapping)
            report['gates'].update(validate_public_abi(union_symbols(up_facts), union_symbols(actual)))
            report['gates'].update(verify_own_identity(candidate[mapping[NATIVE]]))
            report['versionReadback'] = {
                'bootstrap': inspect_versions(candidate[mapping[host.BOOTSTRAP_OWNER]], host.BOOTSTRAP_OWNER, 'install', 1, 1),
                'integrity': inspect_versions(candidate['classes2.dex'], 'Lcom/github/tvbox/osc/mobile/security/ReleaseIntegrity;',
                                             'initialize', 1, 0)}
            for member, data in candidate.items():
                require(UPSTREAM_PACKAGE.encode() not in data and UPSTREAM_SIGNER.encode() not in data,
                        'Official identity literal remains in final ' + member)
            for member, data in candidate.items():
                with redirect_stdout(sys.stderr):
                    readback = disassemble(ctx, work, data, 'readback-' + member.replace('.', '-'))
                for owner, (container, path, _) in final_tree.items():
                    if container != member:
                        continue
                    emitted = readback / (owner[1:-1] + '.smali')
                    require(emitted.is_file(), 'Final DEX Smali readback missing: ' + owner)
                    require(declarations(path.read_text(), owner) == declarations(emitted.read_text(), owner),
                            'Final DEX declaration readback differs: ' + owner)
                    require(smali_semantics_equal(path.read_text(), emitted.read_text()),
                            'Final DEX semantic readback differs: ' + owner)
            report['gates']['allFinalSmaliSemanticRoundtripVerified'] = True
            require(probe.source_inventory() == sources, 'Production sources changed during host13 migration')
            report['dex'] = {member: info['budget'] for member, info in actual.items()}
            for member, data in candidate.items():
                target = out / member
                target.write_bytes(data)
                require(host._file_sha(target) == report['dex'][member]['sha256'], 'Published DEX changed')
                report['dex'][member]['path'] = str(target)
            del actual
            gc.collect()
            require(work.parent == Path(tempfile.gettempdir()).resolve(), 'Unexpected cleanup root')
        report.update(status='PASS', temporarySmaliRemoved=True)
    except Exception as error:
        report.update(status='FAIL', error=type(error).__name__ + ': ' + str(error))
        raise
    finally:
        report.setdefault('commands', []).extend(ctx.commands[command_start:])
        (out / 'host13-build.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inputs', type=Path, default=Path('/tmp/rev-kore-build13-inputs'))
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args(argv)
    out = args.out.resolve()
    require(out.is_relative_to(ROOT / 'out/upstream-build13-20261207/host13'), 'CLI outputs belong in the dedicated host13 directory')
    settings = driver.load_settings()
    with tempfile.TemporaryDirectory(prefix='rev-kore-host13-driver-') as temporary:
        ctx = probe.ProbeContext(settings, Path(temporary) / 'commands', out)
        with redirect_stdout(sys.stderr):
            result = build_dex(ctx, args.inputs)
        print(json.dumps({'status': result['status'], 'dex': result['dex'], 'report': str(out / 'host13-build.json')}, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
