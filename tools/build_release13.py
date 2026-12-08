#!/usr/bin/env python3
"""Build the current Own build.13 release through tools/build.py release13.

Host/core/UI are rebuilt from the pinned official inputs and current editable
seams. Every build executes all nine suites on its actual host DEX bytes before
packaging; reports are bound to those bytes and unchanged harness sources.
"""
from __future__ import annotations

import gc
import json
from pathlib import Path
import shutil
import sys
import tempfile

import build as driver
import build_host13
import patch_core13
import patch_ui13
import prepare_build13
import package_build13


def require(value, message):
    if not value:
        raise ValueError(message)


def verify_regression(report, dex, root):
    require(report.get('status') == 'PASS' and report.get('passedSuiteCount') == 9
            and report.get('failedSuiteCount') == 0 and report.get('targetCount') == 45
            and report.get('candidateDexPatched') is False, 'Nine-suite actual DEX regression gate did not pass')
    for part, name in (('primary', 'candidatePrimary'), ('secondary', 'candidateSecondary')):
        require(report['inputs'][name]['sha256'] == package_build13.sha(dex[part]),
                'Regression candidate bytes differ from the rebuilt ' + part)
    for name, row in report['suites'].items():
        require(row['status'] == 'PASS' and row['targetOriginsVerified'] is True
                and row['caseCount'] > 0 and row['assertionCount'] > 0, 'Incomplete module regression: ' + name)
    checked = {}
    for name, digest in report['sourceHashes'].items():
        if name.startswith('host/tests/') or name in ('tools/regress_host13.py', 'tools/test_regress_host13.py'):
            path = Path(root) / name
            require(path.is_file() and driver.sha(path) == digest, 'Regression harness source changed: ' + name)
            checked[name] = digest
    require(any(name.startswith('host/tests/') for name in checked), 'Regression report has no bound harness source')
    return {'status': 'PASS', 'caseCount': report['caseCount'], 'assertionCount': report['assertionCount'],
            'suiteCount': 9, 'candidateDexBytesIdentical': True, 'candidateDexPatched': False,
            'harnessSourceCount': len(checked), 'observationsBoundToExactDex': True,
            'deviceTestsExecuted': False, 'boundaries': report['boundaries']}


def run_regression(ctx, candidate, dex):
    with tempfile.TemporaryDirectory(prefix='rev-kore-host13-regression-', dir='/tmp') as directory:
        work = Path(directory).resolve()
        require(work.parent == Path('/tmp') and work.name.startswith('rev-kore-host13-regression-')
                and not any(work.iterdir()), 'Regression work path differs from the allocated empty directory')
        work.rmdir()
        output = package_build13.BASE / 'regression' / work.name
        ctx.run([sys.executable, '-B', ctx.root / 'tools/regress_host13.py',
                 '--candidate-dir', candidate, '--work', work, '--out', output], 'release13-regression')
        report = json.loads((output / 'summary.json').read_text())
        result = verify_regression(report, dex, ctx.root)
        result.update(freshSuitesExecuted=True, reusedObservationsForIdenticalDex=False,
                      evidenceDirectory=str(output))
        return report, result


def build(ctx):
    settings = {name: getattr(ctx, name) for name in
                ('root', 'inputs', 'tools', 'libraries', 'archive', 'dex2jarLibraries', 'manifest')}
    reports = ctx.out / 'reports'
    reports.mkdir(parents=True, exist_ok=True)
    prepared = ctx.work / 'inputs'
    preparation = prepare_build13.prepare(prepared, ctx.inputs, ctx.archive)
    (reports / 'input-preparation.json').write_text(json.dumps(preparation, ensure_ascii=False, indent=2) + '\n')

    def run_component(name, action):
        component_out = ctx.out / 'dex' / name
        component_out.mkdir(parents=True)
        with tempfile.TemporaryDirectory(prefix=name + '-', dir=ctx.work) as temporary:
            child = driver.Context(settings, Path(temporary) / 'work', component_out)
            try:
                value = action(child)
                if isinstance(value, tuple):
                    blob, report = value
                    target = component_out / 'classes.dex'
                    target.write_bytes(blob)
                    report['artifact'] = str(target)
                else:
                    report = value
                    blob = None
            finally:
                failure_report = component_out / 'host13-build.json'
                report_for_logs = locals().get('report')
                if report_for_logs is None and failure_report.is_file():
                    report_for_logs = json.loads(failure_report.read_text())
                commands = (report_for_logs or {}).get('commands', child.commands)
                retained = []
                for index, row in enumerate(commands):
                    source = Path(row['log'])
                    require(source.is_file(), 'Component command log missing before cleanup: ' + str(source))
                    label = name + '-' + str(index) + '-' + row['label']
                    log = ctx.work / 'logs' / (label + '.log')
                    shutil.copy2(source, log)
                    ctx.commands.append(dict(row, label=label, log=str(log)))
                    retained.append(dict(row, label=label, log=str(ctx.out / 'logs' / log.name)))
            report['commands'] = retained
            (reports / (name + '.json')).write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
            if name == 'host13':
                for member in ('classes.dex', 'classes2.dex'):
                    require((component_out / member).is_file(), 'Host component did not emit ' + member)
                # Keep the migration report beside its DEX files for the independent runner.
                (component_out / 'host13-build.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
            gc.collect()
            return blob, report

    _, host = run_component('host13', lambda child: build_host13.build_dex(child, prepared))
    core, _ = run_component('core13', lambda child: patch_core13.build_dex(child, prepared))
    ui, _ = run_component('ui13', lambda child: patch_ui13.build_dex(child, prepared))
    dex = {'primary': (ctx.out / 'dex/host13/classes.dex').read_bytes(),
           'secondary': (ctx.out / 'dex/host13/classes2.dex').read_bytes(), 'core': core, 'ui': ui}
    regression_report, regression = run_regression(ctx, ctx.out / 'dex/host13', dex)
    (reports / 'actual-dex-regression.json').write_text(json.dumps(regression_report, ensure_ascii=False, indent=2) + '\n')
    result = package_build13.package_release(ctx, dex)
    result.update(regression=regression, currentSourceRebuilt=True,
                  sourceModules=11, screenRawSmaliClasses=5,
                  versionsChangedFromPinnedOwnInputs=True)
    return result
