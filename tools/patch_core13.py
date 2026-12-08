#!/usr/bin/env python3
"""Merge six verified Own routing methods into the authenticated build.13 core.

No APK/plugin packaging, signing, installed-app access, or manifest edits occur.
The upstream DEX supplies every class and declaration. Only identity literals and
six method bodies differ; unrelated upstream additions and removals survive.
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import struct
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'mpv-channel')]
from rewrite_dex import patch_smali
from package_subtitles import dex_facts

INPUT_SHA = {
    'original': '37626c5ab1faf9e43d6412f07f35544231f4193dc065a7473f97976e94e4bb3f',
    'own': 'c33ce020779b18c1e95860dc74c84bf5c8c2f72cb208663247365086f0083fef',
    'upstream': '2d0d7e14d7c05a28355123b9f07d7fc409cbefab858f9ddcba3713bc6e197e29',
}
PREFIX = 'com/github/tvbox/osc/'
EXPECTED_METHODS = {
    PREFIX + 'util/PlayerHelper.smali': {
        'getPlayersInfo()Ljava/util/HashMap;',
        'updateCfg(Lxyz/doikki/videoplayer/player/VideoView;)V',
        'updateCfg(Lxyz/doikki/videoplayer/player/VideoView;Lorg/json/JSONObject;I)V',
    },
    PREFIX + 'bean/LivePlayerManager.smali': {
        'changeLivePlayerType(Lxyz/doikki/videoplayer/player/VideoView;I)V',
        'getLivePlayerType()I',
        'switchLivePlayer(Lxyz/doikki/videoplayer/player/VideoView;)Z',
    },
}
METHOD = re.compile(r'^\.method [^\n]+\n.*?^\.end method$', re.M | re.S)
TRACK_CLASSES = [PREFIX + 'player/' + name + '.smali' for name in ('TrackInfo', 'TrackInfoBean')]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def text_sha(text):
    return digest(text.encode('utf-8'))


def methods(text):
    matches = list(METHOD.finditer(text))
    result = {m.group().splitlines()[0].split()[-1]: m for m in matches}
    require(len(result) == len(matches) == len(re.findall(r'^\.method\b', text, re.M)) ==
            len(re.findall(r'^\.end method\b', text, re.M)), 'Duplicate or incomplete Smali method')
    return result


def merge_class(original, own, upstream):
    """Keep the upstream class shell and non-conflicting methods byte for byte."""
    before, ours, theirs = (methods(t) for t in (original, own, upstream))
    require(before.keys() == ours.keys(), 'Own method declarations added or removed')
    require(METHOD.sub('', original) == METHOD.sub('', own), 'Own non-method content changed')
    changed = {}
    for identity in sorted(before):
        old, new = before[identity].group(), ours[identity].group()
        if old == new:
            continue
        require(old.splitlines()[0] == new.splitlines()[0], 'Own method declaration changed: ' + identity)
        require(identity in theirs, 'Upstream removed Own target: ' + identity)
        current = theirs[identity].group()
        require(current in (old, new), 'Three-way method conflict: ' + identity)
        changed[identity] = new
    merged = METHOD.sub(lambda m: changed.get(m.group().splitlines()[0].split()[-1], m.group()), upstream)
    return merged, changed


def read_tree(tree):
    result = {}
    for path in sorted(tree.rglob('*.smali')):
        require(path.is_file() and not path.is_symlink(), 'Smali must be a regular file: ' + str(path))
        name = path.relative_to(tree).as_posix()
        text = path.read_text(encoding='utf-8')
        owners = [row.split()[-1] for row in re.findall(r'^\.class ([^\n]+)$', text, re.M)]
        require(owners == ['L' + name[:-6] + ';'], 'Smali class/path mismatch: ' + name)
        methods(text)
        result[name] = text
    require(result, 'Empty Smali tree: ' + str(tree))
    return result


def normalize_tree(tree, signer):
    result, counts = {}, Counter()
    for name, text in tree.items():
        result[name], changed = patch_smali(text, signer)
        counts.update(changed)
    return result, dict(counts)


def merge_trees(original, own, upstream):
    require(original.keys() == own.keys(), 'Pinned Own core class set changed')
    merged, changed = dict(upstream), {}
    for name in sorted(original):
        if original[name] == own[name]:
            continue
        require(name in upstream, 'Upstream removed changed Own class: ' + name)
        merged[name], bodies = merge_class(original[name], own[name], upstream[name])
        if bodies:
            changed[name] = set(bodies)
    require(changed == EXPECTED_METHODS, 'Own routing change set differs from the six reviewed methods')
    for name in TRACK_CLASSES:
        require(original[name] == own[name] == upstream[name], 'Track API/body drift: ' + name)
    return merged, changed


def verify_readback(expected, actual):
    require(expected.keys() == actual.keys(), 'Actual DEX class set differs from staged sources')
    drift = sorted(name for name in expected if expected[name] != actual[name])
    require(not drift, 'Actual DEX Smali body differs: ' + ', '.join(drift[:8]))


def checked_inputs(inputs_dir):
    record_path = inputs_dir / 'input-record.json'
    record = json.loads(record_path.read_text(encoding='utf-8'))
    require(record.get('status') == 'PASS', 'Payload authentication preparation did not pass')
    result = {}
    for branch, expected in INPUT_SHA.items():
        path = inputs_dir / (branch + '-core/classes.dex')
        require(path.is_file() and digest(path.read_bytes()) == expected, 'Pinned core input changed: ' + branch)
        row = record['payloads'][branch + '-core']
        require(row.get('dexSha256') == expected and row.get('aesGcmVerified') is True and
                row.get('rsa_signature', row.get('rsaSignatureVerified')) is True,
                'Core authentication record differs: ' + branch)
        result[branch] = path
    return result, {'path': str(record_path), 'sha256': digest(record_path.read_bytes())}


def build_dex(ctx, inputs_dir):
    """Return (DEX bytes, report); ctx.work is this component's exclusive directory."""
    inputs_dir, work = Path(inputs_dir).resolve(), Path(ctx.work).resolve()
    inputs, preparation = checked_inputs(inputs_dir)
    require(not (inputs_dir == work or inputs_dir.is_relative_to(work)), 'Work overlaps authenticated inputs')
    destinations = [work / (name + '-smali') for name in (*INPUT_SHA, 'merged', 'readback')]
    output = work / 'classes.dex'
    require(not output.exists() and all(not p.exists() for p in destinations), 'Core output paths must be fresh')
    signer_path = Path(ctx.archive) / 'signer-public.json'
    signer = json.loads(signer_path.read_text(encoding='utf-8'))['certificate_sha256']
    patch_smali('', signer)
    source_paths = [Path(__file__).resolve(), ROOT / 'rewrite_dex.py', ROOT / 'binary_patch.py',
                    ROOT / 'mpv-channel/package_subtitles.py', ROOT / 'verify_dex_order.py']
    source_hashes = {str(p.relative_to(ROOT)): digest(p.read_bytes()) for p in source_paths}
    tools = {name: {'path': str(ctx.tools[name]), 'sha256': digest(Path(ctx.tools[name]).read_bytes())}
             for name in ('smali', 'baksmali')}
    for name, row in tools.items():
        require(row['sha256'] == ctx.manifest['tools'][name]['sha256'], 'Pinned core tool changed: ' + name)
    work.mkdir(parents=True, exist_ok=True)
    start_command = len(ctx.commands)
    trees, identity_counts = {}, {}
    for branch, dex in inputs.items():
        tree = work / (branch + '-smali')
        ctx.run([ctx.tools['baksmali'], 'disassemble', '-a', '26', '-j', '2', '-o', tree, dex],
                'core13-disassemble-' + branch, expected=0)
        trees[branch], identity_counts[branch] = normalize_tree(read_tree(tree), signer)
    original, own, upstream = (trees[name] for name in INPUT_SHA)
    merged, changed = merge_trees(original, own, upstream)
    staged = work / 'merged-smali'
    for name, text in merged.items():
        path = staged / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')
    ctx.run([ctx.tools['smali'], 'assemble', '-a', '26', '-j', '2', '-o', output, staged],
            'core13-assemble', expected=0)
    blob = output.read_bytes()
    before, after = dex_facts(inputs['upstream'].read_bytes(), 'upstream-core'), dex_facts(blob, 'own-core13')
    require(before['symbols'] == after['symbols'], 'Core13 changed an upstream DEX declaration')
    budget = {name: struct.unpack_from('<I', blob, offset)[0] for name, offset in
              (('types', 64), ('protos', 72), ('fields', 80), ('methods', 88), ('classes', 96))}
    require(all(count <= 65536 for count in budget.values()), 'Core13 exceeds DEX identifier budget')
    readback = work / 'readback-smali'
    ctx.run([ctx.tools['baksmali'], 'disassemble', '-a', '26', '-j', '2', '-o', readback, output],
            'core13-readback', expected=0)
    actual = read_tree(readback)
    verify_readback(merged, actual)
    for path, expected in source_hashes.items():
        require(digest((ROOT / path).read_bytes()) == expected, 'Core build source changed: ' + path)
    checked_inputs(inputs_dir)
    upstream_changed = sorted(name for name in original.keys() & upstream.keys() if original[name] != upstream[name])
    upstream_added = sorted(upstream.keys() - original.keys())
    preserved = upstream_changed + upstream_added
    require(all(actual[name] == upstream[name] for name in preserved), 'Core lost an upstream change')
    required = {
        PREFIX + 'cache/VodCollectDao.smali': ['observeAll()Landroidx/lifecycle/LiveData;',
            'observeSaved(Ljava/lang/String;Ljava/lang/String;)Landroidx/lifecycle/LiveData;'],
        PREFIX + 'cache/RoomDataManger.smali': ['setVodCollect(Ljava/lang/String;Lcom/github/tvbox/osc/bean/VodInfo;Z)V'],
        PREFIX + 'mobile/ui/theme/SystemBarIconsKt.smali': [
            'SystemBarIconApplier(ZLkotlin/jvm/functions/Function2;Landroidx/compose/runtime/Composer;I)V',
            'SystemBarIconClaim(ZZLcom/github/tvbox/osc/mobile/ui/theme/SystemBarIconPriority;Landroidx/compose/runtime/Composer;II)V'],
        PREFIX + 'mobile/ui/theme/SystemBarVisibilityKt.smali': ['HideSystemBars(Landroidx/compose/runtime/Composer;I)V'],
    }
    for name, signatures in required.items():
        require(set(signatures) <= methods(actual[name]).keys(), 'Required upstream interface missing: ' + name)
    changes = []
    for name, identities in changed.items():
        versions = {branch: methods(trees[branch][name]) for branch in INPUT_SHA}
        current = methods(actual[name])
        for identity in sorted(identities):
            changes.append({'class': 'L' + name[:-6] + ';', 'method': identity,
                            **{branch + 'MethodSha256': text_sha(rows[identity].group()) for branch, rows in versions.items()},
                            'candidateMethodSha256': text_sha(current[identity].group()),
                            'bodyMatchesOwn': current[identity].group() == versions['own'][identity].group(),
                            'upstreamMethodWasUnchanged': versions['original'][identity].group() == versions['upstream'][identity].group()})
    report = {
        'status': 'PASS', 'artifact': str(output), 'dexSha256': digest(blob), 'bytes': len(blob),
        'inputDexSha256': INPUT_SHA, 'preparation': preparation, 'signerSha256': signer,
        'sourceSha256': source_hashes, 'tools': tools, 'identityLiteralChanges': identity_counts,
        'methodMigrations': changes, 'migratedMethodCount': len(changes),
        'changedClassCount': len(changed), 'ownOnlyClasses': [],
        'classCounts': {**{name: len(tree) for name, tree in trees.items()}, 'candidate': len(actual)},
        'upstreamAddedClasses': upstream_added, 'upstreamRemovedClasses': sorted(original.keys() - upstream.keys()),
        'upstreamChangedClasses': upstream_changed,
        'preservedUpstreamClassSha256': {name: text_sha(actual[name]) for name in preserved},
        'trackClasses': {name: {'sha256': text_sha(actual[name]), 'allThreeInputsAndCandidateEqual': True} for name in TRACK_CLASSES},
        'requiredUpstreamInterfaces': required,
        'budget': budget, 'allUpstreamDeclarationsPreserved': True,
        'allUpstreamBodiesOutsideSixMethodsPreserved': True, 'fullSmaliReadbackMatches': True,
        'introducedReferences': sorted(after['references'] - before['references']),
        'removedReferences': sorted(before['references'] - after['references']),
        'commands': [dict(row) for row in ctx.commands[start_command:]],
        'deviceTestsExecuted': False, 'privateSigningKeysRead': False,
        'limitations': ['Static DEX assembly/readback only; no Android/ART playback or device test.',
            'Core Room observers return LiveData; UI Flow adapters are outside this module.',
            'TrackInfo and TrackInfoBean are unchanged in all three inputs; UI track selection is a separate migration.',
            'Manifest exports/imports and external MPV/OpenPlayers provider closure are integrated by the packaging stage.'],
    }
    return blob, report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inputs', type=Path, default=Path('/tmp/rev-kore-build13-inputs'))
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--config', type=Path)
    args = parser.parse_args(argv)
    work, report_path = args.work.resolve(), args.report.resolve()
    require(work.parent == Path('/tmp').resolve() and work.name.startswith('rev-kore-core13-'),
            'CLI work must be a fresh /tmp/rev-kore-core13-* directory')
    require(not work.exists() and not report_path.exists(), 'Work/report already exists')
    require(report_path == ROOT / 'out/upstream-build13-20261207/core13' / report_path.name,
            'CLI report belongs in out/upstream-build13-20261207/core13/')
    import build as driver
    settings = driver.load_settings(args.config)
    ctx = driver.Context(settings, work, work / 'unused-output')
    _, report = build_dex(ctx, args.inputs)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({key: report[key] for key in ('status', 'artifact', 'dexSha256', 'migratedMethodCount', 'budget')}, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
