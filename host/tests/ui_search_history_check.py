#!/usr/bin/env python3
"""Differential replay of the UI SearchViewModel search-history seam on a controlled JVM.

The frozen reference UI DEX and the candidate UI DEX are sliced down to the SearchViewModel owner
and its state companions, reassembled, converted with dex2jar and frame-fixed, so `searchHistory`,
`deleteHistoryItem` and `clearHistory` execute their real bytecode. Hawk, HistoryHelper and the
MutableStateFlow are test doubles. This is neither Android nor device testing: no network,
dispatcher, plugin or Compose rendering runs.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import zipfile

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(ROOT / 'tools')]
import patch_ui13  # noqa: E402
import ui_source_visibility_check as visibility  # noqa: E402

require, file_sha = visibility.require, visibility.file_sha

OWNER = 'com/github/tvbox/osc/mobile/data/SearchViewModel'
OWNERS = (
    OWNER,
    OWNER + '$Companion',
    OWNER + '$SearchTask',
    'com/github/tvbox/osc/mobile/data/SearchUiState',
    'com/github/tvbox/osc/mobile/data/TrendingState',
)
MIGRATED = {OWNER, 'com/github/tvbox/osc/mobile/data/SearchUiState'}
METHODS = (
    'searchHistory()Ljava/util/List;',
    'deleteHistoryItem(Ljava/lang/String;)V',
    'clearHistory()V',
)
HARNESS = HERE / 'ui_search_history_jvm'
HARNESS_MAIN = 'HistoryHarness'
FRAME_FIX = HERE / 'jvm/FrameFix.java'
RUNNER_SOURCES = ('host/tests/ui_search_history_check.py', 'host/tests/jvm/FrameFix.java')
CASE_NAMES = ('empty-read', 'read-three', 'delete-middle', 'delete-missing', 'read-after-delete',
              'delete-cas-retry', 'clear', 'read-after-clear', 'delete-null-item',
              'read-wrong-store-type')
NEGATIVES = ('search-history-key', 'delete-history-mask', 'clear-history-mask', 'delete-null-check')
KEY = 'search_history'


def harness_sources():
    return sorted(str(path) for path in HARNESS.rglob('*.java'))


def extract(run, work, dex, label):
    tree = work / (label + '-smali')
    run([run.paths['tools']['baksmali'], 'disassemble', '-a', '26', '-j', '2', '--classes',
         ','.join('L' + name + ';' for name in OWNERS), '-o', tree, dex], label + '-disassemble')
    staged = {path.relative_to(tree).as_posix()[:-len('.smali')]: path.read_text(encoding='utf-8')
              for path in tree.rglob('*.smali')}
    require(set(staged) == set(OWNERS), 'Selected owner set differs: ' + repr(sorted(set(staged) ^ set(OWNERS))))
    compiled = patch_ui13.methods(staged[OWNER])
    for identity in METHODS:
        require(identity in compiled, label + ' owner lost a migrated method: ' + identity)
    return {'tree': tree, 'texts': staged, 'dexPath': str(Path(dex).resolve()), 'dexSha256': file_sha(dex),
            'methodSha256': {identity: patch_ui13.text_sha(patch_ui13.canonical_method(compiled[identity].group()))
                             for identity in METHODS}}


def build_jar(run, work, tree, label):
    dex = work / (label + '-owners.dex')
    run([run.paths['tools']['smali'], 'assemble', '-a', '26', '-j', '2', '-o', dex, tree], label + '-assemble')
    raw = work / (label + '-raw.jar')
    run([run.paths['tools']['bash'], run.paths['tools']['dex2jar'], '--force', '-o', raw, dex], label + '-dex2jar')
    frame_classes = work / 'frame-classes'
    frame_classes.mkdir(exist_ok=True)
    asm = run.paths['asm']
    if not (frame_classes / 'FrameFix.class').is_file():
        run([run.paths['tools']['javac'], '--release', '8', '-cp', asm, '-d', frame_classes, FRAME_FIX],
            label + '-framefix-javac')
    fixed = work / (label + '.jar')
    run([run.paths['tools']['java'], '-cp', os.pathsep.join((str(frame_classes), str(asm))),
         'FrameFix', raw, fixed], label + '-framefix')
    with zipfile.ZipFile(fixed) as archive:
        entries = sorted(name for name in archive.namelist() if name.endswith('.class'))
    require(OWNER + '.class' in entries, label + ' converted jar omitted the target owner')
    for shadowed in ('com/orhanobut/hawk/Hawk.class', 'com/github/tvbox/osc/util/HistoryHelper.class',
                     'core/ui/fixture/history/HistoryFlow.class'):
        require(shadowed not in entries, label + ' converted jar shadows a test double: ' + shadowed)
    return {'jar': fixed, 'dex': dex, 'dexSha256': file_sha(dex), 'jarSha256': file_sha(fixed),
            'classEntries': entries}


def compile_harness(run, work):
    doubles, harness = work / 'doubles', work / 'harness'
    doubles.mkdir()
    harness.mkdir()
    javac = run.paths['tools']['javac']
    kotlin = str(run.paths['libraries']['kotlin'])
    common = [javac, '-source', '8', '-target', '8', '-g:none', '-encoding', 'UTF-8']
    run([*common, '-cp', kotlin, '-d', str(doubles)] + [source for source in harness_sources()
                                                       if not source.endswith(HARNESS_MAIN + '.java')],
        'javac-doubles')
    run([*common, '-cp', os.pathsep.join((str(doubles), kotlin)), '-d', str(harness),
         str(HARNESS / (HARNESS_MAIN + '.java'))], 'javac-harness')
    return doubles, harness


def replay(run, work, jar, doubles, harness, label, expected=0):
    out = work / (label + '.json')
    classpath = os.pathsep.join((str(harness), str(doubles), str(jar),
                                 str(run.paths['libraries']['kotlin'])))
    process = run([run.paths['tools']['java'], '-ea', '-Xverify:none', '-Xmx512m', '-cp', classpath,
                   HARNESS_MAIN, str(jar), str(doubles), str(run.paths['libraries']['kotlin']), str(out)],
                  label + '-jvm', expected=expected)
    steps = json.loads(out.read_text()) if out.is_file() else None
    return process, steps


def expectations():
    """Independent Python model of the three methods: store, CAS attempts, state delta, keys."""
    read_empty = {'returned': [], 'thrown': None, 'store': {}, 'casAttempts': 0,
                  'statePublished': False, 'changed': {}}
    return [
        ('empty-read', read_empty),
        ('read-three', {'returned': ['a', 'b', 'c'], 'thrown': None,
                        'store': {KEY: ['a', 'b', 'c']}, 'casAttempts': 0,
                        'statePublished': False, 'changed': {}}),
        ('delete-middle', {'returned': None, 'thrown': None, 'store': {KEY: ['a', 'c']},
                           'casAttempts': 1, 'statePublished': True,
                           'changed': {'history': {'before': ['a', 'b', 'c'], 'after': ['a', 'c']}}}),
        ('delete-missing', {'returned': None, 'thrown': None, 'store': {KEY: ['a', 'c']},
                            'casAttempts': 1, 'statePublished': True, 'changed': {}}),
        ('read-after-delete', {'returned': ['a', 'c'], 'thrown': None,
                               'store': {KEY: ['a', 'c']}, 'casAttempts': 0,
                               'statePublished': False, 'changed': {}}),
        ('delete-cas-retry', {'returned': None, 'thrown': None, 'store': {KEY: ['b']},
                              'casAttempts': 3, 'statePublished': True,
                              'changed': {'history': {'before': ['a', 'b'], 'after': ['b']}}}),
        ('clear', {'returned': None, 'thrown': None, 'store': {}, 'casAttempts': 1,
                   'statePublished': True,
                   'changed': {'history': {'before': ['a', 'b'], 'after': []}}}),
        ('read-after-clear', {'returned': [], 'thrown': None, 'store': {}, 'casAttempts': 0,
                              'statePublished': False, 'changed': {}}),
        ('delete-null-item', {'returned': None, 'thrown': 'java.lang.NullPointerException',
                              'store': {KEY: ['a']}, 'casAttempts': 0,
                              'statePublished': False, 'changed': {}}),
        ('read-wrong-store-type', {'returned': None, 'thrown': 'java.lang.ClassCastException',
                                   'store': {KEY: 'bogus'}, 'casAttempts': 0,
                                   'statePublished': False, 'changed': {}}),
    ]


def compare(observed, label):
    wanted = expectations()
    require(observed is not None, label + ' produced no observation file')
    require([row['name'] for row in observed] == [name for name, _ in wanted] == list(CASE_NAMES),
            label + ' step order differs from the frozen contract')
    failures, assertions = [], 0
    for row, (name, expected) in zip(observed, wanted):
        for field in ('returned', 'thrown', 'store', 'casAttempts', 'statePublished', 'changed'):
            assertions += 1
            actual = row.get(field)
            if actual != expected[field]:
                failures.append({'side': label, 'step': name, 'field': field,
                                 'expected': expected[field], 'actual': actual})
    return failures, assertions


def mutate(tree, kind):
    """Four real bytecode mutations of the candidate slice, each caught by the replay."""
    text = tree['texts']
    owner = text[OWNER]
    methods = patch_ui13.methods(owner)
    anchors = {
        'search-history-key': ('searchHistory()Ljava/util/List;',
                               'const-string(?:/jumbo)? (v\\d+), "search_history"',
                               'const-string \\1, "search_history_x"'),
        'delete-history-mask': ('deleteHistoryItem(Ljava/lang/String;)V',
                                r'const (v\d+), 0x7ff7f', r'const \1, 0x7ffff'),
        'clear-history-mask': ('clearHistory()V', r'const (v\d+), 0x7ff7f', r'const \1, 0x7ffff'),
        'delete-null-check': ('deleteHistoryItem(Ljava/lang/String;)V',
                              r'\n\s*invoke-virtual(?:/range)? \{p1(?: \.\. p1)?\}, Ljava/lang/Object;->getClass\(\)Ljava/lang/Class;',
                              ''),
    }
    require(kind in anchors, 'unknown mutation control: ' + kind)
    identity, pattern, replacement = anchors[kind]
    body = methods[identity].group()
    found = re.search(pattern, body)
    require(found is not None, 'mutation anchor is missing: ' + kind)
    mutated = body[:found.start()] + re.sub(pattern, replacement, body[found.start():found.end()], count=1) + body[found.end():]
    require(mutated != body, 'mutation did not change the method: ' + kind)
    staged = dict(text, **{OWNER: owner.replace(body, mutated, 1)})
    tree_dir = Path(tree['tree'].parent) / ('mutant-' + kind) / 'smali'
    if tree_dir.parent.exists():
        shutil.rmtree(tree_dir.parent)
    for name, content in staged.items():
        path = tree_dir / (name + '.smali')
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding='utf-8')
    return tree_dir


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('reference-dex', 'work', 'report'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--candidate-dex', type=Path)
    parser.add_argument('--config', type=Path)
    parser.add_argument('--expected-reference-sha256')
    parser.add_argument('--negatives', action='store_true')
    args = parser.parse_args(argv)
    work, report_path = args.work.resolve(), args.report.resolve()
    require(work.parent == Path('/tmp').resolve() and work.name.startswith('rev-kore-ui-search-history-'),
            'Work must be a fresh /tmp/rev-kore-ui-search-history-* directory')
    require(not work.exists() and not report_path.exists(), 'Work and report must be fresh')
    require(args.reference_dex.is_file(), 'Reference DEX input missing')
    candidate_dex = args.candidate_dex.resolve() if args.candidate_dex else args.reference_dex.resolve()
    require(candidate_dex.is_file(), 'Candidate DEX input missing')
    report = {'status': 'RUNNING', 'owners': list(OWNERS), 'migratedMethods': list(METHODS),
              'caseNames': list(CASE_NAMES), 'deviceTestsExecuted': False, 'networkExecuted': False,
              'pluginExecuted': False, 'dispatcherExecuted': False, 'androidArtExecuted': False,
              'boundaries': ['Only SearchViewModel history methods and SearchUiState execute real DEX bytecode.',
                             'Hawk, HistoryHelper, CollectionsKt emptyList and MutableStateFlow are doubles.',
                             'No device, ART, real store, coroutine dispatcher, network or Compose rendering runs.',
                             'Class verification is off; only the three migrated methods execute.']}
    run = None
    try:
        work.mkdir(parents=True)
        paths = visibility.resolve_paths(args.config)
        run = visibility.Run(paths, work)
        tools = visibility.tool_inventory(paths)
        reference_sha, candidate_sha = file_sha(args.reference_dex), file_sha(candidate_dex)
        if args.expected_reference_sha256:
            require(reference_sha == args.expected_reference_sha256,
                    'Reference DEX is not the frozen pre-seam UI DEX this batch starts from')
        reference = extract(run, work, args.reference_dex.resolve(), 'reference')
        candidate = extract(run, work, candidate_dex, 'candidate')
        changed = [name for name in OWNERS if reference['texts'][name] != candidate['texts'][name]]
        require(set(changed) <= MIGRATED, 'Candidate changed a non-target owner: ' + repr(changed))
        ref_jar = build_jar(run, work, reference['tree'], 'reference')
        can_jar = build_jar(run, work, candidate['tree'], 'candidate')
        doubles, harness = compile_harness(run, work)
        ref_process, ref_steps = replay(run, work, ref_jar['jar'], doubles, harness, 'replay-reference')
        can_process, can_steps = replay(run, work, can_jar['jar'], doubles, harness, 'replay-candidate')
        require('PASS steps=' in ref_process.stdout and 'PASS steps=' in can_process.stdout,
                'Reference or candidate replay did not complete')
        ref_failures, assertions = compare(ref_steps, 'reference')
        can_failures, _ = compare(can_steps, 'candidate')
        require(not ref_failures, 'Reference behavior differs from the independent model: '
                + json.dumps(ref_failures[:3], ensure_ascii=False))
        require(not can_failures, 'Candidate behavior differs from the independent model: '
                + json.dumps(can_failures[:3], ensure_ascii=False))
        require(ref_steps == can_steps, 'Reference and candidate search-history behavior differs')
        source_hashes = {name: file_sha(ROOT / name) for name in RUNNER_SOURCES}
        source_hashes.update({p.relative_to(ROOT).as_posix(): file_sha(p) for p in map(Path, harness_sources())})
        report.update(status='PASS', referenceDexSha256=reference_sha, candidateDexSha256=candidate_sha,
                      caseCount=len(CASE_NAMES), assertionCount=2 * assertions,
                      targetOwnerChanged=bool(changed), changedOwners=changed,
                      classCount=len(OWNERS),
                      referenceSelectedDexSha256=ref_jar['dexSha256'],
                      candidateSelectedDexSha256=can_jar['dexSha256'],
                      referenceJarSha256=ref_jar['jarSha256'], candidateJarSha256=can_jar['jarSha256'],
                      referenceMethodSha256=reference['methodSha256'],
                      candidateMethodSha256=candidate['methodSha256'],
                      observations=ref_steps, sourceHashes=source_hashes, inputsAndTools=tools)
        if args.negatives:
            detected = []
            for kind in NEGATIVES:
                tree = mutate(candidate, kind)
                mutant = build_jar(run, work, tree, 'mutant-' + kind)
                process, steps = replay(run, work, mutant['jar'], doubles, harness,
                                        'replay-mutant-' + kind, expected=None)
                failures = []
                if steps is not None:
                    failures, _ = compare(steps, 'mutant')
                if steps is None or process.returncode != 0:
                    failures = failures or [{'side': 'mutant', 'step': 'replay', 'field': 'exit',
                                             'expected': 0, 'actual': process.returncode}]
                require(failures, 'Negative control was not detected: ' + kind)
                detected.append({'mutation': kind, 'detected': True,
                                 'steps': sorted({row['step'] for row in failures
                                                  if isinstance(row, dict) and row.get('step')}),
                                 'mutatedDexSha256': mutant['dexSha256']})
            report['negatives'] = detected
        require(file_sha(args.reference_dex) == reference_sha and file_sha(candidate_dex) == candidate_sha,
                'A UI DEX input changed during replay')
    except Exception as error:
        report['status'] = 'FAIL'
        report['error'] = type(error).__name__ + ': ' + str(error)
        raise
    finally:
        if run:
            report['commands'] = run.commands
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'status': report['status'], 'caseCount': report.get('caseCount'),
                      'assertionCount': report.get('assertionCount'),
                      'negatives': len(report.get('negatives') or [])}))
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (ValueError, RuntimeError, OSError, subprocess.SubprocessError) as error:
        print('UI_SEARCH_HISTORY_CHECK_FAILED: ' + str(error), file=sys.stderr)
        raise SystemExit(1)
