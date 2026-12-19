#!/usr/bin/env python3
"""Behaviour replay of the UI SearchViewModel B7c scheduler dispatch on a controlled JVM.

Both DEX sides are sliced down to the `SearchViewModel` owner, its inner classes and the state
data classes, reassembled, converted with dex2jar and frame-fixed.  The view model is allocated
without its constructor and its `_state` field receives a `FakeStateFlow` double that can fail a
fixed number of compare-and-set calls, so the `update { }` retry loops execute their real
bytecode.  Android `Handler`/`Looper`, the coroutine job and the crash reporter are doubles.
This is neither Android nor device testing, and no network, dispatcher or Compose rendering runs.
"""
from __future__ import annotations

import argparse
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
HARNESS = HERE / 'ui_b7_jvm'
OWNER = 'com/github/tvbox/osc/mobile/data/SearchViewModel'
DATA = 'com/github/tvbox/osc/mobile/data/'
# The reachable neighbourhood: the owner, every inner class the replay can construct, and the
# state data classes its bodies read.  Only the owner may differ between the two sides.
OWNERS = (
    OWNER,
    DATA + 'SearchViewModel$Companion',
    DATA + 'SearchViewModel$SearchTask',
    DATA + 'SearchViewModel$loadTrending$1',
    DATA + 'SearchViewModel$loadTrending$1$groups$1',
    DATA + 'SearchViewModel$submitTask$1',
    DATA + 'SearchViewModel$request$2',
    DATA + 'SearchViewModel$request$2$1',
    DATA + 'SearchViewModel$request$2$1$result$1',
    DATA + 'SearchViewModel$runSource$1',
    DATA + 'SearchViewModel$fetchSuggestions$1',
    DATA + 'SearchViewModel$fetchSuggestions$3',
    DATA + 'SearchUiState',
    DATA + 'TrendingState',
    DATA + 'TrendingGroup',
    DATA + 'SourceSearchEntry',
)
# This batch retires R8 synthetic runnables and introduces named nested classes, so the two sides
# are selected with different owner sets and compared outside the swap.
RETIRED = (
    DATA + '$$ExternalSynthetic$kp$8d52c23d3fe8407334e8d3738e536788',
    DATA + '$$ExternalSynthetic$kp$fc82335ca2f766847841fb6db3fc2284',
    DATA + '$$ExternalSynthetic$kp$a960c1e2432bbfad9b7b9ca5fcfc48de',
)
ADDED = (
    DATA + 'SearchViewModel$AdvanceRunnable',
    DATA + 'SearchViewModel$TimeoutRunnable',
    DATA + 'SearchViewModel$TimeoutDispatch',
)
METHODS = (
    'scheduleAdvance(Lcom/github/tvbox/osc/mobile/data/SearchViewModel$SearchTask;)V',
    'scheduleTimeout(Lcom/github/tvbox/osc/mobile/data/SearchViewModel$SearchTask;)V',
    'scheduleTimeout$lambda$0$0(Lcom/github/tvbox/osc/mobile/data/SearchViewModel;'
    'Lcom/github/tvbox/osc/mobile/data/SearchViewModel$SearchTask;)V',
)
# The B7b product: the frozen base this batch starts from.
REFERENCE_SHA = 'a2cd267dd9b3bfafb0f97f73a0f4a995822649d42ccfd3d3f4203a7deb08d105'
MUTATIONS = {
    # Each entry lists every rewrite a mutation needs.  Patterns are regex escapes, replacements
    # are literal, and a class swap must rename both the allocation and the constructor call or
    # the mutant would not assemble.
    'advance-delay': [(r'const-wide/16 v2, 0xbb8', 'const-wide/16 v2, 0xbb9')],
    'timeout-delay': [(r'const-wide/16 v2, 0x3a98', 'const-wide/16 v2, 0x3a99')],
    'advance-runnable': [
        (r'new-instance v1, Lcom/github/tvbox/osc/mobile/data/SearchViewModel\$AdvanceRunnable;',
         'new-instance v1, Lcom/github/tvbox/osc/mobile/data/SearchViewModel$TimeoutRunnable;'),
        (r'invoke-direct \{v1, p0, p1\}, Lcom/github/tvbox/osc/mobile/data/'
         r'SearchViewModel\$AdvanceRunnable;-><init>',
         'invoke-direct {v1, p0, p1}, Lcom/github/tvbox/osc/mobile/data/'
         'SearchViewModel$TimeoutRunnable;-><init>'),
    ],
    'timeout-runnable': [
        (r'new-instance v1, Lcom/github/tvbox/osc/mobile/data/SearchViewModel\$TimeoutRunnable;',
         'new-instance v1, Lcom/github/tvbox/osc/mobile/data/SearchViewModel$AdvanceRunnable;'),
        (r'invoke-direct \{v1, p0, p1\}, Lcom/github/tvbox/osc/mobile/data/'
         r'SearchViewModel\$TimeoutRunnable;-><init>',
         'invoke-direct {v1, p0, p1}, Lcom/github/tvbox/osc/mobile/data/'
         'SearchViewModel$AdvanceRunnable;-><init>'),
    ],
    'dispatch-runnable': [
        (r'new-instance v1, Lcom/github/tvbox/osc/mobile/data/SearchViewModel\$TimeoutDispatch;',
         'new-instance v1, Lcom/github/tvbox/osc/mobile/data/SearchViewModel$TimeoutRunnable;'),
        (r'invoke-direct \{v1, p0, p1\}, Lcom/github/tvbox/osc/mobile/data/'
         r'SearchViewModel\$TimeoutDispatch;-><init>',
         'invoke-direct {v1, p0, p1}, Lcom/github/tvbox/osc/mobile/data/'
         'SearchViewModel$TimeoutRunnable;-><init>'),
    ],
}
RUNNER_SOURCES = ('host/tests/ui_b7c_check.py', 'host/tests/jvm/FrameFix.java')


