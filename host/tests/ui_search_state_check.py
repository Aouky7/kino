#!/usr/bin/env python3
"""Differential replay of the UI SearchUiState owner rebuild on a controlled JVM.

The frozen reference UI DEX and the candidate UI DEX are sliced down to `SearchUiState` and the two
model companions its signatures name, reassembled, converted with dex2jar and frame-fixed, so the
nineteen getters, `getHasKeyword`, `entryOf`, `copy`, `equals`, `hashCode` and `toString` execute
their real bytecode. `SearchUiState`, `TrendingState` and `SourceSearchEntry` are the dissected DEX
classes and the Kotlin standard library is the pinned jar; nothing else is loaded. This is neither
Android nor device testing: no network, store, dispatcher, plugin or Compose rendering runs.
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

OWNER = 'com/github/tvbox/osc/mobile/data/SearchUiState'
TRENDING = 'com/github/tvbox/osc/mobile/data/TrendingState'
ENTRY = 'com/github/tvbox/osc/mobile/data/SourceSearchEntry'
OWNERS = (OWNER, TRENDING, ENTRY)
PARAMS = ('Ljava/lang/String;Ljava/lang/String;ZLjava/util/List;ILjava/util/Map;'
          'Ljava/util/List;Ljava/util/List;IIILjava/lang/String;Z'
          'Lcom/github/tvbox/osc/mobile/data/TrendingState;Ljava/util/List;ZZLjava/util/Set;Z')
METHODS = (
    '<init>(' + PARAMS + ')V',
    'copy(' + PARAMS + ')Lcom/github/tvbox/osc/mobile/data/SearchUiState;',
    'entryOf(Ljava/lang/String;)Lcom/github/tvbox/osc/mobile/data/SourceSearchEntry;',
    'equals(Ljava/lang/Object;)Z',
    'getAggregated()Ljava/util/List;',
    'getBlockedSources()Ljava/util/Set;',
    'getHasKeyword()Z',
    'getHistory()Ljava/util/List;',
    'getInput()Ljava/lang/String;',
    'getKeyword()Ljava/lang/String;',
    'getOnlyDefaultSource()Z',
    'getResultViewMode()I',
    'getResults()Ljava/util/Map;',
    'getSearching()Z',
    'getSelectedTab()I',
    'getShowSuggestions()Z',
    'getSuggestions()Ljava/util/List;',
    'getSuggestionsLoading()Z',
    'getTabs()Ljava/util/List;',
    'getTrending()Lcom/github/tvbox/osc/mobile/data/TrendingState;',
    'getTrendingCat()I',
    'getTrendingGroupKey()Ljava/lang/String;',
    'getTrendingSwitching()Z',
    'getTrendingViewMode()I',
    'hashCode()I',
    'toString()Ljava/lang/String;',
)
HARNESS = HERE / 'ui_search_state_jvm'
HARNESS_MAIN = 'StateHarness'
FRAME_FIX = HERE / 'jvm/FrameFix.java'
RUNNER_SOURCES = ('host/tests/ui_search_state_check.py', 'host/tests/jvm/FrameFix.java')
CASE_NAMES = ('getter-input', 'getter-keyword', 'getter-searching', 'getter-tabs',
              'getter-selected-tab', 'getter-results', 'getter-aggregated', 'getter-history',
              'getter-result-view-mode', 'getter-trending-view-mode', 'getter-trending-cat',
              'getter-trending-group-key', 'getter-trending-switching', 'getter-trending',
              'getter-suggestions', 'getter-suggestions-loading', 'getter-show-suggestions',
              'getter-blocked-sources', 'getter-only-default-source', 'getter-identity',
              'has-keyword-non-empty', 'has-keyword-empty', 'has-keyword-blank',
              'entry-of-hit', 'entry-of-miss',
              'entry-of-null-key',
              'ctor-null-input', 'ctor-null-keyword', 'ctor-null-tabs', 'ctor-null-results',
              'ctor-null-aggregated', 'ctor-null-history', 'ctor-null-trending-group-key',
              'ctor-null-trending', 'ctor-null-suggestions', 'ctor-null-blocked-sources',
              'copy-changed-keyword', 'copy-identical', 'equals-field-set', 'copy-field-fidelity',
              'copy-null-fields', 'equals-self', 'equals-same-content',
              'equals-keyword-differs', 'equals-input-differs', 'equals-null-and-foreign',
              'hash-code', 'hash-code-equal-instances', 'hash-code-keyed', 'to-string')
NEGATIVES = ('input-getter-field-swapped', 'has-keyword-inverted', 'hash-multiplier-changed',
             'to-string-separator-renamed', 'equals-input-field-swapped',
             'trending-getter-field-swapped', 'copy-aggregated-field-swapped',
             'equals-history-field-swapped', 'hash-results-field-swapped')
INPUT = '输入 kw'
KEYWORD = 'kw'
BLOCKED = 'b1'
HISTORY = ('h1', 'h2')
SUGGESTION = 's'
TRENDING_GROUP_KEY = 'g'
NPE = 'java.lang.NullPointerException'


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
    require(set(compiled) == set(METHODS) | set(patch_ui13.UI_STATE_FROZEN),
            label + ' owner method inventory differs from the frozen contract')
    return {'tree': tree, 'texts': staged, 'dexPath': str(Path(dex).resolve()), 'dexSha256': file_sha(dex),
            'methodSha256': {identity: patch_ui13.text_sha(patch_ui13.canonical_method(compiled[identity].group()))
                             for identity in METHODS},
            'frozenMethodSha256': {identity: patch_ui13.text_sha(patch_ui13.canonical_method(compiled[identity].group()))
                                   for identity in patch_ui13.UI_STATE_FROZEN}}


def build_jar(run, work, tree, label):
    dex = work / (label + '-owners.dex')
    run([run.paths['tools']['smali'], 'assemble', '-a', '26', '-j', '1', '-o', dex, tree], label + '-assemble')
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
    return {'jar': fixed, 'dex': dex, 'dexSha256': file_sha(dex), 'jarSha256': file_sha(fixed),
            'classEntries': entries}


def compile_harness(run, work):
    harness = work / 'harness'
    harness.mkdir()
    kotlin = str(run.paths['libraries']['kotlin'])
    run([run.paths['tools']['javac'], '-source', '8', '-target', '8', '-g:none', '-encoding', 'UTF-8',
         '-cp', kotlin, '-d', str(harness)] + harness_sources(), 'javac-harness')
    return harness


def replay(run, work, jar, harness, label, expected=0):
    out = work / (label + '.json')
    classpath = os.pathsep.join((str(harness), str(jar), str(run.paths['libraries']['kotlin'])))
    process = run([run.paths['tools']['java'], '-ea', '-Xverify:none', '-Xmx512m', '-cp', classpath,
                   HARNESS_MAIN, str(jar), str(run.paths['libraries']['kotlin']), str(out)],
                  label + '-jvm', expected=expected)
    steps = json.loads(out.read_text()) if out.is_file() else None
    return process, steps


def java_string_hash(text):
    value = 0
    encoded = text.encode('utf-16-be')
    for index in range(0, len(encoded), 2):
        unit = int.from_bytes(encoded[index:index + 2], 'big')
        value = (31 * value + unit) & 0xFFFFFFFF
    return value - 0x100000000 if value >= 0x80000000 else value


def wrap32(value):
    value &= 0xFFFFFFFF
    return value - 0x100000000 if value >= 0x80000000 else value


def boolean_hash(flag):
    return 1231 if flag else 1237


def list_hash(items):
    value = 1
    for item in items:
        element = pair_hash(*item) if isinstance(item, tuple) else java_string_hash(item)
        value = wrap32(31 * value + element)
    return value


def pair_hash(first, second):
    return wrap32(31 * java_string_hash(first) + java_string_hash(second))


def trending_hash(loading, error, groups):
    value = boolean_hash(loading)
    value = wrap32(31 * value + boolean_hash(error))
    return wrap32(31 * value + list_hash(groups))


def entry_hash(key, name, loading, items=()):
    """The frozen `SourceSearchEntry` 31-chain: key, name, loading, items."""
    value = java_string_hash(key)
    value = wrap32(31 * value + java_string_hash(name))
    value = wrap32(31 * value + boolean_hash(loading))
    return wrap32(31 * value + list_hash(list(items)))


def map_hash(entries):
    """`java.util.Map.hashCode`: the sum of every entry hash, with no 31-chain."""
    value = 0
    for key, element in entries:
        value = wrap32(value + (java_string_hash(key) ^ element))
    return value


def state_hash(**members):
    """The released 31-chain, in the frozen constructor order."""
    value = java_string_hash(members['input'])
    value = wrap32(31 * value + java_string_hash(members['keyword']))
    value = wrap32(31 * value + boolean_hash(members['searching']))
    value = wrap32(31 * value + list_hash(members['tabs']))
    value = wrap32(31 * value + members['selected_tab'])
    value = wrap32(31 * value + members['results'])  # empty map contributes 0
    value = wrap32(31 * value + list_hash(members['aggregated']))
    value = wrap32(31 * value + list_hash(members['history']))
    value = wrap32(31 * value + members['result_view_mode'])
    value = wrap32(31 * value + members['trending_view_mode'])
    value = wrap32(31 * value + members['trending_cat'])
    value = wrap32(31 * value + java_string_hash(members['trending_group_key']))
    value = wrap32(31 * value + boolean_hash(members['trending_switching']))
    value = wrap32(31 * value + members['trending'])
    value = wrap32(31 * value + list_hash(members['suggestions']))
    value = wrap32(31 * value + boolean_hash(members['suggestions_loading']))
    value = wrap32(31 * value + boolean_hash(members['show_suggestions']))
    value = wrap32(31 * value + members['blocked_sources'])
    return wrap32(31 * value + boolean_hash(members['only_default_source']))


def expectations():
    """Independent Python model of the twenty-six members over the frozen fixture."""
    hash_code = state_hash(input=INPUT, keyword=KEYWORD, searching=True, tabs=[('t', 'v')],
                           selected_tab=3, results=0, aggregated=[],
                           history=list(HISTORY), result_view_mode=1, trending_view_mode=2,
                           trending_cat=4, trending_group_key=TRENDING_GROUP_KEY,
                           trending_switching=True,
                           trending=trending_hash(False, False, []),
                           suggestions=[SUGGESTION], suggestions_loading=True,
                           show_suggestions=True,
                           blocked_sources=java_string_hash(BLOCKED),
                           only_default_source=True)
    keyed_hash = state_hash(input=INPUT, keyword=KEYWORD, searching=True, tabs=[('t', 'v')],
                            selected_tab=3,
                            results=map_hash([('s1', entry_hash('s1', '来源', False))]),
                            aggregated=[], history=list(HISTORY), result_view_mode=1,
                            trending_view_mode=2, trending_cat=4,
                            trending_group_key=TRENDING_GROUP_KEY, trending_switching=True,
                            trending=trending_hash(False, False, []), suggestions=[SUGGESTION],
                            suggestions_loading=True, show_suggestions=True,
                            blocked_sources=java_string_hash(BLOCKED), only_default_source=True)
    text = ('SearchUiState(input=' + INPUT + ', keyword=' + KEYWORD
            + ', searching=true, tabs=[(t, v)], selectedTab=3, results={}, aggregated=[], history=['
            + ', '.join(HISTORY) + '], resultViewMode=1, trendingViewMode=2, trendingCat=4'
            ', trendingGroupKey=' + TRENDING_GROUP_KEY
            + ', trendingSwitching=true, trending=TrendingState(loading=false, error=false, groups=[])'
            ', suggestions=[' + SUGGESTION + '], suggestionsLoading=true, showSuggestions=true'
            ', blockedSources=[' + BLOCKED + '], onlyDefaultSource=true)')
    rows = [
        ('getter-input', INPUT, None),
        ('getter-keyword', KEYWORD, None),
        ('getter-searching', True, None),
        ('getter-tabs', '[(t, v)]', None),
        ('getter-selected-tab', 3, None),
        ('getter-results', '{}', None),
        ('getter-aggregated', '[]', None),
        ('getter-history', '[' + ', '.join(HISTORY) + ']', None),
        ('getter-result-view-mode', 1, None),
        ('getter-trending-view-mode', 2, None),
        ('getter-trending-cat', 4, None),
        ('getter-trending-group-key', TRENDING_GROUP_KEY, None),
        ('getter-trending-switching', True, None),
        ('getter-trending', 'TrendingState(loading=false, error=false, groups=[])', None),
        ('getter-suggestions', '[' + SUGGESTION + ']', None),
        ('getter-suggestions-loading', True, None),
        ('getter-show-suggestions', True, None),
        ('getter-blocked-sources', '[' + BLOCKED + ']', None),
        ('getter-only-default-source', True, None),
        ('getter-identity', '|'.join(['true'] * 7), None),
        ('has-keyword-non-empty', True, None),
        ('has-keyword-empty', False, None),
        ('has-keyword-blank', True, None),
        ('entry-of-hit', True, None),
        ('entry-of-miss', None, None),
        ('entry-of-null-key', None, NPE),
        ('ctor-null-input', None, NPE),
        ('ctor-null-keyword', None, NPE),
        ('ctor-null-tabs', None, NPE),
        ('ctor-null-results', None, NPE),
        ('ctor-null-aggregated', None, NPE),
        ('ctor-null-history', None, NPE),
        ('ctor-null-trending-group-key', None, NPE),
        ('ctor-null-trending', None, NPE),
        ('ctor-null-suggestions', None, NPE),
        ('ctor-null-blocked-sources', None, NPE),
        ('copy-changed-keyword', 'kw2|true|' + KEYWORD, None),
        ('copy-identical', 'true|true|true', None),
        ('equals-field-set', '|'.join(['false'] * 17), None),
        ('copy-field-fidelity', '|'.join('0' * slot + '1' + '0' * (18 - slot)
                                         for slot in range(19)), None),
        ('copy-null-fields', '|'.join([NPE] * 10), None),
        ('equals-self', True, None),
        ('equals-same-content', True, None),
        ('equals-keyword-differs', False, None),
        ('equals-input-differs', False, None),
        ('equals-null-and-foreign', 'false|false', None),
                   ('hash-code', hash_code, None),
        ('hash-code-equal-instances', True, None),
        ('hash-code-keyed', keyed_hash, None),
        ('to-string', text, None),
    ]
    return [(name, {'returned': returned, 'thrown': thrown}) for name, returned, thrown in rows]


def compare(observed, label):
    wanted = expectations()
    require(observed is not None, label + ' produced no observation file')
    names = [row.get('name') for row in observed]
    require(names == [name for name, _ in wanted] == list(CASE_NAMES),
            label + ' step order differs from the frozen contract')
    failures, assertions = [], 0
    for row, (name, expected) in zip(observed, wanted):
        for field in ('returned', 'thrown'):
            assertions += 1
            actual = row.get(field)
            if actual != expected[field]:
                failures.append({'side': label, 'step': name, 'field': field,
                                 'expected': expected[field], 'actual': actual})
    return failures, assertions


FLIP = {'if-eqz': 'if-nez', 'if-nez': 'if-eqz', 'if-ltz': 'if-gez', 'if-gez': 'if-ltz',
        'if-gtz': 'if-lez', 'if-lez': 'if-gtz', 'if-le': 'if-ge', 'if-ge': 'if-le',
        'if-lt': 'if-gt', 'if-gt': 'if-lt'}


def mutate(tree, kind):
    """Six real bytecode mutations of the candidate slice, each caught by the replay."""
    text = tree['texts']
    owner = text[OWNER]
    methods = patch_ui13.methods(owner)
    anchors = {
        'input-getter-field-swapped': ('getInput()Ljava/lang/String;',
                                       r'(->)input(:Ljava/lang/String;)', r'\1keyword\2'),
        'has-keyword-inverted': ('getHasKeyword()Z',
                                 r'\b(if-(?:eqz|nez|ltz|gez|gtz|lez)) (v\d+), (:[0-9a-f]+)',
                                 lambda match: FLIP[match.group(1)] + ' ' + match.group(2) + ', '
                                 + match.group(3)),
        'hash-multiplier-changed': ('hashCode()I', r'mul-int/lit8 (v\d+), \1, 0x1f',
                                    r'mul-int/lit8 \1, \1, 0x20'),
        'to-string-separator-renamed': ('toString()Ljava/lang/String;',
                                        r'const-string(?:/jumbo)? (v\d+), ", keyword="',
                                        r'const-string \1, ", keywordX="'),
        'equals-input-field-swapped': ('equals(Ljava/lang/Object;)Z',
                                       r'(->)input(:Ljava/lang/String;)', r'\1keyword\2'),
        'trending-getter-field-swapped': ('getTrending()Lcom/github/tvbox/osc/mobile/data/TrendingState;',
                                          r'->trending(:Lcom/github/tvbox/osc/mobile/data/TrendingState;)',
                                          r'->suggestions\1'),
        # G3: `copy` must carry every field across. Both the frozen reference and the
        # rebuild implement `copy` as a constructor call, so no field store exists inside
        # it; the retarget has to hit the parameter load that feeds the `aggregated`
        # constructor slot instead. Landing `history` there makes the per-slot fidelity
        # case see the stolen field rather than the requested one.
        'copy-aggregated-field-swapped': ('copy(' + PARAMS + ')Lcom/github/tvbox/osc/mobile/data/SearchUiState;',
                                          r'(move-object(?:/from16)?) (v\d+), p7\b', r'\1 \2, p8'),
        # G1: `equals` must consult every field; retargeting one field reference makes the
        # one-field-at-a-time case in `equals-field-set` answer true where the model says false.
        'equals-history-field-swapped': ('equals(Ljava/lang/Object;)Z',
                                         r'(->)history(:Ljava/util/List;)', r'\1aggregated\2'),
        # G5: the empty fixture map hashes to 0, so an aggregate that is not the map hash is
        # invisible there; the keyed fixture carries one entry and lands a non-zero contribution.
        'hash-results-field-swapped': ('hashCode()I',
                                       r'Ljava/util/Map;->hashCode\(\)I',
                                       'Ljava/util/Map;->size()I'),
    }
    require(kind in anchors, 'unknown mutation control: ' + kind)
    identity, pattern, replacement = anchors[kind]
    body = methods[identity].group()
    found = re.search(pattern, body)
    require(found is not None, 'mutation anchor is missing: ' + kind)
    swapped = (replacement(found) if callable(replacement)
               else re.sub(pattern, replacement, found.group(), count=1))
    mutated = body[:found.start()] + swapped + body[found.end():]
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
    require(work.parent == Path('/tmp').resolve() and work.name.startswith('rev-kore-ui-search-state-'),
            'Work must be a fresh /tmp/rev-kore-ui-search-state-* directory')
    require(not work.exists() and not report_path.exists(), 'Work and report must be fresh')
    require(args.reference_dex.is_file(), 'Reference DEX input missing')
    candidate_dex = args.candidate_dex.resolve() if args.candidate_dex else args.reference_dex.resolve()
    require(candidate_dex.is_file(), 'Candidate DEX input missing')
    report = {'status': 'RUNNING', 'owners': list(OWNERS), 'migratedMethods': list(METHODS),
              'caseNames': list(CASE_NAMES), 'deviceTestsExecuted': False, 'networkExecuted': False,
              'pluginExecuted': False, 'dispatcherExecuted': False, 'androidArtExecuted': False,
              'boundaries': ['Only the twenty-six SearchUiState members execute real DEX bytecode; TrendingState and SourceSearchEntry supply the fixture values.',
                             'The Kotlin standard library comes from the pinned jar; no double replaces a shipped owner.',
                             'No device, ART, store, coroutine dispatcher, network or Compose rendering runs.',
                             'Class verification is off; the sliced owners are the only code that executes.']}
    run = None
    try:
        work.mkdir(parents=True)
        paths = visibility.resolve_paths(args.config)
        run = visibility.Run(paths, work)
        tools = visibility.tool_inventory(paths)
        reference_sha, candidate_sha = file_sha(args.reference_dex), file_sha(candidate_dex)
        if args.expected_reference_sha256:
            require(reference_sha == args.expected_reference_sha256,
                    'Reference DEX is not the frozen pre-SearchUiState UI DEX this batch starts from')
        reference = extract(run, work, args.reference_dex.resolve(), 'reference')
        candidate = extract(run, work, candidate_dex, 'candidate')
        changed = [name for name in OWNERS if reference['texts'][name] != candidate['texts'][name]]
        require(set(changed) <= {OWNER}, 'Candidate changed a non-target owner: ' + repr(changed))
        ref_jar = build_jar(run, work, reference['tree'], 'reference')
        can_jar = build_jar(run, work, candidate['tree'], 'candidate')
        harness = compile_harness(run, work)
        ref_process, ref_steps = replay(run, work, ref_jar['jar'], harness, 'replay-reference')
        can_process, can_steps = replay(run, work, can_jar['jar'], harness, 'replay-candidate')
        require('PASS steps=' in ref_process.stdout and 'PASS steps=' in can_process.stdout,
                'Reference or candidate replay did not complete')
        ref_failures, assertions = compare(ref_steps, 'reference')
        can_failures, _ = compare(can_steps, 'candidate')
        require(not ref_failures, 'Reference behavior differs from the independent model: '
                + json.dumps(ref_failures[:3], ensure_ascii=False))
        require(not can_failures, 'Candidate behavior differs from the independent model: '
                + json.dumps(can_failures[:3], ensure_ascii=False))
        require(ref_steps == can_steps, 'Reference and candidate SearchUiState behavior differs')
        require(reference['frozenMethodSha256'] == candidate['frozenMethodSha256'],
                'A frozen Kotlin synthetic method changed between the reference and the candidate')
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
                      frozenMethodSha256=candidate['frozenMethodSha256'],
                      observations=ref_steps, sourceHashes=source_hashes, inputsAndTools=tools)
        if args.negatives:
            detected = []
            for kind in NEGATIVES:
                tree = mutate(candidate, kind)
                mutant = build_jar(run, work, tree, 'mutant-' + kind)
                process, steps = replay(run, work, mutant['jar'], harness,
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
        print('UI_SEARCH_STATE_CHECK_FAILED: ' + str(error), file=sys.stderr)
        raise SystemExit(1)
