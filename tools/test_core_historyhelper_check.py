#!/usr/bin/env python3
"""Guards for the HistoryHelper replay runner (pure functions, no DEX work)."""
import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / 'host/tests'))

import core_historyhelper_check as runner  # noqa: E402


def observation(name, **fields):
    """A replay row that satisfies every expected field of one case."""
    row = copy.deepcopy(runner.EXPECTED[name])
    row.update(fields)
    return dict(name=name, **row)


def observations():
    return [observation(name) for name in runner.CASES]


class InventoryTests(unittest.TestCase):
    def test_inventory_covers_history_helper_surface(self):
        self.assertEqual(runner.CASES, (
            'static-init', 'build-api-line', 'parse-api-line', 'merge-api-lines',
            'search-history-default', 'search-history-move-front', 'search-history-cap',
            'search-history-null', 'clear-search-history', 'api-history',
            'api-history-existing-no-move', 'api-history-cap', 'live-api-history',
            'live-api-history-cap', 'clear-api-line-list', 'hawk-wrong-type'))
        self.assertEqual(len(set(runner.CASES)), len(runner.CASES))
        self.assertEqual(set(runner.EXPECTED), set(runner.CASES))

    def test_the_single_spliced_owner_is_the_only_target(self):
        self.assertEqual(runner.TARGETS, (runner.OWNER,))
        for name in runner.NEGATIVE_CASES:
            self.assertEqual(name[2], runner.OWNER, name[0])

    def test_assertion_inventory_matches_the_reviewed_count(self):
        expected = sum(runner.count_leaves(runner.EXPECTED[name]) for name in runner.CASES)
        self.assertEqual(runner.ASSERTIONS, 175)
        self.assertEqual(expected, runner.ASSERTIONS)

    def test_storage_keys_and_limits_are_pinned(self):
        self.assertEqual(runner.EXPECTED['static-init']['array'], [30, 50, 100])
        self.assertEqual(runner.EXPECTED['search-history-cap']['stored'][0], 'new')
        self.assertEqual(len(runner.EXPECTED['search-history-cap']['stored']), 30)
        self.assertEqual(len(runner.EXPECTED['api-history-cap']['stored']), 30)
        self.assertEqual(len(runner.EXPECTED['live-api-history-cap']['stored']), 30)
        self.assertEqual(runner.EXPECTED['api-history-existing-no-move']['stored'], ['a', 'b'])
        self.assertEqual(runner.EXPECTED['live-api-history']['stored'], ['b', 'a'])


class EvaluationTests(unittest.TestCase):
    def test_a_faithful_replay_passes_every_case(self):
        errors, count = runner.evaluate(observations())
        self.assertEqual(errors, [])
        self.assertEqual(count, runner.ASSERTIONS)

    def test_a_missing_case_is_refused_instead_of_skipped(self):
        with self.assertRaisesRegex(ValueError, 'missing case: hawk-wrong-type'):
            runner.evaluate(observations()[:-1])

    def test_a_single_field_drift_is_reported_with_both_values(self):
        rows = observations()
        rows[0] = observation('static-init', array=[31, 50, 100])
        errors, count = runner.evaluate(rows)
        self.assertEqual(count, runner.ASSERTIONS)
        self.assertEqual(errors, [dict(case='static-init', field='array',
                                       actual=[31, 50, 100], expected=[30, 50, 100])])

    def test_an_unexpected_field_is_reported_rather_than_ignored(self):
        rows = observations()
        rows[1] = observation('build-api-line', extra=True)
        errors, _ = runner.evaluate(rows)
        self.assertEqual(errors, [dict(case='build-api-line', field='extra', error='unexpected',
                                       actual=True)])

    def test_a_narrowed_negative_control_only_judges_its_own_cases(self):
        rows = observations()
        rows[0] = observation('static-init', array=[31, 50, 100])
        self.assertEqual(runner.evaluate(rows)[0][0]['case'], 'static-init')
        errors, count = runner.evaluate(rows, ('merge-api-lines',))
        self.assertEqual((errors, count), ([], runner.count_leaves(runner.EXPECTED['merge-api-lines'])))

    def test_event_sequences_are_compared_in_order_and_whole(self):
        rows = observations()
        expected = runner.EXPECTED['api-history']
        rows[runner.CASES.index('api-history')] = observation(
            'api-history', events=list(reversed(expected['events'])))
        errors, _ = runner.evaluate(rows)
        self.assertEqual([row['field'] for row in errors], ['events'])


class NegativeControlTests(unittest.TestCase):
    def test_every_negative_control_mutates_one_frozen_member(self):
        self.assertEqual(runner.NEGATIVES, (
            'historyhelper-clinit-limits', 'historyhelper-build-separator',
            'historyhelper-parse-name-chop', 'historyhelper-parse-url-no-trim',
            'historyhelper-merge-overwrites-duplicates', 'historyhelper-search-history-append',
            'historyhelper-search-history-cap-threshold', 'historyhelper-api-history-key',
            'historyhelper-live-api-history-key', 'historyhelper-clear-search-key',
            'historyhelper-clear-api-line-source'))
        for name, cases, owner, find, replace in runner.NEGATIVE_CASES:
            self.assertNotEqual(find, replace, name)
            self.assertTrue(find.strip(), name)
            self.assertTrue(cases and set(cases) <= set(runner.CASES), name)
            self.assertIn(owner, runner.TARGETS, name)

    def test_the_negative_inventory_reaches_every_case_with_a_distinct_anchor(self):
        judged = {case for row in runner.NEGATIVE_CASES for case in row[1]}
        for name in ('search-history-default', 'search-history-null', 'hawk-wrong-type'):
            self.assertNotIn(name, judged)
        anchors = [row[3] for row in runner.NEGATIVE_CASES]
        self.assertEqual(len(anchors), len(set(anchors)))

    def test_a_negative_control_names_the_behaviour_it_breaks(self):
        anchors = {name: find for name, _, _, find, _ in runner.NEGATIVE_CASES}
        self.assertIn('"api_history"', anchors['historyhelper-api-history-key'])
        self.assertIn('"live_api_history"', anchors['historyhelper-live-api-history-key'])
        self.assertIn('"search_history"', anchors['historyhelper-clear-search-key'])
        self.assertIn('containsKey', anchors['historyhelper-merge-overwrites-duplicates'])
        self.assertEqual(anchors['historyhelper-search-history-append'].count('add('), 1)


class BoundaryTests(unittest.TestCase):
    def test_the_runner_source_inventory_exists_and_has_no_absolute_paths(self):
        for name in [*runner.RUNNER_SOURCES, *runner.FIXTURE_SOURCES]:
            self.assertFalse(Path(name).is_absolute(), name)
            self.assertTrue((ROOT / name).is_file(), name)

    def test_the_fixture_set_contains_only_the_recording_hawk(self):
        owners = {Path(name).with_suffix('').as_posix()
                  for name in runner.FIXTURE_SOURCES}
        self.assertEqual(owners, {'host/tests/core_historyhelper_jvm/fixtures/com/orhanobut/hawk/Hawk'})
        self.assertNotIn(runner.OWNER, {owner for owner in owners})

    def test_the_target_owner_is_never_taken_from_the_fixture(self):
        for name in runner.FIXTURE_SOURCES:
            self.assertNotIn(runner.OWNER, name)


if __name__ == '__main__':
    unittest.main()
