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
        for name in release.SOURCE_VISIBILITY_SOURCES:
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('// fixture ' + name)
            self.sources[name] = build.sha(path)
        self.reference = self.root / 'pre-linestore.dex'
        self.reference.write_bytes(b'pre-line-store reference')
        self.visibility_reference = self.root / 'pre-source-visibility.dex'
        self.visibility_reference.write_bytes(b'pre-source-visibility reference')
        for name in release.SEARCH_VIEW_SOURCES:
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('// fixture ' + name)
            self.sources[name] = build.sha(path)
        self.search_reference = self.root / 'pre-search-view.dex'
        self.search_reference.write_bytes(b'pre-search-view reference')
        for name in release.UI_STATE_SOURCES:
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('// fixture ' + name)
            self.sources[name] = build.sha(path)
        self.state_reference = self.root / 'pre-search-ui-state.dex'
        self.state_reference.write_bytes(b'pre-search-ui-state reference')
        self.ui_source = {'uiDexSha256': sha(self.UI), 'uiDexPath': str(self.root / 'classes.dex'),
                          'preLineStoreDex': str(self.reference),
                          'preLineStoreDexSha256': sha(self.reference.read_bytes())}
        (self.root / 'classes.dex').write_bytes(self.UI)

    def tearDown(self):
        self.temporary.cleanup()

    def visibility_migration(self):
        return {'class': release.patch_ui13.SOURCE_VISIBILITY_OWNER,
                'method': release.SOURCE_VISIBILITY_METHOD,
                'resolution': release.patch_ui13.SOURCE_VISIBILITY_RESOLUTION,
                'originalCanonicalSha256': 'b' * 64,
                'compiledMethodSha256': 'a' * 64,
                'mergedCanonicalSha256': 'c' * 64}

    def search_migrations(self):
        return [{'class': release.SEARCH_VIEW_OWNER, 'method': name,
                 'resolution': release.patch_ui13.SEARCH_VIEW_RESOLUTION,
                 'originalCanonicalSha256': 'd' * 64, 'compiledMethodSha256': 'e' * 64,
                 'mergedCanonicalSha256': 'e' * 64}
                for name in sorted(release.SEARCH_VIEW_METHODS)]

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
            'sourceVisibility': {
                'owner': release.patch_ui13.SOURCE_VISIBILITY_OWNER,
                'javaSource': release.patch_ui13.SOURCE_VISIBILITY_JAVA,
                'compileStub': release.patch_ui13.SOURCE_VISIBILITY_STUB,
                'compileStubExcludedFromDex': True,
                'methodMigration': self.visibility_migration(),
                'preSourceVisibilityDex': str(self.visibility_reference),
                'preSourceVisibilityDexSha256': sha(self.visibility_reference.read_bytes()),
            },
            'methodMigrations': [self.visibility_migration(), *self.search_migrations()],
            'sourceSearchView': {
                'owner': release.SEARCH_VIEW_OWNER,
                'javaSource': release.patch_ui13.SEARCH_VIEW_JAVA,
                'compileOnlyStubs': list(release.patch_ui13.SEARCH_VIEW_STUBS),
                'compileStubExcludedFromDex': True,
                'migratedMethods': sorted(release.SEARCH_VIEW_METHODS),
                'compiledMethodSha256': {name: 'e' * 64 for name in release.SEARCH_VIEW_METHODS},
                'methodMigrations': self.search_migrations(),
                'preSearchViewDex': str(self.search_reference),
                'preSearchViewDexSha256': sha(self.search_reference.read_bytes()),
            },
            'sourceSearchUiState': {
                'owner': 'L' + release.UI_STATE_CLASS_OWNER + ';',
                'javaSource': release.patch_ui13.UI_STATE_JAVA,
                'compileOnlyStubs': list(release.patch_ui13.UI_STATE_STUBS),
                'compileStubExcludedFromDex': True,
                'frozenSyntheticMethods': sorted(release.UI_STATE_FROZEN_METHODS),
                'migratedMethods': sorted(release.UI_STATE_METHODS),
                'compiledMethodSha256': {name: 'f' * 64 for name in release.UI_STATE_METHODS},
                'frozenMethodSha256': {name: 'a' * 64 for name in release.UI_STATE_FROZEN_METHODS},
                'fieldCount': release.UI_STATE_FIELDS,
                'methodMigrations': [{'class': release.patch_ui13.UI_STATE_OWNER, 'method': name,
                                      'resolution': release.patch_ui13.UI_STATE_RESOLUTION,
                                      'originalCanonicalSha256': 'b' * 64,
                                      'compiledMethodSha256': 'f' * 64,
                                      'mergedCanonicalSha256': 'c' * 64}
                                     for name in sorted(release.UI_STATE_METHODS)],
                'preSearchUiStateDex': str(self.state_reference),
                'preSearchUiStateDexSha256': sha(self.state_reference.read_bytes()),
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

    def test_ui_source_gate_rejects_search_view_drift(self):
        for mutate, message in (
                (lambda r: r.pop('sourceSearchView'), 'SearchViewModel owner/source/stub/method'),
                (lambda r: r['sourceSearchView'].update(migratedMethods=sorted(release.SEARCH_VIEW_METHODS)[:4]),
                 'SearchViewModel owner/source/stub/method'),
                (lambda r: r['sourceSearchView']['methodMigrations'][0].update(
                    resolution='inline-copy'), 'migrations differ'),
                (lambda r: r['sourceSearchView']['methodMigrations'][0].update(
                    mergedCanonicalSha256='0'), 'migrations differ')):
            report = self.ui_report()
            mutate(report)
            with self.assertRaisesRegex(ValueError, message):
                release.verify_ui_source(report, self.UI, self.root)
        report = self.ui_report()
        report['sourceSha256'][release.patch_ui13.SEARCH_VIEW_JAVA] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'SearchViewModel Java/stub input changed'):
            release.verify_ui_source(report, self.UI, self.root)
        report = self.ui_report()
        report['sourceSearchView']['preSearchViewDexSha256'] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'Pre-SearchViewModel reference DEX'):
            release.verify_ui_source(report, self.UI, self.root)

    def test_ui_source_gate_rejects_search_ui_state_drift(self):
        for mutate, message in (
                (lambda r: r.pop('sourceSearchUiState'),
                 'SearchUiState owner/source/stub/method/field'),
                (lambda r: r['sourceSearchUiState'].update(owner='Lother/Owner;'),
                 'SearchUiState owner/source/stub/method/field'),
                (lambda r: r['sourceSearchUiState'].update(migratedMethods=sorted(
                    release.UI_STATE_METHODS)[:25]),
                 'SearchUiState owner/source/stub/method/field'),
                (lambda r: r['sourceSearchUiState'].update(compileStubExcludedFromDex=False),
                 'SearchUiState owner/source/stub/method/field'),
                (lambda r: r['sourceSearchUiState'].update(frozenSyntheticMethods=[]),
                 'SearchUiState owner/source/stub/method/field'),
                (lambda r: r['sourceSearchUiState'].update(fieldCount=19),
                 'SearchUiState owner/source/stub/method/field'),
                (lambda r: r['sourceSearchUiState'].update(methodMigrations=[]),
                 'SearchUiState method migrations differ'),
                (lambda r: r['sourceSearchUiState']['methodMigrations'][0].update(
                    mergedCanonicalSha256='0'), 'SearchUiState method migrations differ'),
                (lambda r: r['sourceSearchUiState']['methodMigrations'][0].update(
                    resolution=release.patch_ui13.SEARCH_VIEW_RESOLUTION),
                 'SearchUiState method migrations differ')):
            report = self.ui_report()
            mutate(report)
            with self.assertRaisesRegex(ValueError, message):
                release.verify_ui_source(report, self.UI, self.root)
        report = self.ui_report()
        report['sourceSha256'][release.patch_ui13.UI_STATE_JAVA] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'SearchUiState Java/stub input changed'):
            release.verify_ui_source(report, self.UI, self.root)
        report = self.ui_report()
        report['sourceSha256'][release.patch_ui13.UI_STATE_STUBS[2]] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'SearchUiState Java/stub input changed'):
            release.verify_ui_source(report, self.UI, self.root)
        report = self.ui_report()
        report['sourceSearchUiState']['preSearchUiStateDexSha256'] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'Pre-SearchUiState reference DEX'):
            release.verify_ui_source(report, self.UI, self.root)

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


