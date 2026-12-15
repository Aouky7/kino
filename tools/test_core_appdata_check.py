#!/usr/bin/env python3
"""Guards for the AppData lifecycle replay runner (pure functions, no DEX work)."""
import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / 'host/tests'))

import core_appdata_check as runner  # noqa: E402


def observation(name, **fields):
    """A replay row that satisfies every expected field of one case."""
    row = copy.deepcopy(runner.EXPECTED[name])
    row.update(fields)
    return dict(name=name, **row)


def observations():
    return [observation(name) for name in runner.CASES]


class InventoryTests(unittest.TestCase):
    def test_inventory_covers_the_database_lifecycle(self):
        self.assertEqual(runner.CASES, (
            'dbpath', 'get-before-init', 'get-builds-once', 'migration', 'callback',
            'backup-missing', 'backup-copies', 'backup-open', 'restore-existing',
            'restore-directory', 'restore-missing-parent', 'restore-open'))
        self.assertEqual(len(set(runner.CASES)), len(runner.CASES))
        self.assertEqual(set(runner.EXPECTED), set(runner.CASES))

    def test_the_three_spliced_owners_are_the_only_targets(self):
        self.assertEqual(runner.TARGETS, (runner.OWNER, runner.OWNER + '$1', runner.OWNER + '$2'))
        for name in runner.NEGATIVE_CASES:
            self.assertIn(name[2], runner.TARGETS, name[0])

    def test_the_database_name_is_the_one_pinned_in_every_expectation(self):
        self.assertEqual(runner.DB, 'koreplay.v3.db')
        self.assertEqual(runner.EXPECTED['dbpath']['return'], runner.DB)
        self.assertTrue(any(event.startswith('room.builder:' + runner.DB + ':')
                            for event in runner.BUILD_EVENTS))
        self.assertIn('context.getDatabasePath:' + runner.DB, runner.RESTORE_EVENTS)

    def test_assertion_inventory_matches_the_reviewed_count(self):
        expected = sum(runner.count_leaves(runner.EXPECTED[name]) for name in runner.CASES)
        self.assertEqual(runner.ASSERTIONS, 77)
        self.assertEqual(expected, runner.ASSERTIONS)


class EvaluationTests(unittest.TestCase):
    def test_a_faithful_replay_passes_every_case(self):
        errors, count = runner.evaluate(observations())
        self.assertEqual(errors, [])
        self.assertEqual(count, runner.ASSERTIONS)

    def test_a_missing_case_is_refused_instead_of_skipped(self):
        with self.assertRaisesRegex(ValueError, 'missing case: restore-open'):
            runner.evaluate(observations()[:-1])

    def test_a_single_field_drift_is_reported_with_both_values(self):
        rows = observations()
        rows[0] = observation('dbpath', **{'return': 'koreplay.v2.db'})
        errors, count = runner.evaluate(rows)
        self.assertEqual(count, runner.ASSERTIONS)
        self.assertEqual(errors, [dict(case='dbpath', field='return', actual='koreplay.v2.db',
                                       expected=runner.DB)])

    def test_an_unexpected_field_is_reported_rather_than_ignored(self):
        rows = observations()
        rows[1] = observation('get-before-init', extra=True)
        errors, _ = runner.evaluate(rows)
        self.assertEqual(errors, [dict(case='get-before-init', field='extra', error='unexpected',
                                       actual=True)])

    def test_a_narrowed_negative_control_only_judges_its_own_cases(self):
        rows = observations()
        rows[0] = observation('dbpath', **{'return': 'koreplay.v3x.db'})
        self.assertEqual(runner.evaluate(rows)[0][0]['case'], 'dbpath')
        errors, count = runner.evaluate(rows, ('backup-copies',))
        self.assertEqual((errors, count), ([], runner.count_leaves(runner.EXPECTED['backup-copies'])))

    def test_event_sequences_are_compared_in_order_and_whole(self):
        rows = observations()
        expected = runner.EXPECTED['get-builds-once']
        rows[2] = observation('get-builds-once', events=list(reversed(expected['events'])))
        errors, _ = runner.evaluate(rows)
        self.assertEqual([row['field'] for row in errors], ['events'])


class NegativeControlTests(unittest.TestCase):
    def test_every_negative_control_mutates_one_frozen_owner_member(self):
        self.assertEqual(runner.NEGATIVES, (
            'appdata-db-path-suffix', 'appdata-allow-uninitialized', 'appdata-rebuild-each-get',
            'appdata-skip-migration', 'appdata-backup-ignore-missing', 'appdata-restore-skip-copy',
            'appdata-callback-drops-super'))
        for name, cases, owner, find, replace in runner.NEGATIVE_CASES:
            self.assertNotEqual(find, replace, name)
            self.assertTrue(find.strip(), name)
            self.assertTrue(cases and set(cases) <= set(runner.CASES), name)
            self.assertIn(owner, runner.TARGETS, name)

    def test_the_negative_inventory_reaches_every_owner(self):
        owners = {row[2] for row in runner.NEGATIVE_CASES}
        self.assertEqual(owners, set(runner.TARGETS))
        judged = {case for row in runner.NEGATIVE_CASES for case in row[1]}
        self.assertEqual(judged, set(runner.CASES)
                         - {'backup-copies', 'backup-open', 'restore-directory',
                            'restore-missing-parent', 'restore-open'})

    def test_a_negative_control_names_the_behaviour_it_breaks(self):
        anchors = {name: find for name, _, _, find, _ in runner.NEGATIVE_CASES}
        self.assertIn('"' + runner.DB + '"', anchors['appdata-db-path-suffix'])
        self.assertIn('dbInstance', anchors['appdata-rebuild-each-get'])
        self.assertIn('ALTER TABLE `vodRecord` ADD COLUMN `apiUrl` TEXT',
                      anchors['appdata-skip-migration'])
        self.assertEqual(anchors['appdata-callback-drops-super'].count('invoke-super'), 1)


class BoundaryTests(unittest.TestCase):
    def test_the_runner_source_inventory_exists_and_has_no_absolute_paths(self):
        for name in [*runner.RUNNER_SOURCES, *runner.FIXTURE_SOURCES]:
            self.assertFalse(Path(name).is_absolute(), name)
            self.assertTrue((ROOT / name).is_file(), name)

    def test_the_compile_only_shapes_stay_out_of_the_runtime_fixture_set(self):
        self.assertIn('com/github/tvbox/osc/data/AppDataBase', runner.SHAPES)
        for name in runner.FIXTURE_SOURCES:
            owner = Path(name).with_suffix('').as_posix()
            self.assertNotIn('shapes/' + runner.OWNER, owner)
        self.assertFalse(runner.SHAPES & {runner.OWNER, runner.OWNER + '$1', runner.OWNER + '$2'})

    def test_the_target_owners_are_never_taken_from_the_shapes_or_doubles(self):
        packaged = {Path(name).with_suffix('').as_posix() for name in runner.FIXTURE_SOURCES}
        for owner in runner.TARGETS:
            self.assertEqual({path for path in packaged if path.endswith('/' + owner)}, set(), owner)


if __name__ == '__main__':
    unittest.main()
