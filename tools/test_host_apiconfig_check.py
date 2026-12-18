#!/usr/bin/env python3
"""Guards for the host ApiConfig B4 dual-DEX replay runner (pure functions)."""
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'host/tests'))

import host_apiconfig_check as runner  # noqa: E402


class SeamTests(unittest.TestCase):
    def test_planned_method_count_is_frozen(self):
        total = sum(len(methods) for methods in runner.B4_OWNERS.values())
        self.assertEqual(total, 16)
        self.assertEqual(set(runner.B4_OWNERS), {'com/github/tvbox/osc/api/ApiConfig'})

    def test_clinit_is_planned_but_not_a_changed_method(self):
        owner = 'com/github/tvbox/osc/api/ApiConfig'
        self.assertIn('<clinit>()V', runner.B4_OWNERS[owner])
        self.assertNotIn('<clinit>()V', runner.B4_CHANGED[owner])
        self.assertEqual(len(runner.B4_CHANGED[owner]), 15)

    def test_mutants_target_planned_methods(self):
        for kind, (owner, method, old, new) in runner.MUTANTS.items():
            self.assertIn(owner, runner.B4_OWNERS, kind)
            self.assertIn(method, runner.B4_OWNERS[owner], kind)
            self.assertNotEqual(old, new, kind)

    def test_reference_and_core_shas_are_frozen(self):
        for value in (runner.REFERENCE_SHA, runner.CORE_SHA):
            self.assertEqual(len(value), 64)
            self.assertEqual(value, value.lower())

    def test_harness_class_sets_are_disjoint(self):
        target = set(runner.TARGET_CLASSES)
        library = set(runner.LIBRARY_CLASSES)
        core = set(runner.CORE_CLASSES)
        shadowed = set(runner.SHADOWED_CLASSES)
        self.assertFalse(target & shadowed)
        self.assertFalse(library & shadowed)
        self.assertFalse(core & shadowed)

    def test_source_hash_set_names_every_input(self):
        hashes = runner.source_hashes()
        for name in runner.SOURCE_FILES:
            self.assertIn(name, hashes)
        self.assertIn('host/tests/host_apiconfig_jvm/ApiConfigHarness.java', hashes)
        self.assertIn('b-src20/host-src/java/com/github/tvbox/osc/api/ApiConfig.java', hashes)


class HostInventoryTests(unittest.TestCase):
    def test_dash_names_are_renamed_like_dex2jar(self):
        tree = {'a/b-C': '.class public La/b-C;\n.super Ljava/lang/Object;\n'}
        expected, renamed = runner.host_jar_classes(tree)
        self.assertEqual(expected, {'a/b_C'})
        self.assertEqual(renamed, {})

    def test_rename_collision_is_rejected(self):
        tree = {'a/b-C': '.class public La/b-C;\n.super Ljava/lang/Object;\n',
                'a/b_C': '.class public La/b_C;\n.super Ljava/lang/Object;\n'}
        with self.assertRaises(ValueError):
            runner.host_jar_classes(tree)


class FixtureAccountingTests(unittest.TestCase):
    def test_assertion_count_counts_expectations(self):
        cases = [{'name': 'a', 'expect': {'x': 1, 'y': 2}}, {'name': 'b', 'expect': {'z': 3}}]
        self.assertEqual(runner.assertion_count(cases), 3)

    def test_assertion_count_tolerates_absent_keys(self):
        self.assertEqual(runner.assertion_count([{'name': 'a'}]), 0)