def select(runner, dex, out, label, owners):
    out.mkdir(parents=True, exist_ok=False)
    tree = out / 'smali'
    runner.run([runner.tools['baksmali'], 'disassemble', '-a', '26', '-j', '2', '--classes',
                ','.join('L' + owner + ';' for owner in owners), '-o', tree, dex],
               label + '-select')
    text = sourcebean.read_tree(tree)
    require(set(text) == set(owners),
            'Selected owner set differs: ' + repr(sorted(set(text) ^ set(owners))))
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
                'SearchSchedulerHarness', str(result), str(jar)], label + '-jvm')
    require(result.is_file(), label + ' produced no result file')
    return json.loads(result.read_text(encoding='utf-8'))


def compare(reference, candidate):
    require(len(reference) == len(candidate), 'JVM case count differs')
    failures = []
    for ref, cand in zip(reference, candidate):
        require(ref.get('name') == cand.get('name'), 'JVM case order differs')
        for key in ('calls', 'state', 'events', 'thrown'):
            if ref.get(key) != cand.get(key):
                failures.append(dict(case=ref['name'], field=key,
                                     reference=ref.get(key), candidate=cand.get(key)))
    return failures


def mutate(tree, kind):
    require(kind in MUTATIONS, 'unknown mutation ' + kind)
    text = tree[OWNER]
    for pattern, replacement in MUTATIONS[kind]:
        found = re.search(pattern, text)
        require(found is not None, 'mutation anchor is missing: ' + kind)
        text = text[:found.start()] + replacement + text[found.end():]
    require(text != tree[OWNER], 'mutation did not change the tree: ' + kind)
    return dict(tree, **{OWNER: text})


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('reference-dex', 'work', 'report'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--candidate-dex', type=Path)
    parser.add_argument('--config', type=Path)
    parser.add_argument('--expected-reference-sha256', default=REFERENCE_SHA)
    parser.add_argument('--negatives', action='store_true')
    args = parser.parse_args(argv)
    spec = importlib.util.spec_from_file_location('ui_b7c_build_settings',
                                                  ROOT / 'tools/build.py')
    build = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(build)
    settings = build.load_settings(args.config)
    reference_dex = args.reference_dex.resolve()
    work, report_path = args.work.resolve(), args.report.resolve()
    candidate_dex = args.candidate_dex.resolve() if args.candidate_dex else reference_dex
    require(reference_dex.is_file() and candidate_dex.is_file(), 'Both DEX inputs must exist')
    require(sha(reference_dex) == args.expected_reference_sha256,
            'Reference DEX is not the frozen B7b UI DEX this batch starts from')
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
                      'Only the seven migrated write-back methods execute real DEX bytecode; the '
                      'view model is allocated without its constructor.',
                      'The state flow, coroutine job and crash reporter are harness doubles; the '
                      'follow-up search/loadTrending bodies run but may stop on a double.',
                      'The reference side is the delivered B7a UI DEX; the candidate defaults to it.',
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
        reference_tree = select(runner, reference_dex, work / 'reference-select', 'reference',
                                OWNERS + RETIRED)
        candidate_tree = select(runner, candidate_dex, work / 'candidate-select', 'candidate',
                                OWNERS + ADDED)
        require(set(reference_tree) - set(OWNERS) == set(RETIRED),
                'Reference side does not carry exactly the retired classes')
        require(set(candidate_tree) - set(OWNERS) == set(ADDED),
                'Candidate side does not carry exactly the added classes')
        changed = [name for name in OWNERS if reference_tree[name] != candidate_tree[name]]
        require(changed == [OWNER],
                'Candidate changed an unexpected owner: ' + repr(changed))
        reference = convert(runner, reference_tree, work / 'reference-convert', 'reference')
        candidate = convert(runner, candidate_tree, work / 'candidate-convert', 'candidate')
        ref = replay(runner, classes, reference['jar'], work / 'replay', 'reference',
                     kotlin, json_jar)
        cand = replay(runner, classes, candidate['jar'], work / 'replay', 'candidate',
                      kotlin, json_jar)
        failures = compare(ref, cand)
        if failures:
            report['failures'] = failures
            raise ValueError('SearchViewModel write-back replay differs: '
                             + failures[0]['case'] + '/' + failures[0]['field'])
        report.update(status='PASS', caseCount=len(ref), addedClasses=list(ADDED),
                      retiredClasses=list(RETIRED),
                      referenceSubsetDexSha256=reference['dexSha256'],
                      candidateSubsetDexSha256=candidate['dexSha256'],
                      classCount=len(OWNERS), referenceJarSha256=sha(reference['jar']),
                      candidateJarSha256=sha(candidate['jar']),
                      targetOwnerChanged=True, changedOwners=changed,
                      sourceHashes=source_hashes)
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