class SourceVisibilityGateTests(unittest.TestCase):
    """The source-visibility replay must reject drift, escapes and crossed boundaries."""

    UI = b'source-visibility ui dex'

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='rev-kore-visibility-gate-')
        self.root = Path(self.temporary.name)
        self.reference = self.root / 'pre-source-visibility.dex'
        self.reference.write_bytes(b'pre-source-visibility reference')
        self.candidate = self.root / 'classes.dex'
        self.candidate.write_bytes(self.UI)
        self.sources = {}
        for name in release.SOURCE_VISIBILITY_RUNNER_SOURCES:
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('// fixture ' + name)
            self.sources[name] = build.sha(path)
        self.ui_source = {
            'uiDexSha256': sha(self.UI), 'uiDexPath': str(self.candidate),
            'sourceVisibility': {
                'owner': release.patch_ui13.SOURCE_VISIBILITY_OWNER,
                'method': release.SOURCE_VISIBILITY_METHOD,
                'preSourceVisibilityDex': str(self.reference),
                'preSourceVisibilityDexSha256': sha(self.reference.read_bytes()),
                'referenceMethodCanonicalSha256': 'b' * 64,
                'candidateMethodCanonicalSha256': 'c' * 64,
            },
        }

    def tearDown(self):
        self.temporary.cleanup()

    def report(self):
        return {
            'status': 'PASS', 'owner': release.patch_ui13.SOURCE_VISIBILITY,
            'method': release.SOURCE_VISIBILITY_METHOD,
            'caseCount': 3, 'caseNames': ['null', 'empty', 'hide-1-0-other-order-object-identity'],
            'behaviorChecks': 24,
            'referenceOwner': {'fullDexSha256': sha(self.reference.read_bytes()),
                               'methodCanonicalSha256': 'b' * 64},
            'candidateOwner': {'fullDexSha256': sha(self.UI), 'methodCanonicalSha256': 'c' * 64},
            'differential': {'status': 'PASS', 'outputsEqual': True},
            'independentExpected': {'status': 'PASS'},
            'negativeControls': {'count': len(release.SOURCE_VISIBILITY_NEGATIVES), 'allDetected': True,
                                 'results': [{'name': name, 'detected': True}
                                             for name in sorted(release.SOURCE_VISIBILITY_NEGATIVES)]},
            'sourceHashes': dict(self.sources),
            'deviceTestsExecuted': False, 'androidArtExecuted': False, 'networkExecuted': False,
        }

    def test_bound_visibility_replay_passes(self):
        result = release.verify_visibility_regression(self.report(), self.ui_source, self.UI, self.root)
        self.assertEqual(result['caseCount'], 3)
        self.assertEqual(result['negativeControlsDetected'], len(release.SOURCE_VISIBILITY_NEGATIVES))

    def test_visibility_gate_rejects_unbound_or_incomplete_replay(self):
        for mutate, message in (
                (lambda r: r['candidateOwner'].update(fullDexSha256='0' * 64), 'candidate differs'),
                (lambda r: r['referenceOwner'].update(fullDexSha256='0' * 64), 'reference differs'),
                (lambda r: r['candidateOwner'].update(methodCanonicalSha256='0' * 64), 'method hash'),
                (lambda r: r.update(caseNames=[], caseCount=0), 'case inventory'),
                (lambda r: r['differential'].update(outputsEqual=False), 'behavior differs'),
                (lambda r: r['negativeControls'].update(allDetected=False), 'incomplete'),
                (lambda r: r['negativeControls']['results'][0].update(detected=False), 'escaped'),
                (lambda r: r['sourceHashes'].update(
                    {release.SOURCE_VISIBILITY_RUNNER_SOURCES[0]: '0' * 64}), 'runner input changed'),
                (lambda r: r.update(networkExecuted=True), 'boundary')):
            report = self.report()
            mutate(report)
            with self.assertRaisesRegex(ValueError, message):
                release.verify_visibility_regression(report, self.ui_source, self.UI, self.root)


