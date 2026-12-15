#!/usr/bin/env python3
"""Contract checks for the rebuilt SearchUiState replay; DEX evidence comes from its CLI."""
from __future__ import annotations

import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
# Resolved from the marker file so this test keeps working when discovery runs it from tools/.
ROOT = next(parent for parent in Path(__file__).resolve().parents
            if (parent / 'tools/patch_ui13.py').is_file())
HERE = ROOT / 'host/tests'
PARAMS = ('Ljava/lang/String;Ljava/lang/String;ZLjava/util/List;ILjava/util/Map;'
          'Ljava/util/List;Ljava/util/List;IIILjava/lang/String;Z'
          'Lcom/github/tvbox/osc/mobile/data/TrendingState;Ljava/util/List;ZZLjava/util/Set;Z')
CASES = ('getter-input', 'getter-keyword', 'getter-searching', 'getter-tabs',
         'getter-selected-tab', 'getter-results', 'getter-aggregated', 'getter-history',
         'getter-result-view-mode', 'getter-trending-view-mode', 'getter-trending-cat',
         'getter-trending-group-key', 'getter-trending-switching', 'getter-trending',
         'getter-suggestions', 'getter-suggestions-loading', 'getter-show-suggestions',
         'getter-blocked-sources', 'getter-only-default-source', 'getter-identity',
         'has-keyword-non-empty', 'has-keyword-empty', 'has-keyword-blank', 'entry-of-hit',
         'entry-of-miss',
         'entry-of-null-key', 'ctor-null-input', 'ctor-null-keyword', 'ctor-null-tabs',
         'ctor-null-results', 'ctor-null-aggregated', 'ctor-null-history',
         'ctor-null-trending-group-key', 'ctor-null-trending', 'ctor-null-suggestions',
         'ctor-null-blocked-sources', 'copy-changed-keyword', 'copy-identical',
         'equals-field-set', 'copy-field-fidelity', 'copy-null-fields', 'equals-self',
         'equals-same-content', 'equals-keyword-differs', 'equals-input-differs',
         'equals-null-and-foreign', 'hash-code', 'hash-code-equal-instances', 'hash-code-keyed',
         'to-string')
NEGATIVES = ('input-getter-field-swapped', 'has-keyword-inverted', 'hash-multiplier-changed',
             'to-string-separator-renamed', 'equals-input-field-swapped',
             'trending-getter-field-swapped', 'copy-aggregated-field-swapped',
             'equals-history-field-swapped', 'hash-results-field-swapped')


