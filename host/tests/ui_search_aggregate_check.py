#!/usr/bin/env python3
"""Differential replay of the UI SearchViewModel aggregate-publish seam on a controlled JVM.

The frozen reference UI DEX and the candidate UI DEX are sliced down to `SearchViewModel`, its
`SearchTask`/`SearchUiState`/`SourceSearchEntry`/`TrendingState` companions and the comparator the
publish sorts with, reassembled, converted with dex2jar and frame-fixed, so `publishResult` runs its
real bytecode: the `resultOrder`/`orderCounter` write, the tab de-duplication, the empty-result
filter, the ordered merge and the `copy$default` mask. The flow the state is published through, the
order table and the carried items are test doubles. This is neither Android nor device testing: no
network, dispatcher, plugin or Compose rendering runs.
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
COMPARATOR = OWNER + '$publishResult$lambda$1$$inlined$sortedBy$1'
OWNERS = (
    OWNER,
    OWNER + '$Companion',
    OWNER + '$SearchTask',
    'com/github/tvbox/osc/mobile/data/SearchUiState',
    'com/github/tvbox/osc/mobile/data/SourceSearchEntry',
    'com/github/tvbox/osc/mobile/data/TrendingState',
    COMPARATOR,
)
MIGRATED = {OWNER, COMPARATOR, 'com/github/tvbox/osc/mobile/data/SearchUiState'}
METHODS = ('publishResult(Lcom/github/tvbox/osc/mobile/data/SearchViewModel$SearchTask;Ljava/util/List;)V',)
COMPARATOR_METHOD = 'compare(Ljava/lang/Object;Ljava/lang/Object;)I'
HARNESS = HERE / 'ui_search_aggregate_jvm'
HARNESS_MAIN = 'AggregateHarness'
FRAME_FIX = HERE / 'jvm/FrameFix.java'
RUNNER_SOURCES = ('host/tests/ui_search_aggregate_check.py', 'host/tests/jvm/FrameFix.java')
CASE_NAMES = ('single-source', 'two-source-order', 'empty-items-no-tab', 'duplicate-key-single-tab',
              'tabs-empty-add', 'tabs-present-no-add', 'results-retain-old-source',
              'aggregated-skips-empty', 'three-source-shuffled', 'cas-retry-once',
              'cas-identity-mismatch', 'other-fields-preserved', 'null-items-throws')
NEGATIVES = ('tab-dedup-removed', 'aggregated-sort-neutralized', 'items-filter-removed',
             'order-counter-read-only', 'empty-items-tab-guard-removed', 'copy-mask-widened')
# Label-free controls run on the shipped candidate; label-anchored controls run on the frozen
# reference, whose instruction labels are the ones the anchors were derived from.
NEGATIVE_SIDES = {'tab-dedup-removed': 'reference', 'aggregated-sort-neutralized': 'candidate',
                  'items-filter-removed': 'reference', 'order-counter-read-only': 'candidate',
                  'empty-items-tab-guard-removed': 'reference', 'copy-mask-widened': 'candidate'}
STATE_FIELDS = ('aggregated', 'blockedSources', 'history', 'input', 'keyword', 'onlyDefaultSource',
                'resultViewMode', 'results', 'searching', 'selectedTab', 'showSuggestions',
                'suggestions', 'suggestionsLoading', 'tabs', 'trending', 'trendingCat',
                'trendingGroupKey', 'trendingSwitching', 'trendingViewMode')
ROW_FIELDS = ('taskKey', 'items', 'thrown', 'casAttempts', 'casTrace', 'statePublished',
              'orderCounter', 'resultOrder', 'sortLookups', 'changed')
ABSENT = '<absent>'
MISSING_ORDER = 0x7fffffff


def harness_sources():
    return sorted(str(path) for path in HARNESS.rglob('*.java'))


def extract(run, work, dex, label):
    tree = work / (label + '-smali')
    run([run.paths['tools']['baksmali'], 'disassemble', '-a', '26', '-j', '2', '--classes',
         ','.join('L' + name + ';' for name in OWNERS), '-o', tree, dex], label + '-disassemble')
    staged = {path.relative_to(tree).as_posix()[:-len('.smali')]: path.read_text(encoding='utf-8')
              for path in tree.rglob('*.smali')}
    require(set(staged) == set(OWNERS), 'Selected owner set differs: ' + repr(sorted(set(staged) ^ set(OWNERS))))
    owner = patch_ui13.methods(staged[OWNER])
    comparator = patch_ui13.methods(staged[COMPARATOR])
    for identity in METHODS:
        require(identity in owner, label + ' owner lost the aggregate publish method: ' + identity)
    require(COMPARATOR_METHOD in comparator, label + ' slice lost the sorting comparator body')
    return {'tree': tree, 'texts': staged, 'dexPath': str(Path(dex).resolve()), 'dexSha256': file_sha(dex),
            'methodSha256': {identity: patch_ui13.text_sha(patch_ui13.canonical_method(owner[identity].group()))
                             for identity in METHODS},
            'comparatorSha256': patch_ui13.text_sha(
                patch_ui13.canonical_method(comparator[COMPARATOR_METHOD].group()))}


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
    require(COMPARATOR + '.class' in entries, label + ' converted jar omitted the sorting comparator')
    for shadowed in ('core/ui/fixture/aggregate/AggregateFlow.class',
                     'core/ui/fixture/aggregate/TracingOrderMap.class',
                     'core/ui/fixture/aggregate/SearchItem.class',
                     'kotlinx/coroutines/flow/MutableStateFlow.class',
                     'kotlin/collections/MapsKt__MapsKt.class',
                     'kotlin/comparisons/ComparisonsKt__ComparisonsKt.class'):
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


def base(**over):
    """The nineteen-field state every case starts from, before the case overrides grow it."""
    state = {'aggregated': [], 'blockedSources': ['srcBlocked'], 'history': ['h1', 'h2'],
             'input': 'iron', 'keyword': 'iron', 'onlyDefaultSource': False, 'resultViewMode': 0,
             'results': {}, 'searching': True, 'selectedTab': 1, 'showSuggestions': True,
             'suggestions': ['sug1'], 'suggestionsLoading': False, 'tabs': [],
             'trending': {'error': False, 'groups': [], 'loading': False}, 'trendingCat': 3,
             'trendingGroupKey': 'kg', 'trendingSwitching': True, 'trendingViewMode': 0}
    state.update(over)
    return state


def publish(state, order, counter, key, name, items):
    """Independent model of publishResult: order write, entry store, tab rule, ordered merge."""
    order = dict(order)
    order[key] = counter
    counter += 1
    results = {source: [cell[0], cell[1], list(cell[2])] for source, cell in state['results'].items()}
    results[key] = [name, False, list(items)]
    tabs = [[tab[0], tab[1]] for tab in state['tabs']]
    if items and (not tabs or all(tab[0] != key for tab in tabs)):
        tabs.append([key, name])
    merged = sorted((pair for pair in results.items() if pair[1][2]),
                    key=lambda pair: order.get(pair[0], MISSING_ORDER))
    aggregated = [item for pair in merged for item in pair[1][2]]
    lookups = sorted(pair[0] for pair in merged) if len(merged) >= 2 else []
    return (dict(state, results=results, tabs=tabs, aggregated=aggregated), order, counter, lookups)


def changed_fields(before, after):
    return {field: {'before': before[field], 'after': after[field]}
            for field in STATE_FIELDS if before[field] != after[field]}


def expectations():
    """Independent model of the frozen seam, one row per replay step."""
    rows = []

    def emit(name, before, after, order, counter, lookups, key, items,
             attempts=1, trace=('ok',), thrown=None, published=True):
        expected = {'taskKey': key, 'items': items, 'thrown': thrown, 'casAttempts': attempts,
                    'casTrace': list(trace), 'statePublished': published, 'orderCounter': counter,
                    'resultOrder': dict(order), 'sortLookups': lookups,
                    'changed': changed_fields(before, after)}
        expected.update({'state.' + field: after[field] for field in STATE_FIELDS})
        rows.append({'name': name, 'expected': expected})

    initial = base()
    after, order, counter, lookups = publish(initial, {}, 0, 's1', '源一', ['s1:a', 's1:b'])
    emit('single-source#1', initial, after, order, counter, lookups, 's1', ['s1:a', 's1:b'])

    first, order, counter, lookups = publish(base(), {}, 0, 's1', '源一', ['s1:a'])
    emit('two-source-order#1', base(), first, order, counter, lookups, 's1', ['s1:a'])
    second, order, counter, lookups = publish(first, order, counter, 's2', '源二', ['s2:b'])
    emit('two-source-order#2', first, second, order, counter, lookups, 's2', ['s2:b'])

    after, order, counter, lookups = publish(base(), {}, 0, 's3', '源三', [])
    emit('empty-items-no-tab#1', base(), after, order, counter, lookups, 's3', [])

    first, order, counter, lookups = publish(base(), {}, 0, 's1', '源一', ['s1:a'])
    emit('duplicate-key-single-tab#1', base(), first, order, counter, lookups, 's1', ['s1:a'])
    second, order, counter, lookups = publish(first, order, counter, 's1', '源一', ['s1:b'])
    emit('duplicate-key-single-tab#2', first, second, order, counter, lookups, 's1', ['s1:b'])

    loaded = base(results={'s0': ['源零', False, []]})
    after, order, counter, lookups = publish(loaded, {}, 0, 's2', '源二', ['s2:b'])
    emit('tabs-empty-add#1', loaded, after, order, counter, lookups, 's2', ['s2:b'])

    tabbed = base(tabs=[['s1', '源一'], ['s2', '源二']],
                  results={'s1': ['源一', False, ['s1:a']]})
    after, order, counter, lookups = publish(tabbed, {}, 0, 's1', '源一', ['s1:a2'])
    emit('tabs-present-no-add#1', tabbed, after, order, counter, lookups, 's1', ['s1:a2'])

    stale = base(tabs=[['s0', '源零']], results={'s0': ['源零', False, ['s0:x']]})
    after, order, counter, lookups = publish(stale, {}, 0, 's1', '源一', ['s1:a'])
    emit('results-retain-old-source#1', stale, after, order, counter, lookups, 's1', ['s1:a'])

    mixed = base(results={'s0': ['源零', False, []], 's5': ['源五', False, ['s5:y']]})
    after, order, counter, lookups = publish(mixed, {}, 0, 's2', '源二', ['s2:b'])
    emit('aggregated-skips-empty#1', mixed, after, order, counter, lookups, 's2', ['s2:b'])

    shuffled = base(results={'s3': ['源三', False, ['s3:c']], 's1': ['源一', False, ['s1:a']],
                             's2': ['源二', False, ['s2:b']]},
                    tabs=[['s1', '源一'], ['s2', '源二'], ['s3', '源三']])
    after, order, counter, lookups = publish(shuffled, {'s1': 0, 's2': 1, 's3': 2}, 3,
                                             's4', '源四', ['s4:d'])
    emit('three-source-shuffled#1', shuffled, after, order, counter, lookups, 's4', ['s4:d'])

    retried = base(input='retry', keyword='retry', searching=False, selectedTab=7, history=['h9'],
                   results={'s9': ['源九', False, ['s9:z']]}, tabs=[['s9', '源九']])
    after, order, counter, lookups = publish(retried, {}, 0, 's1', '源一', ['s1:a'])
    emit('cas-retry-once#1', base(), after, order, counter, lookups, 's1', ['s1:a'],
         attempts=2, trace=('fail', 'ok'))

    raced = base(keyword='race', results={'s8': ['源八', False, ['s8:w']]},
                 tabs=[['s8', '源八']])
    after, order, counter, lookups = publish(raced, {}, 0, 's1', '源一', ['s1:a'])
    emit('cas-identity-mismatch#1', base(), after, order, counter, lookups, 's1', ['s1:a'],
         attempts=2, trace=('identity-mismatch', 'ok'))

    rich = base(input='iron man', keyword='钢铁', searching=False, selectedTab=9,
                history=['h9', 'h8', 'h7'], resultViewMode=2, trendingViewMode=1, trendingCat=5,
                trendingGroupKey='k9', trendingSwitching=False,
                trending={'error': True, 'groups': ['g1'], 'loading': True},
                suggestions=['x', 'y'], suggestionsLoading=True, showSuggestions=False,
                blockedSources=['a', 'b'], onlyDefaultSource=True)
    after, order, counter, lookups = publish(rich, {}, 0, 's2', '源二', ['s2:a'])
    emit('other-fields-preserved#1', rich, after, order, counter, lookups, 's2', ['s2:a'])

    untouched = base()
    emit('null-items-throws#1', untouched, untouched, {'s1': 0}, 1, [], 's1', None,
         attempts=0, trace=(), thrown='java.lang.NullPointerException', published=False)
    return rows


def compare(observed, label):
    wanted = expectations()
    require(observed is not None, label + ' produced no observation file')
    require([row['name'] for row in observed] == [step['name'] for step in wanted],
            label + ' step order differs from the frozen contract')
    failures, assertions = [], 0
    for row, step in zip(observed, wanted):
        for field, expected in step['expected'].items():
            assertions += 1
            if field.startswith('state.'):
                actual = (row.get('state') or {}).get(field[len('state.'):], ABSENT)
            else:
                actual = row.get(field, ABSENT)
            if actual != expected:
                failures.append({'side': label, 'step': row['name'], 'field': field,
                                 'expected': expected, 'actual': actual})
    return failures, assertions


ANCHORS = {
    'tab-dedup-removed': (
        (r'^\s*goto :goto_88$', '    goto :cond_79'),
    ),
    'aggregated-sort-neutralized': (
        (r'invoke-static \{p1, p0\}, Lkotlin/comparisons/ComparisonsKt__ComparisonsKt;->'
         r'compareValues\(Ljava/lang/Comparable;Ljava/lang/Comparable;\)I\s*move-result p0\s*return p0',
         'const/4 p0, 0x0\n\n    return p0'),
    ),
    'items-filter-removed': (
        (r'invoke-interface \{v8\}, Ljava/util/Collection;->isEmpty\(\)Z\s*move-result v8\s*'
         r'if-nez v8, :cond_97', 'if-nez v8, :goto_filter_add'),
        (r'^\s*invoke-interface \{v5, v6\}, Ljava/util/Collection;->add\(Ljava/lang/Object;\)Z$',
         '    :goto_filter_add\n    invoke-interface {v5, v6}, Ljava/util/Collection;->add(Ljava/lang/Object;)Z'),
    ),
    'order-counter-read-only': (
        (r'invoke-virtual \{(\w+)\}, Ljava/util/concurrent/atomic/AtomicInteger;->getAndIncrement\(\)I',
         r'invoke-virtual {\1}, Ljava/util/concurrent/atomic/AtomicInteger;->get()I'),
    ),
    'empty-items-tab-guard-removed': (
        (r'^\s*if-nez v4, :cond_88$', '    nop'),
    ),
    'copy-mask-widened': (
        (r'const (v\d+), 0x7ff97', r'const \1, 0x7ffff'),
    ),
}


def replace_once(text, pattern, replacement, kind):
    found = list(re.finditer(pattern, text, re.M))
    require(len(found) == 1, 'mutation anchor is not unique for ' + kind + ': ' + str(len(found)))
    return text[:found[0].start()] + found[0].expand(replacement) + text[found[0].end():]


def mutate(tree, kind):
    """Real bytecode mutations of the shipped slice, each one caught by the replay."""
    require(kind in ANCHORS, 'unknown mutation control: ' + kind)
    require(kind in NEGATIVE_SIDES, 'mutation control has no side: ' + kind)
    target = COMPARATOR if kind == 'aggregated-sort-neutralized' else OWNER
    identity = COMPARATOR_METHOD if target == COMPARATOR else METHODS[0]
    text = tree['texts'][target]
    methods = patch_ui13.methods(text)
    require(identity in methods, 'mutation target method is missing: ' + identity)
    body = methods[identity].group()
    mutated = body
    for pattern, replacement in ANCHORS[kind]:
        mutated = replace_once(mutated, pattern, replacement, kind)
    require(mutated != body, 'mutation did not change the method: ' + kind)
    staged = dict(tree['texts'], **{target: text.replace(body, mutated, 1)})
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
    require(work.parent == Path('/tmp').resolve() and work.name.startswith('rev-kore-ui-search-aggregate-'),
            'Work must be a fresh /tmp/rev-kore-ui-search-aggregate-* directory')
    require(not work.exists() and not report_path.exists(), 'Work and report must be fresh')
    require(args.reference_dex.is_file(), 'Reference DEX input missing')
    candidate_dex = args.candidate_dex.resolve() if args.candidate_dex else args.reference_dex.resolve()
    require(candidate_dex.is_file(), 'Candidate DEX input missing')
    report = {'status': 'RUNNING', 'owners': list(OWNERS), 'migratedMethods': list(METHODS),
              'comparatorMethod': COMPARATOR_METHOD, 'caseNames': list(CASE_NAMES),
              'stepNames': [step['name'] for step in expectations()],
              'deviceTestsExecuted': False, 'networkExecuted': False, 'pluginExecuted': False,
              'dispatcherExecuted': False, 'androidArtExecuted': False,
              'boundaries': [
                  'Only publishResult, the sorting comparator and the four state data classes '
                  'execute real DEX bytecode.',
                  'MutableStateFlow (value/compareAndSet with one injectable failure), the resultOrder '
                  'HashMap and the carried SourceSearchEntry items are doubles.',
                  'Kotlin collection/comparison facades that are package private in kotlin-stdlib, '
                  'plus the view-model scope/handler/OkGo/JsLoader stand-ins, are doubles.',
                  'No Android device, ART, app process, store, network, dispatcher, plugin or Compose '
                  'rendering runs.',
                  'Class verification is off; only the aggregate publish path executes.']}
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
        require(set(changed) <= MIGRATED,
                'Candidate changed a non-target owner: ' + repr(changed))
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
        require(ref_steps == can_steps, 'Reference and candidate aggregate-publish behavior differs')
        source_hashes = {name: file_sha(ROOT / name) for name in RUNNER_SOURCES}
        source_hashes.update({p.relative_to(ROOT).as_posix(): file_sha(p) for p in map(Path, harness_sources())})
        report.update(status='PASS', referenceDexSha256=reference_sha, candidateDexSha256=candidate_sha,
                      caseCount=len(CASE_NAMES), stepCount=len(ref_steps),
                      assertionCount=2 * assertions, checkedFields=len(ROW_FIELDS) + len(STATE_FIELDS),
                      targetOwnerChanged=OWNER in changed, changedOwners=changed,
                      classCount=len(OWNERS),
                      referenceSelectedDexSha256=ref_jar['dexSha256'],
                      candidateSelectedDexSha256=can_jar['dexSha256'],
                      referenceJarSha256=ref_jar['jarSha256'], candidateJarSha256=can_jar['jarSha256'],
                      referenceMethodSha256=reference['methodSha256'],
                      candidateMethodSha256=candidate['methodSha256'],
                      referenceComparatorSha256=reference['comparatorSha256'],
                      candidateComparatorSha256=candidate['comparatorSha256'],
                      observations=ref_steps, sourceHashes=source_hashes, inputsAndTools=tools)
        if args.negatives:
            detected = []
            for kind in NEGATIVES:
                side = NEGATIVE_SIDES[kind]
                tree = mutate(candidate if side == 'candidate' else reference, kind)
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
                detected.append({'mutation': kind, 'side': side, 'detected': True,
                                 'steps': sorted({row['step'] for row in failures
                                                  if isinstance(row, dict) and row.get('step')}),
                                 'fields': sorted({row['field'] for row in failures
                                                   if isinstance(row, dict) and row.get('field')})[:6],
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
                      'stepCount': report.get('stepCount'),
                      'assertionCount': report.get('assertionCount'),
                      'negatives': len(report.get('negatives') or [])}))
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (ValueError, RuntimeError, OSError, subprocess.SubprocessError) as error:
        print('UI_SEARCH_AGGREGATE_CHECK_FAILED: ' + str(error), file=sys.stderr)
        raise SystemExit(1)
