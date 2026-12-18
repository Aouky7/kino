#!/usr/bin/env python3
"""Guards for the host ApiConfig B5a dual-DEX replay runner (pure functions)."""
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'host/tests'))

import host_apiconfig_config_check as runner  # noqa: E402


class SeamTests(unittest.TestCase):
    def test_planned_method_count_is_frozen(self):
        total = sum(len(methods) for methods in runner.B5A_OWNERS.values())
        self.assertEqual(total, 13)
        self.assertEqual(set(runner.B5A_OWNERS), {'com/github/tvbox/osc/api/ApiConfig'})

    def test_changed_plan_is_a_subset_of_the_plan(self):
        for owner, methods in runner.B5A_CHANGED.items():
            self.assertIn(owner, runner.B5A_OWNERS)
            self.assertTrue(set(methods) <= runner.B5A_OWNERS[owner], owner)

    def test_mutants_target_planned_methods(self):
        for kind, (owner, method, old, new) in runner.MUTANTS.items():
            self.assertIn(owner, runner.B5A_OWNERS, kind)
            self.assertIn(method, runner.B5A_OWNERS[owner], kind)
            self.assertNotEqual(old, new, kind)

    def test_reference_and_core_shas_are_frozen(self):
        for value in (runner.REFERENCE_SHA, runner.CORE_SHA):
            self.assertEqual(len(value), 64)
            self.assertEqual(value, value.lower())

    def test_harness_class_sets_are_disjoint(self):
        target = set(runner.TARGET_CLASSES)
        shadowed = set(runner.SHADOWED_CLASSES)
        library = set(runner.LIBRARY_CLASSES)
        core = set(runner.CORE_CLASSES)
        self.assertFalse(target & shadowed)
        self.assertFalse(library & shadowed)
        self.assertFalse(core & shadowed)

    def test_every_called_helper_is_a_harness_double(self):
        # The batch bodies call these helpers; they must be shadowed so the replay is
        # deterministic and the call log is part of the contract.
        for name in ('com.github.tvbox.osc.util.AES',
                     'com.github.tvbox.osc.util.DefaultConfig',
                     'com.github.tvbox.osc.util.HistoryHelper',
                     'com.github.tvbox.osc.util.RegexUtils',
                     'com.github.tvbox.osc.server.ControlManager',
                     'com.github.tvbox.osc.player.MediaUriResolver',
                     'android.util.Base64'):
            self.assertIn(name, runner.SHADOWED_CLASSES)

    def test_source_hash_set_names_every_input(self):
        hashes = runner.source_hashes()
        for name in runner.SOURCE_FILES:
            self.assertIn(name, hashes)
        self.assertIn('host/tests/host_apiconfig_config_jvm/ApiConfigConfigHarness.java', hashes)
        self.assertIn('b-src20/host-src/java/com/github/tvbox/osc/api/ApiConfig.java', hashes)


class CompareTests(unittest.TestCase):
    def observation(self, name, **fields):
        row = {'name': name, 'entry': 'configUrl', 'ret': 'http://x'}
        row.update(fields)
        return row

    def test_compare_accepts_identical_observations(self):
        case = {'name': 'a', 'entry': 'configUrl'}
        row = self.observation('a')
        self.assertEqual(runner.compare([case], [row], [dict(row)]), [])

    def test_compare_reports_any_differing_field(self):
        case = {'name': 'a', 'entry': 'configUrl'}
        left = self.observation('a', ret='http://x')
        right = self.observation('a', ret='http://y')
        failures = runner.compare([case], [left], [right])
        self.assertEqual(len(failures), 1)
        self.assertEqual(failures[0]['kind'], 'differential')

    def test_compare_requires_the_same_case_order(self):
        cases = [{'name': 'a', 'entry': 'configUrl'}, {'name': 'b', 'entry': 'trimJsonObject'}]
        left = [self.observation('b'), self.observation('a')]
        with self.assertRaises(ValueError):
            runner.compare(cases, left, left)

    def test_case_rows_summarise_the_observation(self):
        case = {'name': 'a', 'entry': 'configUrl', 'expect': {'ret': 'http://x'}}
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

    def test_validate_origins_rejects_a_foreign_target(self):
        report = self.build('/tmp/side.jar', '/tmp/libs.jar', '/tmp/core.jar')
        report['origins'][runner.TARGET_CLASSES[0]] = '/tmp/other.jar'
        with self.assertRaises(ValueError):
            runner.validate_origins(report, Path('/tmp/side.jar'), Path('/tmp/libs.jar'),
                                    Path('/tmp/core.jar'))

    def test_validate_origins_rejects_a_foreign_core(self):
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

    def test_validate_origins_requires_a_core_origin_claim(self):
        report = self.build('/tmp/side.jar', '/tmp/libs.jar', '/tmp/core.jar')
        report.pop('coreOriginVerified')
        with self.assertRaises(ValueError):
            runner.validate_origins(report, Path('/tmp/side.jar'), Path('/tmp/libs.jar'),
                                    Path('/tmp/core.jar'))


if __name__ == '__main__':
    unittest.main()
