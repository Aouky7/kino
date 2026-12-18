#!/usr/bin/env python3
"""Guards for the SourceViewModel B3 dual-DEX replay runner (pure functions)."""
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'host/tests'))

import core_play_check as runner  # noqa: E402


class SeamTests(unittest.TestCase):
    def test_planned_method_count_is_frozen(self):
        total = sum(len(methods) for methods in runner.PLAY_OWNERS.values())
        self.assertEqual(total, 34)
        self.assertEqual(set(runner.PLAY_OWNERS), {
            'com/github/tvbox/osc/viewmodel/SourceViewModel',
            'com/github/tvbox/osc/viewmodel/SourceViewModel$PushUrl',
            'com/github/tvbox/osc/viewmodel/SourceViewModel$21',
            'com/github/tvbox/osc/viewmodel/SourceViewModel$21$1',
            'com/github/tvbox/osc/viewmodel/SourceViewModel$22',
            'com/github/tvbox/osc/viewmodel/SourceViewModel$23',
            'com/github/tvbox/osc/viewmodel/SourceViewModel$24',
        })

    def test_mutants_target_planned_methods(self):
        for kind, (owner, method, old, new) in runner.MUTANTS.items():
            self.assertIn(owner, runner.PLAY_OWNERS, kind)
            self.assertIn(method, runner.PLAY_OWNERS[owner], kind)
            self.assertNotEqual(old, new, kind)

    def test_reference_sha_is_the_b2_gate_candidate(self):
        self.assertEqual(len(runner.REFERENCE_SHA), 64)
        self.assertEqual(runner.REFERENCE_SHA, runner.REFERENCE_SHA.lower())

    def test_source_hash_set_names_every_input(self):
        hashes = runner.source_hashes()
        for name in runner.SOURCE_FILES:
            self.assertIn(name, hashes)
        self.assertIn('host/tests/core_sourcelist_jvm/PlayHarness.java', hashes)


class FixtureAccountingTests(unittest.TestCase):
    def test_assertion_count_counts_expectations_and_events(self):
        cases = [
            {'name': 'a', 'expect': {'x': 1, 'y': 2}, 'eventsContain': ['e1'], 'eventsExclude': ['e2']},
            {'name': 'b', 'expect': {'z': 3}},
        ]
        self.assertEqual(runner.assertion_count(cases), 5)

    def test_assertion_count_tolerates_absent_keys(self):
        self.assertEqual(runner.assertion_count([{'name': 'a'}]), 0)

    def test_assertion_count_includes_recorded_traffic(self):
        cases = [{'name': 'a', 'requestsContain': ['params:extend={"a":1}']}]
        self.assertEqual(runner.assertion_count(cases), 1)


class CompareTests(unittest.TestCase):
    def observation(self, name, **fields):
        row = {'name': name, 'ret': None, 'playResult': None, 'events.main': [],
               'events.pool': [], 'requestsMain': [], 'requestsPool': [],
               'postValueCount': 0, 'quiesced': True}
        row.update(fields)
        return row

    def test_compare_accepts_identical_observations(self):
        case = {'name': 'a', 'entry': 'getPlay'}
        row = self.observation('a')
        self.assertEqual(runner.compare([case], [row], [dict(row)]), [])

    def test_compare_reports_any_differing_field(self):
        case = {'name': 'a', 'entry': 'getPlay'}
        left = self.observation('a', postValueCount=1)
        right = self.observation('a', postValueCount=0)
        failures = runner.compare([case], [left], [right])
        self.assertEqual(len(failures), 1)
        self.assertEqual(failures[0]['kind'], 'differential')

    def test_compare_requires_the_same_case_order(self):
        cases = [{'name': 'a', 'entry': 'getPlay'}, {'name': 'b', 'entry': 'createPushDetail'}]
        left = [self.observation('b'), self.observation('a')]
        with self.assertRaises(ValueError):
            runner.compare(cases, left, left)

    def test_case_rows_summarise_the_thread_split_shape(self):
        case = {'name': 'a', 'entry': 'getPlay'}
        row = self.observation('a', postValueCount=1)
        del row['events.main']
        del row['events.pool']
        row['events.main'] = ['e1', 'e2']
        row['events.pool'] = ['e3']
        rows = runner.case_rows([case], [row], [dict(row)])
        self.assertEqual(rows[0]['identical'], True)
        self.assertEqual(rows[0]['events'], 3)
        self.assertEqual(rows[0]['requests'], 0)

    def test_case_rows_still_summarise_the_flat_shape(self):
        case = {'name': 'a', 'entry': 'getPlay'}
        row = self.observation('a', events=['e1'], requests=['GET:x'], postValueCount=1)
        del row['events.main']
        del row['events.pool']
        del row['requestsMain']
        del row['requestsPool']
        rows = runner.case_rows([case], [row], [dict(row)])
        self.assertEqual(rows[0]['identical'], True)
        self.assertEqual(rows[0]['events'], 1)
        self.assertEqual(rows[0]['requests'], 1)


class OriginTests(unittest.TestCase):
    def build(self, source, library):
        origins = {name: str(source) for name in runner.TARGET_CLASSES}
        for name in runner.LIBRARY_CLASSES:
            origins[name] = str(library)
        return {
            'targetOriginsVerified': True,
            'libraryOriginVerified': True,
            'harnessOriginVerified': True,
            'expectedSourceJar': str(source),
            'expectedLibraryJar': str(library),
            'origins': origins,
            'harnessOrigins': {name: '/tmp/classes' for name in runner.SHADOWED_CLASSES},
        }

    def test_validate_origins_accepts_the_expected_layout(self):
        report = self.build('/tmp/side.jar', '/tmp/libs.jar')
        self.assertTrue(runner.validate_origins(report, Path('/tmp/side.jar'), Path('/tmp/libs.jar')))

    def test_validate_origins_rejects_a_foreign_origin(self):
        report = self.build('/tmp/side.jar', '/tmp/libs.jar')
        report['origins'][runner.TARGET_CLASSES[0]] = '/tmp/other.jar'
        with self.assertRaises(ValueError):
            runner.validate_origins(report, Path('/tmp/side.jar'), Path('/tmp/libs.jar'))

    def test_validate_origins_rejects_a_shadowed_side_class(self):
        report = self.build('/tmp/side.jar', '/tmp/libs.jar')
        report['harnessOrigins'][runner.SHADOWED_CLASSES[0]] = '/tmp/side.jar'
        with self.assertRaises(ValueError):
            runner.validate_origins(report, Path('/tmp/side.jar'), Path('/tmp/libs.jar'))


if __name__ == '__main__':
    unittest.main()