class SearchRegressionGateTests(unittest.TestCase):
    """The search replay must be differential, byte-bound and negative-controlled."""

    CORE = b'core13 search candidate'

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='rev-kore-search-gate-')
        self.root = Path(self.temporary.name)
        self.reference = self.root / 'reference-core.dex'
        self.reference.write_bytes(b'frozen s1-0 core')
        self.candidate = self.root / 'classes.dex'
        self.candidate.write_bytes(self.CORE)
        self.work = self.root / 'work'
        self.reference_jar = self.work / 'core/actual.jar'
        self.candidate_jar = self.work / 'candidate-core/actual.jar'
        for jar, content in ((self.reference_jar, b'reference search jar'),
                             (self.candidate_jar, b'candidate search jar')):
            jar.parent.mkdir(parents=True, exist_ok=True)
            jar.write_bytes(content)
        self.core_report = {'artifact': str(self.candidate),
                            'referenceArtifact': str(self.reference)}
        self.frozen = release.patch_core13.S1_BASELINE_SHA
        self.patch = patch.object(release.patch_core13, 'S1_BASELINE_SHA', sha(self.reference.read_bytes()))
        self.patch.start()
        self.addCleanup(self.patch.stop)

    def tearDown(self):
        self.temporary.cleanup()

    def report(self):
        cases = [{'name': 'case-' + str(index), 'expected': {'a': index}, 'observed': {'a': index},
                  'candidateObserved': {'a': index}}
                 for index in range(release.SEARCH_CASES)]
        return {
            'status': 'PASS', 'failures': [],
            'referenceDexSha256': sha(self.reference.read_bytes()),
            'candidateDexSha256': sha(self.CORE),
            'replays': {
                'reference': {'dexSha256': sha(self.reference.read_bytes()),
                              'jarSha256': sha(self.reference_jar.read_bytes()),
                              'targetOriginsVerified': True},
                'candidate': {'dexSha256': sha(self.CORE),
                              'jarSha256': sha(self.candidate_jar.read_bytes()),
                              'targetOriginsVerified': True},
            },
            'caseCount': release.SEARCH_CASES, 'assertionCount': release.SEARCH_ASSERTIONS,
            'fixtureSha256': 'f' * 64, 'dependencyApkSha256': 'd' * 64,
            'deviceTestsExecuted': False, 'networkExecuted': False, 'pluginExecuted': False,
            'cases': cases,
            'negativeControls': [{'name': name, 'detected': True, 'divergedCount': 3}
                                 for name in sorted(release.SEARCH_NEGATIVES)],
        }

    def test_bound_search_replay_passes(self):
        result = release.verify_search_regression(self.report(), self.core_report, self.CORE,
                                                  Path(release.__file__).parents[1], self.work)
        self.assertEqual(result['caseCount'], release.SEARCH_CASES)
        self.assertEqual(set(result['negativeControls']), release.SEARCH_NEGATIVES)
        self.assertEqual(result['replays'], self.report()['replays'])
        self.assertEqual(result['runnerSha256'], sha(
            (Path(release.__file__).parents[1] / 'host/tests/core_search_check.py').read_bytes()))

    def test_search_gate_rejects_unbound_incomplete_or_undetected_replay(self):
        for mutate, message in (
                (lambda r: r.update(status='FAIL'), 'differential failed'),
                (lambda r: r.update(failures=[{'case': 'x'}]), 'differential failed'),
                (lambda r: r.update(referenceDexSha256='0' * 64), 'reference differs'),
                (lambda r: r.update(candidateDexSha256='0' * 64), 'candidate differs'),
                (lambda r: r.update(caseCount=25), 'case/assertion count'),
                (lambda r: r.update(assertionCount=103), 'case/assertion count'),
                (lambda r: r.update(networkExecuted=True), 'boundary'),
                (lambda r: r.update(pluginExecuted=True), 'boundary'),
                (lambda r: r['cases'][3].pop('candidateObserved'),
                 'both-side candidate observations'),
                (lambda r: r['cases'][3].update(observed={'a': -1}), 'every recorded expectation'),
                (lambda r: r['cases'][3].update(candidateObserved={'a': -1}),
                 'every recorded expectation'),
                (lambda r: r.pop('replays'), 'both-side replay provenance'),
                (lambda r: r['replays'].pop('candidate'), 'lacks candidate replay provenance'),
                (lambda r: r['replays'].pop('reference'), 'lacks reference replay provenance'),
                (lambda r: r['replays']['reference'].update(dexSha256='0' * 64),
                 'reference replay DEX differs'),
                (lambda r: r['replays']['candidate'].update(dexSha256='0' * 64),
                 'candidate replay DEX differs'),
                (lambda r: r['replays']['reference'].update(jarSha256='0' * 63),
                 'reference replay JAR digest'),
                (lambda r: r['replays']['candidate'].update(jarSha256='g' * 64),
                 'candidate replay JAR digest'),
                (lambda r: r['replays']['candidate'].update(
                    jarSha256=r['replays']['reference']['jarSha256']), 'not distinct'),
                (lambda r: r['replays']['reference'].update(targetOriginsVerified=False),
                 'reference target origins were not verified'),
                (lambda r: r['replays']['candidate'].update(targetOriginsVerified=False),
                 'candidate target origins were not verified'),
                (lambda r: r['replays']['candidate'].pop('targetOriginsVerified'),
                 'candidate target origins were not verified'),
                (lambda r: r['negativeControls'].pop(), 'negative controls'),
                (lambda r: r['negativeControls'][0].update(detected=False), 'negative controls'),
                (lambda r: r['negativeControls'][0].update(divergedCount=0), 'negative controls')):
            report = self.report()
            mutate(report)
            with self.assertRaisesRegex(ValueError, message):
                release.verify_search_regression(report, self.core_report, self.CORE,
                                                 Path(release.__file__).parents[1], self.work)

    def test_search_gate_rejects_legacy_single_side_report(self):
        report = self.report()
        for row in report['cases']:
            row.pop('candidateObserved')
        report.pop('replays')
        with self.assertRaisesRegex(ValueError, 'candidate observations'):
            release.verify_search_regression(report, self.core_report, self.CORE,
                                             Path(release.__file__).parents[1], self.work)

    def test_search_gate_recomputes_actual_work_jars(self):
        report = self.report()
        self.candidate_jar.write_bytes(b'tampered candidate jar')
        with self.assertRaisesRegex(ValueError, 'candidate replay JAR differs from the actual work file'):
            release.verify_search_regression(report, self.core_report, self.CORE,
                                             Path(release.__file__).parents[1], self.work)
        self.candidate_jar.unlink()
        with self.assertRaisesRegex(ValueError, 'candidate replay JAR differs from the actual work file'):
            release.verify_search_regression(report, self.core_report, self.CORE,
                                             Path(release.__file__).parents[1], self.work)
        self.reference_jar.unlink()
        with self.assertRaisesRegex(ValueError, 'reference replay JAR differs from the actual work file'):
            release.verify_search_regression(report, self.core_report, self.CORE,
                                             Path(release.__file__).parents[1], self.work)


