#!/usr/bin/env python3
"""Contract checks for the UI SearchViewModel history replay; DEX evidence comes from its CLI."""
from __future__ import annotations

import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / 'host/tests'
FIELDS = ('returned', 'thrown', 'store', 'casAttempts', 'statePublished', 'changed')


def load_check():
    spec = importlib.util.spec_from_file_location('ui_search_history_check',
                                                  HERE / 'ui_search_history_check.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


check = load_check()


def fake_owner():
    """Minimal smali text carrying the four mutation anchors and one unrelated method."""
    return '''.class public final Lcom/github/tvbox/osc/mobile/data/SearchViewModel;
.super Ljava/lang/Object;

# virtual methods
.method public final searchHistory()Ljava/util/List;
    .registers 3
    const-string v0, "search_history"
    return-object v0
.end method

.method public final deleteHistoryItem(Ljava/lang/String;)V
    .registers 3
    invoke-virtual {p1}, Ljava/lang/Object;->getClass()Ljava/lang/Class;
    const v1, 0x7ff7f
    return-void
.end method

.method public final clearHistory()V
    .registers 3
    const v1, 0x7ff7f
    return-void
.end method

.method public final other()V
    .registers 1
    return-void
.end method
'''


def observation(name=None, expected=None):
    row = dict(name=name)
    row.update({field: expected[field] for field in FIELDS})
    return row


class CaseTableTest(unittest.TestCase):
    def test_case_names_are_frozen_unique_and_ordered(self):
        names = [name for name, _ in check.expectations()]
        self.assertEqual(tuple(names), check.CASE_NAMES)
        self.assertEqual(len(names), len(set(names)))
        self.assertEqual(len(names), 10)

    def test_every_case_carries_exactly_the_compared_fields(self):
        for name, expected in check.expectations():
            self.assertEqual(set(expected), set(FIELDS), name)

    def test_compare_passes_the_frozen_model_on_both_sides(self):
        observed = [observation(name, expected) for name, expected in check.expectations()]
        failures, assertions = check.compare(observed, 'candidate')
        self.assertEqual(failures, [])
        self.assertEqual(assertions, 10 * len(FIELDS))

    def test_compare_flags_a_field_difference(self):
        observed = [observation(name, expected) for name, expected in check.expectations()]
        observed[2]['store'][check.KEY].append('z')
        failures, _ = check.compare(observed, 'candidate')
        self.assertEqual(len(failures), 1)
        self.assertEqual((failures[0]['step'], failures[0]['field'], failures[0]['side']),
                         ('delete-middle', 'store', 'candidate'))

    def test_compare_rejects_a_reordered_or_missing_replay(self):
        observed = [observation(name, expected) for name, expected in check.expectations()]
        with self.assertRaises(ValueError):
            check.compare(list(reversed(observed)), 'candidate')
        with self.assertRaises(ValueError):
            check.compare(None, 'candidate')


class MutationTest(unittest.TestCase):
    def tree(self, text):
        return {'texts': {check.OWNER: text, 'kh/Other': '.class public Lkh/Other;\n'},
                'tree': Path(tempfile.mkdtemp(prefix='rev-kore-history-test-')) / 'smali'}

    def test_every_control_changes_only_the_owner_text(self):
        with tempfile.TemporaryDirectory(prefix='rev-kore-history-test-') as directory:
            tree = {'texts': {check.OWNER: fake_owner(), 'kh/Other': '.class public Lkh/Other;\n'},
                    'tree': Path(directory) / 'smali'}
            for kind in check.NEGATIVES:
                tree_dir = check.mutate(tree, kind)
                owner = (tree_dir / (check.OWNER + '.smali')).read_text(encoding='utf-8')
                other = (tree_dir / 'kh' / 'Other.smali').read_text(encoding='utf-8')
                self.assertNotEqual(owner, fake_owner(), kind)
                self.assertEqual(other, tree['texts']['kh/Other'], kind)

    def test_unknown_control_is_rejected(self):
        with self.assertRaises(ValueError):
            check.mutate(self.tree(fake_owner()), 'no-such-control')

    def test_missing_anchor_is_rejected(self):
        broken = fake_owner().replace('0x7ff7f', '0x7ffff')
        with self.assertRaises(ValueError):
            check.mutate(self.tree(broken), 'clear-history-mask')
        with self.assertRaises(ValueError):
            check.mutate(self.tree(fake_owner().replace('"search_history"', '"other"')),
                         'search-history-key')

    def test_null_check_anchor_needs_the_get_class_call(self):
        stripped = fake_owner().replace(
            '    invoke-virtual {p1}, Ljava/lang/Object;->getClass()Ljava/lang/Class;\n', '')
        with self.assertRaises(ValueError):
            check.mutate(self.tree(stripped), 'delete-null-check')


class PinnedInputTest(unittest.TestCase):
    def test_owner_method_and_key_set(self):
        self.assertEqual(check.KEY, 'search_history')
        self.assertIn(check.OWNER, check.OWNERS)
        self.assertEqual(len(check.OWNERS), len(set(check.OWNERS)))
        for suffix in ('$Companion', '$SearchTask'):
            self.assertIn(check.OWNER + suffix, check.OWNERS)
        self.assertEqual(check.OWNERS[3:], (check.OWNER.replace('ViewModel', 'UiState'),
                                            check.OWNER.replace('SearchViewModel', 'TrendingState')))
        self.assertEqual(tuple(check.METHODS), (
            'searchHistory()Ljava/util/List;',
            'deleteHistoryItem(Ljava/lang/String;)V',
            'clearHistory()V'))
        self.assertEqual(set(check.NEGATIVES), {
            'search-history-key', 'delete-history-mask', 'clear-history-mask', 'delete-null-check'})
        self.assertEqual(check.RUNNER_SOURCES,
                         ('host/tests/ui_search_history_check.py', 'host/tests/jvm/FrameFix.java'))

    def test_harness_sources_are_complete_and_exist(self):
        sources = check.harness_sources()
        self.assertGreaterEqual(len(sources), 20)
        self.assertTrue(all(Path(name).is_file() for name in sources))
        self.assertIn(str(HERE / 'ui_search_history_jvm/HistoryHarness.java'), sources)


if __name__ == '__main__':
    unittest.main()
