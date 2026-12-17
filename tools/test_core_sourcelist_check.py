#!/usr/bin/env python3
"""Guards for the SourceViewModel B1a dual-DEX replay runner (pure functions, no DEX work)."""
import json
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'host/tests'))

import core_sourcelist_check as runner  # noqa: E402


def observation(case, **overrides):
    row = dict(runner.expected(case))
    row.update(overrides)
    return row


class CaseInventoryTests(unittest.TestCase):
    def test_inventory_is_unique_and_covers_every_entry(self):
        cases = runner.build_cases()
        names = [case['name'] for case in cases]
        self.assertEqual(len(cases), 77)
        self.assertEqual(len(set(names)), len(names))
        self.assertEqual({case['entry'] for case in cases}, set(runner.ENTRIES))
        kinds = {source['type'] for case in cases for source in case['sources']}
        self.assertEqual(kinds, {0, 1, 3, 4, 9})

    def test_expected_inventory_and_assertion_count_are_frozen(self):
        cases = runner.build_cases()
        fields = sum(len(runner.expected(case)) for case in cases)
        self.assertEqual(fields, 924)
        self.assertEqual(fields + len(cases), 1001)
        failures, assertions = runner.compare(
            cases, [runner.normalise(observation(case)) for case in cases],
            [runner.normalise(observation(case)) for case in cases])
        self.assertEqual((failures, assertions), ([], 1001))

    def test_fixture_json_is_deterministic(self):
        first = json.dumps(runner.build_cases(), ensure_ascii=False, separators=(',', ':'))
        second = json.dumps(runner.build_cases(), ensure_ascii=False, separators=(',', ':'))
        self.assertEqual(first, second)

    def test_every_expected_row_has_the_harness_key_set(self):
        keys = {'name', 'sortResult', 'listResult', 'callback', 'sortCache',
                'extendCacheKeys', 'sortTasks', 'listTasks', 'ret', 'events',
                'requests', 'futureCancels'}
        for case in runner.build_cases():
            self.assertEqual(set(runner.expected(case)), keys, case['name'])


class NormaliseAndCompareTests(unittest.TestCase):
    def test_normalise_drops_logs_and_canonicalises_param_runs(self):
        view = runner.normalise({
            'name': 'x', 'events': ['log.trace:a', 'e1'],
            'requests': ['GET:u', 'params:b=2', 'params:a=1', 'execute:u'],
        })
        self.assertEqual(view['events'], ['e1'])
        self.assertEqual(view['requests'], ['GET:u', 'params:a=1', 'params:b=2', 'execute:u'])

    def test_compare_reports_reference_expectation_and_differential(self):
        case = runner.build_cases()[0]
        expected = runner.normalise(runner.expected(case))
        broken = dict(expected, sortResult=None)
        failures, assertions = runner.compare([case], [broken], [expected])
        self.assertEqual(assertions, len(expected) + 1)
        self.assertTrue(any(row['kind'] == 'reference-expectation' for row in failures))
        self.assertTrue(any(row['kind'] == 'differential' for row in failures))


class StructuralBindingTests(unittest.TestCase):
    def test_unplanned_owner_change_is_rejected(self):
        original = runner.B1A_OWNERS
        try:
            runner.B1A_OWNERS = {'a.smali': {'target()V'}}
            reference = {'a.smali': '.class La;\n.method target()V\n return-void\n.end method\n',
                         'b.smali': 'unplanned'}
            candidate = {'a.smali': '.class La;\n.method target()V\n nop\n.end method\n',
                         'b.smali': 'changed'}
            with self.assertRaisesRegex(ValueError, 'Unplanned owner changed'):
                runner.structural_binding(reference, candidate)
        finally:
            runner.B1A_OWNERS = original

    def test_planned_owner_without_change_is_rejected(self):
        original = runner.B1A_OWNERS
        try:
            runner.B1A_OWNERS = {'a.smali': {'target()V'}}
            text = '.class La;\n.method target()V\n return-void\n.end method\n'
            with self.assertRaisesRegex(ValueError, 'Planned B1a owner is unchanged'):
                runner.structural_binding({'a.smali': text}, {'a.smali': text})
        finally:
            runner.B1A_OWNERS = original


if __name__ == '__main__':
    unittest.main()