class PlayableDetailRegressionGateTests(unittest.TestCase):
    """The hasPlayableDetail replay must reject drift, escapes and crossed boundaries."""

    CORE = b'core13 playabledetail candidate'

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='rev-kore-playabledetail-gate-')
        self.root = Path(self.temporary.name)
        self.reference = self.root / 'tools/baselines/core-playabledetail-s1.dex'
        self.reference.parent.mkdir(parents=True, exist_ok=True)
        self.reference.write_bytes(b'frozen s1-13 core')
        self.candidate = self.root / 'classes.dex'
        self.candidate.write_bytes(self.CORE)
        self.work = self.root / 'work'
        self.reference_jar = self.work / 'reference-core/actual.jar'
        self.candidate_jar = self.work / 'candidate-core/actual.jar'
        for jar, content in ((self.reference_jar, b'reference playabledetail jar'),
                             (self.candidate_jar, b'candidate playabledetail jar')):
            jar.parent.mkdir(parents=True, exist_ok=True)
            jar.write_bytes(content)
        self.library_jar = self.work / 'libraries/libs.jar'
        self.library_jar.parent.mkdir(parents=True, exist_ok=True)
        self.library_jar.write_bytes(b'issued library playabledetail jar')
        self.reference_sha = sha(self.reference.read_bytes())
        self.candidate_sha = sha(self.CORE)
        self.patch = patch.object(release, 'PLAYABLEDETAIL_BASELINE_SHA', self.reference_sha)
        self.patch.start()
        self.addCleanup(self.patch.stop)
        self.repo_root = Path(release.__file__).parents[1]
        self.core_report = {
            'artifact': str(self.candidate),
            'playableDetailReferenceArtifact': str(self.reference),
            'playableDetailSource': {
                'referenceSha256': self.reference_sha,
                'candidateCoreSha256': self.candidate_sha,
            },
        }

    def tearDown(self):
        self.temporary.cleanup()

    def report(self):
        cases = []
        for index in range(release.PLAYABLEDETAIL_CASES):
            expected = {'returned': False, 'exception': None, 'inputUnchanged': True,
                        'inputBefore': None, 'inputAfter': None}
            cases.append({'name': 'case-' + str(index), 'expected': dict(expected),
                          'observed': dict(expected), 'candidateObserved': dict(expected)})
        replays = {}
        for side, jar in (('reference', self.reference_jar), ('candidate', self.candidate_jar)):
            replays[side] = {
                'dexSha256': self.reference_sha if side == 'reference' else self.candidate_sha,
                'jarSha256': sha(jar.read_bytes()),
                'targetOriginsVerified': True,
                'gsonOriginVerified': True,
                'origins': dict({name: str(jar) for name in release.PLAYABLEDETAIL_CLASSES},
                                **{'com.google.gson.Gson': str(self.library_jar)}),
                'expectedJar': str(jar.resolve()),
            }
        return {
            'status': 'PASS', 'failures': [],
            'referenceDexSha256': self.reference_sha,
            'candidateDexSha256': self.candidate_sha,
            'dependencyApkSha256': 'd' * 64,
            'libraryJarSha256': sha(self.library_jar.read_bytes()),
            'caseCount': release.PLAYABLEDETAIL_CASES,
            'assertionCount': release.PLAYABLEDETAIL_ASSERTIONS,
            'fixtureSha256': 'f' * 64,
            'cases': cases,
            'replays': replays,
            'negativeControls': [{'name': name, 'detected': True, 'divergedCount': 3}
                                 for name in sorted(release.PLAYABLEDETAIL_NEGATIVES)],
            'sourceHashes': release.playabledetail_source_hashes(self.repo_root),
            'deviceTestsExecuted': False, 'networkExecuted': False,
            'pluginExecuted': False, 'androidArtExecuted': False,
            'referenceDexUnchanged': True, 'candidateDexUnchanged': True,
            'dependencyApkUnchanged': True, 'sourceHashesUnchanged': True,
        }

    def test_bound_playabledetail_replay_passes(self):
        result = release.verify_playabledetail_regression(
            self.report(), self.core_report, self.CORE, self.repo_root, self.work)
        self.assertEqual(result['caseCount'], release.PLAYABLEDETAIL_CASES)
        self.assertEqual(result['assertionCount'], release.PLAYABLEDETAIL_ASSERTIONS)
        self.assertEqual(set(result['negativeControls']), release.PLAYABLEDETAIL_NEGATIVES)
        self.assertEqual(result['runnerSha256'], sha(
            (self.repo_root / 'host/tests/core_playabledetail_check.py').read_bytes()))

    def test_playabledetail_gate_accepts_runner_named_observations(self):
        report = self.report()
        for row in report['cases']:
            row['observed'] = dict(row['observed'], name=row['name'])
            row['candidateObserved'] = dict(row['candidateObserved'], name=row['name'])
        result = release.verify_playabledetail_regression(
            report, self.core_report, self.CORE, self.repo_root, self.work)
        self.assertEqual(result['caseCount'], release.PLAYABLEDETAIL_CASES)
        bad = self.report()
        bad['cases'][3]['observed'] = dict(bad['cases'][3]['observed'],
                                           name='wrong-name')
        with self.assertRaisesRegex(ValueError, 'every recorded expectation'):
            release.verify_playabledetail_regression(
                bad, self.core_report, self.CORE, self.repo_root, self.work)

    def test_playabledetail_gate_rejects_unbound_incomplete_or_undetected_replay(self):
        for mutate, message in (
                (lambda r: r.update(status='FAIL'), 'differential failed'),
                (lambda r: r.update(failures=[{'case': 'x'}]), 'differential failed'),
                (lambda r: r.update(referenceDexSha256='0' * 64), 'reference differs'),
                (lambda r: r.update(candidateDexSha256='0' * 64), 'candidate differs'),
                (lambda r: r.update(caseCount=32), 'case/assertion count'),
                (lambda r: r.update(assertionCount=197), 'case/assertion count'),
                (lambda r: r.update(deviceTestsExecuted=True), 'runtime boundary'),
                (lambda r: r.update(networkExecuted=True), 'runtime boundary'),
                (lambda r: r.update(pluginExecuted=True), 'runtime boundary'),
                (lambda r: r.update(androidArtExecuted=True), 'runtime boundary'),
                (lambda r: r['cases'][3].pop('candidateObserved'), 'candidate observations'),
                (lambda r: r['cases'][3].update(observed={'returned': True}),
                 'every recorded expectation'),
                (lambda r: r['cases'][3].update(candidateObserved={'returned': True}),
                 'every recorded expectation'),
                (lambda r: r.pop('replays'), 'both-side replay provenance'),
                (lambda r: r['replays'].pop('candidate'), 'lacks candidate replay provenance'),
                (lambda r: r['replays'].pop('reference'), 'lacks reference replay provenance'),
                (lambda r: r['replays']['reference'].update(dexSha256='0' * 64),
                 'reference replay DEX differs'),
                (lambda r: r['replays']['candidate'].update(dexSha256='0' * 64),
                 'candidate replay DEX differs'),
                (lambda r: r['replays']['reference'].update(jarSha256='g' * 64),
                 'reference replay JAR digest'),
                (lambda r: r['replays']['candidate'].update(jarSha256='g' * 64),
                 'candidate replay JAR digest'),
                (lambda r: r['replays']['candidate'].update(
                    jarSha256=r['replays']['reference']['jarSha256']), 'not distinct'),
                (lambda r: r['replays']['reference'].update(targetOriginsVerified=False),
                 'origins were not verified'),
                (lambda r: r['replays']['candidate'].update(gsonOriginVerified=False),
                 'origins were not verified'),
                (lambda r: r['replays']['candidate']['origins'].pop(
                    'com.github.tvbox.osc.bean.AbsXml'), 'origin owner set differs'),
                (lambda r: r['replays']['candidate']['origins'].update(
                    {'com.google.gson.Gson': str(self.candidate_jar)}),
                 'origin paths differ from the work JARs'),
                (lambda r: r['replays']['reference']['origins'].update(
                    {'com.github.tvbox.osc.viewmodel.SourceViewModel': str(self.library_jar)}),
                 'origin paths differ from the work JARs'),
                (lambda r: r['replays']['candidate'].update(expectedJar=str(self.library_jar)),
                 'origin paths differ from the work JARs'),
                (lambda r: r.update(libraryJarSha256='0' * 64),
                 'library JAR differs from the actual work file'),
                (lambda r: r['negativeControls'].pop(), 'negative controls'),
                (lambda r: r['negativeControls'][0].update(detected=False), 'negative controls'),
                (lambda r: r['negativeControls'][0].update(divergedCount=0), 'negative controls'),
                (lambda r: r['sourceHashes'].update(
                    {'host/tests/core_playabledetail_check.py': '0' * 64}),
                 'runner source inventory changed'),
                (lambda r: r.update(candidateDexUnchanged=False), 'proven unchanged'),
                (lambda r: r.update(referenceDexUnchanged=False), 'proven unchanged'),
                (lambda r: r.update(dependencyApkUnchanged=False), 'proven unchanged'),
                (lambda r: r.update(sourceHashesUnchanged=False), 'proven unchanged'),
                (lambda r: r.update(cases=[]), 'candidate observations')):
            report = self.report()
            mutate(report)
            with self.assertRaisesRegex(ValueError, message):
                release.verify_playabledetail_regression(
                    report, self.core_report, self.CORE, self.repo_root, self.work)

    def test_playabledetail_gate_recomputes_actual_work_jars(self):
        report = self.report()
        self.candidate_jar.write_bytes(b'tampered candidate playabledetail jar')
        with self.assertRaisesRegex(ValueError, 'candidate replay JAR differs from the actual work file'):
            release.verify_playabledetail_regression(
                report, self.core_report, self.CORE, self.repo_root, self.work)
        self.candidate_jar.unlink()
        with self.assertRaisesRegex(ValueError, 'candidate replay JAR differs from the actual work file'):
            release.verify_playabledetail_regression(
                report, self.core_report, self.CORE, self.repo_root, self.work)
        self.reference_jar.unlink()
        with self.assertRaisesRegex(ValueError, 'reference replay JAR differs from the actual work file'):
            release.verify_playabledetail_regression(
                report, self.core_report, self.CORE, self.repo_root, self.work)
        self.reference_jar.write_bytes(b'reference playabledetail jar')
        self.library_jar.write_bytes(b'tampered library playabledetail jar')
        with self.assertRaisesRegex(ValueError, 'library JAR differs from the actual work file'):
            release.verify_playabledetail_regression(
                report, self.core_report, self.CORE, self.repo_root, self.work)
        self.library_jar.unlink()
        with self.assertRaisesRegex(ValueError, 'library JAR differs from the actual work file'):
            release.verify_playabledetail_regression(
                report, self.core_report, self.CORE, self.repo_root, self.work)

    def test_playabledetail_gate_rejects_unbound_core_report(self):
        for key, value, message in (
                ('referenceSha256', 'wrong', 'reference differs'),
                ('candidateCoreSha256', 'wrong', 'candidate differs')):
            core_report = copy.deepcopy(self.core_report)
            core_report['playableDetailSource'][key] = value
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, message):
                release.verify_playabledetail_regression(
                    self.report(), core_report, self.CORE, self.repo_root, self.work)


