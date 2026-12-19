#!/usr/bin/env python3
"""Behaviour replay of the UI SearchViewModel B7h search main chain on a controlled JVM.

Both DEX sides are sliced down to the `SearchViewModel` owner, every continuation class the chain
constructs, and the state data classes; each side is reassembled, converted with dex2jar and
frame-fixed.  The view model is allocated without its constructor and its `_state` field receives
a `FakeStateFlow` double over a real `SearchUiState`, so the released `update { }` retry loops
execute their own bytecode.  The coroutine builders, the scoped-coroutine builder, the timeout
helper and the dispatcher lookup are doubles; the API config, the visibility seam, the bean nodes
and the detail view model are desk-JVM ports.  This is neither Android nor device testing, and no
network, dispatcher or Compose rendering runs.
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
# The JSON implementation the shipped parsers use is not exercised here, but the harness jar
# classpath must still resolve it because the sliced owner references org.json types.
ORG_JSON = Path('/usr/share/java/com.android.json.jar')
OWNER = 'com/github/tvbox/osc/mobile/data/SearchViewModel'
DATA = 'com/github/tvbox/osc/mobile/data/'
# The reachable neighbourhood: the owner, every inner class the chain constructs and the state data
# classes its bodies read.  Only the owner may differ between the two sides.
OWNERS = (
    OWNER,
    DATA + 'SearchViewModel$Companion',
    DATA + 'SearchViewModel$SearchTask',
    DATA + 'SearchViewModel$submitTask$1',
    DATA + 'SearchViewModel$request$2',
    DATA + 'SearchViewModel$publishResult$lambda$1$$inlined$sortedBy$1',
    DATA + 'SearchViewModel$beginSearch$$inlined$sortedByDescending$1',
    DATA + 'SearchViewModel$loadTrending$1',
    DATA + 'SearchViewModel$onInput$3',
    DATA + 'SearchViewModel$fetchSuggestions$1',
    DATA + 'SearchViewModel$fetchSuggestions$3',
    DATA + 'SearchViewModel$fetchSourceItems$1',
    DATA + 'SearchViewModel$fetchSourceItems$xml$1',
    DATA + 'SearchViewModel$quickSearch$1',
    DATA + 'SearchViewModel$quickSearch$xml$1',
    DATA + 'SearchViewModel$runSource$1',
    DATA + 'SearchViewModel$AdvanceRunnable',
    DATA + 'SearchViewModel$TimeoutRunnable',
    DATA + 'SearchViewModel$TimeoutDispatch',
    DATA + 'SearchViewModel$SearchWorkerFactory',
    DATA + 'SearchViewModel$SearchTimerFactory',
    DATA + 'SearchUiState',
    DATA + 'TrendingState',
    DATA + 'TrendingGroup',
    DATA + 'TrendingItem',
    DATA + 'SourceSearchEntry',
    DATA + 'VodItem',
    DATA + 'VodStyle',
)
METHODS = (
    'beginSearch(Ljava/lang/String;Ljava/lang/String;)V',
    'resumeSearch()V',
    'onInput(Ljava/lang/String;)V',
    'loadTrending(Z)V',
    'fetchSuggestions(Ljava/lang/String;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;',
    'fetchSourceItems(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;'
    'Lkotlin/coroutines/Continuation;)Ljava/lang/Object;',
    'quickSearch(Ljava/lang/String;Ljava/lang/String;Lkotlin/coroutines/Continuation;)'
    'Ljava/lang/Object;',
    'runSource(Lcom/github/tvbox/osc/mobile/data/SearchViewModel$SearchTask;'
    'Lkotlin/coroutines/Continuation;)Ljava/lang/Object;',
)
# The B7g product: the frozen base this batch starts from.
REFERENCE_SHA = 'f44f8a777ba53461cbd6a94c7f48d7057fdcdd19033dbc92efd8f654cc6b9423'
MUTATIONS = {
    # Each entry lists (pattern, replacement[, count]) rewrites applied to the candidate owner.
    # The anchors are literal constants or call descriptors, not register numbers, so they survive
    # the compiler's register allocation.
    'begin-results-mask': [(r'(const(?:/16)? v\d+, )0x7ffdf\b', r'\g<1>0x7f7df')],
    'input-suggestions-mask': [(r'(const(?:/16)? v\d+, )0x63fff\b', r'\g<1>0x77fff')],
    'searching-mask': [(r'(const(?:/16)? v\d+, )0x7fffb\b', r'\g<1>0x7f7fb')],
    # The fan-out keeps only searchable sources; handing back the key keeps no source at all.
    'begin-searchable-flag': [
        (r'(invoke-virtual \{v\d+\}, Lcom/github/tvbox/osc/bean/SourceBean;->)'
         r'isSearchable\(\)Z', r'\g<1>getKey()Ljava/lang/String;'),
    ],
    # The XML mapping drops blank identifiers through this check.
    'items-blank-check': [
        (r'(invoke-static \{v\d+\}, Lkotlin/text/StringsKt__StringsKt;->)'
         r'isBlank\(Ljava/lang/CharSequence;\)Z',
         r'\g<1>trim(Ljava/lang/CharSequence;)Ljava/lang/CharSequence;'),
    ],
}
RUNNER_SOURCES = ('host/tests/ui_b7h_check.py', 'host/tests/jvm/FrameFix.java')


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
                os.pathsep.join([str(classes), str(kotlin), str(json_jar), str(ORG_JSON)]),
                'SearchMainChainHarness', str(result), str(jar)], label + '-jvm')
    require(result.is_file(), label + ' produced no result file')
    return json.loads(result.read_text(encoding='utf-8'))


def compare(reference, candidate):
    require(len(reference) == len(candidate), 'JVM case count differs')
    failures = []
    for ref, cand in zip(reference, candidate):
        require(ref.get('name') == cand.get('name'), 'JVM case order differs')
        for key in ('state', 'block', 'blockTimeout', 'cont', 'suggestJob', 'trendingJob',
                    'pending', 'startedKeys', 'startedTasks', 'jobs', 'waiting', 'token',
                    'paused', 'scheduler', 'executor', 'events', 'network', 'result', 'thrown'):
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
    spec = importlib.util.spec_from_file_location('ui_b7h_build_settings',
                                                  ROOT / 'tools/build.py')
    build = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(build)
    settings = build.load_settings(args.config)
    reference_dex = args.reference_dex.resolve()
    work, report_path = args.work.resolve(), args.report.resolve()
    candidate_dex = args.candidate_dex.resolve() if args.candidate_dex else reference_dex
    require(reference_dex.is_file() and candidate_dex.is_file(), 'Both DEX inputs must exist')
    require(sha(reference_dex) == args.expected_reference_sha256,
            'Reference DEX is not the frozen B7g UI DEX this batch starts from')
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
                      'Only the eight main-chain methods come from our source; the coroutine '
                      'builders, the scoped-coroutine builder, the timeout helper and the '
                      'dispatcher lookup are doubles that never run their blocks.',
                      'The shipped continuation classes keep their released bodies; the replay '
                      'drives them through the state machine the rebuilt methods implement.',
                      'The API config, the visibility seam, the bean nodes and the detail view '
                      'model are desk-JVM ports; no Android, ART, real dispatcher, thread pool, '
                      'network, plugin or Compose rendering is exercised.',
                      'Class verification is off because the owner\'s eager pre-50 verifier would '
                      'need the whole app type graph.'])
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
                                OWNERS)
        candidate_tree = select(runner, candidate_dex, work / 'candidate-select', 'candidate',
                                OWNERS)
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
            raise ValueError('SearchViewModel main-chain replay differs: '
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
