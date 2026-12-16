#!/usr/bin/env python3
"""Fail-closed controls for phase-one release orchestration."""
import copy
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import build_release20 as release


class Release20Tests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='rev-kore-release20-test-')
        self.root = Path(self.temporary.name)
        self.ctx = SimpleNamespace(root=self.root, out=self.root / 'out', work=self.root / 'work',
            inputs={}, tools={'java': Path('/usr/bin/java')}, libraries={}, archive=self.root / 'archive',
            dex2jarLibraries=self.root, manifest={})
        (self.ctx.work / 'logs').mkdir(parents=True)
        self.ctx.out.mkdir()
        self.ctx.commands = []
        self.source = self.root / 'runner.py'
        self.source.write_text('frozen source')
        self.hashes = {'runner.py': release.driver.sha(self.source)}
        self.dex = {name: name.encode() for name in release.package.DEX_PARTS}
        self.host_report = {'placement': {
            'Lcom/github/tvbox/osc/mobile/plugins/PluginPackageInstaller;': 'classes2.dex',
            'Lcom/github/tvbox/osc/mobile/plugins/PluginPackageInstaller$Validated;': 'classes2.dex',
            'Lcom/github/tvbox/osc/mobile/plugins/PluginPackageInstaller$InstalledPlugin;': 'classes2.dex',
            'Lcom/github/tvbox/osc/mobile/plugins/MobileUiPlugins;': 'classes2.dex',
            'Lcom/github/tvbox/osc/mobile/extension/MobileExtensions;': 'classes.dex'}}

    def tearDown(self):
        self.temporary.cleanup()

    def components(self):
        directory = self.ctx.out / 'components/host20'
        directory.mkdir(parents=True)
        host = dict(status='PASS', versionCode=1006001, applicationId='com.koreplay.ownapp',
                    signerSha256=release.cfg.IDENTITY['signerSha256'], sourceSha256=self.hashes,
                    gates={name: True for name in release.HOST_GATES}, dex={}, **self.host_report)
        for member, part in (('classes.dex', 'primary'), ('classes2.dex', 'secondary')):
            (directory / member).write_bytes(self.dex[part])
            host['dex'][member] = dict(sha256=release.package.sha(self.dex[part]))
        reports = {'host20': host}
        for part in ('core', 'ui'):
            artifact = self.ctx.out / (part + '.dex')
            artifact.write_bytes(self.dex[part])
            reports[part + '20'] = dict(status='PASS', phase1Only=True, s1SourcesUsed=False,
                artifact=str(artifact), dexSha256=release.package.sha(self.dex[part]),
                sourceSha256=self.hashes)
        reports['core20'].update(classes={'upstream': 523, 'merged': 523}, readbackClasses=523,
            replacedMethods=[{'class': owner, 'method': method}
                             for owner, methods in release.cfg.PHASE1_CORE_METHODS.items()
                             for method in methods])
        reports['ui20'].update(allUpstreamDeclarationsPreserved=True, fullSmaliReadbackMatches=True,
                               upstreamNonDexMembersPreserved=True)
        return reports

    def test_component_gate_rejects_stale_bytes_missing_gates_and_source_drift(self):
        reports = self.components()
        release.verify_components(self.ctx, self.dex, reports)
        mutations = [('host20', 'status', 'FAIL'), ('core20', 'dexSha256', '0' * 64),
                     ('core20', 's1SourcesUsed', True), ('core20', 'readbackClasses', 522),
                     ('core20', 'replacedMethods', []), ('ui20', 'fullSmaliReadbackMatches', False)]
        for component, field, value in mutations:
            changed = copy.deepcopy(reports)
            changed[component][field] = value
            with self.subTest(component=component, field=field), self.assertRaises(ValueError):
                release.verify_components(self.ctx, self.dex, changed)
        changed = copy.deepcopy(reports)
        changed['host20']['gates'].pop(release.HOST_GATES[-1])
        with self.assertRaises(ValueError):
            release.verify_components(self.ctx, self.dex, changed)
        self.source.write_text('mutated')
        with self.assertRaisesRegex(ValueError, 'source changed'):
            release.verify_components(self.ctx, self.dex, reports)

    def regression(self):
        parts = self.ctx.out / 'candidate-parts'
        parts.mkdir(exist_ok=True)
        for member, part in (('classes.dex', 'primary'), ('classes2.dex', 'secondary')):
            (parts / member).write_bytes(self.dex[part])
        report = dict(status='PASS', passedSuiteCount=9, failedSuiteCount=0,
            observationsBoundToExactDex=True, inputsUnchanged=True, frozenSourcesUnchanged=True,
            candidateDexPatched=False, sourceHashes=self.hashes, suites={})
        for part, key in (('primary', 'Primary'), ('secondary', 'Secondary')):
            report['candidate' + key + 'Sha256'] = release.package.sha(self.dex[part])
        for name in release.regress_host20.SUITES:
            part = 'primary' if name in release.regress_host20.legacy.PRIMARY else 'secondary'
            report['suites'][name] = dict(status='PASS', candidateDexSha256=release.package.sha(self.dex[part]),
                referenceExpectationsMatch=True, candidateExpectationsMatch=True,
                targetOriginsVerified=True, caseCount=1, assertionCount=1)
            if name in release.regress_host20.PARTITIONED:
                from build20.partitioned import TARGETS
                report['suites'][name].update(
                    candidateDexParts={member: dict(path=str(parts / member),
                        sha256=release.package.sha(self.dex[key])) for member, key in
                        (('classes.dex', 'primary'), ('classes2.dex', 'secondary'))},
                    candidatePrimaryDexSha256=release.package.sha(self.dex['primary']),
                    candidateSecondaryDexSha256=release.package.sha(self.dex['secondary']),
                    candidateTargetPartitions={owner: self.host_report['placement']['L' + owner + ';']
                                               for owner in TARGETS[name]},
                    fullClassSelectionVerified=True, targetMethodsSliced=False,
                    candidateDexPatched=False, candidateExecution=True, calibrationOnly=False)
        path = self.ctx.out / 'regression.json'
        release.save(path, report)
        summary = {name: report[name] for name in ('status', 'passedSuiteCount', 'failedSuiteCount',
            'observationsBoundToExactDex', 'candidatePrimarySha256', 'candidateSecondarySha256')}
        summary.update(report=str(path), reportSha256=release.driver.sha(path))
        return report, summary

    def test_regression_rejects_missing_suite_failed_origins_and_calibration(self):
        report, summary = self.regression()
        release.verify_regression(self.ctx, self.dex, report, summary, self.host_report)
        for field, value in (('status', 'FAIL'), ('candidateDexPatched', True),
                             ('observationsBoundToExactDex', False), ('calibrationOnly', True),
                             ('candidatePrimarySha256', '0' * 64)):
            changed = copy.deepcopy(report)
            changed[field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                release.verify_regression(self.ctx, self.dex, changed, summary, self.host_report)
        for field, value in (('targetOriginsVerified', False), ('candidateExecution', False),
                              ('calibrationOnly', True), ('candidateExpectationsMatch', False)):
            changed = copy.deepcopy(report)
            changed['suites']['manager'][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                release.verify_regression(self.ctx, self.dex, changed, summary, self.host_report)
        for field, value in (('candidateSecondaryDexSha256', '0' * 64),
                             ('candidateTargetPartitions', {}), ('targetMethodsSliced', True)):
            changed = copy.deepcopy(report)
            changed['suites']['runtime'][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                release.verify_regression(self.ctx, self.dex, changed, summary, self.host_report)
        changed = copy.deepcopy(report)
        changed['suites'].pop('downloader')
        with self.assertRaisesRegex(ValueError, 'mandatory'):
            release.verify_regression(self.ctx, self.dex, changed, summary, self.host_report)
        Path(summary['report']).write_text('{}')
        with self.assertRaisesRegex(ValueError, 'report changed'):
            release.verify_regression(self.ctx, self.dex, report, summary, self.host_report)

    def test_component_failure_retains_log_before_temporary_cleanup(self):
        settings = {name: getattr(self.ctx, name) for name in
                    ('root', 'inputs', 'tools', 'libraries', 'archive', 'dex2jarLibraries', 'manifest')}

        def fail(child, preparation):
            log = child.work / 'logs/failed.log'
            log.write_text('compiler failed\n[exit code: 7]\n')
            child.commands.append(dict(label='failed', exitCode=7, log=str(log)))
            raise RuntimeError('compile failed')

        with self.assertRaisesRegex(RuntimeError, 'compile failed'):
            release.run_component(self.ctx, settings, self.root / 'prepared', 'core20',
                                  SimpleNamespace(build_dex=fail))
        report = json.loads((self.ctx.out / 'components/core20/core20-build.json').read_text())
        self.assertEqual(report['status'], 'FAIL')
        self.assertEqual(report['commands'][0]['exitCode'], 7)
        self.assertIn('compiler failed', Path(self.ctx.commands[0]['log']).read_text())

    def test_missing_component_artifact_never_calls_packaging(self):
        manifest = self.root / 'tools/build-inputs20.json'
        release.save(manifest, {})
        fake_regression = SimpleNamespace(status='FAIL')
        with patch.object(release.driver, 'preflight', return_value={}), \
             patch.object(release.driver, 'source_inventory', return_value=self.hashes), \
             patch.object(release.prepare_build20, 'verify_inputs', return_value={}), \
             patch.object(release.prepare_build20, 'prepare', return_value={'status': 'PASS'}), \
             patch.object(release, 'run_component', return_value=(b'fixture', fake_regression)), \
             patch.object(release.package, 'package_release') as package:
            # Missing host bytes must fail before regressions or archive sealing.
            with self.assertRaises(FileNotFoundError):
                release.build(self.ctx)
            package.assert_not_called()
        report = json.loads((self.ctx.out / 'release20-gates.json').read_text())
        self.assertEqual(report['status'], 'FAIL')
        self.assertFalse(report['s1SourcesUsed'])

    def test_failed_regression_prevents_sealing_and_pass_seals_the_exact_pair(self):
        reports = self.components()
        for name, report in reports.items():
            release.save(self.ctx.out / 'components' / name / (name + '-build.json'), report)
        release.save(self.root / 'tools/build-inputs20.json', {})
        raw, summary = self.regression()
        results = [(None, reports['host20']), (self.dex['core'], reports['core20']),
                   (self.dex['ui'], reports['ui20'])]
        with patch.object(release.driver, 'preflight', return_value={}), \
             patch.object(release.driver, 'source_inventory', return_value=self.hashes), \
             patch.object(release.prepare_build20, 'verify_inputs', return_value={}), \
             patch.object(release.prepare_build20, 'prepare', return_value={'status': 'PASS'}), \
             patch.object(release, 'run_component', side_effect=results * 2), \
             patch.object(release.regress_host20, 'run_host_regressions',
                          side_effect=[(dict(raw, status='FAIL'), summary), (raw, summary)]), \
             patch.object(release.package, 'package_release', return_value=dict(status='PASS',
                 dexSha256={name: release.package.sha(data) for name, data in self.dex.items()})) as package:
            with self.assertRaisesRegex(ValueError, 'Host regression did not pass'):
                release.build(self.ctx)
            package.assert_not_called()
            self.assertEqual(json.loads((self.ctx.out / 'release20-gates.json').read_text())['status'], 'FAIL')
            result = release.build(self.ctx)
            package.assert_called_once_with(self.ctx, self.dex)
            self.assertEqual(result['status'], 'PASS')
            self.assertTrue(result['phase1Only'])
            self.assertEqual(json.loads((self.ctx.out / 'release20-gates.json').read_text())['status'], 'PASS')


if __name__ == '__main__':
    unittest.main()
