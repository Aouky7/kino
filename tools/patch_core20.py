#!/usr/bin/env python3
"""Phase-1 core20: official build.20 core with reviewed Own routing and branding.

The build.20 core changes 116 methods and 62 class sets, but its three-way
comparison with the Own release13 core reports zero conflicts:
out/upstream-build20-20261215/diff2-core.json has conflictCount 0.

So this module deliberately does NOT reuse tools/patch_core13.py's S1 pipeline.
It preserves the build.20 class tree and replaces six routing methods and three
branding methods in four classes, then proves the replacement by readback.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'tools'), str(ROOT / 'mpv-channel')]
from patch_core13 import METHOD, methods, normalize_tree, read_tree, require
import build20_config as cfg

EXPECTED_INPUTS = {
    'original': '37626c5ab1faf9e43d6412f07f35544231f4193dc065a7473f97976e94e4bb3f',
    'own': 'c33ce020779b18c1e95860dc74c84bf5c8c2f72cb208663247365086f0083fef',
    'upstream': '1b89aece56d97684e435fd4eb9d8c44ef31f19483b17e67055e7a01ee3132190',
}


def digest(data):
    import hashlib
    return hashlib.sha256(data).hexdigest()


def own_delta(original, own):
    """Own-only Core changes are measured against the v11 original, never build.13.

    tools/patch_core13.py keeps the Hotfix2 core on the v11 original, so the Own
    delta is (own vs original). build.13 itself differs from the original in 15
    further classes, and build.20 carries those upstream changes; treating them as
    Own changes would revert upstream work.
    """
    require(original.keys() == own.keys(), 'Own Core class inventory changed')
    shared = set(original)
    changed = {}
    for name in sorted(shared):
        if original[name] == own[name]:
            continue
        before, ours = methods(original[name]), methods(own[name])
        diff = sorted(k for k in ours if k not in before or ours[k].group() != before[k].group())
        changed[name] = diff
    require(set(changed) == set(cfg.PHASE1_CORE_METHODS),
            'Own Core delta classes changed: ' + repr(sorted(set(changed) - set(cfg.PHASE1_CORE_METHODS))))
    for name, identities in changed.items():
        require(tuple(identities) == tuple(sorted(cfg.PHASE1_CORE_METHODS[name])),
                'Own Core delta methods changed: ' + name)
    return changed


def merge(original, own, upstream):
    """Keep the build.20 tree; replace only reviewed Own method bodies."""
    targets = cfg.PHASE1_CORE_METHODS
    own_delta(original, own)
    require(set(targets) <= set(upstream), 'build.20 removed an Own target class')
    merged, rows = {}, []
    for name in sorted(upstream):
        if name not in targets:
            merged[name] = upstream[name]
            continue
        require(name in own and name in original, 'Own target class missing on one side: ' + name)
        before, ours, theirs = (methods(t) for t in (original[name], own[name], upstream[name]))
        require(before.keys() == ours.keys(), 'Own method declarations changed: ' + name)
        require(METHOD.sub('', original[name]) == METHOD.sub('', own[name]),
                'Own non-method content changed: ' + name)
        for identity in targets[name]:
            require(identity in before, 'Own target missing in build.13 baseline: ' + identity)
            old, new = before[identity].group(), ours[identity].group()
            match = theirs.get(identity)
            require(match is not None, 'build.20 removed an Own target: ' + identity)
            current = match.group()
            require(old.splitlines()[0] == new.splitlines()[0],
                    'Own target declaration changed: ' + identity)
            require(current == old or current == new,
                    'Unreviewed three-way Core conflict: ' + name + ' -> ' + identity)
            rows.append({'class': name, 'method': identity,
                         'upstreamChanged': current != old,
                         'ownSha256': digest(new.encode()),
                         'upstreamSha256': digest(current.encode())})
            merged[name] = merged.get(name) or upstream[name]
        text = upstream[name]
        replacement = {identity: ours[identity].group() for identity in targets[name]}
        merged[name] = METHOD.sub(
            lambda match: replacement.get(match.group().splitlines()[0].split()[-1], match.group()),
            text)
        after = methods(merged[name])
        require(after.keys() == theirs.keys(), 'Method set changed on a target: ' + name)
        for identity in theirs:
            if identity in replacement:
                require(after[identity].group() == replacement[identity], 'Replacement not applied: ' + identity)
            else:
                require(after[identity].group() == theirs[identity].group(),
                        'Non-target method changed: ' + name + ' -> ' + identity)
    return merged, rows


def build_dex(ctx, preparation, *, s1_batches=(), b_batches=()):
    """Return (DEX bytes, report); `preparation` is a prepare_build20 work directory.

    `s1_batches` selects build.20 S1 replay batches (see tools/s1_core20.py);
    `b_batches` selects phase B source-takeover batches (see tools/b_core20.py).
    The default stays the phase-one build.
    """
    preparation = Path(preparation).resolve()
    record = json.loads((preparation / 'input-record.json').read_text(encoding='utf-8'))
    require(record.get('status') == 'PASS', 'Preparation record did not pass')
    work = Path(ctx.work).resolve()
    require(not (work == preparation or work.is_relative_to(preparation)),
            'Work overlaps the preparation directory')
    directories = {'original': 'original-core', 'own': 'own-core', 'upstream': 'new-core'}
    sources = {}
    for branch, expected in EXPECTED_INPUTS.items():
        path = preparation / (directories[branch] + '/classes.dex')
        require(path.is_file(), 'Missing prepared core: ' + str(path))
        actual = digest(path.read_bytes())
        require(actual == expected, 'Prepared core identity changed: ' + branch)
        sources[branch] = path
    output = work / 'classes.dex'
    require(not output.exists(), 'Core output must be fresh')
    work.mkdir(parents=True, exist_ok=True)
    trees = {}
    for branch, dex in sources.items():
        tree = work / (branch + '-smali')
        ctx.run([ctx.tools['baksmali'], 'disassemble', '-a', '26', '-j', '2', '-o', tree, dex],
                'core20-disassemble-' + branch, expected=0)
        trees[branch] = read_tree(tree)
    tree = {name: text for name, text in trees.items()}
    merged, rows = merge(tree['original'], tree['own'], tree['upstream'])
    s1 = None
    if s1_batches:
        import s1_core20
        merged, s1 = s1_core20.apply(ctx, work, merged, s1_batches)
    phase_b = None
    if b_batches:
        import b_core20
        merged, phase_b = b_core20.apply(ctx, work, merged, b_batches)
    stage = work / 'merged-smali'
    for name, text in merged.items():
        path = stage / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')
    ctx.run([ctx.tools['smali'], 'assemble', '-a', '26', '-j', '2', '-o', output, stage],
            'core20-assemble', expected=0)
    readback_tree = work / 'readback-smali'
    ctx.run([ctx.tools['baksmali'], 'disassemble', '-a', '26', '-j', '2', '-o', readback_tree, output],
            'core20-readback', expected=0)
    actual = read_tree(readback_tree)
    require(actual.keys() == merged.keys(), 'Core readback class set changed')
    differing = [name for name in merged if actual[name] != merged[name]]
    require(not differing, 'Core readback body changed: ' + ', '.join(differing[:5]))
    blob = output.read_bytes()
    report = {
        'status': 'PASS',
        'artifact': str(output),
        'dexSha256': digest(blob),
        'dexBytes': len(blob),
        'classes': {'original': len(trees['original']), 'own': len(trees['own']),
                    'upstream': len(trees['upstream']), 'merged': len(merged)},
        'targetClasses': sorted(cfg.PHASE1_CORE_METHODS),
        'replacedMethods': rows,
        'upstreamMethodsPreserved': sum(len(methods(text)) for text in trees['upstream'].values()) - len(rows),
        'upstreamNonTargetClassesPreserved': len(merged) - len(cfg.PHASE1_CORE_METHODS),
        'readbackClasses': len(actual),
        'sources': {branch: {'path': str(path), 'sha256': EXPECTED_INPUTS[branch]}
                    for branch, path in sources.items()},
        'phase1Only': not s1_batches and not b_batches,
        's1SourcesUsed': bool(s1_batches),
        's1Batches': list(s1_batches),
        's1': s1,
        'phaseBSourcesUsed': bool(b_batches),
        'bBatches': list(b_batches),
        'phaseB': phase_b,
        'deviceTestsExecuted': False,
        'sourceSha256': {name: digest((ROOT / name).read_bytes()) for name in
                         ('tools/patch_core20.py', 'tools/patch_core13.py', 'tools/build20_config.py',
                          'rewrite_dex.py', 'mpv-channel/package_subtitles.py')},
        'preparationRecordSha256': digest((preparation / 'input-record.json').read_bytes()),
    }
    return blob, report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prepared', type=Path, required=True, help='prepare_build20 work directory')
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--manifest', type=Path, default=ROOT / 'tools/build-inputs20.json')
    args = parser.parse_args(argv)
    require(not args.report.exists(), 'Report already exists')
    args.report.parent.mkdir(parents=True, exist_ok=True)
    require(Path('/tmp').resolve() in args.work.resolve().parents, 'Work belongs under /tmp')
    import build as driver
    settings = driver.load_settings(manifest=args.manifest.resolve())
    ctx = driver.Context(settings, args.work.resolve(), args.work.resolve().parent / 'unused-out')
    ctx.work.mkdir(parents=True, exist_ok=True)
    ctx.out.mkdir(parents=True, exist_ok=True)
    _, report = build_dex(ctx, args.prepared)
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({key: report[key] for key in ('status', 'dexSha256', 'dexBytes', 'classes')}, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
