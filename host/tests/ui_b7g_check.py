#!/usr/bin/env python3
"""Behaviour replay of the UI SearchViewModel B7g runtime, timer and suspend methods.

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
# The shipped parsers read their payload with org.json; the harness runs the real implementation
# so the replay exercises actual JSON parsing instead of a scripted object.
ORG_JSON = Path('/usr/share/java/com.android.json.jar')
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
    DATA + 'SearchViewModel$fetchIqiyiSuggestions$2',
    DATA + 'SearchViewModel$fetchTencentSuggestions$2',
    DATA + 'SearchViewModel$publishResult$lambda$1$$inlined$sortedBy$1',
    DATA + 'SearchUiState',
    DATA + 'TrendingState',
    DATA + 'TrendingGroup',
    DATA + 'TrendingItem',
    DATA + 'SourceSearchEntry',
)
# This batch retires R8 synthetic runnables and introduces named nested classes, so the two sides
# are selected with different owner sets and compared outside the swap.
RETIRED = (
    DATA + '$$ExternalSynthetic$kp$90cbe277f5e6d198b9bc690c19d3fd42',
    DATA + '$$ExternalSynthetic$kp$6010ddd60d50bf4c3c49b492e15da1c0',
)
ADDED = (
    DATA + 'SearchViewModel$SearchWorkerFactory',
    DATA + 'SearchViewModel$SearchTimerFactory',
)
METHODS = (
    'ensureSearchRuntime()V',
    'scheduleAdvance$lambda$0$0(Lcom/github/tvbox/osc/mobile/data/SearchViewModel;'
    'Lcom/github/tvbox/osc/mobile/data/SearchViewModel$SearchTask;)V',
    'scheduleTimeout$lambda$0$0$0(Lcom/github/tvbox/osc/mobile/data/SearchViewModel;'
    'Lcom/github/tvbox/osc/mobile/data/SearchViewModel$SearchTask;)V',
    'request(Landroidx/lifecycle/LiveData;Lkotlin/jvm/functions/Function1;'
    'Lkotlin/coroutines/Continuation;)Ljava/lang/Object;',
    'fetchIqiyiSuggestions(Ljava/lang/String;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;',
    'fetchTencentSuggestions(Ljava/lang/String;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;',
)
# The B7f product: the frozen base this batch starts from.
REFERENCE_SHA = 'd364a063ccfb33b732c58bfbebef4bfde7679c1ba7aacf2f785b0b4d0b216911'
MUTATIONS = {
    # Each entry lists (pattern, replacement[, count]) rewrites; the anchors capture the register
    # so the replacement keeps the mutant well typed.
    # Thread names live in the added factory classes, which this harness only rewrites inside the
    # owner, so the pool's shape is mutated instead.
    'core-pool-size': [(r'(const/4 v2, )0x0(\n\n    const-wide/16 v4, 0x1e)', r'\g<1>0x1\g<2>')],
    'keep-alive': [(r'(const-wide/16 v\d+, )0x1e\b', r'\g<1>0x1f')],
    'timeout-millis': [(r'(const-wide/16 p\d+, )0x61a8\b', r'\g<1>0x61a9')],
    # The advance body is the only place that reads releasedKeys right before the source key.
    'advance-released-field': [
        (r'(iget-object v0, p0, Lcom/github/tvbox/osc/mobile/data/SearchViewModel;->)releasedKeys'
         r'(:Ljava/util/Set;\n\n    invoke-virtual \{p1\}, '
         r'Lcom/github/tvbox/osc/mobile/data/SearchViewModel\$SearchTask;->getSourceKey)',
         r'\g<1>pendingKeys\g<2>'),
    ],
    'pool-ise-shutdown': [(r'(invoke-virtual \{v\d+\}, Ljava/util/concurrent/ThreadPoolExecutor;->)'
                            r'isShutdown\(\)Z', r'\g<1>getMaximumPoolSize()I')],
}
RUNNER_SOURCES = ('host/tests/ui_b7g_check.py', 'host/tests/jvm/FrameFix.java')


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
    runner.run([runner.tools['java'], '-ea', '-Xverify:none', '-Xmx512m',
                '--add-opens=java.base/java.util.concurrent=ALL-UNNAMED', '-cp',
                os.pathsep.join([str(classes), str(kotlin), str(json_jar), str(ORG_JSON)]),
                'SearchLifecycleHarness', str(result), str(jar)], label + '-jvm')
    require(result.is_file(), label + ' produced no result file')
    return json.loads(result.read_text(encoding='utf-8'))


def compare(reference, candidate):
    require(len(reference) == len(candidate), 'JVM case count differs')
    failures = []
    for ref, cand in zip(reference, candidate):
        require(ref.get('name') == cand.get('name'), 'JVM case order differs')
        for key in ('executor', 'executorFactory', 'scheduler', 'schedulerFactory', 'dispatcher',
                    'executorPreserved', 'schedulerPreserved', 'pending', 'released',
                    'startedKeys', 'startedTasks', 'runningJobs', 'waiting', 'events', 'network',
                    'result', 'state', 'thrown'):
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
        changed = re.sub(pattern, replacement, text, count=count)
        require(changed != text, 'mutation anchor is missing: ' + kind)
        text = changed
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
    spec = importlib.util.spec_from_file_location('ui_b7g_build_settings',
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
    require(ORG_JSON.is_file(), 'The org.json implementation is missing: ' + str(ORG_JSON))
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
                      'Only the three migrated board fetchers come from our source; the HTTP helper '
                      'is a scripted double and org.json is the real implementation.',
                      'The Quark query joins the parameters directly instead of the retired '
                      'synthetic Function1 transform; the cache-busting millisecond parameter is '
                      'normalized before comparison.',
                      'The reference side is the delivered B7e UI DEX; the candidate retires the '
                      'Quark transform class and adds the JsonErrors helper.',
                      'No device, ART, coroutine dispatcher, network, plugin or Compose rendering is '
                      'exercised; class verification is off because the owner\'s eager pre-50 verifier '
                      'would need the whole app type graph.'])
    try:
        frame_classes = work / 'frame-classes'
        frame_classes.mkdir()
        asm = settings['dex2jarLibraries'] / 'asm-9.5.jar'
        runner.run([runner.tools['javac'], '--release', '8', '-cp', str(asm), '-d',
                    str(frame_classes), str(HERE / 'jvm/FrameFix.java')], 'javac-frame-fix')
        classes = compile_harness(runner, work, os.pathsep.join(
            (str(kotlin), str(json_jar), str(ORG_JSON))))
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
