#!/usr/bin/env python3
"""Compose the phase-one build.20 components and mandatory release gates."""
from __future__ import annotations

import json
from pathlib import Path
import shutil
import tempfile

import build as driver
import build20_config as cfg
import build_host20
import package_build20 as package
import patch_core20
import patch_ui20
import prepare_build20
import regress_host20

require = package.require
HOST_GATES = ('classUniquenessVerified', 'actualPartitionVerified',
              'nonOverlayDeclarationsUnchanged', 'compiledOverlayDeclarationsVerified',
              'officialPublicAbiPreserved', 'noNewUnresolvedManagerReferences',
              'nativeIdentityHasNoNativeMethods', 'bundledSeedingDisabled',
              'allFinalSmaliSemanticRoundtripVerified')


def save(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def verify_sources(root, hashes, label):
    require(bool(hashes), label + ' source snapshot is missing')
    for name, digest in hashes.items():
        path = Path(root) / name
        require(path.is_file() and driver.sha(path) == digest,
                label + ' source changed: ' + name)


def verify_components(ctx, dex, reports):
    require(set(dex) == set(package.DEX_PARTS), 'Phase-one DEX set differs')
    host, core, ui = (reports[name] for name in ('host20', 'core20', 'ui20'))
    regress_host20.candidate_pins(ctx.out / 'components/host20', dex['primary'],
                                 dex['secondary'], host)
    require(all(host.get('gates', {}).get(name) is True for name in HOST_GATES),
            'A mandatory host static gate is missing')
    for name, report in (('core', core), ('ui', ui)):
        package.verify_report_bytes(name, dex[name], report)
        require(report.get('phase1Only') is True and report.get('s1SourcesUsed') is False,
                name + ' is not a phase-one component')
        artifact = Path(report['artifact'])
        require(artifact.is_file() and artifact.read_bytes() == dex[name],
                name + ' published DEX differs')
    require(core.get('readbackClasses') == core.get('classes', {}).get('upstream') ==
            core.get('classes', {}).get('merged') and core.get('readbackClasses', 0) > 0,
            'Core class/readback gate differs')
    actual = {(row['class'], row['method']) for row in core.get('replacedMethods', [])}
    expected = {(owner, method) for owner, methods in cfg.PHASE1_CORE_METHODS.items()
                for method in methods}
    require(actual == expected and len(core['replacedMethods']) == len(expected),
            'Core phase-one method inventory differs')
    require(all(ui.get(name) is True for name in
                ('allUpstreamDeclarationsPreserved', 'fullSmaliReadbackMatches',
                 'upstreamNonDexMembersPreserved')), 'A mandatory UI static gate is missing')
    for name, report in reports.items():
        verify_sources(ctx.root, report.get('sourceSha256'), name)
    return {name: {'sha256': package.sha(data), 'bytes': len(data)}
            for name, data in dex.items()}


def verify_regression(ctx, dex, report, summary, host_report):
    require(report.get('status') == summary.get('status') == 'PASS',
            'Host regression did not pass')
    require(set(report.get('suites', {})) == set(regress_host20.SUITES),
            'A mandatory host regression suite is missing')
    require(report.get('passedSuiteCount') == summary.get('passedSuiteCount') == len(regress_host20.SUITES)
            and report.get('failedSuiteCount') == summary.get('failedSuiteCount') == 0,
            'Host regression suite counts differ')
    require(report.get('observationsBoundToExactDex') is True and
            summary.get('observationsBoundToExactDex') is True and
            report.get('inputsUnchanged') is True and report.get('frozenSourcesUnchanged') is True and
            report.get('candidateDexPatched') is False and not report.get('calibrationOnly', False),
            'Host regression is unbound or calibration-only')
    for part, key in (('primary', 'Primary'), ('secondary', 'Secondary')):
        require(report.get('candidate' + key + 'Sha256') == summary.get('candidate' + key + 'Sha256') ==
                package.sha(dex[part]), 'Host regression candidate bytes differ: ' + part)
    for name, row in report['suites'].items():
        part = 'primary' if name in regress_host20.legacy.PRIMARY else 'secondary'
        regress_host20.suite_gate(name, row, package.sha(dex[part]),
                                 candidate_parts={member: package.sha(dex[key]) for member, key in
                                                  (('classes.dex', 'primary'),
                                                   ('classes2.dex', 'secondary'))},
                                 placement=host_report.get('placement'))
        require(not row.get('calibrationOnly', False) and row.get('candidateExecution') is not False,
                name + ': calibration cannot count as candidate execution')
    path = Path(summary['report'])
    require(path.is_file() and driver.sha(path) == summary.get('reportSha256') and
            json.loads(path.read_text()) == report, 'Host regression report changed')
    verify_sources(ctx.root, report.get('sourceHashes'), 'Host regression')
    return dict(summary)


def run_component(ctx, settings, preparation, name, backend):
    """Retain emitted bytes, reports and command logs before temporary cleanup."""
    out = ctx.out / 'components' / name
    out.mkdir(parents=True)
    report_path = out / (name + '-build.json')
    report, blob = {'status': 'FAIL', 'component': name}, None
    with tempfile.TemporaryDirectory(prefix='rev-kore-release20-' + name + '-') as temporary:
        child = driver.Context(settings, Path(temporary) / 'work', out)
        try:
            result = backend.build_dex(child, preparation)
            if name == 'host20':
                report = result
            else:
                blob, report = result
                require(Path(report['artifact']).read_bytes() == blob,
                        name + ' build artifact differs from returned bytes')
                target = out / 'classes.dex'
                with target.open('xb') as stream:
                    stream.write(blob)
                report['artifact'] = str(target)
            return blob, report
        except Exception as error:
            if report_path.is_file():
                report = json.loads(report_path.read_text())
            report.update(status='FAIL', error=type(error).__name__ + ': ' + str(error))
            raise
        finally:
            retained = []
            for index, row in enumerate(report.get('commands', child.commands)):
                source = Path(row['log'])
                require(source.is_file(), 'Component command log missing: ' + str(source))
                label = name + '-' + str(index) + '-' + row['label']
                target = ctx.work / 'logs' / (label + '.log')
                shutil.copy2(source, target)
                ctx.commands.append(dict(row, label=label, log=str(target)))
                retained.append(dict(row, label=label, log=str(ctx.out / 'logs' / target.name)))
            report['commands'] = retained
            save(report_path, report)


def build(ctx):
    require(not cfg.pending(), 'Release20 decisions are incomplete')
    settings = {name: getattr(ctx, name) for name in
                ('root', 'inputs', 'tools', 'libraries', 'archive', 'dex2jarLibraries', 'manifest')}
    manifest = Path(ctx.root) / 'tools/build-inputs20.json'
    source_snapshot = driver.source_inventory(ctx.root)
    manifest_sha = driver.sha(manifest)
    checked = driver.preflight(settings, ['release20'])
    preparation_inputs = prepare_build20.verify_inputs()
    record = dict(status='FAIL', phase1Only=True, s1SourcesUsed=False,
                  deviceTestsExecuted=False, installedAutomatically=False,
                  sourceSha256=source_snapshot, manifestSha256=manifest_sha,
                  inputsAndTools=checked, components={})

    def verify_state():
        require(driver.source_inventory(ctx.root) == source_snapshot,
                'Source files changed during release20')
        require(driver.sha(manifest) == manifest_sha, 'Release20 manifest changed')
        current = dict(settings, manifest=json.loads(manifest.read_text()))
        require(driver.preflight(current, ['release20']) == checked,
                'Release20 input or dependency bytes changed')
        require(prepare_build20.verify_inputs() == preparation_inputs,
                'Preparation inputs changed during release20')

    try:
        with tempfile.TemporaryDirectory(prefix='rev-kore-release20-preparation-') as temporary:
            preparation = Path(temporary) / 'prepared'
            prepared = prepare_build20.prepare(preparation)
            save(ctx.out / 'reports/preparation20.json', prepared)
            dex, reports = {}, {}
            for name, backend in (('host20', build_host20), ('core20', patch_core20), ('ui20', patch_ui20)):
                blob, reports[name] = run_component(ctx, settings, preparation, name, backend)
                path = ctx.out / 'components' / name / (name + '-build.json')
                record['components'][name] = dict(report=str(path), sha256=driver.sha(path))
                if name == 'host20':
                    for member, part in (('classes.dex', 'primary'), ('classes2.dex', 'secondary')):
                        dex[part] = (path.parent / member).read_bytes()
                else:
                    dex[name[:-2]] = blob
            record['dex'] = verify_components(ctx, dex, reports)
            verify_state()
            raw, summary = regress_host20.run_host_regressions(
                ctx, dex['primary'], dex['secondary'], reports['host20'],
                ctx.out / 'components/host20')
            record['regression'] = verify_regression(ctx, dex, raw, summary, reports['host20'])
            verify_components(ctx, dex, reports)
            verify_state()
            result = package.package_release(ctx, dex)
            require(result.get('status') == 'PASS' and result.get('dexSha256') ==
                    {name: package.sha(data) for name, data in dex.items()},
                    'Packaged DEX differs from gated components')
            verify_state()
            record.update(status='PASS', packageReport=str(ctx.out / 'package-record.json'))
            result.update(regression=record['regression'], componentReports=record['components'],
                          phase1Only=True, s1SourcesUsed=False, versionsChangedFromPinnedOwnInputs=True)
            return result
    except Exception as error:
        record['error'] = dict(type=type(error).__name__, message=str(error))
        raise
    finally:
        save(ctx.out / 'release20-gates.json', record)