def load_check():
    spec = importlib.util.spec_from_file_location('ui_search_state_check',
                                                  HERE / 'ui_search_state_check.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


check = load_check()


def fake_owner():
    """Minimal smali text carrying every mutation anchor plus one unrelated method."""
    return '''.class public final Lcom/github/tvbox/osc/mobile/data/SearchUiState;
.super Ljava/lang/Object;

# virtual methods
.method public final equals(Ljava/lang/Object;)Z
    .registers 4

    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/data/SearchUiState;->input:Ljava/lang/String;

    iget-object v1, p0, Lcom/github/tvbox/osc/mobile/data/SearchUiState;->history:Ljava/util/List;

    invoke-static {v0, v1}, Lkotlin/jvm/internal/Intrinsics;->areEqual(Ljava/lang/Object;Ljava/lang/Object;)Z

    move-result v0

    return v0
.end method

.method public final copy(''' + PARAMS + ''')Lcom/github/tvbox/osc/mobile/data/SearchUiState;
    .registers 21

    move-object/from16 v8, p7

    return-object p0
.end method

.method public final getHasKeyword()Z
    .registers 3

    invoke-virtual {v0}, Ljava/lang/String;->length()I

    move-result v0

    if-lez v0, :cond_10

    const/4 v0, 0x0

    return v0

    :cond_10
    const/4 v0, 0x1

    return v0
.end method

.method public final getInput()Ljava/lang/String;
    .registers 2

    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/data/SearchUiState;->input:Ljava/lang/String;

    return-object v0
.end method

.method public final getTrending()Lcom/github/tvbox/osc/mobile/data/TrendingState;
    .registers 2

    iget-object v0, p0, Lcom/github/tvbox/osc/mobile/data/SearchUiState;->trending:Lcom/github/tvbox/osc/mobile/data/TrendingState;

    return-object v0
.end method

.method public hashCode()I
    .registers 3

    invoke-interface {v1}, Ljava/util/Map;->hashCode()I

    invoke-virtual {v0}, Ljava/lang/String;->hashCode()I

    move-result v0

    mul-int/lit8 v0, v0, 0x1f

    return v0
.end method

.method public toString()Ljava/lang/String;
    .registers 4

    new-instance v0, Ljava/lang/StringBuilder;

    const-string v1, ", keyword="

    invoke-direct {v0, v1}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    return-object v0
.end method

.method public final unrelated()V
    .registers 1

    return-void
.end method
'''


def tree(directory, owner=None):
    return {'texts': {check.OWNER: owner if owner is not None else fake_owner()},
            'tree': Path(directory) / 'smali'}


def observed(values=None):
    rows = []
    for name, expected in check.expectations():
        rows.append({'name': name,
                     'returned': expected['returned'] if values is None else values.get(name, expected['returned']),
                     'thrown': expected['thrown']})
    return rows


class ModelTest(unittest.TestCase):
    def test_primitive_hashes_match_java(self):
        self.assertEqual(check.java_string_hash(''), 0)
        self.assertEqual(check.java_string_hash('abc'), 96354)
        self.assertEqual(check.java_string_hash('kw'), 3436)
        self.assertEqual(check.boolean_hash(True), 1231)
        self.assertEqual(check.boolean_hash(False), 1237)
        self.assertEqual(check.list_hash([]), 1)
        self.assertEqual(check.pair_hash('t', 'v'), 31 * 116 + 118)

    def test_entry_and_map_hashes_match_java_collections(self):
        self.assertEqual(check.map_hash([]), 0)
        self.assertEqual(check.map_hash([('a', 5)]), check.java_string_hash('a') ^ 5)
        self.assertEqual(check.map_hash([('a', 5), ('b', 7)]),
                         (check.java_string_hash('a') ^ 5) + (check.java_string_hash('b') ^ 7))
        # Frozen `SourceSearchEntry("s1", "来源", false, [])` chain: key, name, loading, items.
        chain = check.java_string_hash('s1')
        chain = check.wrap32(31 * chain + check.java_string_hash('来源'))
        chain = check.wrap32(31 * chain + check.boolean_hash(False))
        self.assertEqual(check.entry_hash('s1', '来源', False),
                         check.wrap32(31 * chain + check.list_hash([])))

    def test_chain_reacts_to_members_but_not_to_identity(self):
        members = dict(input=check.INPUT, keyword=check.KEYWORD, searching=True,
                       tabs=[('t', 'v')], selected_tab=3, results=0, aggregated=[],
                       history=list(check.HISTORY), result_view_mode=1, trending_view_mode=2,
                       trending_cat=4, trending_group_key=check.TRENDING_GROUP_KEY,
                       trending_switching=True,
                       trending=check.trending_hash(False, False, []),
                       suggestions=[check.SUGGESTION], suggestions_loading=True,
                       show_suggestions=True, blocked_sources=check.java_string_hash(check.BLOCKED),
                       only_default_source=True)
        self.assertEqual(check.state_hash(**members), check.state_hash(**dict(members)))
        for name, value in (('keyword', 'kw2'), ('selected_tab', 4), ('searching', False),
                            ('blocked_sources', 0), ('only_default_source', False)):
            self.assertNotEqual(check.state_hash(**dict(members, **{name: value})),
                                check.state_hash(**members), name)

    def test_frozen_fixture_hash_and_label(self):
        rows = dict(check.expectations())
        self.assertEqual(rows['hash-code']['returned'], -10017158)
        self.assertEqual(rows['to-string']['returned'],
                         'SearchUiState(input=' + check.INPUT + ', keyword=' + check.KEYWORD
                         + ', searching=true, tabs=[(t, v)], selectedTab=3, results={}, aggregated=[], '
                         'history=[h1, h2], resultViewMode=1, trendingViewMode=2, trendingCat=4, '
                         'trendingGroupKey=g, trendingSwitching=true, '
                         'trending=TrendingState(loading=false, error=false, groups=[]), '
                         'suggestions=[s], suggestionsLoading=true, showSuggestions=true, '
                         'blockedSources=[b1], onlyDefaultSource=true)')
        self.assertEqual(rows['copy-identical']['returned'], 'true|true|true')
        self.assertEqual(rows['copy-changed-keyword']['returned'], 'kw2|true|kw')
        self.assertEqual(rows['entry-of-null-key'],
                         {'returned': None, 'thrown': 'java.lang.NullPointerException'})
        nulls = [name for name in rows if name.startswith('ctor-null-')]
        self.assertEqual(len(nulls), 10)
        self.assertTrue(all(rows[name]['thrown'] == 'java.lang.NullPointerException' for name in nulls))
        self.assertTrue(all(rows[name]['returned'] is None for name in nulls))
        self.assertEqual(rows['has-keyword-empty']['returned'], False)
        self.assertEqual(rows['has-keyword-non-empty']['returned'], True)
        self.assertEqual(rows['has-keyword-blank']['returned'], True)
        self.assertEqual(rows['getter-identity']['returned'], '|'.join(['true'] * 7))
        self.assertEqual(rows['hash-code-keyed']['returned'], 1698569203)
        self.assertEqual(rows['equals-field-set']['returned'], '|'.join(['false'] * 17))
        self.assertEqual(rows['copy-field-fidelity']['returned'],
                         '|'.join('0' * slot + '1' + '0' * (18 - slot) for slot in range(19)))
        self.assertEqual(rows['copy-null-fields']['returned'],
                         '|'.join(['java.lang.NullPointerException'] * 10))

    def test_case_names_and_order_are_frozen(self):
        self.assertEqual(tuple(name for name, _ in check.expectations()), CASES)
        self.assertEqual(tuple(check.CASE_NAMES), CASES)
        self.assertEqual(len(set(CASES)), len(CASES))
        self.assertEqual(len(CASES), 50)


class CompareTest(unittest.TestCase):
    def test_matching_observations_pass(self):
        failures, assertions = check.compare(observed(), 'candidate')
        self.assertEqual(failures, [])
        self.assertEqual(assertions, 2 * len(CASES))

    def test_missing_file_and_reordered_steps_are_rejected(self):
        with self.assertRaisesRegex(ValueError, 'no observation'):
            check.compare(None, 'candidate')
        rows = observed()
        with self.assertRaisesRegex(ValueError, 'step order'):
            check.compare(list(reversed(rows)), 'candidate')
        with self.assertRaisesRegex(ValueError, 'step order'):
            check.compare(rows[:-1], 'candidate')

    def test_single_field_drift_is_reported(self):
        failures, _ = check.compare(observed({'getter-selected-tab': 4}), 'candidate')
        self.assertEqual([(row['step'], row['field'], row['expected'], row['actual'])
                          for row in failures], [('getter-selected-tab', 'returned', 3, 4)])
        rows = observed()
        rows[[row['name'] for row in rows].index('entry-of-null-key')]['thrown'] = None
        failures, _ = check.compare(rows, 'candidate')
        self.assertEqual([row['field'] for row in failures], ['thrown'])


class MutationTest(unittest.TestCase):
    def test_every_control_changes_only_the_target_owner(self):
        with tempfile.TemporaryDirectory(prefix='rev-kore-state-test-') as directory:
            for kind in check.NEGATIVES:
                tree_dir = check.mutate(tree(directory), kind)
                owner = (tree_dir / (check.OWNER + '.smali')).read_text(encoding='utf-8')
                self.assertNotEqual(owner, fake_owner(), kind)
                self.assertEqual(sorted(path.relative_to(tree_dir).as_posix() for path
                                        in tree_dir.rglob('*.smali')),
                                 [check.OWNER + '.smali'], kind)

    def test_unknown_control_is_rejected(self):
        with tempfile.TemporaryDirectory(prefix='rev-kore-state-test-') as directory:
            with self.assertRaises(ValueError):
                check.mutate(tree(directory), 'no-such-control')

    def test_every_anchor_is_required(self):
        anchors = {'input-getter-field-swapped':
                       ('->input:Ljava/lang/String;', '->other:Ljava/lang/String;'),
                   'has-keyword-inverted': ('if-lez v0, :cond_10', 'goto :cond_10'),
                   'hash-multiplier-changed': ('mul-int/lit8 v0, v0, 0x1f', 'nop'),
                   'to-string-separator-renamed': ('const-string v1, ", keyword="', 'const-string v1, ""'),
                   'equals-input-field-swapped':
                       ('->input:Ljava/lang/String;', '->other:Ljava/lang/String;'),
                   'trending-getter-field-swapped':
                       ('->trending:Lcom/github/tvbox/osc/mobile/data/TrendingState;',
                        '->other:Lcom/github/tvbox/osc/mobile/data/TrendingState;'),
                   'copy-aggregated-field-swapped': ('move-object/from16 v8, p7', 'nop'),
                   'equals-history-field-swapped':
                       ('->history:Ljava/util/List;', '->other:Ljava/util/List;'),
                   'hash-results-field-swapped':
                       ('Ljava/util/Map;->hashCode()I', 'Ljava/util/Map;->size()I')}
        self.assertEqual(set(anchors), set(check.NEGATIVES))
        with tempfile.TemporaryDirectory(prefix='rev-kore-state-test-') as directory:
            for kind, (before, after) in anchors.items():
                broken = fake_owner().replace(before, after)
                self.assertNotEqual(broken, fake_owner(), kind)
                with self.assertRaises(ValueError):
                    check.mutate(tree(directory, owner=broken), kind)


class PinnedInventoryTest(unittest.TestCase):
    def test_owner_slice_methods_controls_and_sources(self):
        self.assertEqual(check.OWNER, 'com/github/tvbox/osc/mobile/data/SearchUiState')
        self.assertEqual(check.TRENDING, 'com/github/tvbox/osc/mobile/data/TrendingState')
        self.assertEqual(check.ENTRY, 'com/github/tvbox/osc/mobile/data/SourceSearchEntry')
        self.assertEqual(check.OWNERS, (check.OWNER, check.TRENDING, check.ENTRY))
        self.assertEqual(len(set(check.OWNERS)), 3)
        self.assertEqual(len(check.METHODS), 26)
        self.assertEqual(len(set(check.METHODS)), 26)
        self.assertEqual(check.METHODS[0], '<init>(' + PARAMS + ')V')
        self.assertEqual(check.METHODS[1], 'copy(' + PARAMS + ')Lcom/github/tvbox/osc/mobile/data/SearchUiState;')
        self.assertIn('getHasKeyword()Z', check.METHODS)
        self.assertIn('entryOf(Ljava/lang/String;)Lcom/github/tvbox/osc/mobile/data/SourceSearchEntry;',
                      check.METHODS)
        for frozen in check.patch_ui13.UI_STATE_FROZEN:
            self.assertNotIn(frozen, check.METHODS)
        self.assertEqual(len(check.METHODS) + len(check.patch_ui13.UI_STATE_FROZEN), 29)
        self.assertEqual(set(check.NEGATIVES), set(NEGATIVES))
        self.assertEqual(check.RUNNER_SOURCES,
                         ('host/tests/ui_search_state_check.py', 'host/tests/jvm/FrameFix.java'))

    def test_fixture_values_are_distinct(self):
        values = (check.INPUT, check.KEYWORD, check.BLOCKED, check.SUGGESTION,
                  check.TRENDING_GROUP_KEY)
        self.assertEqual(len(set(values)), len(values))
        self.assertNotEqual(check.INPUT, check.KEYWORD)

    def test_harness_source_is_pinned(self):
        sources = check.harness_sources()
        self.assertEqual(sources, [str(HERE / 'ui_search_state_jvm' / (check.HARNESS_MAIN + '.java'))])
        self.assertTrue(all(Path(name).is_file() for name in sources))
        self.assertTrue((HERE / 'jvm/FrameFix.java').is_file())


if __name__ == '__main__':
    unittest.main()