class SearchHistoryGateTests(unittest.TestCase):
    """The SearchViewModel history replay must reject drift, escapes and crossed boundaries."""

    UI = b'search-history ui dex'

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='rev-kore-ui-search-history-gate-')
        self.root = Path(self.temporary.name)
        self.reference = self.root / 'pre-search-view.dex'
        self.reference.write_bytes(b'pre-search-view reference')
        self.candidate = self.root / 'classes.dex'
        self.candidate.write_bytes(self.UI)
        self.sources = {}
        names = [*release.SEARCH_HISTORY_RUNNER_SOURCES]
        for index in range(20):
            names.append(release.SEARCH_HISTORY_HARNESS_DIR + '/stub/Double%d.java' % index)
        for name in names:
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('// fixture ' + name)
            self.sources[name] = build.sha(path)
        self.ui_source = {
            'uiDexSha256': sha(self.UI), 'uiDexPath': str(self.candidate),
            'sourceSearchView': {
                'owner': release.SEARCH_VIEW_OWNER,
                'methods': sorted(release.SEARCH_VIEW_METHODS),
                'preSearchViewDex': str(self.reference),
                'preSearchViewDexSha256': sha(self.reference.read_bytes()),
                'compiledMethodSha256': {name: 'e' * 64 for name in release.SEARCH_VIEW_METHODS},
                'mergedMethodSha256': {name: 'e' * 64 for name in release.SEARCH_VIEW_METHODS},
            },
        }

    def tearDown(self):
        self.temporary.cleanup()

    def report(self):
        return {
            'status': 'PASS',
            'referenceDexSha256': sha(self.reference.read_bytes()),
            'candidateDexSha256': sha(self.UI),
            'owners': [release.SEARCH_VIEW_CLASS_OWNER, release.SEARCH_VIEW_CLASS_OWNER + '$Companion',
                       release.SEARCH_VIEW_CLASS_OWNER + '$SearchTask',
                       'com/github/tvbox/osc/mobile/data/SearchUiState',
                       'com/github/tvbox/osc/mobile/data/TrendingState'],
            'classCount': release.SEARCH_HISTORY_OWNERS,
            'migratedMethods': sorted(release.SEARCH_HISTORY_METHODS),
            'caseCount': release.SEARCH_HISTORY_CASES,
            'assertionCount': release.SEARCH_HISTORY_ASSERTIONS,
            'targetOwnerChanged': True, 'changedOwners': [release.SEARCH_VIEW_CLASS_OWNER],
            'sourceHashes': dict(self.sources),
            'negatives': [{'mutation': name, 'detected': True, 'steps': ['read-three'],
                           'mutatedDexSha256': 'a' * 64}
                          for name in sorted(release.SEARCH_HISTORY_NEGATIVES)],
            'deviceTestsExecuted': False, 'networkExecuted': False,
            'pluginExecuted': False, 'dispatcherExecuted': False, 'androidArtExecuted': False,
        }

    def test_bound_history_replay_passes(self):
        result = release.verify_search_history_regression(self.report(), self.ui_source, self.UI, self.root)
        self.assertEqual(result['caseCount'], release.SEARCH_HISTORY_CASES)
        self.assertEqual(result['negativeControlsDetected'], len(release.SEARCH_HISTORY_NEGATIVES))

    def test_history_gate_rejects_unbound_or_incomplete_replay(self):
        for mutate, message in (
                (lambda r: r.update(status='FAIL'), 'not PASS'),
                (lambda r: r.update(candidateDexSha256='0' * 64), 'candidate differs'),
                (lambda r: r.update(referenceDexSha256='0' * 64), 'reference differs'),
                (lambda r: r.update(classCount=4), 'inventory'),
                (lambda r: r.update(owners=[release.SEARCH_VIEW_CLASS_OWNER]), 'inventory'),
                (lambda r: r.update(migratedMethods=sorted(release.SEARCH_HISTORY_METHODS)[:2]), 'inventory'),
                (lambda r: r.update(caseCount=9), 'case/assertion'),
                (lambda r: r.update(assertionCount=119), 'case/assertion'),
                (lambda r: r.update(targetOwnerChanged=False), 'non-target'),
                (lambda r: r.update(changedOwners=['x/Y']), 'non-target'),
                (lambda r: r.update(changedOwners=[release.SEARCH_VIEW_CLASS_OWNER, 'x/Y']), 'non-target'),
                (lambda r: r['sourceHashes'].update({release.SEARCH_HISTORY_RUNNER: '0' * 64}),
                 'runner input changed'),
                (lambda r: r['sourceHashes'].pop(release.SEARCH_HISTORY_HARNESS_DIR + '/stub/Double3.java'),
                 'runner input changed'),
                (lambda r: r['negatives'].pop(), 'negative controls'),
                (lambda r: r['negatives'][0].update(detected=False), 'negative controls'),
                (lambda r: r['negatives'][0].update(steps=[]), 'negative controls'),
                (lambda r: r.update(androidArtExecuted=True), 'boundary'),
                (lambda r: r.update(networkExecuted=True), 'boundary')):
            report = self.report()
            mutate(report)
            with self.assertRaisesRegex(ValueError, message):
                release.verify_search_history_regression(report, self.ui_source, self.UI, self.root)


