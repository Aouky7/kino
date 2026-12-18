#!/usr/bin/env python3
"""Guards for the AbsJson$AbsJsonVod B10 dual-DEX replay runner (pure functions)."""
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'host/tests'))

import core_absjson_check as runner  # noqa: E402


class SeamTests(unittest.TestCase):
    def test_planned_method_count_is_frozen(self):
        total = sum(len(methods) for methods in runner.B10_OWNERS.values())
        self.assertEqual(total, 12)
        self.assertEqual(set(runner.B10_OWNERS),
                         {'com/github/tvbox/osc/bean/AbsJson$AbsJsonVod'})

    def test_mutants_target_planned_methods(self):
        for kind, (owner, method, old, new) in runner.MUTANTS.items():
            self.assertIn(owner, runner.B10_OWNERS, kind)
            self.assertIn(method, runner.B10_OWNERS[owner], kind)
            self.assertNotEqual(old, new, kind)

    def test_reference_sha_is_the_b3_gate_candidate(self):
        self.assertEqual(len(runner.REFERENCE_SHA), 64)
        self.assertEqual(runner.REFERENCE_SHA, runner.REFERENCE_SHA.lower())

    def test_source_hash_set_names_every_input(self):
        hashes = runner.source_hashes()
        for name in runner.SOURCE_FILES:
            self.assertIn(name, hashes)
        self.assertIn('host/tests/core_absjson_jvm/AbsJsonHarness.java', hashes)


class FixtureAccountingTests(unittest.TestCase):
    def test_assertion_count_counts_expectations(self):
        cases = [{'name': 'a', 'expect': {'x': 1, 'y': 2}}, {'name': 'b', 'expect': {'z': 3}}]
        self.assertEqual(runner.assertion_count(cases), 3)

    def test_assertion_count_tolerates_absent_keys(self):
        self.assertEqual(runner.assertion_count([{'name': 'a'}]), 0)


class CompareTests(unittest.TestCase):
    def observation(self, name, **fields):
        row = {'name': name, 'entry': 'toXmlVideo', 'video': {'id': '1'}}
        row.update(fields)
        return row

    def test_compare_accepts_identical_observations(self):
        case = {'name': 'a', 'entry': 'toXmlVideo'}
        row = self.observation('a')
        self.assertEqual(runner.compare([case], [row], [dict(row)]), [])

    def test_compare_reports_any_differing_field(self):
        case = {'name': 'a', 'entry': 'toXmlVideo'}
        left = self.observation('a', video={'id': '1'})
        right = self.observation('a', video={'id': '2'})
        failures = runner.compare([case], [left], [right])
        self.assertEqual(len(failures), 1)
        self.assertEqual(failures[0]['kind'], 'differential')

    def test_compare_requires_the_same_case_order(self):
        cases = [{'name': 'a', 'entry': 'toXmlVideo'}, {'name': 'b', 'entry': 'articleJson'}]
        left = [self.observation('b'), self.observation('a')]
        with self.assertRaises(ValueError):
            runner.compare(cases, left, left)

    def test_case_rows_summarise_the_observation(self):
        case = {'name': 'a', 'entry': 'toXmlVideo', 'expect': {'video.id': '1'}}
        row = self.observation('a')
        rows = runner.case_rows([case], [row], [dict(row)])
        self.assertEqual(rows[0]['identical'], True)
        self.assertEqual(rows[0]['exceptions'], False)
        self.assertEqual(rows[0]['expectations'], 1)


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
            'harnessClassDir': '/tmp/harness-classes',
            'origins': origins,
            'harnessOrigins': {},
        }

    def test_validate_origins_accepts_the_expected_layout(self):
        report = self.build('/tmp/side.jar', '/tmp/libs.jar')
        self.assertTrue(runner.validate_origins(report, Path('/tmp/side.jar'),
                                               Path('/tmp/libs.jar')))

    def test_validate_origins_rejects_a_foreign_origin(self):
        report = self.build('/tmp/side.jar', '/tmp/libs.jar')
        report['origins'][runner.TARGET_CLASSES[0]] = '/tmp/other.jar'
        with self.assertRaises(ValueError):
            runner.validate_origins(report, Path('/tmp/side.jar'), Path('/tmp/libs.jar'))

    def test_validate_origins_rejects_a_harness_class_in_a_side_jar(self):
        report = self.build('/tmp/side.jar', '/tmp/libs.jar')
        report['harnessClassDir'] = '/tmp/side.jar'
        with self.assertRaises(ValueError):
            runner.validate_origins(report, Path('/tmp/side.jar'), Path('/tmp/libs.jar'))


if __name__ == '__main__':
    unittest.main()