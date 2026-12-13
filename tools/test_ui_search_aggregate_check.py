#!/usr/bin/env python3
"""Contract checks for the UI SearchViewModel aggregate-publish replay; DEX evidence comes from its CLI."""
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
FIELDS = tuple('state.' + name for name in (
    'aggregated', 'blockedSources', 'history', 'input', 'keyword', 'onlyDefaultSource',
    'resultViewMode', 'results', 'searching', 'selectedTab', 'showSuggestions', 'suggestions',
    'suggestionsLoading', 'tabs', 'trending', 'trendingCat', 'trendingGroupKey',
    'trendingSwitching', 'trendingViewMode')) + (
    'taskKey', 'items', 'thrown', 'casAttempts', 'casTrace', 'statePublished', 'orderCounter',
    'resultOrder', 'sortLookups', 'changed')


def load_check():
    spec = importlib.util.spec_from_file_location('ui_search_aggregate_check',
                                                  HERE / 'ui_search_aggregate_check.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


check = load_check()


def fake_owner():
    """Minimal smali text carrying the four owner mutation anchors and one unrelated method."""
    return '''.class public final Lcom/github/tvbox/osc/mobile/data/SearchViewModel;
.super Ljava/lang/Object;

# virtual methods
.method public final publishResult(Lcom/github/tvbox/osc/mobile/data/SearchViewModel$SearchTask;Ljava/util/List;)V
    .registers 28
    invoke-virtual {v4}, Ljava/util/concurrent/atomic/AtomicInteger;->getAndIncrement()I
    if-nez v4, :cond_88
    invoke-interface {v8}, Ljava/util/Collection;->isEmpty()Z
    move-result v8
    if-nez v8, :cond_97
    invoke-interface {v5, v6}, Ljava/util/Collection;->add(Ljava/lang/Object;)Z
    const v4, 0x7ff97
    goto :goto_88
    return-void
.end method

.method public final other()V
    .registers 1
    return-void
.end method
'''


def fake_comparator():
    return '''.class public final Lcom/github/tvbox/osc/mobile/data/SearchViewModel$publishResult$lambda$1$$inlined$sortedBy$1;
.super Ljava/lang/Object;
.implements Ljava/util/Comparator;

# virtual methods
.method public final compare(Ljava/lang/Object;Ljava/lang/Object;)I
    .registers 5

    invoke-static {p1, p0}, Lkotlin/comparisons/ComparisonsKt__ComparisonsKt;->compareValues(Ljava/lang/Comparable;Ljava/lang/Comparable;)I

    move-result p0

    return p0
.end method
'''


def tree(root, owner=None, comparator=None):
    return {'texts': {check.OWNER: fake_owner() if owner is None else owner,
                      check.COMPARATOR: fake_comparator() if comparator is None else comparator},
            'tree': Path(root) / 'smali'}


def observation(name=None, expected=None):
    row = {'name': name, 'state': {field[len('state.'):]: expected[field]
                                   for field in FIELDS if field.startswith('state.')}}
    row.update({field: expected[field] for field in FIELDS if not field.startswith('state.')})
    return row


class CaseTableTest(unittest.TestCase):
    def test_case_and_step_names_are_frozen_unique_and_ordered(self):
        names = [step['name'] for step in check.expectations()]
        self.assertEqual(len(names), 15)
        self.assertEqual(len(names), len(set(names)))
        self.assertEqual(list(dict.fromkeys(name.split('#')[0] for name in names)),
                         list(check.CASE_NAMES))
        for case in check.CASE_NAMES:
            indices = [int(name.split('#')[1]) for name in names if name.split('#')[0] == case]
            self.assertEqual(indices, list(range(1, 1 + len(indices))), case)

    def test_every_step_carries_exactly_the_compared_fields(self):
        for step in check.expectations():
            self.assertEqual(set(step['expected']), set(FIELDS), step['name'])

    def test_compare_passes_the_frozen_model_on_both_sides(self):
        observed = [observation(step['name'], step['expected']) for step in check.expectations()]
        failures, assertions = check.compare(observed, 'candidate')
        self.assertEqual(failures, [])
        self.assertEqual(assertions, 15 * len(FIELDS))

    def test_compare_flags_a_field_difference(self):
        observed = [observation(step['name'], step['expected']) for step in check.expectations()]
        observed[7]['state']['tabs'].append(['s1', '源一'])
        failures, _ = check.compare(observed, 'candidate')
        self.assertEqual(len(failures), 1)
        self.assertEqual((failures[0]['step'], failures[0]['field'], failures[0]['side']),
                         ('tabs-present-no-add#1', 'state.tabs', 'candidate'))

    def test_compare_rejects_a_reordered_or_missing_replay(self):
        observed = [observation(step['name'], step['expected']) for step in check.expectations()]
        with self.assertRaises(ValueError):
            check.compare(list(reversed(observed)), 'candidate')
        with self.assertRaises(ValueError):
            check.compare(None, 'candidate')


class ModelTest(unittest.TestCase):
    def test_tab_rule_needs_items_and_an_unknown_key(self):
        state, _, _, _ = check.publish(check.base(), {}, 0, 's1', '源一', [])
        self.assertEqual(state['tabs'], [])
        state, _, _, _ = check.publish(check.base(), {}, 0, 's1', '源一', ['s1:a'])
        self.assertEqual(state['tabs'], [['s1', '源一']])
        again, _, _, _ = check.publish(state, {'s1': 0}, 1, 's1', '源一', ['s1:b'])
        self.assertEqual(again['tabs'], [['s1', '源一']])

    def test_order_counter_advances_and_duplicates_overwrite(self):
        _, order, counter, _ = check.publish(check.base(), {}, 0, 's1', '源一', ['s1:a'])
        self.assertEqual((order, counter), ({'s1': 0}, 1))
        _, order, counter, _ = check.publish(check.base(tabs=[['s1', '源一']]), {'s1': 4}, 5,
                                            's1', '源一', ['s1:a'])
        self.assertEqual((order, counter), ({'s1': 5}, 6))

    def test_sources_without_an_order_entry_merge_last(self):
        state = check.base(results={'s0': ['源零', False, ['s0:x']]})
        merged, _, _, lookups = check.publish(state, {}, 0, 's1', '源一', ['s1:a'])
        self.assertEqual(merged['aggregated'], ['s1:a', 's0:x'])
        self.assertEqual(lookups, ['s0', 's1'])

    def test_empty_results_are_never_compared(self):
        state = check.base(results={'s0': ['源零', False, []], 's5': ['源五', False, ['s5:y']]})
        merged, _, _, lookups = check.publish(state, {}, 0, 's2', '源二', ['s2:b'])
        self.assertEqual(merged['aggregated'], ['s2:b', 's5:y'])
        self.assertEqual(lookups, ['s2', 's5'])
        single, _, _, lookups = check.publish(check.base(), {}, 0, 's1', '源一', ['s1:a'])
        self.assertEqual(single['aggregated'], ['s1:a'])
        self.assertEqual(lookups, [])


class MutationTest(unittest.TestCase):
    def test_every_control_changes_only_its_target_class(self):
        with tempfile.TemporaryDirectory(prefix='rev-kore-aggregate-test-') as directory:
            for kind in check.NEGATIVES:
                tree_dir = check.mutate(tree(directory), kind)
                owner = (tree_dir / (check.OWNER + '.smali')).read_text(encoding='utf-8')
                comparator = (tree_dir / (check.COMPARATOR + '.smali')).read_text(encoding='utf-8')
                if kind == 'aggregated-sort-neutralized':
                    self.assertNotEqual(comparator, fake_comparator(), kind)
                    self.assertEqual(owner, fake_owner(), kind)
                else:
                    self.assertNotEqual(owner, fake_owner(), kind)
                    self.assertEqual(comparator, fake_comparator(), kind)

    def test_unknown_control_is_rejected(self):
        with tempfile.TemporaryDirectory(prefix='rev-kore-aggregate-test-') as directory:
            with self.assertRaises(ValueError):
                check.mutate(tree(directory), 'no-such-control')

    def test_every_anchor_is_required(self):
        anchors = {'tab-dedup-removed': ('goto :goto_88', 'goto :cond_55'),
                   'aggregated-sort-neutralized': ('compareValues(Ljava/lang/Comparable;'
                                                   'Ljava/lang/Comparable;)I', 'compareValues()I'),
                   'items-filter-removed': ('invoke-interface {v5, v6}, Ljava/util/Collection;->add',
                                            'invoke-interface {v7, v4}, Ljava/util/Collection;->add'),
                   'order-counter-read-only': ('getAndIncrement()I', 'incrementAndGet()I'),
                   'empty-items-tab-guard-removed': ('if-nez v4, :cond_88', 'if-eqz v4, :cond_9b'),
                   'copy-mask-widened': ('const v4, 0x7ff97', 'const v4, 0x7ff7f')}
        self.assertEqual(set(anchors), set(check.NEGATIVES))
        with tempfile.TemporaryDirectory(prefix='rev-kore-aggregate-test-') as directory:
            for kind, (before, after) in anchors.items():
                owner = fake_owner().replace(before, after)
                broken = fake_comparator().replace(before, after)
                with self.assertRaises(ValueError):
                    check.mutate(tree(directory, owner=owner, comparator=broken), kind)


class PinnedInventoryTest(unittest.TestCase):
    def test_owner_slice_methods_controls_and_sources(self):
        self.assertEqual(len(check.OWNERS), 7)
        self.assertEqual(len(set(check.OWNERS)), 7)
        self.assertEqual(check.OWNERS[0], check.OWNER)
        self.assertEqual(check.OWNERS[1:3], (check.OWNER + '$Companion', check.OWNER + '$SearchTask'))
        self.assertEqual(check.OWNERS[3:], ('com/github/tvbox/osc/mobile/data/SearchUiState',
                                            'com/github/tvbox/osc/mobile/data/SourceSearchEntry',
                                            'com/github/tvbox/osc/mobile/data/TrendingState',
                                            check.COMPARATOR))
        self.assertEqual(check.COMPARATOR, check.OWNER + '$publishResult$lambda$1$$inlined$sortedBy$1')
        self.assertEqual(tuple(check.METHODS),
                         ('publishResult(Lcom/github/tvbox/osc/mobile/data/SearchViewModel$SearchTask;'
                          'Ljava/util/List;)V',))
        self.assertEqual(check.COMPARATOR_METHOD, 'compare(Ljava/lang/Object;Ljava/lang/Object;)I')
        self.assertEqual(tuple(check.CASE_NAMES), ('single-source', 'two-source-order',
                                                   'empty-items-no-tab', 'duplicate-key-single-tab',
                                                   'tabs-empty-add', 'tabs-present-no-add',
                                                   'results-retain-old-source', 'aggregated-skips-empty',
                                                   'three-source-shuffled', 'cas-retry-once',
                                                   'cas-identity-mismatch', 'other-fields-preserved',
                                                   'null-items-throws'))
        self.assertEqual(set(check.NEGATIVES), {'tab-dedup-removed', 'aggregated-sort-neutralized',
                                                'items-filter-removed', 'order-counter-read-only',
                                                'empty-items-tab-guard-removed', 'copy-mask-widened'})
        self.assertEqual(check.RUNNER_SOURCES,
                         ('host/tests/ui_search_aggregate_check.py', 'host/tests/jvm/FrameFix.java'))

    def test_harness_sources_are_complete_and_exist(self):
        sources = check.harness_sources()
        self.assertGreaterEqual(len(sources), 20)
        self.assertTrue(all(Path(name).is_file() for name in sources))
        for name in ('AggregateHarness.java', 'core/ui/fixture/aggregate/AggregateFlow.java',
                     'core/ui/fixture/aggregate/TracingOrderMap.java',
                     'core/ui/fixture/aggregate/SearchItem.java'):
            self.assertIn(str(HERE / 'ui_search_aggregate_jvm' / name), sources)


if __name__ == '__main__':
    unittest.main()
