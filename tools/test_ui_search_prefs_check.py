#!/usr/bin/env python3
"""Contract checks for the UI SearchViewModel source-blocking replay; DEX evidence comes from its CLI."""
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
FIELDS = ('returned', 'thrown', 'hawkTraffic', 'apiCalls', 'visibilityCalls', 'casAttempts',
          'statePublished', 'store', 'changed')
CASES = ('blocked-empty', 'blocked-three', 'blocked-null-store', 'toggle-block-add',
         'toggle-block-remove', 'toggle-block-cas-retry', 'toggle-null-key', 'set-all-blocked',
         'set-all-unblocked', 'set-all-api-throws', 'set-all-cas-retry', 'set-only-default-true',
         'set-only-default-false', 'set-trending-mode', 'toggle-result-view-0',
         'toggle-result-view-1')
NEGATIVES = ('blocked-key-renamed', 'toggle-always-add', 'toggle-blocked-key-renamed',
             'all-blocked-ignores-arg', 'only-default-key-renamed', 'result-view-mask-widened')


def load_check():
    spec = importlib.util.spec_from_file_location('ui_search_prefs_check',
                                                  HERE / 'ui_search_prefs_check.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


check = load_check()


def fake_owner():
    """Minimal smali text carrying every mutation anchor plus one unrelated method."""
    return '''.class public final Lcom/github/tvbox/osc/mobile/data/SearchViewModel;
.super Ljava/lang/Object;

# virtual methods
.method public final blockedSources()Ljava/util/Set;
    .registers 4

    const-string v0, "mobile_search_blocked_sources"

    new-instance v1, Ljava/util/ArrayList;

    invoke-direct {v1}, Ljava/util/ArrayList;-><init>()V

    invoke-static {v0, v1}, Lcom/orhanobut/hawk/Hawk;->get(Ljava/lang/String;Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object v0

    return-object v0
.end method

.method public final toggleSourceBlocked(Ljava/lang/String;)V
    .registers 8

    const-string v1, "mobile_search_blocked_sources"

    invoke-virtual {p1}, Ljava/lang/String;->getClass()Ljava/lang/Class;

    if-eqz v0, :cond_10

    invoke-virtual {v1, p1}, Ljava/util/Set;->add(Ljava/lang/Object;)Z

    :cond_10
    invoke-static {v1, v2}, Lcom/orhanobut/hawk/Hawk;->put(Ljava/lang/String;Ljava/lang/Object;)V

    return-void
.end method

.method public final setAllSourcesBlocked(Z)V
    .registers 6

    if-eqz p1, :cond_20

    invoke-static {}, Lcom/github/tvbox/osc/api/ApiConfig;->get()Lcom/github/tvbox/osc/api/ApiConfig;

    :cond_20
    return-void
.end method

.method public final setOnlyDefaultSource(Z)V
    .registers 5

    const-string v0, "mobile_search_only_default"

    invoke-static {v0, v1}, Lcom/orhanobut/hawk/Hawk;->put(Ljava/lang/String;Ljava/lang/Object;)V

    return-void
.end method

.method public final setTrendingViewMode(I)V
    .registers 5

    const-string v0, "mobile_trending_view_mode"

    invoke-static {v0, v1}, Lcom/orhanobut/hawk/Hawk;->put(Ljava/lang/String;Ljava/lang/Object;)V

    return-void
.end method

.method public final toggleResultViewMode()V
    .registers 6

    const v0, 0x7feff

    goto :goto_30

    :goto_30
    return-void
.end method

.method public final other()V
    .registers 1
    return-void
.end method
'''


def tree(root, owner=None):
    return {'texts': {check.OWNER: fake_owner() if owner is None else owner},
            'tree': Path(root) / 'smali'}


def observation(name, expected):
    row = {'name': name}
    row.update({field: expected[field] for field in FIELDS})
    return row


class CaseTableTest(unittest.TestCase):
    def test_case_names_are_frozen_unique_and_ordered(self):
        names = [name for name, _ in check.expectations()]
        self.assertEqual(names, list(check.CASE_NAMES))
        self.assertEqual(names, list(CASES))
        self.assertEqual(len(names), len(set(names)))

    def test_every_case_carries_exactly_the_compared_fields(self):
        for name, expected in check.expectations():
            self.assertEqual(set(expected), set(FIELDS), name)

    def test_compare_passes_the_frozen_model_on_both_sides(self):
        observed = [observation(name, expected) for name, expected in check.expectations()]
        failures, assertions = check.compare(observed, 'candidate')
        self.assertEqual(failures, [])
        self.assertEqual(assertions, len(CASES) * len(FIELDS))

    def test_compare_flags_a_field_difference(self):
        observed = [observation(name, expected) for name, expected in check.expectations()]
        observed[1]['store'][check.BLOCKED] = ['a', 'b']
        failures, _ = check.compare(observed, 'candidate')
        self.assertEqual(len(failures), 1)
        self.assertEqual((failures[0]['step'], failures[0]['field'], failures[0]['side']),
                         ('blocked-three', 'store', 'candidate'))
        observed = [observation(name, expected) for name, expected in check.expectations()]
        observed[4]['changed'] = {}
        failures, _ = check.compare(observed, 'candidate')
        self.assertEqual([(row['step'], row['field']) for row in failures],
                         [('toggle-block-remove', 'changed')])

    def test_compare_rejects_a_reordered_or_missing_replay(self):
        observed = [observation(name, expected) for name, expected in check.expectations()]
        with self.assertRaises(ValueError):
            check.compare(list(reversed(observed)), 'candidate')
        with self.assertRaises(ValueError):
            check.compare(None, 'candidate')


class ModelTest(unittest.TestCase):
    def expected(self, name):
        return next(expected for case, expected in check.expectations() if case == name)

    def test_reads_report_the_stored_shape(self):
        self.assertEqual(self.expected('blocked-empty')['hawkTraffic'],
                         ['get:' + check.BLOCKED + ':miss'])
        self.assertEqual(self.expected('blocked-empty')['returned'], [])
        self.assertEqual(self.expected('blocked-three')['returned'], ['a', 'b', 'c'])
        self.assertEqual(self.expected('blocked-null-store')['returned'], [])
        self.assertIsNone(self.expected('blocked-null-store')['store'][check.BLOCKED])
        for case in ('blocked-empty', 'blocked-three', 'blocked-null-store'):
            row = self.expected(case)
            self.assertFalse(row['statePublished'])
            self.assertEqual((row['casAttempts'], row['apiCalls'], row['visibilityCalls']),
                             (0, 0, []))

    def test_toggle_cases_publish_only_the_blocked_set(self):
        for case in ('toggle-block-add', 'toggle-block-remove', 'toggle-block-cas-retry'):
            row = self.expected(case)
            self.assertEqual(set(row['changed']), {'blockedSources'})
            self.assertTrue(row['statePublished'])
        self.assertEqual(self.expected('toggle-block-add')['changed']['blockedSources'],
                         {'before': [], 'after': ['a']})
        self.assertEqual(self.expected('toggle-block-remove')['store'][check.BLOCKED], ['b'])
        self.assertEqual(self.expected('toggle-block-cas-retry')['casAttempts'], 3)

    def test_null_key_fails_before_the_store_is_touched(self):
        row = self.expected('toggle-null-key')
        self.assertEqual(row['thrown'], 'java.lang.NullPointerException')
        self.assertEqual(row['hawkTraffic'], [])
        self.assertFalse(row['statePublished'])

    def test_set_all_reads_visible_sources_unless_unblocking(self):
        blocked = self.expected('set-all-blocked')
        self.assertEqual((blocked['apiCalls'], blocked['visibilityCalls']), (1, ['visible:3']))
        self.assertEqual(blocked['store'][check.BLOCKED], ['s1', 's2'])
        unblocked = self.expected('set-all-unblocked')
        self.assertEqual(unblocked['apiCalls'], 1)
        self.assertEqual(unblocked['store'][check.BLOCKED], [])
        self.assertEqual(unblocked['changed']['blockedSources'],
                         {'before': ['s1', 's2'], 'after': []})

    def test_set_all_keeps_the_state_when_the_source_lookup_throws(self):
        row = self.expected('set-all-api-throws')
        self.assertEqual((row['apiCalls'], row['visibilityCalls'], row['changed']), (1, [], {}))
        self.assertTrue(row['statePublished'])
        self.assertEqual(row['store'][check.BLOCKED], [])


class MutationTest(unittest.TestCase):
    def test_every_control_changes_only_the_target_owner(self):
        with tempfile.TemporaryDirectory(prefix='rev-kore-prefs-test-') as directory:
            for kind in check.NEGATIVES:
                tree_dir = check.mutate(tree(directory), kind)
                owner = (tree_dir / (check.OWNER + '.smali')).read_text(encoding='utf-8')
                self.assertNotEqual(owner, fake_owner(), kind)
                self.assertEqual(sorted(path.relative_to(tree_dir).as_posix() for path
                                        in tree_dir.rglob('*.smali')),
                                 [check.OWNER + '.smali'], kind)

    def test_unknown_control_is_rejected(self):
        with tempfile.TemporaryDirectory(prefix='rev-kore-prefs-test-') as directory:
            with self.assertRaises(ValueError):
                check.mutate(tree(directory), 'no-such-control')

    def test_every_anchor_is_required(self):
        anchors = {'blocked-key-renamed': ('"mobile_search_blocked_sources"',
                                           '"mobile_search_blocked_sources_x"'),
                   'toggle-always-add': ('if-eqz v0, :cond_10', 'nop'),
                   'toggle-blocked-key-renamed': ('"mobile_search_blocked_sources"',
                                                  '"mobile_search_blocked_sources_x"'),
                   'all-blocked-ignores-arg': ('if-eqz p1, :cond_20', 'goto :cond_20'),
                   'only-default-key-renamed': ('"mobile_search_only_default"',
                                                '"mobile_search_only_default_x"'),
                   'result-view-mask-widened': ('const v0, 0x7feff', 'const v0, 0x7ffff')}
        self.assertEqual(set(anchors), set(check.NEGATIVES))
        with tempfile.TemporaryDirectory(prefix='rev-kore-prefs-test-') as directory:
            for kind, (before, after) in anchors.items():
                broken = fake_owner().replace(before, after)
                self.assertNotEqual(broken, fake_owner(), kind)
                with self.assertRaises(ValueError):
                    check.mutate(tree(directory, owner=broken), kind)


class PinnedInventoryTest(unittest.TestCase):
    def test_owner_slice_methods_controls_and_sources(self):
        self.assertEqual(len(check.OWNERS), 5)
        self.assertEqual(len(set(check.OWNERS)), 5)
        self.assertEqual(check.OWNERS[0], check.OWNER)
        self.assertEqual(check.OWNERS[1:3], (check.OWNER + '$Companion',
                                             check.OWNER + '$SearchTask'))
        self.assertEqual(check.OWNERS[3:], ('com/github/tvbox/osc/mobile/data/SearchUiState',
                                            'com/github/tvbox/osc/mobile/data/TrendingState'))
        self.assertEqual(tuple(check.METHODS), (
            'blockedSources()Ljava/util/Set;', 'setAllSourcesBlocked(Z)V',
            'setOnlyDefaultSource(Z)V', 'setTrendingViewMode(I)V', 'toggleResultViewMode()V',
            'toggleSourceBlocked(Ljava/lang/String;)V'))
        self.assertEqual(tuple(check.CASE_NAMES), CASES)
        self.assertEqual(set(check.NEGATIVES), set(NEGATIVES))
        self.assertEqual(check.RUNNER_SOURCES,
                         ('host/tests/ui_search_prefs_check.py', 'host/tests/jvm/FrameFix.java'))

    def test_preference_keys_are_distinct(self):
        keys = (check.BLOCKED, check.ONLY_DEFAULT, check.TRENDING_MODE, check.RESULT_MODE)
        self.assertEqual(len(set(keys)), 4)
        for key in keys:
            self.assertTrue(key.startswith('mobile_'), key)

    def test_harness_sources_are_complete_and_exist(self):
        sources = check.harness_sources()
        self.assertGreaterEqual(len(sources), 25)
        self.assertTrue(all(Path(name).is_file() for name in sources))
        for name in ('PrefsHarness.java', 'core/ui/fixture/prefs/PrefsFlow.java',
                     'com/orhanobut/hawk/Hawk.java', 'com/github/tvbox/osc/api/ApiConfig.java',
                     'com/github/tvbox/osc/mobile/data/SourceVisibilityKt.java',
                     'kotlin/collections/SetsKt__SetsKt.java'):
            self.assertIn(str(HERE / 'ui_search_prefs_jvm' / name), sources)


if __name__ == '__main__':
    unittest.main()
