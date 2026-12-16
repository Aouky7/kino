#!/usr/bin/env python3
"""Negative controls for build.20 byte binding and mandatory independent gates."""
import copy
import hashlib
from pathlib import Path
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch
import zipfile
import regress_host20 as gate


class Host20GateTests(unittest.TestCase):
    def test_report_and_both_published_files_must_bind_exact_argument_bytes(self):
        with tempfile.TemporaryDirectory(prefix='rev-kore-host20-regression-test-') as temp:
            directory = Path(temp)
            data = (b'primary-fixture', b'secondary-fixture')
            report = dict(status='PASS', versionCode=1006001, applicationId='com.koreplay.ownapp',
                          signerSha256=gate.SIGNER,
                          dex={n: dict(sha256=hashlib.sha256(d).hexdigest())
                               for n, d in zip(('classes.dex', 'classes2.dex'), data)})
            for n, d in zip(('classes.dex', 'classes2.dex'), data):
                (directory / n).write_bytes(d)
            pins = gate.candidate_pins(directory, *data, report)
            self.assertEqual(pins['candidatePrimary'], report['dex']['classes.dex']['sha256'])
            for key, value in (('status', 'FAIL'), ('versionCode', 10009), ('signerSha256', '0' * 64),
                               ('applicationId', 'com.koreplay.mobile')):
                changed = copy.deepcopy(report)
                changed[key] = value
                with self.subTest(key=key), self.assertRaises(ValueError):
                    gate.candidate_pins(directory, *data, changed)
            for index, name in enumerate(('classes.dex', 'classes2.dex')):
                changed = list(data)
                changed[index] += b'changed'
                with self.subTest(name=name), self.assertRaises(ValueError):
                    gate.candidate_pins(directory, *changed, report)
                (directory / name).write_bytes(b'changed-on-disk')
                with self.assertRaises(ValueError):
                    gate.candidate_pins(directory, *data, report)
                (directory / name).write_bytes(data[index])

    def test_pass_requires_nonempty_independent_expectations_origins_and_input(self):
        result = dict(status='PASS', candidateDexSha256='pinned', referenceExpectationsMatch=True,
                      candidateExpectationsMatch=True, targetOriginsVerified=True,
                      caseCount=1, assertionCount=1)
        gate.suite_gate('manager', result, 'pinned')
        for field, value in (('status', 'FAIL'), ('candidateDexSha256', 'wrong'),
                             ('referenceExpectationsMatch', False), ('candidateExpectationsMatch', False),
                             ('targetOriginsVerified', False), ('caseCount', 0), ('assertionCount', 0)):
            with self.subTest(field=field), self.assertRaises(ValueError):
                gate.suite_gate('manager', dict(result, **{field: value}), 'pinned')

    def test_split_target_suites_require_both_parts_and_complete_class_evidence(self):
        from build20.partitioned import TARGETS
        with tempfile.TemporaryDirectory(prefix='rev-kore-pair-gate-test-') as temporary:
            directory = Path(temporary)
            parts = {}
            for member in ('classes.dex', 'classes2.dex'):
                path = directory / member
                path.write_bytes(member.encode())
                parts[member] = dict(path=str(path), sha256=gate.sha(path))
            expected = {member: row['sha256'] for member, row in parts.items()}
            for name in gate.PARTITIONED:
                placement = {'L' + owner + ';': 'classes2.dex' for owner in TARGETS[name]}
                if name == 'runtime':
                    placement['Lcom/github/tvbox/osc/mobile/extension/MobileExtensions;'] = 'classes.dex'
                result = dict(status='PASS', candidateDexSha256=expected['classes.dex'],
                    referenceExpectationsMatch=True, candidateExpectationsMatch=True,
                    targetOriginsVerified=True, caseCount=1, assertionCount=1,
                    candidateDexParts=parts, candidatePrimaryDexSha256=expected['classes.dex'],
                    candidateSecondaryDexSha256=expected['classes2.dex'],
                    candidateTargetPartitions={owner: placement['L' + owner + ';'] for owner in TARGETS[name]},
                    fullClassSelectionVerified=True, targetMethodsSliced=False,
                    candidateDexPatched=False, candidateExecution=True, calibrationOnly=False)
                options = dict(candidate_parts=expected, placement=placement)
                gate.suite_gate(name, result, expected['classes.dex'], **options)
                mutations = [('candidateDexParts', {'classes.dex': parts['classes.dex']}),
                    ('candidateSecondaryDexSha256', '0' * 64), ('candidateTargetPartitions', {}),
                    ('fullClassSelectionVerified', False), ('targetMethodsSliced', True),
                    ('candidateDexPatched', True), ('candidateExecution', False), ('calibrationOnly', True)]
                for field, value in mutations:
                    with self.subTest(name=name, field=field), self.assertRaises(ValueError):
                        gate.suite_gate(name, dict(result, **{field: value}), expected['classes.dex'], **options)
                with self.assertRaisesRegex(ValueError, 'expected candidate pair'):
                    gate.suite_gate(name, result, expected['classes.dex'])
                wrong = dict(placement)
                wrong[next(iter(wrong))] = 'classes.dex' if name == 'installer' else 'classes2.dex'
                if wrong == placement:
                    wrong[next(iter(wrong))] = 'classes.dex'
                with self.assertRaisesRegex(ValueError, 'partition evidence'):
                    gate.suite_gate(name, result, expected['classes.dex'], candidate_parts=expected, placement=wrong)
            Path(parts['classes2.dex']['path']).write_bytes(b'mutated-secondary')
            with self.assertRaisesRegex(ValueError, 'pair bytes differ'):
                gate.suite_gate('runtime', result, expected['classes.dex'], **options)

    def test_legacy_path_config_filters_unknown_build20_input_names(self):
        settings = gate.build.load_settings(manifest=gate.ROOT / 'tools/build-inputs20.json')
        paths = gate.legacy_paths(settings)
        gate.build.load_settings()
        self.assertNotIn('provider_node_upstream', paths['inputs'])
        self.assertEqual(paths['inputs']['host'], str(settings['inputs']['host']))

    def test_signed_version_observations_reject_stale_missing_and_duplicate_rows(self):
        from build20 import bootstrap
        rows = [dict(side=side, fixtureVersion=version, actual=bootstrap.expected_version(side, version))
                for side in ('reference', 'candidate') for version in bootstrap.VERSIONS]
        self.assertEqual(bootstrap.verify_version_rows(rows), 24)
        with self.assertRaises(ValueError):
            bootstrap.verify_version_rows(rows[:-1])
        with self.assertRaises(ValueError):
            bootstrap.verify_version_rows(rows[:-1] + [rows[0]])
        bad = copy.deepcopy(rows)
        bad[-1]['actual'] = bootstrap.expected_version('reference', 1006001)
        with self.assertRaisesRegex(ValueError, 'explicit version expectation failed'):
            bootstrap.verify_version_rows(bad)

    def test_normalization_expectations_are_independent_for_both_sides(self):
        from build20 import compatibility
        cases = compatibility.fixtures()
        observations = {side: [dict(name=c['name'], **c['expected'][side]) for c in cases]
                        for side in ('reference', 'candidate')}
        self.assertGreater(compatibility.verify_cases(cases, observations), 100)
        observations['candidate'][0]['result'] = 'M|Lx;->a()V|25'
        with self.assertRaisesRegex(ValueError, 'independent expectations failed'):
            compatibility.verify_cases(cases, observations)

    def test_source_drift_persists_failure_and_cannot_claim_byte_bound_pass(self):
        with tempfile.TemporaryDirectory(prefix='rev-kore-host20-gate-test-') as temp:
            root = Path(temp)
            candidate = root / 'candidate'
            candidate.mkdir()
            data = (b'primary-fixture', b'secondary-fixture')
            build_report = dict(status='PASS', versionCode=gate.VERSION,
                applicationId='com.koreplay.ownapp', signerSha256=gate.SIGNER,
                dex={n: dict(sha256=hashlib.sha256(d).hexdigest())
                     for n, d in zip(('classes.dex', 'classes2.dex'), data)})
            for n, d in zip(('classes.dex', 'classes2.dex'), data):
                (candidate / n).write_bytes(d)
            gate.save(candidate / 'host20-build.json', build_report)
            host = root / 'reference.apk'
            with zipfile.ZipFile(host, 'w') as archive:
                archive.writestr('classes.dex', b'reference-primary-fixture')
                archive.writestr('classes2.dex', b'reference-secondary-fixture')
            ctx = SimpleNamespace(root=gate.ROOT, inputs={'host': host}, tools={}, libraries={},
                                  archive=root, dex2jarLibraries=root, manifest={})
            passed = dict(status='PASS', candidateDexSha256=build_report['dex']['classes2.dex']['sha256'],
                          referenceDexSha256=gate.legacy.PINS['referenceSecondary'],
                          referenceExpectationsMatch=True, differentialMatch=True,
                          targetOriginsVerified=True, caseCount=1, assertionCount=2)
            with patch.object(gate, 'OUT', root / 'out'), patch.object(gate, 'SUITES', ('plugin_system',)), \
                 patch.object(gate, 'source_hashes', side_effect=[{'runner': 'before'}, {'runner': 'after'},
                                                               {'runner': 'after'}]), \
                 patch.object(gate, 'run_legacy', return_value=passed), \
                 patch.object(gate.legacy, 'verify_inputs'), \
                 patch.object(gate, 'regression_dependencies', return_value={}), \
                 patch.object(gate, 'dependency_snapshot', return_value={}):
                report, summary = gate.run_host_regressions(ctx, *data, build_report, candidate)
            self.assertEqual(report['status'], 'FAIL')
            self.assertFalse(summary['observationsBoundToExactDex'])
            self.assertIn('source changed', report['error']['message'])
            self.assertEqual(gate.json.loads(Path(summary['report']).read_text()), report)
            self.assertTrue(report['workCleaned'])
            self.assertFalse(Path(report['workDirectory']).exists())

    def test_archive_cleanup_rejects_unowned_paths(self):
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            with self.assertRaisesRegex(ValueError, 'escaped owned'):
                gate.archive_work(directory, directory, directory.name)
            with self.assertRaisesRegex(ValueError, 'escaped owned'):
                gate.archive_remaining_work(directory, directory)

    def test_official_apk_snapshot_binds_path_and_pinned_hash(self):
        settings = gate.build.load_settings(manifest=gate.ROOT / 'tools/build-inputs20.json')
        before = gate.dependency_snapshot(settings)
        moved = copy.deepcopy(settings)
        moved['inputs']['host_upstream'] = Path('/relocated/official.apk')
        self.assertNotEqual(gate.dependency_snapshot(moved), before)
        changed = copy.deepcopy(settings)
        changed['manifest']['inputs']['host_upstream']['sha256'] = '0' * 64
        self.assertNotEqual(gate.dependency_snapshot(changed), before)

    def test_official_dependency_verifier_rejects_mutation(self):
        settings = gate.build.load_settings(manifest=gate.ROOT / 'tools/build-inputs20.json')
        with tempfile.TemporaryDirectory(prefix='rev-kore-host20-regression-deps-test-') as temp:
            path = Path(temp) / 'official.apk'
            path.write_bytes(b'official-fixture')
            settings['inputs']['host_upstream'] = path
            settings['manifest']['inputs']['host_upstream']['sha256'] = gate.sha(path)
            with patch.object(gate.legacy, 'regression_dependencies', return_value={}):
                self.assertEqual(gate.regression_dependencies(settings)['inputs/host_upstream']['sha256'],
                                 gate.sha(path))
                path.write_bytes(b'mutated')
                with self.assertRaisesRegex(ValueError, 'official build.20 APK changed'):
                    gate.regression_dependencies(settings)


if __name__ == '__main__':
    unittest.main()
