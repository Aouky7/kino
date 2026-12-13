#!/usr/bin/env python3
"""Contract checks for the UI SearchViewModel scheduler replay; DEX evidence comes from its CLI."""
from __future__ import annotations

import importlib.util
from pathlib import Path
import sys
import unittest

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / 'host/tests'


def load_check():
    spec = importlib.util.spec_from_file_location('ui_search_scheduler_check',
                                                  HERE / 'ui_search_scheduler_check.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


check = load_check()


def fake_owner():
    """Minimal smali text carrying the four mutation anchors and one unrelated method."""
    return '''.class public final Lcom/github/tvbox/osc/mobile/data/SearchViewModel;
.super Ljava/lang/Object;

# virtual methods
.method public final submitTask(Lcom/github/tvbox/osc/mobile/data/SearchViewModel$SearchTask;)Z
    .registers 3
    if-lt v0, v1, :cond_1
    :cond_1
    return v0
.end method

.method public final takeNextTask(Ljava/lang/String;)Lcom/github/tvbox/osc/mobile/data/SearchViewModel$SearchTask;
    .registers 3
    if-nez v0, :cond_1
    :cond_1
    return-object v0
.end method

.method public final markFinished(Ljava/lang/String;Ljava/lang/String;)Z
    .registers 3
    invoke-virtual {v0, v1}, Ljava/util/Set;->remove(Ljava/lang/Object;)Z
    return v0
.end method

.method public final finishIfDone(Ljava/lang/String;)V
    .registers 3
    const v0, 0x7fffb
    return-void
.end method

.method public final other()V
    .registers 1
    return-void
.end method
'''


class CaseTableTest(unittest.TestCase):
    def test_sdk_threads_table(self):
        self.assertEqual(check.max_threads(28), 12)
        self.assertEqual(check.max_threads(29), 12)
        self.assertEqual(check.max_threads(30), 18)
        self.assertEqual(check.max_threads(34), 18)
        self.assertEqual(check.max_threads(35), 24)

    def test_cases_are_named_unique_and_cover_all_five_methods(self):
        for sdk in check.SDKS:
            cases = check.build_cases(sdk)
            names = [case['name'] for case in cases]
            self.assertEqual(len(names), len(set(names)))
            ops = {step['op'] for case in cases for step in case['steps']}
            self.assertEqual(ops, {'submit', 'takeNext', 'startNext', 'markFinished', 'finishIfDone'})

    def test_capacity_cases_use_the_sdk_specific_limit(self):
        for sdk in check.SDKS:
            limit = check.max_threads(sdk)
            by_name = {case['name']: case for case in check.build_cases(sdk)}
            full = [task['key'] for task in by_name['submit-at-capacity']['tasks'] if task['key'].startswith('cap-')]
            under = [task['key'] for task in by_name['submit-under-capacity']['tasks']
                     if task['key'].startswith('cap-')]
            self.assertEqual((len(full), len(under)), (limit, limit - 1))
            self.assertEqual(sorted(by_name['submit-at-capacity']['startedTasks']), sorted(full))

    def test_submit_requires_pending_and_matching_token(self):
        for sdk in check.SDKS:
            by_name = {case['name']: case for case in check.build_cases(sdk)}
            self.assertEqual(check.simulate(by_name['submit-accepted'], sdk)['steps'][0]['return'], True)
            self.assertEqual(check.simulate(by_name['submit-missing-key'], sdk)['steps'][0]['return'], False)
            self.assertEqual(check.simulate(by_name['submit-token-mismatch'], sdk)['steps'][0]['return'], False)
            self.assertEqual(check.simulate(by_name['submit-at-capacity'], sdk)['steps'][0]['return'], False)
            self.assertEqual(check.simulate(by_name['submit-under-capacity'], sdk)['steps'][0]['return'], True)

    def test_take_next_skips_stale_token_released_and_started_tasks(self):
        for sdk in check.SDKS:
            by_name = {case['name']: case for case in check.build_cases(sdk)}
            self.assertEqual(check.simulate(by_name['take-stale-token'], sdk)['steps'][0]['task'], 'a')
            self.assertEqual(check.simulate(by_name['take-released-key'], sdk)['steps'][0]['task'], None)
            self.assertEqual(check.simulate(by_name['take-already-started'], sdk)['steps'][0]['task'], 'b')
            self.assertEqual(check.simulate(by_name['take-mixed-order'], sdk)['steps'][0]['task'], 'b')

    def test_finish_only_runs_when_nothing_is_pending(self):
        for sdk in check.SDKS:
            by_name = {case['name']: case for case in check.build_cases(sdk)}
            pending = check.simulate(by_name['finish-pending-remains'], sdk)['final']
            self.assertEqual((pending['searching'], pending['casAttempts'], pending['scheduler']),
                             (True, 0, []))
            done = check.simulate(by_name['finish-complete'], sdk)['final']
            self.assertEqual(done['searching'], False)
            self.assertEqual(done['scheduler'], ['shutdownNow'])


class CompactTest(unittest.TestCase):
    def test_compact_keeps_known_fields_and_full_schedule_labels(self):
        observation = dict(
            name='x', steps=[dict(op='submit', **{'return': True}, junk=1)],
            final=dict(pending=[], waiting=[], startedKeys=[], startedTasks=['a'], jobs=['a'],
                       searching=True, casAttempts=0, network=[],
                       scheduler=['schedule:3000:a', 'schedule:15000:a', 'shutdownNow'], extra=1))
        view = check.compact(observation)
        self.assertEqual(view['steps'], [dict(op='submit', **{'return': True})])
        self.assertEqual(view['final']['scheduler'], ['schedule:3000:a', 'schedule:15000:a', 'shutdownNow'])
        self.assertNotIn('extra', view['final'])
        self.assertNotIn('exception', view)

    def test_compact_carries_the_exception(self):
        observation = dict(name='x', steps=[], final={}, exception='java.lang.Error: boom')
        self.assertEqual(check.compact(observation)['exception'], 'java.lang.Error: boom')


class MutationTest(unittest.TestCase):
    def test_every_control_changes_only_the_owner_text(self):
        tree = {check.OWNER: fake_owner(), 'kh/Other': '.class public Lkh/Other;\n'}
        for kind in ('capacity-inverted', 'take-token-not-compared', 'mark-finished-adds',
                     'finish-keeps-searching'):
            mutant = check.mutate(tree, kind)
            self.assertNotEqual(mutant[check.OWNER], tree[check.OWNER])
            self.assertEqual(mutant['kh/Other'], tree['kh/Other'])

    def test_unknown_control_is_rejected(self):
        with self.assertRaises(ValueError):
            check.mutate({check.OWNER: fake_owner()}, 'no-such-control')

    def test_missing_anchor_is_rejected(self):
        with self.assertRaises(ValueError):
            check.mutate({check.OWNER: fake_owner().replace('0x7fffb', '0x7ffff')}, 'finish-keeps-searching')


class PinnedInputTest(unittest.TestCase):
    def test_reference_sha_is_the_frozen_final_4_ui_dex(self):
        self.assertEqual(check.REFERENCE_SHA,
                         '5d202c5e7f69813c73586ad9e6898b38eac74c6f4e00fcdfa96a734a597bea2b')

    def test_sdk_groups_are_pinned(self):
        self.assertEqual(check.SDKS, (29, 34, 35))

    def test_owner_set_covers_the_five_method_owners_and_companions(self):
        self.assertIn(check.OWNER, check.OWNERS)
        self.assertEqual(len(check.OWNERS), len(set(check.OWNERS)))
        for suffix in ('$Companion', '$SearchTask', '$submitTask$1'):
            self.assertIn(check.OWNER + suffix, check.OWNERS)
        self.assertEqual(len(check.METHODS), 5)


if __name__ == '__main__':
    unittest.main()
