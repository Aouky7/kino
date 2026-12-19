#!/usr/bin/env python3
"""Behaviour replay of the UI ApiConfigViewModel B9a class initializer and state cells.

Both DEX sides are sliced down to the `ApiConfigViewModel` owner, its companion and the idle
status object, plus the shipped line store and codec; each side is reassembled, converted with
dex2jar and frame-fixed.  The view model is constructed for real, so the released constructor and
`refresh()` run: the three state cells, the views published beside them, the companion, the
activation mutex and the persisted values they pick up are compared.  The flow and mutex factories
are doubles; `Hawk` keeps an in-memory store.  This is neither Android nor device testing, and no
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
OWNER = 'com/github/tvbox/osc/mobile/data/ApiConfigViewModel'
DATA = 'com/github/tvbox/osc/mobile/data/'
SOURCE = 'com/koreplay/sourceconfig/'
# The reachable neighbourhood: the owner, every inner class the chain constructs and the state data
# classes its bodies read.  Only the owner may differ between the two sides.
OWNERS = (
    OWNER,
    DATA + 'ApiConfigViewModel$Companion',
    DATA + 'ApiStatus',
    DATA + 'ApiStatus$Idle',
    DATA + 'ApiLine',
    DATA + 'ApiLineStore',
    DATA + 'LocalScriptSourceStore',
    DATA + 'LocalScriptSourceStore$Record',
    SOURCE + 'ApiLine',
    SOURCE + 'ApiLineCodec',
)
METHODS = (
    '<init>()V',
    '<clinit>()V',
    'getActiveUrl()Lkotlinx/coroutines/flow/StateFlow;',
    'getLines()Lkotlinx/coroutines/flow/StateFlow;',
    'getStatus()Lkotlinx/coroutines/flow/StateFlow;',
    'clearStatus()V',
)
# The B8 product: the frozen base this batch starts from.
REFERENCE_SHA = 'f354027f0302ee904bc7b68653b7a413e69ee4eb5b820f8187c94f0a66b82dc3'
MUTATIONS = {
    # Each entry lists (pattern, replacement[, count]) rewrites applied to the candidate owner.
    # The anchors are literal constants or call descriptors, not register numbers, so they survive
    # the compiler's register allocation.
    'stable-flag': [(r'(const/16 v\d+, )0x8(\n\n    sput v\d+, '
                     r'Lcom/github/tvbox/osc/mobile/data/ApiConfigViewModel;->\$stable:I)',
                     r'\g<1>0x9\g<2>')],
    # Handing back the mutable cell from the read-only accessor keeps every identity check honest.
    'getter-lines': [(r'(iget-object (?:v\d+|p\d+), p0, '
                      r'Lcom/github/tvbox/osc/mobile/data/ApiConfigViewModel;->)lines'
                      r':Lkotlinx/coroutines/flow/StateFlow;',
                      r'\g<1>_lines:Lkotlinx/coroutines/flow/MutableStateFlow;')],
    # Handing back the line cell from the url accessor keeps every identity check honest.
    'getter-active': [(r'(iget-object v\d+, p0, '
                       r'Lcom/github/tvbox/osc/mobile/data/ApiConfigViewModel;->)activeUrl',
                       r'\g<1>lines')],
    'clear-set-value': [(r'(invoke-interface \{v\d+, )v\d+(\}, '
                         r'Lkotlinx/coroutines/flow/MutableStateFlow;->setValue)',
                         r'\g<1>v0\g<2>')],
    'ctor-refresh': [(r'(invoke-virtual \{p0\}, '
                      r'Lcom/github/tvbox/osc/mobile/data/ApiConfigViewModel;->)refresh\(\)V',
                      r'\g<1>clearStatus()V')],
}
RUNNER_SOURCES = ('host/tests/ui_b9a_check.py', 'host/tests/jvm/FrameFix.java')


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
                'ApiConfigHarness', str(result), str(jar)], label + '-jvm')
    require(result.is_file(), label + ' produced no result file')
    return json.loads(result.read_text(encoding='utf-8'))


def compare(reference, candidate):
    require(len(reference) == len(candidate), 'JVM case count differs')
    failures = []
    for ref, cand in zip(reference, candidate):
        require(ref.get('name') == cand.get('name'), 'JVM case order differs')
        for key in ('statics', 'cells', 'getters', 'cleared', 'events', 'network', 'result',
                    'thrown'):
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
            'Reference DEX is not the frozen B8 UI DEX this batch starts from')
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
                      'Only the six B9a members come from our source; the flow and mutex factories are '
                      'doubles that ignore their arguments; the released refresh and the line '
                      'store keep their own bodies.',
                      'The object is constructed for real, so the three cells, the views beside '
                      'them and the persisted values the constructor picks up are compared.',
                      'Hawk is an in-memory store; no Android, ART, dispatcher, thread pool, '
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
            raise ValueError('ApiConfigViewModel B9a replay differs: '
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
