#!/usr/bin/env python3
"""Behaviour replay of the UI SearchViewModel B7a accessors on a controlled JVM.

The reference and candidate UI DEX are each sliced down to the SearchViewModel owner and the
companion data classes, reassembled, converted with dex2jar and frame-fixed, so `trimZeros`,
`nextToken`, `getState`, `getMainHandler`, `trendingCategoryLabel` and `formatStat` execute their
real bytecode.  The view model is allocated without its constructor, so the sealed Kotlin
initialiser never runs; Android Handler/Looper and the coroutine flow types are test doubles.
This is neither Android nor device testing, and no network, dispatcher or Compose rendering is
executed.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import re
import shutil
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import core_sourcebean_check as sourcebean  # noqa: E402

require, sha = sourcebean.require, sourcebean.sha
HARNESS = HERE / 'ui_b7a_jvm'
OWNER = 'com/github/tvbox/osc/mobile/data/SearchViewModel'
DATA = 'com/github/tvbox/osc/mobile/data/'
# The owner's <clinit> builds its Kotlin companion and Unsafe.allocateInstance initialises the
# class, so the companion travels with the owner; none of the six members calls into it.
OWNERS = (
    OWNER,
    DATA + 'SearchViewModel$Companion',
    DATA + 'SearchViewModel$SearchTask',
    DATA + 'SearchUiState',
    DATA + 'TrendingState',
    DATA + 'SourceSearchEntry',
)
METHODS = (
    'trimZeros(D)Ljava/lang/String;',
    'nextToken()Ljava/lang/String;',
    'getState()Lkotlinx/coroutines/flow/StateFlow;',
    'getMainHandler()Landroid/os/Handler;',
    'trendingCategoryLabel(I)Ljava/lang/String;',
    'formatStat(Ljava/lang/String;D)Ljava/lang/String;',
)
# The delivered phase2 UI DEX: the frozen base this batch must leave untouched outside the six
# migrated methods.  Its bytes were produced by the pre-serial assembler, so the rebuild of the
# same stage is semantically identical but not byte identical (phaseB-ui-feasibility.md).
REFERENCE_SHA = '0de3c571967da3a17ea9b5141a2c3ffb0b3222f44e669e97f69deb5947c3be7d'
MUTATIONS = {
    # Anchors are the exact smali operand lines of the reference body, one occurrence each.
    'label-movie': (r'const-string p1, "\\u7535\\u5f71"', r'const-string p1, "\\u7535\\u5f71X"'),
    'stat-hundred-million': (r'const-string p3, "\\u4ebf"', r'const-string p3, "\\u4ebfX"'),
    'stat-ten-thousand': (r'const-string p3, "\\u4e07"', r'const-string p3, "\\u4e07X"'),
    'stat-separator': (r'const-string p3, " "', r'const-string p3, "-"'),
    'trim-scale': (r'const-wide/high16 v0, 0x4024000000000000L',
                   r'const-wide/high16 v0, 0x4059000000000000L'),
}
RUNNER_SOURCES = ('host/tests/ui_b7a_check.py', 'host/tests/jvm/FrameFix.java')


def select(runner, dex, out, label):
    out.mkdir(parents=True, exist_ok=False)
    tree = out / 'smali'
    runner.run([runner.tools['baksmali'], 'disassemble', '-a', '26', '-j', '2', '--classes',
                ','.join('L' + owner + ';' for owner in OWNERS), '-o', tree, dex],
               label + '-select')
    text = sourcebean.read_tree(tree)
    require(set(text) == set(OWNERS),
            'Selected owner set differs: ' + repr(sorted(set(text) ^ set(OWNERS))))
    return text


def convert(runner, tree, out, label):
    out.mkdir(parents=True, exist_ok=False)
    staged = out / 'smali'
    for name, text in tree.items():
        path = staged / (name + '.smali')
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')
    dex = out / 'selected.dex'
    runner.run([runner.tools['smali'], 'assemble', '-a', '26', '-j', '1', '-o', dex, staged],
               label + '-smali')
    converted = out / 'converted.jar'
    runner.run([runner.tools['bash'], runner.tools['dex2jar'], '--force', '-o', converted, dex],
               label + '-dex2jar')
    require(not list(out.glob('*error*.zip')), 'dex2jar error archive: ' + label)
    expected = set(tree)
    sourcebean.check_jar_classes(converted, expected)
    jar = runner.run_frame(converted, out / 'actual.jar')
    sourcebean.check_jar_classes(jar, expected)
    return dict(jar=jar, dex=dex, tree=tree, dexSha256=sha(dex))


def compile_harness(runner, work, classpath):
    classes = work / 'harness-classes'
    if classes.exists():
        shutil.rmtree(classes)
    classes.mkdir(parents=True)
    sources = sorted(str(path) for path in HARNESS.rglob('*.java'))
    require(sources, 'No harness sources found')
    # sun.misc.Unsafe is not on the --release 8 symbol file, so the harness compiles with
    # -source/-target like the UI batch itself does.
    runner.run([runner.tools['javac'], '-source', '8', '-target', '8', '-nowarn',
                '-cp', classpath, '-d', str(classes)] + sources, 'javac-harness')
    return classes


def replay(runner, classes, jar, out, label, kotlin, json_jar):
    out.mkdir(parents=True, exist_ok=True)
    result = out / (label + '-results.json')
    runner.run([runner.tools['java'], '-ea', '-Xverify:none', '-Xmx512m', '-cp',
                os.pathsep.join([str(classes), str(kotlin), str(json_jar)]),
                'SearchStateAccessorHarness', str(result), str(jar)], label + '-jvm')
    require(result.is_file(), label + ' produced no result file')
    return json.loads(result.read_text(encoding='utf-8'))


def compare(reference, candidate):
    require(len(reference) == len(candidate), 'JVM case count differs')
    failures = []
    for ref, cand in zip(reference, candidate):
        require(ref.get('name') == cand.get('name'), 'JVM case order differs')
        if ref.get('value') != cand.get('value'):
            failures.append(dict(case=ref['name'], reference=ref.get('value'),
                                 candidate=cand.get('value')))
    return failures


def mutate(tree, kind):
    require(kind in MUTATIONS, 'unknown mutation ' + kind)
    pattern, replacement = MUTATIONS[kind]
    text = tree[OWNER]
    found = re.search(pattern, text)
    require(found is not None, 'mutation anchor is missing: ' + kind)
    changed = text[:found.start()] + replacement + text[found.end():]
    require(changed != text, 'mutation did not change the tree: ' + kind)
    return dict(tree, **{OWNER: changed})


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('reference-dex', 'work', 'report'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--candidate-dex', type=Path)
    parser.add_argument('--config', type=Path)
    parser.add_argument('--expected-reference-sha256', default=REFERENCE_SHA)
    parser.add_argument('--negatives', action='store_true')
    args = parser.parse_args(argv)
    spec = importlib.util.spec_from_file_location('ui_b7a_build_settings',
                                                  ROOT / 'tools/build.py')
    build = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(build)
    settings = build.load_settings(args.config)
    reference_dex = args.reference_dex.resolve()
    work, report_path = args.work.resolve(), args.report.resolve()
    candidate_dex = args.candidate_dex.resolve() if args.candidate_dex else reference_dex
    require(reference_dex.is_file() and candidate_dex.is_file(), 'Both DEX inputs must exist')
    require(sha(reference_dex) == args.expected_reference_sha256,
            'Reference DEX is not the frozen phase2 UI DEX this batch starts from')
    require(not work.exists(), 'Work directory must be new: ' + str(work))
    require(not report_path.exists(), 'Report must be new: ' + str(report_path))
    work.mkdir(parents=True)
    (work / 'logs').mkdir()
    (work / 'tmp').mkdir()
    runner = sourcebean.Runner(settings, work)
    kotlin = settings['libraries']['kotlin']
    json_jar = settings['libraries']['json']
    source_hashes = {name: sha(ROOT / name) for name in
                     sorted(set(RUNNER_SOURCES)
                            | {p.relative_to(ROOT).as_posix() for p in HARNESS.rglob('*.java')})}
    report = dict(status='FAIL', referenceDexSha256=sha(reference_dex),
                  candidateDexSha256=sha(candidate_dex), owners=list(OWNERS),
                  migratedMethods=list(METHODS), deviceTestsExecuted=False,
                  networkExecuted=False, pluginExecuted=False, dispatcherExecuted=False,
                  boundaries=[
                      'Only the six migrated SearchViewModel accessors execute real DEX bytecode; '
                      'the view model is allocated without its constructor.',
                      'Android Handler/Looper and the coroutine flow types are harness doubles.',
                      'The reference side is the delivered phase2 UI DEX; the candidate defaults to it.',
                      'No device, ART, coroutine dispatcher, network, plugin or Compose rendering is '
                      'exercised; class verification is off because the owner\'s eager pre-50 verifier '
                      'would need the whole app type graph.'])
    try:
        frame_classes = work / 'frame-classes'
        frame_classes.mkdir()
        asm = settings['dex2jarLibraries'] / 'asm-9.5.jar'
        runner.run([runner.tools['javac'], '--release', '8', '-cp', str(asm), '-d',
                    str(frame_classes), str(HERE / 'jvm/FrameFix.java')], 'javac-frame-fix')
        classes = compile_harness(runner, work, os.pathsep.join((str(kotlin), str(json_jar))))
        runner.frame_cp = os.pathsep.join(map(str, (frame_classes, asm, classes)))
        reference_tree = select(runner, reference_dex, work / 'reference-select', 'reference')
        candidate_tree = select(runner, candidate_dex, work / 'candidate-select', 'candidate')
        changed = [name for name in reference_tree if reference_tree[name] != candidate_tree[name]]
        require(not changed or changed == [OWNER],
                'Candidate changed a non-target owner: ' + repr(changed))
        require(changed == [OWNER],
                'Candidate did not change the target owner: ' + repr(changed))
        reference = convert(runner, reference_tree, work / 'reference-convert', 'reference')
        candidate = convert(runner, candidate_tree, work / 'candidate-convert', 'candidate')
        ref = replay(runner, classes, reference['jar'], work / 'replay', 'reference',
                     kotlin, json_jar)
        cand = replay(runner, classes, candidate['jar'], work / 'replay', 'candidate',
                      kotlin, json_jar)
        failures = compare(ref, cand)
        if failures:
            report['failures'] = failures
            raise ValueError('SearchViewModel accessor replay differs: ' + failures[0]['case'])
        report.update(status='PASS', caseCount=len(ref),
                      referenceSubsetDexSha256=reference['dexSha256'],
                      candidateSubsetDexSha256=candidate['dexSha256'],
                      classCount=len(OWNERS), referenceJarSha256=sha(reference['jar']),
                      candidateJarSha256=sha(candidate['jar']),
                      targetOwnerChanged=True, changedOwners=changed,
                      sourceHashes=source_hashes,
                      fixtureSha256=hashlib.sha256(
                          json.dumps(ref, ensure_ascii=False, sort_keys=True,
                                     separators=(',', ':')).encode()).hexdigest())
        if args.negatives:
            negatives = []
            for kind in sorted(MUTATIONS):
                mutant = convert(runner, mutate(candidate_tree, kind),
                                 work / ('mutant-' + kind), 'mutant-' + kind)
                obs = replay(runner, classes, mutant['jar'], work / 'mutant-replay',
                             'mutant-' + kind, kotlin, json_jar)
                differences = compare(ref, obs)
                require(differences, 'Negative control was not detected: ' + kind)
                negatives.append(dict(mutation=kind,
                                      cases=sorted({row['case'] for row in differences}),
                                      dexSha256=sha(mutant['dex'])))
            report['negatives'] = negatives
        report['status'] = 'PASS'
    finally:
        body = json.dumps(report, ensure_ascii=False, indent=2) + '\n'
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(body, encoding='utf-8')
    print(json.dumps({key: report[key] for key in report
                      if key not in ('failures', 'negatives', 'sourceHashes', 'boundaries')},
                     indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())