class SearchAggregateGateTests(unittest.TestCase):
    """The SearchViewModel aggregate replay must reject drift, escapes and crossed boundaries."""

    UI = b'search-aggregate ui dex'

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='rev-kore-ui-search-aggregate-gate-')
        self.root = Path(self.temporary.name)
        self.reference = self.root / 'pre-search-view.dex'
        self.reference.write_bytes(b'pre-search-view reference')
        self.candidate = self.root / 'classes.dex'
        self.candidate.write_bytes(self.UI)
        self.sources = {}
        names = [*release.SEARCH_AGGREGATE_RUNNER_SOURCES]
        for index in range(20):
            names.append(release.SEARCH_AGGREGATE_HARNESS_DIR + '/stub/Double%d.java' % index)
        for name in names:
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('// fixture ' + name)
            self.sources[name] = build.sha(path)
        self.ui_source = {
            'uiDexSha256': sha(self.UI), 'uiDexPath': str(self.candidate),
            'sourceSearchView': {
                'owner': release.SEARCH_VIEW_OWNER,
                'methods': sorted(release.SEARCH_VIEW_METHODS),
                'preSearchViewDex': str(self.reference),
                'preSearchViewDexSha256': sha(self.reference.read_bytes()),
                'compiledMethodSha256': {name: 'e' * 64 for name in release.SEARCH_VIEW_METHODS},
                'mergedMethodSha256': {name: 'e' * 64 for name in release.SEARCH_VIEW_METHODS},
            },
        }

    def tearDown(self):
        self.temporary.cleanup()

    def report(self):
        return {
            'status': 'PASS',
            'referenceDexSha256': sha(self.reference.read_bytes()),
            'candidateDexSha256': sha(self.UI),
            'owners': [release.SEARCH_VIEW_CLASS_OWNER, release.SEARCH_VIEW_CLASS_OWNER + '$Companion',
                       release.SEARCH_VIEW_CLASS_OWNER + '$SearchTask',
                       'com/github/tvbox/osc/mobile/data/SearchUiState',
                       'com/github/tvbox/osc/mobile/data/SourceSearchEntry',
                       'com/github/tvbox/osc/mobile/data/TrendingState',
                       release.SEARCH_AGGREGATE_COMPARATOR],
            'classCount': release.SEARCH_AGGREGATE_OWNERS,
            'migratedMethods': sorted(release.SEARCH_AGGREGATE_METHODS),
            'caseCount': release.SEARCH_AGGREGATE_CASES,
            'stepCount': release.SEARCH_AGGREGATE_STEPS,
            'assertionCount': release.SEARCH_AGGREGATE_ASSERTIONS,
            'checkedFields': release.SEARCH_AGGREGATE_FIELDS,
            'referenceComparatorSha256': 'c' * 64, 'candidateComparatorSha256': 'c' * 64,
            'targetOwnerChanged': True, 'changedOwners': [release.SEARCH_VIEW_CLASS_OWNER],
            'sourceHashes': dict(self.sources),
            'negatives': [{'mutation': name, 'detected': True, 'steps': ['single-source#1'],
                           'mutatedDexSha256': 'a' * 64}
                          for name in sorted(release.SEARCH_AGGREGATE_NEGATIVES)],
            'deviceTestsExecuted': False, 'networkExecuted': False,
            'pluginExecuted': False, 'dispatcherExecuted': False, 'androidArtExecuted': False,
        }

    def test_bound_aggregate_replay_passes(self):
        result = release.verify_search_aggregate_regression(self.report(), self.ui_source, self.UI, self.root)
        self.assertEqual(result['caseCount'], release.SEARCH_AGGREGATE_CASES)
        self.assertEqual(result['negativeControlsDetected'], len(release.SEARCH_AGGREGATE_NEGATIVES))

    def test_aggregate_gate_rejects_unbound_or_incomplete_replay(self):
        for mutate, message in (
                (lambda r: r.update(status='FAIL'), 'not PASS'),
                (lambda r: r.update(candidateDexSha256='0' * 64), 'candidate differs'),
                (lambda r: r.update(referenceDexSha256='0' * 64), 'reference differs'),
                (lambda r: r.update(classCount=6), 'inventory'),
                (lambda r: r.update(owners=[release.SEARCH_VIEW_CLASS_OWNER]), 'inventory'),
                (lambda r: r['owners'].remove(release.SEARCH_AGGREGATE_COMPARATOR), 'inventory'),
                (lambda r: r.update(migratedMethods=sorted(release.SEARCH_HISTORY_METHODS)),
                 'inventory'),
                (lambda r: r.update(caseCount=12), 'case/step/field'),
                (lambda r: r.update(stepCount=14), 'case/step/field'),
                (lambda r: r.update(assertionCount=869), 'case/step/field'),
                (lambda r: r.update(checkedFields=28), 'case/step/field'),
                (lambda r: r.update(targetOwnerChanged=False), 'non-target'),
                (lambda r: r.update(changedOwners=['x/Y']), 'non-target'),
                (lambda r: r.update(changedOwners=[release.SEARCH_VIEW_CLASS_OWNER, 'x/Y']), 'non-target'),
                (lambda r: r.update(candidateComparatorSha256=None), 'comparator'),
                (lambda r: r['sourceHashes'].update({release.SEARCH_AGGREGATE_RUNNER: '0' * 64}),
                 'runner input changed'),
                (lambda r: r['sourceHashes'].pop(release.SEARCH_AGGREGATE_HARNESS_DIR + '/stub/Double3.java'),
                 'runner input changed'),
                (lambda r: r['negatives'].pop(), 'negative controls'),
                (lambda r: r['negatives'][0].update(detected=False), 'negative controls'),
                (lambda r: r['negatives'][0].update(steps=[]), 'negative controls'),
                (lambda r: r.update(androidArtExecuted=True), 'boundary'),
                (lambda r: r.update(networkExecuted=True), 'boundary')):
            report = self.report()
            mutate(report)
            with self.assertRaisesRegex(ValueError, message):
                release.verify_search_aggregate_regression(report, self.ui_source, self.UI, self.root)


