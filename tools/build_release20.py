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
S1_CORE_BATCHES = ('S1-1', 'S1-2', 'S1-3', 'S1-4b', 'S1-6', 'S1-10', 'S1-11',
                   'S1-12', 'S1-13', 'S1-14')
S1_UI_BATCHES = ('S1-3', 'S1-4a', 'S1-5', 'S1-6b', 'S1-7b', 'S1-8', 'S1-9')
CORE_S1_ADDED = {
    'S1-1': ['com/github/tvbox/osc/cache/VodCollectStore.smali'],
    'S1-2': ['com/github/tvbox/osc/cache/VodHistoryStore.smali'],
}
UI_S1_ADDED = {
    'S1-3': ['com/github/tvbox/osc/mobile/data/ApiLineStore.smali',
             'com/koreplay/sourceconfig/ApiLine.smali',
             'com/koreplay/sourceconfig/ApiLineCodec.smali'],
}
S1_ALL_BATCHES = {'core': list(S1_CORE_BATCHES), 'ui': list(S1_UI_BATCHES)}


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


def verify_components(ctx, dex, reports, s1_batches=None):
    """Bind component reports to the exact DEX bytes.

    `s1_batches` selects phase-2 replay batches; without it the phase-one
    contract applies unchanged.
    """
    selected = {name: list((s1_batches or {}).get(name, ())) for name in ('core', 'ui')}
    require(set(dex) == set(package.DEX_PARTS), 'Phase-one DEX set differs')
    host, core, ui = (reports[name] for name in ('host20', 'core20', 'ui20'))
    regress_host20.candidate_pins(ctx.out / 'components/host20', dex['primary'],
                                 dex['secondary'], host)
    require(all(host.get('gates', {}).get(name) is True for name in HOST_GATES),
            'A mandatory host static gate is missing')
    for name, report in (('core', core), ('ui', ui)):
        package.verify_report_bytes(name, dex[name], report)
        batches = selected[name]
        phase_one = not batches
        require(report.get('phase1Only') is phase_one and
                report.get('s1SourcesUsed') is (not phase_one),
                name + ' phase flag differs from its batch selection')
        if phase_one:
            require(report.get('s1Batches') in (None, []) and report.get('s1') is None,
                    name + ' phase-one component carries S1 data')
        else:
            require(report.get('s1Batches') == batches, name + ' S1 batch selection differs')
            s1 = report.get('s1') or {}
            require(s1.get('s1SourcesUsed') is True and s1.get('batches') == batches,
                    name + ' S1 report batches differ')
            stages = s1.get('stages') or {}
            require(set(stages) == set(batches), name + ' S1 stage set differs')
            expected_added = CORE_S1_ADDED if name == 'core' else UI_S1_ADDED
            for batch in batches:
                stage = stages[batch]
                require(stage.get('status') == 'PASS', name + ' S1 stage failed: ' + batch)
                delta = stage.get('delta') or {}
                require(delta.get('addedOwners') == expected_added.get(batch, []),
                        name + ' S1 added owners differ: ' + batch)
                require(delta.get('removedOwners') == [], name + ' S1 removed owners: ' + batch)
                require(bool(delta.get('changedMethods')), name + ' S1 stage changed no method: ' + batch)
            verify_sources(ctx.root, s1.get('sourceSha256'), name + ' S1')
        artifact = Path(report['artifact'])
        require(artifact.is_file() and artifact.read_bytes() == dex[name],
                name + ' published DEX differs')
    counts = core.get('classes', {})
    require(counts.get('merged') == core.get('readbackClasses') and
            core.get('readbackClasses', 0) > 0, 'Core class/readback gate differs')
    if not selected['core']:
        require(counts.get('upstream') == counts.get('merged'), 'Core phase-one class count differs')
    else:
        delta_classes = sum(len(stage['delta']['addedOwners']) - len(stage['delta']['removedOwners'])
                            for stage in core['s1']['stages'].values())
        require(counts.get('merged') == counts.get('upstream') + delta_classes,
                'Core S1 class count differs')
    actual = {(row['class'], row['method']) for row in core.get('replacedMethods', [])}
    expected = {(owner, method) for owner, methods in cfg.PHASE1_CORE_METHODS.items()
                for method in methods}
    require(actual == expected and len(core['replacedMethods']) == len(expected),
            'Core phase-one method inventory differs')
    require(all(ui.get(name) is True for name in
                ('allUpstreamDeclarationsPreserved', 'fullSmaliReadbackMatches',
                 'upstreamNonDexMembersPreserved')), 'A mandatory UI static gate is missing')
    if selected['ui']:
        ui_counts = ui.get('classCounts') or {}
        added = sum(len(stage['delta']['addedOwners']) for stage in ui['s1']['stages'].values())
        require(ui_counts.get('candidate') == ui_counts.get('upstream') +
                len(ui.get('ownHelperClasses') or []) + added, 'UI S1 class count differs')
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


