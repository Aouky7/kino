#!/usr/bin/env python3
"""Guards for the RoomDataManger replay runner (pure functions, no DEX work)."""
import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / 'host/tests'))

import core_roomdata_check as runner  # noqa: E402


def observation(name, **fields):
    """A replay row that satisfies every expected field of one case."""
    row = copy.deepcopy(runner.EXPECTED[name])
    row.update(fields)
    return dict(name=name, **row)


def observations():
    return [observation(name) for name in runner.CASES]


class InventoryTests(unittest.TestCase):
    def test_inventory_covers_roomdata_surface(self):
        self.assertEqual(runner.CASES, (
            'static-init', 'gson-build', 'gson-alt-strategy',
            'current-api-default', 'current-api-trim', 'current-api-null',
            'current-api-wrong-type', 'vod-record-name', 'collect-delegation',
            'history-delegation', 'set-collect-true', 'set-collect-false',
            'set-collect-failure', 'insert-record', 'insert-record-failure',
            'null-database-set', 'null-database-record'))
        self.assertEqual(len(set(runner.CASES)), len(runner.CASES))
        self.assertEqual(set(runner.EXPECTED), set(runner.CASES))

    def test_the_single_spliced_owner_is_the_only_target(self):
        self.assertEqual(runner.TARGETS, (runner.OWNER,))
        for name, cases, owner, old, new in runner.NEGATIVE_CASES:
            self.assertEqual(owner, runner.OWNER, name)
            self.assertTrue(cases and set(cases) <= set(runner.CASES), name)
            self.assertNotEqual(old, new, name)

    def test_negative_control_inventory_matches_the_reviewed_set(self):
        self.assertEqual(runner.NEGATIVES, (
            'roomdata-current-api-key', 'roomdata-current-api-no-trim',
            'roomdata-record-name-no-trim', 'roomdata-collect-delete-all-dropped',
            'roomdata-history-lookup-dropped', 'roomdata-set-collect-inverted',
            'roomdata-insert-record-skips-transaction', 'roomdata-gson-drops-field-strategy'))
        self.assertEqual(len(set(runner.NEGATIVES)), 8)

    def test_assertion_inventory_matches_the_reviewed_count(self):
        expected = sum(runner.count_leaves(runner.EXPECTED[name]) for name in runner.CASES)
        self.assertEqual(runner.ASSERTIONS, 67)
        self.assertEqual(expected, runner.ASSERTIONS)

    def test_static_and_gson_expectations_are_pinned(self):
        self.assertEqual(runner.EXPECTED['static-init']['strategyClass'],
                         'com.github.tvbox.osc.cache.RoomDataManger$1')
        self.assertEqual(runner.EXPECTED['static-init']['fieldSkips'],
                         [True, True, False, False, False, False])
        self.assertEqual(runner.EXPECTED['gson-alt-strategy']['gsonStrategyClass'],
                         'fixture.AltStrategy')

    def test_current_api_and_record_name_expectations_are_pinned(self):
        self.assertEqual(runner.EXPECTED['current-api-default']['value'], '')
        self.assertEqual(runner.EXPECTED['current-api-null']['exceptionClass'],
                         'java.lang.NullPointerException')
        self.assertEqual(runner.EXPECTED['current-api-wrong-type']['exceptionClass'],
                         'java.lang.ClassCastException')
        self.assertEqual(runner.EXPECTED['vod-record-name']['names'],
                         ['', '', '', 'Name', '', '剧集🧩'])

    def test_transaction_and_delegation_expectations_are_pinned(self):
        self.assertEqual(runner.EXPECTED['set-collect-true']['events'],
                         [runner.TX_113, 'collect.insert:src:v4:N4:P4', 'tx.end'])
        self.assertEqual(runner.EXPECTED['insert-record']['events'],
                         [runner.TX_C63, 'db.getVodRecordDao',
                          'history.save:dao:api:src:v5:N5:P5', 'tx.end'])
        self.assertEqual(runner.EXPECTED['insert-record-failure']['events'],
                         [runner.TX_C63, 'db.getVodRecordDao',
                          'history.save:dao:api:src:v5:N5:P5'])


class EvaluationTests(unittest.TestCase):
    def test_a_faithful_replay_passes_every_case(self):
        errors, count = runner.evaluate(observations())
        self.assertEqual(errors, [])
        self.assertEqual(count, runner.ASSERTIONS)

    def test_a_missing_case_is_refused_instead_of_skipped(self):
        with self.assertRaisesRegex(ValueError, 'missing case: null-database-record'):
            runner.evaluate(observations()[:-1])

    def test_a_single_field_drift_is_reported_with_both_values(self):
        rows = observations()
        rows[0] = observation('static-init', strategyClass='fixture.AltStrategy')
        errors, count = runner.evaluate(rows)
        self.assertEqual(count, runner.ASSERTIONS)
        self.assertEqual(errors, [dict(case='static-init', field='strategyClass',
                                       actual='fixture.AltStrategy',
                                       expected='com.github.tvbox.osc.cache.RoomDataManger$1')])

    def test_an_unexpected_field_is_reported_rather_than_ignored(self):
        rows = observations()
        rows[1] = observation('gson-build', extra=True)
        errors, _ = runner.evaluate(rows)
        self.assertEqual(errors, [dict(case='gson-build', field='extra', error='unexpected',
                                       actual=True)])

    def test_a_missing_field_is_reported_as_missing(self):
        rows = observations()
        del rows[2]['sameStrategy']
        errors, _ = runner.evaluate(rows)
        self.assertEqual(errors, [dict(case='gson-alt-strategy', field='sameStrategy',
                                       error='missing', expected=True)])


class SourceInventoryTests(unittest.TestCase):
    def test_the_runner_source_inventory_exists_and_has_no_absolute_paths(self):
        for name in [*runner.RUNNER_SOURCES, *runner.FIXTURE_SOURCES]:
            self.assertFalse(Path(name).is_absolute(), name)
            self.assertTrue((ROOT / name).is_file(), name)

    def test_the_fixture_set_has_no_roomdata_fixture_owner(self):
        owners = {Path(name).with_suffix('').as_posix()
                  for name in runner.FIXTURE_SOURCES}
        self.assertNotIn(runner.OWNER, {owner for owner in owners})
        self.assertEqual(runner.FIXTURE_CLASSES,
                         sorted(owner.removeprefix('host/tests/core_roomdata_jvm/fixtures/')
                                for owner in owners))

    def test_the_target_owner_is_never_taken_from_the_fixture(self):
        for name in runner.FIXTURE_SOURCES:
            self.assertNotIn(runner.OWNER, name)


if __name__ == '__main__':
    unittest.main()