class SearchPrefsGateTests(unittest.TestCase):
    """The SearchViewModel source-blocking replay must reject drift, escapes and crossed boundaries."""

    UI = b'search-prefs ui dex'

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='rev-kore-ui-search-prefs-gate-')
        self.root = Path(self.temporary.name)
        self.reference = self.root / 'pre-search-view.dex'
        self.reference.write_bytes(b'pre-search-view reference')
        self.candidate = self.root / 'classes.dex'
        self.candidate.write_bytes(self.UI)
        self.sources = {}
        names = [*release.SEARCH_PREFS_RUNNER_SOURCES]
        for index in range(20):
            names.append(release.SEARCH_PREFS_HARNESS_DIR + '/stub/Double%d.java' % index)
        for name in names:
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('// fixture ' + name)
            self.sources[name] = build.sha(path)
        self.ui_source = {
            'uiDexSha256': sha(self.UI), 'uiDexPath': str(self.candidate),
            'sourceSearchView': {
                'owner': release.SEARCH_VIEW_OWNER,
                'methods': sorted(release.SEARCH_VIEW_METHODS),
                'preSearchViewDex': str(self.reference),
                'preSearchViewDexSha256': sha(self.reference.read_bytes()),
                'compiledMethodSha256': {name: 'e' * 64 for name in release.SEARCH_VIEW_METHODS},
                'mergedMethodSha256': {name: 'e' * 64 for name in release.SEARCH_VIEW_METHODS},
            },
        }

    def tearDown(self):
        self.temporary.cleanup()

    def report(self):
        return {
            'status': 'PASS',
            'referenceDexSha256': sha(self.reference.read_bytes()),
            'candidateDexSha256': sha(self.UI),
            'owners': [release.SEARCH_VIEW_CLASS_OWNER, release.SEARCH_VIEW_CLASS_OWNER + '$Companion',
                       release.SEARCH_VIEW_CLASS_OWNER + '$SearchTask',
                       'com/github/tvbox/osc/mobile/data/SearchUiState',
                       'com/github/tvbox/osc/mobile/data/TrendingState'],
            'classCount': release.SEARCH_PREFS_OWNERS,
            'migratedMethods': sorted(release.SEARCH_PREFS_METHODS),
            'caseCount': release.SEARCH_PREFS_CASES,
            'assertionCount': release.SEARCH_PREFS_ASSERTIONS,
            'targetOwnerChanged': True, 'changedOwners': [release.SEARCH_VIEW_CLASS_OWNER],
            'sourceHashes': dict(self.sources),
            'negatives': [{'mutation': name, 'detected': True, 'steps': ['blocked-empty']}
                          for name in sorted(release.SEARCH_PREFS_NEGATIVES)],
            'deviceTestsExecuted': False, 'networkExecuted': False,
            'pluginExecuted': False, 'dispatcherExecuted': False, 'androidArtExecuted': False,
        }

    def test_bound_prefs_replay_passes(self):
        result = release.verify_search_prefs_regression(self.report(), self.ui_source, self.UI,
                                                       self.root)
        self.assertEqual(result['caseCount'], release.SEARCH_PREFS_CASES)
        self.assertEqual(result['assertionCount'], release.SEARCH_PREFS_ASSERTIONS)
        self.assertEqual(result['trackedFields'], release.SEARCH_PREFS_TRACKED_FIELDS)
        self.assertEqual(result['negativeControlsDetected'], len(release.SEARCH_PREFS_NEGATIVES))

    def test_gate_rejects_a_thin_harness(self):
        (self.root / release.SEARCH_PREFS_HARNESS_DIR / 'stub/Double0.java').unlink()
        with self.assertRaisesRegex(ValueError, 'harness double inventory'):
            release.verify_search_prefs_regression(self.report(), self.ui_source, self.UI, self.root)

    def test_prefs_gate_rejects_unbound_or_incomplete_replay(self):
        for mutate, message in (
                (lambda r: r.update(status='FAIL'), 'not PASS'),
                (lambda r: r.update(candidateDexSha256='0' * 64), 'candidate differs'),
                (lambda r: r.update(referenceDexSha256='0' * 64), 'reference differs'),
                (lambda r: r.update(classCount=6), 'inventory'),
                (lambda r: r.update(owners=[release.SEARCH_VIEW_CLASS_OWNER]), 'inventory'),
                (lambda r: r.update(migratedMethods=sorted(release.SEARCH_AGGREGATE_METHODS)),
                 'inventory'),
                (lambda r: r.update(caseCount=15), 'case/assertion'),
                (lambda r: r.update(assertionCount=287), 'case/assertion'),
                (lambda r: r.update(targetOwnerChanged=False), 'non-target'),
                (lambda r: r.update(changedOwners=[]), 'non-target'),
                (lambda r: r.update(changedOwners=[release.SEARCH_VIEW_CLASS_OWNER, 'x/Y']),
                 'non-target'),
                (lambda r: r['sourceHashes'].update({release.SEARCH_PREFS_RUNNER: '0' * 64}),
                 'runner input changed'),
                (lambda r: r['negatives'].pop(), 'negative controls'),
                (lambda r: r['negatives'][0].update(detected=False), 'negative controls'),
                (lambda r: r['negatives'][0].update(steps=[]), 'negative controls'),
                (lambda r: r.update(androidArtExecuted=True), 'boundary'),
                (lambda r: r.update(pluginExecuted=True), 'boundary')):
            report = self.report()
            mutate(report)
            with self.assertRaisesRegex(ValueError, message):
                release.verify_search_prefs_regression(report, self.ui_source, self.UI, self.root)


class SearchSchedulerGateTests(unittest.TestCase):
    """The SearchViewModel scheduler replay must reject drift, escapes and crossed boundaries."""

    UI = b'search-scheduler ui dex'

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='rev-kore-ui-search-scheduler-gate-')
        self.root = Path(self.temporary.name)
        self.reference = self.root / 'pre-search-view.dex'
        self.reference.write_bytes(b'pre-search-view reference')
        self.candidate = self.root / 'classes.dex'
        self.candidate.write_bytes(self.UI)
        self.sources = {}
        for name in release.SEARCH_SCHEDULER_RUNNER_SOURCES:
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('// fixture ' + name)
            self.sources[name] = build.sha(path)
        self.ui_source = {
            'uiDexSha256': sha(self.UI), 'uiDexPath': str(self.candidate),
            'sourceSearchView': {
                'owner': release.SEARCH_VIEW_OWNER,
                'methods': sorted(release.SEARCH_VIEW_METHODS),
                'preSearchViewDex': str(self.reference),
                'preSearchViewDexSha256': sha(self.reference.read_bytes()),
                'compiledMethodSha256': {name: 'e' * 64 for name in release.SEARCH_VIEW_METHODS},
                'mergedMethodSha256': {name: 'e' * 64 for name in release.SEARCH_VIEW_METHODS},
            },
        }

    def tearDown(self):
        self.temporary.cleanup()

    def report(self):
        return {
            'status': 'PASS',
            'referenceDexSha256': sha(self.reference.read_bytes()),
            'candidateDexSha256': sha(self.UI),
            'owners': [release.SEARCH_VIEW_CLASS_OWNER] + ['x/Companion%d' % index for index in range(7)],
            'classCount': release.SEARCH_SCHEDULER_OWNERS,
            'migratedMethods': sorted(release.SEARCH_SCHEDULER_METHODS),
            'caseCount': release.SEARCH_SCHEDULER_CASES,
            'assertionCount': release.SEARCH_SCHEDULER_ASSERTIONS,
            'fixtureSha256': 'f' * 64,
            'targetOwnerChanged': True, 'changedOwners': [release.SEARCH_VIEW_CLASS_OWNER],
            'sourceHashes': dict(self.sources),
            'negatives': [{'mutation': name, 'detected': True, 'cases': ['submit-accepted'],
                           'dexSha256': 'a' * 64} for name in sorted(release.SEARCH_SCHEDULER_NEGATIVES)],
            'deviceTestsExecuted': False, 'networkExecuted': False,
            'pluginExecuted': False, 'dispatcherExecuted': False,
        }

    def test_bound_scheduler_replay_passes(self):
        result = release.verify_search_scheduler_regression(self.report(), self.ui_source, self.UI, self.root)
        self.assertEqual(result['caseCount'], release.SEARCH_SCHEDULER_CASES)
        self.assertEqual(result['negativeControlsDetected'], len(release.SEARCH_SCHEDULER_NEGATIVES))

    def test_scheduler_gate_rejects_unbound_or_incomplete_replay(self):
        for mutate, message in (
                (lambda r: r.update(status='FAIL'), 'not PASS'),
                (lambda r: r.update(candidateDexSha256='0' * 64), 'candidate differs'),
                (lambda r: r.update(referenceDexSha256='0' * 64), 'reference differs'),
                (lambda r: r.update(classCount=7), 'inventory'),
                (lambda r: r.update(owners=[release.SEARCH_VIEW_OWNER] + ['x/Companion%d' % index
                                                                         for index in range(7)]), 'inventory'),
                (lambda r: r.update(changedOwners=[release.SEARCH_VIEW_OWNER]), 'non-target'),
                (lambda r: r.update(migratedMethods=sorted(release.SEARCH_SCHEDULER_METHODS)[:4]), 'inventory'),
                (lambda r: r.update(caseCount=74), 'case/assertion'),
                (lambda r: r.update(assertionCount=839), 'case/assertion'),
                (lambda r: r.update(targetOwnerChanged=False), 'non-target'),
                (lambda r: r.update(changedOwners=[release.SEARCH_VIEW_CLASS_OWNER, 'x/Y']), 'non-target'),
                (lambda r: r.update(fixtureSha256=''), 'fixture hash'),
                (lambda r: r['sourceHashes'].update(
                    {release.SEARCH_SCHEDULER_RUNNER: '0' * 64}), 'runner input changed'),
                (lambda r: r['negatives'].pop(), 'negative controls'),
                (lambda r: r['negatives'][0].update(detected=False), 'negative controls'),
                (lambda r: r.update(dispatcherExecuted=True), 'boundary')):
            report = self.report()
            mutate(report)
            with self.assertRaisesRegex(ValueError, message):
                release.verify_search_scheduler_regression(report, self.ui_source, self.UI, self.root)


