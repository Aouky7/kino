#!/usr/bin/env python3
"""Behaviour replay of the UI SearchViewModel B7d teardown and search-entry methods.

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
METHODS = (
    'stopScheduler()V',
    'stopSearchRuntime()V',
    'cancelNetwork()V',
    'onCleared()V',
    'startBatch(Ljava/lang/String;)V',
    'pauseSearch()V',
    'search(Ljava/lang/String;Ljava/lang/String;)V',
)
# The B7c product: the frozen base this batch starts from.
REFERENCE_SHA = 'd5184a9ad6def1882afbb6c7d2a6d27e4d63d146fe9517d1a99a0b1a8214051c'
MUTATIONS = {
    # Each entry lists (pattern, replacement[, count]) rewrites; the anchors capture the register
    # so the replacement keeps the mutant well typed.  The pause mask also appears in the still
    # un-migrated resumeSearch, so that rewrite deliberately hits every occurrence.
    'pause-mask': [(r'(const v\d+, )0x7fffb', r'\g<1>0x7ffff', 0)],
    'search-mask': [(r'(const v\d+, )0x6bf00', r'\g<1>0x6bf01')],
    'search-all-tag': [(r'(const-string v\d+, )"__all__"', r'\g<1>"__some__"')],
    # The batch cap shares its literal with another method, so the anchor keeps the loop test.
    'batch-size': [(r'(const/4 v\d+, )0x6(\n\n    if-ge v\d+, v\d+)', r'\g<1>0x1\g<2>')],
    'cancel-tag': [(r'(const-string v\d+, )"detail_fallback_search"',
                    r'\g<1>"detail_fallback"')],
}
RUNNER_SOURCES = ('host/tests/ui_b7d_check.py', 'host/tests/jvm/FrameFix.java')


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
                'SearchRuntimeHarness', str(result), str(jar)], label + '-jvm')
    require(result.is_file(), label + ' produced no result file')
    return json.loads(result.read_text(encoding='utf-8'))


def compare(reference, candidate):
    require(len(reference) == len(candidate), 'JVM case count differs')
    failures = []
    for ref, cand in zip(reference, candidate):
        require(ref.get('name') == cand.get('name'), 'JVM case order differs')
        for key in ('calls', 'events', 'network', 'paused', 'token', 'scheduler', 'executor',
                    'dispatcher', 'jobs', 'waiting', 'started', 'state', 'thrown'):
            if ref.get(key) != cand.get(key):
                failures.append(dict(case=ref['name'], field=key,
                                     reference=ref.get(key), candidate=cand.get(key)))
    return failures


def mutate(tree, kind):
    require(kind in MUTATIONS, 'unknown mutation ' + kind)
    text = tree[OWNER]
    for entry in MUTATIONS[kind]:
        pattern, replacement = entry[0], entry[1]
        count = entry[2] if len(entry) > 2 else 1
        text = re.sub(pattern, replacement, text, count=count)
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
    spec = importlib.util.spec_from_file_location('ui_b7d_build_settings',
                                                  ROOT / 'tools/build.py')
    build = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(build)
    settings = build.load_settings(args.config)
    reference_dex = args.reference_dex.resolve()
    work, report_path = args.work.resolve(), args.report.resolve()
    candidate_dex = args.candidate_dex.resolve() if args.candidate_dex else reference_dex
    require(reference_dex.is_file() and candidate_dex.is_file(), 'Both DEX inputs must exist')
    require(sha(reference_dex) == args.expected_reference_sha256,
            'Reference DEX is not the frozen B7c UI DEX this batch starts from')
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
                      'Only the seven migrated teardown/search-entry methods execute real DEX '
                      'bytecode; the view model is allocated without its constructor.',
                      'The scheduler, dispatcher, HTTP client, spider loader, coroutine job and '
                      'state flow are harness doubles; the follow-up beginSearch body runs but may '
                      'stop on a double.',
                      'The reference side is the delivered B7c UI DEX; the candidate defaults to it.',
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
            raise ValueError('SearchViewModel write-back replay differs: '
                             + failures[0]['case'] + '/' + failures[0]['field'])
        report.update(status='PASS', caseCount=len(ref),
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