class CompareTests(unittest.TestCase):
    def observation(self, name, **fields):
        row = {'name': name, 'entry': 'getSource', 'source': {'key': 'a'}}
        row.update(fields)
        return row

    def test_compare_accepts_identical_observations(self):
        case = {'name': 'a', 'entry': 'getSource'}
        row = self.observation('a')
        self.assertEqual(runner.compare([case], [row], [dict(row)]), [])

    def test_compare_reports_any_differing_field(self):
        case = {'name': 'a', 'entry': 'getSource'}
        left = self.observation('a', source={'key': 'a'})
        right = self.observation('a', source={'key': 'b'})
        failures = runner.compare([case], [left], [right])
        self.assertEqual(len(failures), 1)
        self.assertEqual(failures[0]['kind'], 'differential')

    def test_compare_requires_the_same_case_order(self):
        cases = [{'name': 'a', 'entry': 'getSource'}, {'name': 'b', 'entry': 'getPushSourceBean'}]
        left = [self.observation('b'), self.observation('a')]
        with self.assertRaises(ValueError):
            runner.compare(cases, left, left)

    def test_case_rows_summarise_the_observation(self):
        case = {'name': 'a', 'entry': 'getSource', 'expect': {'source.key': 'a'}}
        row = self.observation('a')
        rows = runner.case_rows([case], [row], [dict(row)])
        self.assertEqual(rows[0]['identical'], True)
        self.assertEqual(rows[0]['exceptions'], False)
        self.assertEqual(rows[0]['expectations'], 1)


class OriginTests(unittest.TestCase):
    def build(self, source, library, core):
        origins = {name: str(source) for name in runner.TARGET_CLASSES}
        for name in runner.LIBRARY_CLASSES:
            origins[name] = str(library)
        for name in runner.CORE_CLASSES:
            origins[name] = str(core)
        harness = {name: '/tmp/harness-classes' for name in runner.SHADOWED_CLASSES}
        return {
            'targetOriginsVerified': True,
            'libraryOriginVerified': True,
            'coreOriginVerified': True,
            'harnessOriginVerified': True,
            'expectedSourceJar': str(source),
            'expectedLibraryJar': str(library),
            'expectedCoreJar': str(core),
            'harnessClassDir': '/tmp/harness-classes',
            'origins': origins,
            'harnessOrigins': harness,
        }

    def test_validate_origins_accepts_the_expected_layout(self):
        report = self.build('/tmp/side.jar', '/tmp/libs.jar', '/tmp/core.jar')
        self.assertTrue(runner.validate_origins(report, Path('/tmp/side.jar'),
                                                Path('/tmp/libs.jar'), Path('/tmp/core.jar')))

    def test_validate_origins_rejects_a_foreign_origin(self):
        report = self.build('/tmp/side.jar', '/tmp/libs.jar', '/tmp/core.jar')
        report['origins'][runner.TARGET_CLASSES[0]] = '/tmp/other.jar'
        with self.assertRaises(ValueError):
            runner.validate_origins(report, Path('/tmp/side.jar'), Path('/tmp/libs.jar'),
                                    Path('/tmp/core.jar'))

    def test_validate_origins_rejects_a_foreign_core_origin(self):
        report = self.build('/tmp/side.jar', '/tmp/libs.jar', '/tmp/core.jar')
        report['origins'][runner.CORE_CLASSES[0]] = '/tmp/other.jar'
        with self.assertRaises(ValueError):
            runner.validate_origins(report, Path('/tmp/side.jar'), Path('/tmp/libs.jar'),
                                    Path('/tmp/core.jar'))

    def test_validate_origins_rejects_a_double_outside_the_harness_dir(self):
        report = self.build('/tmp/side.jar', '/tmp/libs.jar', '/tmp/core.jar')
        report['harnessOrigins'][runner.SHADOWED_CLASSES[0]] = '/tmp/other.jar'
        with self.assertRaises(ValueError):
            runner.validate_origins(report, Path('/tmp/side.jar'), Path('/tmp/libs.jar'),
                                    Path('/tmp/core.jar'))

    def test_validate_origins_rejects_a_harness_class_in_a_side_jar(self):
        report = self.build('/tmp/side.jar', '/tmp/libs.jar', '/tmp/core.jar')
        report['harnessClassDir'] = '/tmp/side.jar'
        with self.assertRaises(ValueError):
            runner.validate_origins(report, Path('/tmp/side.jar'), Path('/tmp/libs.jar'),
                                    Path('/tmp/core.jar'))


if __name__ == '__main__':
    unittest.main()