class SearchStateGateTests(unittest.TestCase):
    """The SearchUiState body replay must be differential, byte-bound and negative-controlled."""

    UI = b'search-state ui dex'

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='rev-kore-ui-search-state-gate-')
        self.root = Path(self.temporary.name)
        self.reference = self.root / 'pre-search-ui-state.dex'
        self.reference.write_bytes(b'pre-search-ui-state reference')
        self.candidate = self.root / 'classes.dex'
        self.candidate.write_bytes(self.UI)
        harness = self.root / release.UI_STATE_HARNESS_DIR / 'StateHarness.java'
        harness.parent.mkdir(parents=True, exist_ok=True)
        harness.write_text('// fixture harness')
        self.harness = harness.relative_to(self.root).as_posix()
        self.sources = {}
        for name in (*release.UI_STATE_RUNNER_SOURCES, self.harness):
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            if not path.is_file():
                path.write_text('// fixture ' + name)
            self.sources[name] = build.sha(path)
        self.ui_source = {
            'uiDexSha256': sha(self.UI), 'uiDexPath': str(self.candidate),
            'sourceSearchUiState': {
                'owner': 'L' + release.UI_STATE_CLASS_OWNER + ';',
                'methods': sorted(release.UI_STATE_METHODS),
                'frozenMethods': sorted(release.UI_STATE_FROZEN_METHODS),
                'fields': release.UI_STATE_FIELDS,
                'preSearchUiStateDex': str(self.reference),
                'preSearchUiStateDexSha256': sha(self.reference.read_bytes()),
                'compiledMethodSha256': {name: 'f' * 64 for name in release.UI_STATE_METHODS},
                'frozenMethodSha256': {name: 'a' * 64 for name in release.UI_STATE_FROZEN_METHODS},
            },
        }

    def tearDown(self):
        self.temporary.cleanup()

    def report(self):
        return {
            'status': 'PASS',
            'referenceDexSha256': sha(self.reference.read_bytes()),
            'candidateDexSha256': sha(self.UI),
            'owners': ['com/github/tvbox/osc/mobile/data/SearchUiState',
                       'com/github/tvbox/osc/mobile/data/TrendingState',
                       'com/github/tvbox/osc/mobile/data/SourceSearchEntry'],
            'classCount': release.UI_STATE_OWNERS,
            'migratedMethods': sorted(release.UI_STATE_METHODS),
            'caseCount': release.UI_STATE_CASES,
            'assertionCount': release.UI_STATE_ASSERTIONS,
            'targetOwnerChanged': True,
            'changedOwners': [release.UI_STATE_CLASS_OWNER],
            'sourceHashes': dict(self.sources),
            'negatives': [{'mutation': name, 'detected': True, 'steps': ['getter-keyword']}
                          for name in sorted(release.UI_STATE_NEGATIVES)],
            'deviceTestsExecuted': False, 'networkExecuted': False,
            'pluginExecuted': False, 'dispatcherExecuted': False, 'androidArtExecuted': False,
        }

    def test_bound_state_replay_passes(self):
        result = release.verify_search_state_regression(self.report(), self.ui_source, self.UI,
                                                        self.root)
        self.assertEqual(result['caseCount'], release.UI_STATE_CASES)
        self.assertEqual(result['assertionCount'], release.UI_STATE_ASSERTIONS)
        self.assertEqual(result['negativeControlsDetected'], len(release.UI_STATE_NEGATIVES))
        self.assertEqual(result['candidateUiSha256'], sha(self.UI))

    def test_gate_rejects_a_second_or_missing_harness(self):
        (self.root / release.UI_STATE_HARNESS_DIR / 'Extra.java').write_text('// fixture extra')
        with self.assertRaisesRegex(ValueError, 'harness inventory'):
            release.verify_search_state_regression(self.report(), self.ui_source, self.UI, self.root)
        (self.root / release.UI_STATE_HARNESS_DIR / 'Extra.java').unlink()
        (self.root / release.UI_STATE_HARNESS_DIR / 'StateHarness.java').unlink()
        with self.assertRaisesRegex(ValueError, 'harness inventory'):
            release.verify_search_state_regression(self.report(), self.ui_source, self.UI, self.root)

    def test_state_gate_rejects_unbound_or_incomplete_replay(self):
        for mutate, message in (
                (lambda r: r.update(status='FAIL'), 'not PASS'),
                (lambda r: r.update(candidateDexSha256='0' * 64), 'candidate differs'),
                (lambda r: r.update(referenceDexSha256='0' * 64), 'reference differs'),
                (lambda r: r.update(classCount=2), 'inventory'),
                (lambda r: r.update(owners=[]), 'inventory'),
                (lambda r: r.update(owners=['a/A', 'b/B', 'c/C']), 'inventory'),
                (lambda r: r.update(migratedMethods=sorted(release.UI_STATE_METHODS)[:25]),
                 'inventory'),
                (lambda r: r.update(caseCount=43), 'case/assertion count'),
                (lambda r: r.update(assertionCount=88), 'case/assertion count'),
                (lambda r: r.update(targetOwnerChanged=False), 'non-target'),
                (lambda r: r.update(changedOwners=[]), 'non-target'),
                (lambda r: r.update(changedOwners=[release.UI_STATE_CLASS_OWNER,
                                                   'com/github/tvbox/osc/mobile/data/TrendingState']),
                 'non-target'),
                (lambda r: r['sourceHashes'].update({release.UI_STATE_RUNNER: '0' * 64}),
                 'runner input changed'),
                (lambda r: r['sourceHashes'].update({self.harness: '0' * 64}),
                 'runner input changed'),
                (lambda r: r['sourceHashes'].pop('host/tests/jvm/FrameFix.java'),
                 'runner input changed'),
                (lambda r: r['negatives'].pop(), 'negative controls'),
                (lambda r: r['negatives'][0].update(detected=False), 'negative controls'),
                (lambda r: r['negatives'][0].update(steps=[]), 'negative controls'),
                (lambda r: r['negatives'].pop(0), 'negative controls'),
                (lambda r: r.update(deviceTestsExecuted=True), 'boundary'),
                (lambda r: r.update(androidArtExecuted=True), 'boundary'),
                (lambda r: r.update(dispatcherExecuted=True), 'boundary')):
            report = self.report()
            mutate(report)
            with self.assertRaisesRegex(ValueError, message):
                release.verify_search_state_regression(report, self.ui_source, self.UI, self.root)


if __name__ == '__main__':
    unittest.main()
