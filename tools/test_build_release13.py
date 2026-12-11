#!/usr/bin/env python3
"""Verify reuse of real DEX observations is bound to bytes and harness sources."""
import copy
from pathlib import Path
from types import SimpleNamespace
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

import build_release13 as release
import build
from package_build13 import sha


class RegressionBindingTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='rev-kore-release13-test-')
        self.root = Path(self.temporary.name)
        self.harness = self.root / 'host/tests/fixture.py'
        self.harness.parent.mkdir(parents=True)
        self.harness.write_text('fixture')
        self.dex = {'primary': b'actual primary', 'secondary': b'actual secondary'}
        self.report = {'status': 'PASS', 'passedSuiteCount': 9, 'failedSuiteCount': 0,
                       'targetCount': 45, 'candidateDexPatched': False, 'caseCount': 651,
                       'assertionCount': 3858, 'boundaries': ['controlled JVM only'],
                       'inputs': {'candidatePrimary': {'sha256': sha(self.dex['primary'])},
                                  'candidateSecondary': {'sha256': sha(self.dex['secondary'])}},
                       'sourceHashes': {'host/tests/fixture.py': build.sha(self.harness)},
                       'suites': {name: {'status': 'PASS', 'targetOriginsVerified': True,
                                        'caseCount': 1, 'assertionCount': 2}
                                  for name in ('compatibility', 'plugin_system', 'installer', 'runtime',
                                               'bootstrap', 'manager', 'downloader', 'models', 'screen')}}

    def tearDown(self):
        self.temporary.cleanup()

    def test_identical_dex_and_unchanged_harness_accept_existing_observations(self):
        result = release.verify_regression(self.report, self.dex, self.root)
        self.assertTrue(result['observationsBoundToExactDex'])
        self.assertFalse(result['deviceTestsExecuted'])

    def test_each_build_runs_fresh_suites_and_binds_their_actual_report(self):
        commands = []
        candidate = self.root / 'candidate'

        expected_paths = dict(inputs={'host': str(self.root / 'moved/host.apk')},
                              tools={'java': str(self.root / 'moved/java')},
                              libraries={'kotlin': str(self.root / 'moved/kotlin.jar')},
                              archive=str(self.root / 'archive'), dex2jarLibraries=str(self.root / 'moved/lib'))

        def run(arguments, label):
            commands.append((arguments, label))
            self.assertIn('--config', arguments)
            config = Path(arguments[arguments.index('--config') + 1])
            self.assertEqual(release.json.loads(config.read_text()), expected_paths)
            self.assertTrue(config.is_absolute())
            output = Path(arguments[arguments.index('--out') + 1])
            output.mkdir(parents=True)
            (output / 'summary.json').write_text(release.json.dumps(self.report))

        ctx = SimpleNamespace(root=self.root, out=self.root / 'release-output', run=run,
                              **{group: {name: Path(path) for name, path in expected_paths[group].items()}
                                 for group in ('inputs', 'tools', 'libraries')},
                              archive=Path(expected_paths['archive']),
                              dex2jarLibraries=Path(expected_paths['dex2jarLibraries']))
        with patch.object(release.package_build13, 'BASE', self.root / 'out'):
            report, bound = release.run_regression(ctx, candidate, self.dex)
        self.assertEqual(len(commands), 1)
        self.assertIn(candidate, commands[0][0])
        self.assertEqual(commands[0][1], 'release13-regression')
        self.assertTrue(bound['freshSuitesExecuted'])
        self.assertFalse(bound['reusedObservationsForIdenticalDex'])
        self.assertTrue(bound['observationsBoundToExactDex'])
        self.assertTrue((Path(bound['evidenceDirectory']) / 'summary.json').is_file())
        self.assertEqual(report, self.report)

    def test_new_dex_bytes_require_new_regression(self):
        with self.assertRaisesRegex(ValueError, 'bytes differ'):
            release.verify_regression(self.report, dict(self.dex, primary=b'changed'), self.root)

    def test_changed_or_missing_harness_requires_new_regression(self):
        self.harness.write_text('changed')
        with self.assertRaisesRegex(ValueError, 'harness source changed'):
            release.verify_regression(self.report, self.dex, self.root)

    def test_patched_candidate_failed_suite_and_unverified_origins_fail(self):
        for field, value in (('candidateDexPatched', True), ('passedSuiteCount', 8), ('status', 'FAIL')):
            changed = copy.deepcopy(self.report)
            changed[field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                release.verify_regression(changed, self.dex, self.root)
        changed = copy.deepcopy(self.report)
        changed['suites']['screen']['targetOriginsVerified'] = False
        with self.assertRaisesRegex(ValueError, 'Incomplete module regression'):
            release.verify_regression(changed, self.dex, self.root)


class PreparationPathTests(unittest.TestCase):
    def test_component_log_is_persisted_before_temporary_work_cleanup(self):
        with tempfile.TemporaryDirectory(prefix='rev-kore-component-log-test-') as directory:
            root = Path(directory)
            settings = dict(root=root, inputs={}, tools={'java': Path(sys.executable)},
                            libraries={}, archive=root / 'archive', dex2jarLibraries=root,
                            manifest={})
            parent = build.Context(settings, root / 'release-work', root / 'release-out')
            child = build.Context(settings, root / 'ui13/work', root / 'ui13/out')
            release.retain_component_logs(parent, child, 'ui13')

            child.run([sys.executable, '-c', "print('UI command evidence')"],
                      'ui13-disassemble-original')
            failed = [sys.executable, '-c', "import sys; print('Failure evidence'); sys.exit(7)"]
            with self.assertRaisesRegex(RuntimeError, 'Command failed: ui13-failure'):
                child.run(failed, 'ui13-failure')
            retained = Path(child.commands[0]['log'])
            retained_failure = Path(child.commands[1]['log'])
            shutil.rmtree(child.work)

            self.assertEqual(retained, parent.work / 'logs/ui13-0-ui13-disassemble-original.log')
            self.assertEqual(retained_failure, parent.work / 'logs/ui13-1-ui13-failure.log')
            self.assertTrue(retained.is_file())
            self.assertIn('UI command evidence', retained.read_text())
            self.assertTrue(retained_failure.is_file())
            self.assertIn('Failure evidence', retained_failure.read_text())
            self.assertIn('[exit code: 7]', retained_failure.read_text())

    def test_failed_host_keeps_reported_compile_log_after_temporary_cleanup(self):
        with tempfile.TemporaryDirectory(prefix='rev-kore-component-log-test-') as directory:
            root = Path(directory)
            settings = dict(root=root, inputs={}, tools={'java': Path('/usr/bin/java')},
                            libraries={}, archive=root / 'archive', dex2jarLibraries=root,
                            manifest={})
            ctx = build.Context(settings, root / 'work', root / 'out')

            def failing_host(child, prepared):
                log = child.work / 'logs/compile-overlay.log'
                log.write_text('retained compile evidence\n[exit code: 0]\n')
                value = {'status': 'FAIL', 'commands': [{'label': 'compile-overlay', 'exitCode': 0, 'log': str(log)}]}
                (child.out / 'host13-build.json').write_text(release.json.dumps(value))
                raise RuntimeError('round-trip failed')

            with patch.object(release.prepare_build13, 'prepare', return_value={}), patch.object(
                    release.build_host13, 'build_dex', side_effect=failing_host):
                with self.assertRaisesRegex(RuntimeError, 'round-trip failed'):
                    release.build(ctx)
            self.assertEqual(len(ctx.commands), 1)
            retained = Path(ctx.commands[0]['log'])
            self.assertTrue(retained.is_file())
            self.assertIn('retained compile evidence', retained.read_text())

    def test_release13_manifest_covers_every_packaging_input(self):
        spec = build.load_settings()['manifest']
        required = set(release.package_build13.PINS) | {'host_original'}
        self.assertEqual(set(spec['targets']['release13']['inputs']), required)
        for name, (_, digest) in release.package_build13.PINS.items():
            self.assertEqual(spec['inputs'][name]['sha256'], digest)
        self.assertEqual(spec['inputs']['host_original']['sha256'], release.prepare_build13.ORIGINAL_SHA)

    def test_selected_inputs_are_pinned_before_creating_work(self):
        prepare = release.prepare_build13
        with tempfile.TemporaryDirectory(prefix='rev-kore-preparation-test-') as directory:
            root = Path(directory)
            work = root / 'work'
            inputs = {name: root / name for name in ('host', 'ui', 'host_upstream', 'ui_upstream', 'host_original')}
            mapping = {'currentHost': 'host', 'currentUi': 'ui', 'upstreamHost': 'host_upstream', 'upstreamUi': 'ui_upstream'}
            digests = {inputs[mapping[name]]: digest for name, (_, digest) in prepare.INPUTS.items()}
            digests[inputs['host_original']] = prepare.ORIGINAL_SHA
            with patch.object(prepare, 'file_sha', side_effect=lambda path: digests[path]), patch.object(
                    prepare, 'original_inputs', side_effect=RuntimeError('validated extraction boundary')) as extract:
                with self.assertRaisesRegex(RuntimeError, 'validated extraction boundary'):
                    prepare.prepare(work, inputs, root / 'archive')
                extract.assert_called_once_with(work, inputs['host_original'])
            self.assertTrue(work.is_dir())
            wrong = root / 'rejected'
            digests[inputs['ui_upstream']] = 'wrong'
            with patch.object(prepare, 'file_sha', side_effect=lambda path: digests[path]):
                with self.assertRaisesRegex(ValueError, 'Pinned migration input changed'):
                    prepare.prepare(wrong, inputs, root / 'archive')
            self.assertFalse(wrong.exists())


class SourceConfigGateTests(unittest.TestCase):
    """The source-config seam must reject drift in owners, key, delegation and controls."""

    UI = b'source-config ui dex'

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='rev-kore-sourceline-gate-')
        self.root = Path(self.temporary.name)
        self.sources = {}
        for name in release.patch_ui13.LINE_STORE_JAVA + (release.patch_ui13.HAWK_STUB,):
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('// fixture ' + name)
            self.sources[name] = build.sha(path)
        self.reference = self.root / 'pre-linestore.dex'
        self.reference.write_bytes(b'pre-line-store reference')
        self.ui_source = {'uiDexSha256': sha(self.UI), 'uiDexPath': str(self.root / 'classes.dex'),
                          'preLineStoreDex': str(self.reference),
                          'preLineStoreDexSha256': sha(self.reference.read_bytes())}
        (self.root / 'classes.dex').write_bytes(self.UI)

    def tearDown(self):
        self.temporary.cleanup()

    def ui_report(self):
        return {
            'status': 'PASS', 'artifact': str(self.root / 'classes.dex'), 'dexSha256': sha(self.UI),
            'classCounts': {'original': 1, 'own': 2, 'upstream': 8834,
                            'candidate': 8834 + len(release.patch_ui13.OWN_HELPERS)
                                         + len(release.patch_ui13.LINE_STORE_OWNERS)},
            'addedDeclarations': ['M|L' + name[:-6] + ';->x()V|1' for name in release.patch_ui13.LINE_STORE_OWNERS],
            'budget': {'types': 10716, 'protos': 10400, 'fields': 32326, 'methods': 44827, 'classes': 8867},
            'sourceSha256': dict(self.sources),
            'lineStore': {
                'preferenceKey': 'api_line_list',
                'owners': list(release.patch_ui13.LINE_STORE_OWNERS),
                'viewModelMethodsDelegating': len(release.patch_ui13.LINE_STORE_METHODS),
                'methodMigrations': [{'method': name, 'resolution': 'source-owner-delegation'}
                                     for name in release.patch_ui13.LINE_STORE_METHODS],
                'preLineStoreDex': str(self.reference),
                'preLineStoreDexSha256': sha(self.reference.read_bytes()),
            },
        }

    def behaviour_report(self):
        return {
            'status': 'PASS', 'behaviourChecks': 23,
            'sourceOwners': [name[:-6].replace('/', '.') for name in release.patch_ui13.LINE_STORE_OWNERS],
            'candidateUi': {'sha256': sha(self.UI)}, 'referenceUi': {'sha256': sha(self.reference.read_bytes())},
            'structuralGates': {'candidateViewModelDelegates': sorted(release.patch_ui13.LINE_STORE_METHODS),
                                'candidateViewModelOnlyTwoMethodsChanged': True,
                                'referenceViewModelInlinePreferencePreserved': True},
            'negativeControls': {'count': len(release.SOURCELINE_MUTANTS), 'allDetected': True,
                                 'results': [{'name': name, 'detected': True}
                                             for name in sorted(release.SOURCELINE_MUTANTS)]},
            'inventory': {}, 'deviceTestsExecuted': False, 'androidArtExecuted': False, 'networkExecuted': False,
        }

    def test_valid_ui_source_and_replay_pass(self):
        source = release.verify_ui_source(self.ui_report(), self.UI, self.root)
        self.assertEqual(source['preferenceKey'], 'api_line_list')
        self.assertEqual(source['sourceConfigOwners'], sorted(release.SOURCELINE_OWNERS))
        result = release.verify_sourceline_regression(self.behaviour_report(), source, self.UI, self.root)
        self.assertEqual(result['behaviourChecks'], 23)
        self.assertEqual(result['negativeControlsDetected'], len(release.SOURCELINE_MUTANTS))

    def test_ui_source_gate_rejects_key_owner_and_delegation_drift(self):
        for field, value, message in (
                ('preferenceKey', 'api_line_list_v2', 'preference key'),
                ('owners', list(release.patch_ui13.LINE_STORE_OWNERS)[:2], 'owner set'),
                ('viewModelMethodsDelegating', 1, 'does not delegate')):
            report = self.ui_report()
            report['lineStore'][field] = value
            with self.assertRaisesRegex(ValueError, message):
                release.verify_ui_source(report, self.UI, self.root)
        report = self.ui_report()
        report['lineStore']['methodMigrations'][0]['resolution'] = 'inline-copy'
        with self.assertRaisesRegex(ValueError, 'migration set'):
            release.verify_ui_source(report, self.UI, self.root)

    def test_ui_source_gate_rejects_class_count_budget_and_java_drift(self):
        report = self.ui_report()
        report['classCounts']['candidate'] += 1
        with self.assertRaisesRegex(ValueError, 'class count'):
            release.verify_ui_source(report, self.UI, self.root)
        report = self.ui_report()
        report['budget']['methods'] = 70000
        with self.assertRaisesRegex(ValueError, 'budget'):
            release.verify_ui_source(report, self.UI, self.root)
        report = self.ui_report()
        report['sourceSha256'][release.patch_ui13.LINE_STORE_JAVA[0]] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'Java input changed'):
            release.verify_ui_source(report, self.UI, self.root)
        with self.assertRaisesRegex(ValueError, 'bytes differ'):
            release.verify_ui_source(self.ui_report(), b'other ui', self.root)

    def test_sourceline_gate_rejects_unbound_or_incomplete_replay(self):
        source = release.verify_ui_source(self.ui_report(), self.UI, self.root)
        for mutate, message in (
                (lambda r: r['candidateUi'].update(sha256='0' * 64), 'candidate differs'),
                (lambda r: r['referenceUi'].update(sha256='0' * 64), 'reference differs'),
                (lambda r: r.update(behaviourChecks=5), 'too few checks'),
                (lambda r: r['negativeControls'].update(count=4), 'incomplete'),
                (lambda r: r['negativeControls']['results'][0].update(detected=False), 'escaped'),
                (lambda r: r['structuralGates'].update(referenceViewModelInlinePreferencePreserved=False), 'gate'),
                (lambda r: r.update(networkExecuted=True), 'boundary')):
            report = self.behaviour_report()
            mutate(report)
            with self.assertRaisesRegex(ValueError, message):
                release.verify_sourceline_regression(report, source, self.UI, self.root)


if __name__ == '__main__':
    unittest.main()