def run_component(ctx, settings, preparation, name, backend, s1_batches=()):
    """Retain emitted bytes, reports and command logs before temporary cleanup."""
    out = ctx.out / 'components' / name
    out.mkdir(parents=True)
    report_path = out / (name + '-build.json')
    report, blob = {'status': 'FAIL', 'component': name}, None
    with tempfile.TemporaryDirectory(prefix='rev-kore-release20-' + name + '-') as temporary:
        child = driver.Context(settings, Path(temporary) / 'work', out)
        try:
            if s1_batches:
                result = backend.build_dex(child, preparation, s1_batches=s1_batches)
            else:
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


def build(ctx, s1_batches=None):
    """Build the release; `s1_batches` switches to phase-2 S1 replay gates."""
    require(not cfg.pending(), 'Release20 decisions are incomplete')
    if s1_batches:
        require(isinstance(s1_batches, dict) and set(s1_batches) <= {'core', 'ui'},
                'S1 batch selection must be a core/ui mapping')
    batches_map = {name: list((s1_batches or {}).get(name, ())) for name in ('core', 'ui')}
    require(not (s1_batches and not (batches_map['core'] or batches_map['ui'])),
            'S1 batch selection contains no batch')
    use_s1 = bool(batches_map['core'] or batches_map['ui'])
    settings = {name: getattr(ctx, name) for name in
                ('root', 'inputs', 'tools', 'libraries', 'archive', 'dex2jarLibraries', 'manifest')}
    manifest = Path(ctx.root) / 'tools/build-inputs20.json'
    source_snapshot = driver.source_inventory(ctx.root)
    manifest_sha = driver.sha(manifest)
    checked = driver.preflight(settings, ['release20'])
    preparation_inputs = prepare_build20.verify_inputs()
    record = dict(status='FAIL', phase1Only=not use_s1, s1SourcesUsed=use_s1,
                  s1Batches=batches_map if use_s1 else None,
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
                if name == 'host20':
                    blob, reports[name] = run_component(ctx, settings, preparation, name, backend)
                else:
                    blob, reports[name] = run_component(
                        ctx, settings, preparation, name, backend,
                        s1_batches=batches_map[name[:-2]])
                path = ctx.out / 'components' / name / (name + '-build.json')
                record['components'][name] = dict(report=str(path), sha256=driver.sha(path))
                if name == 'host20':
                    for member, part in (('classes.dex', 'primary'), ('classes2.dex', 'secondary')):
                        dex[part] = (path.parent / member).read_bytes()
                else:
                    dex[name[:-2]] = blob
            selected = batches_map if use_s1 else None
            record['dex'] = verify_components(ctx, dex, reports, selected)
            verify_state()
            raw, summary = regress_host20.run_host_regressions(
                ctx, dex['primary'], dex['secondary'], reports['host20'],
                ctx.out / 'components/host20')
            record['regression'] = verify_regression(ctx, dex, raw, summary, reports['host20'])
            verify_components(ctx, dex, reports, selected)
            verify_state()
            if use_s1:
                result = package.package_release(ctx, dex, s1_batches=batches_map)
            else:
                result = package.package_release(ctx, dex)
            require(result.get('status') == 'PASS' and result.get('dexSha256') ==
                    {name: package.sha(data) for name, data in dex.items()},
                    'Packaged DEX differs from gated components')
            verify_state()
            record.update(status='PASS', packageReport=str(ctx.out / 'package-record.json'))
            result.update(regression=record['regression'], componentReports=record['components'],
                          phase1Only=not use_s1, s1SourcesUsed=use_s1,
                          s1Batches=batches_map if use_s1 else None,
                          versionsChangedFromPinnedOwnInputs=True)
            return result
    except Exception as error:
        record['error'] = dict(type=type(error).__name__, message=str(error))
        raise
    finally:
        save(ctx.out / 'release20-gates.json', record)
