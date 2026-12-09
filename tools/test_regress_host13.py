#!/usr/bin/env python3
"""Guard the version-aware comparison against stale versions and hidden drift."""
import copy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import regress_host13 as gate


class Host13RegressionTests(unittest.TestCase):
    def test_explicit_versions_accept_only_their_own_signed_fixture(self):
        rows = [dict(side=side, fixtureVersion=version, actual=gate.expected_version(side, version))
                for side in ('reference', 'candidate') for version in (10009, 10010)]
        self.assertEqual(gate.verify_version_rows(rows), 16)
        bad = copy.deepcopy(rows)
        for row in bad:
            if row['side'] == 'candidate':
                row['actual'] = gate.expected_version('reference', row['fixtureVersion'])
        with self.assertRaisesRegex(ValueError, 'explicit version expectation failed'):
            gate.verify_version_rows(bad)

    def test_explicit_versions_reject_duplicate_or_missing_observations(self):
        row = dict(side='candidate', fixtureVersion=10010, actual=gate.expected_version('candidate', 10010))
        with self.assertRaises(ValueError):
            gate.verify_version_rows([row] * 4)
        with self.assertRaises(ValueError):
            gate.verify_version_rows([row])

    def test_legacy_allowance_does_not_hide_other_state_changes(self):
        before = [dict(name='install-key-mismatch', actual=dict(capabilities=['host'], status='SecurityException'),
                       expected=dict(capabilities=['host'], status='SecurityException')),
                  dict(name='other', actual=dict(value=1), expected=dict(value=1))]
        after = copy.deepcopy(before)
        after[0]['actual']['capabilities'] = []
        gate.legacy_bootstrap_difference(before, after)
        self.assertEqual(before[0]['actual']['capabilities'], ['host'])
        after[1]['actual']['value'] = 2
        with self.assertRaisesRegex(ValueError, 'exceeds the one explicit'):
            gate.legacy_bootstrap_difference(before, after)

    def test_runner_gate_requires_exit_expectations_origin_and_input_identity(self):
        valid = dict(status='PASS', candidateDexSha256='pinned', referenceExpectationsMatch=True,
                     differentialMatch=True, caseCount=1, assertionCount=1, targetOriginsVerified=True)
        gate.result_gate('manager', 0, valid, 'pinned')
        for field, value in (('status', 'FAIL'), ('candidateDexSha256', 'wrong'),
                             ('referenceExpectationsMatch', False), ('differentialMatch', False),
                             ('caseCount', 0), ('assertionCount', 0), ('targetOriginsVerified', False)):
            with self.subTest(field=field), self.assertRaises(ValueError):
                gate.result_gate('manager', 0, dict(valid, **{field: value}), 'pinned')
        with self.assertRaises(ValueError):
            gate.result_gate('manager', 1, valid, 'pinned')

    def test_consumed_manifest_allows_release_targets_but_not_dependency_changes(self):
        settings = gate.settings_module.load_settings()
        before = gate.dependency_snapshot(settings)
        expanded = copy.deepcopy(settings)
        manifest = expanded['manifest']
        manifest['inputs']['host_upstream'] = dict(path='new.apk', sha256='0' * 64)
        manifest['targets']['release13'] = dict(inputs=['host_upstream'])
        for row in manifest['libraries'].values():
            row['targets'].append('release13')
        self.assertEqual(gate.dependency_snapshot(expanded), before)
        manifest['libraries']['kotlin']['sha256'] = '0' * 64
        self.assertNotEqual(gate.dependency_snapshot(expanded), before)

    def test_snapshot_binds_consumed_resolved_paths_for_resume(self):
        settings = gate.settings_module.load_settings()
        before = gate.dependency_snapshot(settings)
        for group, name in (('inputs', 'host'), ('tools', 'java'), ('tools', 'android'),
                            ('libraries', 'kotlin'), ('libraries', 'coroutines')):
            moved = copy.deepcopy(settings)
            moved[group][name] = Path('/relocated') / group / name
            with self.subTest(group=group, name=name):
                self.assertNotEqual(gate.dependency_snapshot(moved), before)
        for name in ('archive', 'dex2jarLibraries'):
            moved = copy.deepcopy(settings)
            moved[name] = Path('/relocated') / name
            with self.subTest(name=name):
                self.assertNotEqual(gate.dependency_snapshot(moved), before)
        unrelated = copy.deepcopy(settings)
        unrelated['inputs']['ui'] = Path('/other-target/ui.koreplugin')
        self.assertEqual(gate.dependency_snapshot(unrelated), before)

    def test_extra_consumed_dependencies_are_hashed_before_and_after_suites(self):
        settings = gate.settings_module.load_settings()
        with TemporaryDirectory(prefix='host13-extra-dependency-test-') as directory:
            for group, name in (('tools', 'android'), ('libraries', 'coroutines')):
                path = Path(directory) / name
                path.write_bytes(name.encode())
                settings[group][name] = path
                settings['manifest'][group][name]['sha256'] = gate.sha(path)
            with patch.object(gate, 'dependencies', return_value={}):
                checked = gate.regression_dependencies(settings)
                self.assertEqual(checked['tools/android']['path'], str(settings['tools']['android']))
                for group, name in (('tools', 'android'), ('libraries', 'coroutines')):
                    path = settings[group][name]
                    content = path.read_bytes()
                    path.write_bytes(b'changed')
                    with self.subTest(group=group), self.assertRaisesRegex(ValueError, 'SHA-256 mismatch'):
                        gate.regression_dependencies(settings)
                    path.write_bytes(content)

    def test_suite_reports_must_consume_the_parent_paths_and_bytes(self):
        checked = {'inputs/host': dict(path='/selected/host.apk', sha256='pinned'),
                   'libraries/coroutines': dict(path='/selected/coroutines.jar', sha256='library')}
        gate.verify_suite_dependencies(dict(inputsAndTools=checked), checked)
        for changed in ({}, {'inputs/host': dict(path='/default/host.apk', sha256='pinned')},
                        {'inputs/host': dict(path='/selected/host.apk', sha256='changed')},
                        {'unknown': dict(path='/unknown', sha256='pinned')}):
            with self.subTest(dependencies=changed), self.assertRaisesRegex(ValueError, 'different dependency'):
                gate.verify_suite_dependencies(dict(inputsAndTools=changed), checked)

    def test_runner_loads_explicit_path_config_before_dependency_validation(self):
        with TemporaryDirectory(prefix='host13-config-test-') as directory:
            root = Path(directory)
            config = root / 'paths.json'
            config.write_text(gate.json.dumps({'inputs': {'host': str(root / 'moved.apk')},
                                               'tools': {'java': str(root / 'java')}}))

            def check(settings):
                self.assertEqual(settings['inputs']['host'], root / 'moved.apk')
                self.assertEqual(settings['tools']['java'], root / 'java')
                raise ValueError('selected paths observed')

            with patch.object(gate, 'dependencies', side_effect=check), self.assertRaisesRegex(
                    ValueError, 'selected paths observed'):
                gate.main(['--config', str(config), '--candidate-dir', str(root / 'candidate'),
                           '--work', '/tmp/rev-kore-host13-regression-' + root.name,
                           '--out', str(gate.OUT / root.name)])

    @staticmethod
    def build_report(pins=gate.PINS):
        return dict(status='PASS', versionCode=10010, applicationId='com.koreplay.ownapp',
                    dex={member: dict(sha256=pins[key]) for member, key in
                         (('classes.dex', 'candidatePrimary'), ('classes2.dex', 'candidateSecondary'))})

    def test_new_candidate_report_binds_bytes_and_rejects_later_mutation(self):
        with TemporaryDirectory(prefix='rev-kore-host13-pin-test-') as temporary:
            candidate = Path(temporary).resolve()
            inputs = {key: candidate / member for member, key in
                      (('classes.dex', 'candidatePrimary'), ('classes2.dex', 'candidateSecondary'))}
            for key, path in inputs.items():
                path.write_bytes(('new-' + key).encode())
            expected = dict(gate.PINS, **{key: gate.sha(path) for key, path in inputs.items()})
            report = self.build_report(expected)
            pins = gate.candidate_pins(candidate, report)
            self.assertEqual(pins, expected)
            self.assertEqual(gate.candidate_pins(gate.CANDIDATE, self.build_report()), gate.PINS)
            gate.verify_inputs(inputs, pins)
            with self.assertRaisesRegex(ValueError, 'Frozen DEX input changed'):
                gate.verify_inputs(inputs)
            for key, path in inputs.items():
                original = path.read_bytes()
                path.write_bytes(original + b'mutated')
                with self.subTest(input=key), self.assertRaisesRegex(ValueError, key):
                    gate.verify_inputs(inputs, pins)
                path.write_bytes(original)
            report['dex']['classes2.dex']['sha256'] = '0' * 64
            self.assertEqual(pins, expected)
            self.assertEqual(pins['referencePrimary'], gate.PINS['referencePrimary'])
            self.assertEqual(pins['referenceSecondary'], gate.PINS['referenceSecondary'])

    def test_default_candidate_keeps_original_digest_pins(self):
        for member in ('classes.dex', 'classes2.dex'):
            report = self.build_report()
            report['dex'][member]['sha256'] = '0' * 64
            with self.subTest(member=member), self.assertRaisesRegex(ValueError, 'candidate SHA differs'):
                gate.candidate_pins(gate.CANDIDATE, report)

    def test_new_candidate_requires_valid_pass_report_identity_and_digests(self):
        for key, value in (('status', 'FAIL'), ('versionCode', 10009), ('applicationId', 'com.koreplay.mobile')):
            report = self.build_report()
            report[key] = value
            with self.subTest(field=key), self.assertRaisesRegex(ValueError, 'Wrong migration build report'):
                gate.candidate_pins(Path('/fixture/new-candidate'), report)
        for member in ('classes.dex', 'classes2.dex'):
            report = self.build_report()
            report['dex'][member]['sha256'] = 'g' * 64
            with self.subTest(member=member), self.assertRaisesRegex(ValueError, 'Invalid candidate SHA'):
                gate.candidate_pins(Path('/fixture/new-candidate'), report)

    def test_resume_requires_exact_sources_input_tools_build_and_dependencies(self):
        report = dict(sourceHashes={name: 'source' for name in
                                   ('host/tests/screen_check.py', 'tools/regress_host13.py',
                                    'tools/test_regress_host13.py')},
                      inputs=dict(candidateSecondary=gate.PINS['candidateSecondary']),
                      tools=dict(java='tool'), buildReport=dict(sha256='build'),
                      dependencySnapshot=dict(host='dependency'))
        gate.verify_checkpoint(copy.deepcopy(report), report)
        for name in report['sourceHashes']:
            previous = copy.deepcopy(report)
            previous['sourceHashes'][name] = 'changed'
            with self.subTest(source=name), self.assertRaisesRegex(ValueError, 'Frozen runner/source drift'):
                gate.verify_checkpoint(previous, report)
        for field in ('inputs', 'tools', 'buildReport', 'dependencySnapshot'):
            previous = copy.deepcopy(report)
            previous[field] = {}
            with self.subTest(field=field), self.assertRaises(ValueError):
                gate.verify_checkpoint(previous, report)

    def test_frozen_input_verifier_rejects_a_patched_candidate(self):
        inputs = {name: Path('/fixture/' + name) for name in gate.PINS}
        def hash_value(path):
            return gate.PINS[path.name] if path.name != 'candidatePrimary' else '0' * 64
        with patch.object(Path, 'is_file', return_value=True), patch.object(gate, 'sha', side_effect=hash_value):
            with self.assertRaisesRegex(ValueError, 'Frozen DEX input changed: candidatePrimary'):
                gate.verify_inputs(inputs)


if __name__ == '__main__':
    unittest.main()
