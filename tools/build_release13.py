#!/usr/bin/env python3
"""Build the current Own build.13 release through tools/build.py release13.

Host/core/UI are rebuilt from the pinned official inputs and current editable
seams. Every build executes all nine suites on its actual host DEX bytes before
packaging; reports are bound to those bytes and unchanged harness sources.
"""
from __future__ import annotations

import gc
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile
import zipfile

import build as driver
import build_host13
import patch_core13
import patch_ui13
import prepare_build13
import package_build13


CACHE = 'Lcom/github/tvbox/osc/cache/'
HISTORY_BASELINE_SHA = 'bfcceff1e375e4bb59495a303718ba5df75ef09613ab1a3fa34af5d70fff3e4b'
SOURCE_BEAN_BASELINE_SHA = patch_core13.S1_SOURCE_BEAN_BASELINE_SHA
COLLECTION_OWNERS = {CACHE + name + ';' for name in ('VodCollect', 'VodCollectStore')}
SOURCE_BEAN_OWNERS = {'Lcom/github/tvbox/osc/bean/SourceBean;'}
SOURCE_BEAN_INTERNAL = 'com/github/tvbox/osc/bean/SourceBean'
SOURCE_BEAN_NEGATIVES = {
    'sourcebean-null-string-not-safe', 'sourcebean-timeout-no-lower-clamp',
    'sourcebean-timeout-no-upper-clamp', 'sourcebean-timeout-zero-default',
    'sourcebean-push-agent-fallback', 'sourcebean-searchable-nonzero',
}
SOURCE_BEAN_RUNNER_SOURCES = (
    'host/tests/core_sourcebean_check.py',
    'host/tests/core_sourcebean_jvm/SourceBeanHarness.java',
    'host/tests/jvm/FrameFix.java',
    'host/tests/compatibility_check.py',
    'host/tests/core_collect_check.py',
    'tools/build.py',
)
HISTORY_OWNERS = {CACHE + name + ';' for name in ('VodRecord', 'VodHistoryStore')}
HISTORY_WRAPPERS = {
    'getVodInfo(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;)Lcom/github/tvbox/osc/bean/VodInfo;',
    'saveHistory(Lcom/github/tvbox/osc/cache/VodRecordDao;Ljava/lang/String;Ljava/lang/String;Lcom/github/tvbox/osc/bean/VodInfo;)V',
    'removeSameNameVodRecords(Lcom/github/tvbox/osc/cache/VodRecordDao;Ljava/lang/String;Ljava/lang/String;Lcom/github/tvbox/osc/bean/VodInfo;)V',
}
HISTORY_NEGATIVES = {
    'history-drop-playback-json-field', 'history-ignore-history-merge',
    'history-collapse-api-source-vod-key', 'history-delete-same-name-across-source',
    'history-propagate-caught-json-error', 'history-null-to-empty',
}
COLLECTION_WRAPPERS = {
    'insertVodCollect(Ljava/lang/String;Lcom/github/tvbox/osc/bean/VodInfo;)V',
    'deleteVodCollect(I)V',
    'deleteVodCollect(Ljava/lang/String;Lcom/github/tvbox/osc/bean/VodInfo;)V',
    'deleteVodCollectAll()V',
}
SOURCELINE_OWNERS = {'L' + name[:-6] + ';' for name in patch_ui13.LINE_STORE_OWNERS}
SOURCELINE_VIEWMODEL_METHODS = set(patch_ui13.LINE_STORE_METHODS)
SOURCELINE_MUTANTS = {
    'store-read-key-changed', 'store-write-key-changed', 'store-drop-write',
    'codec-build-fallback-removed', 'codec-url-skips-tab-split',
}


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
    config = ctx.out / 'reports/regression-paths.json'
    config.parent.mkdir(parents=True, exist_ok=True)
    paths = {group: {name: str(path) for name, path in getattr(ctx, group).items()}
             for group in ('inputs', 'tools', 'libraries')}
    paths.update(archive=str(ctx.archive), dex2jarLibraries=str(ctx.dex2jarLibraries))
    config.write_text(json.dumps(paths, indent=2) + '\n', encoding='utf-8')
    with tempfile.TemporaryDirectory(prefix='rev-kore-host13-regression-', dir='/tmp') as directory:
        work = Path(directory).resolve()
        require(work.parent == Path('/tmp') and work.name.startswith('rev-kore-host13-regression-')
                and not any(work.iterdir()), 'Regression work path differs from the allocated empty directory')
        work.rmdir()
        output = package_build13.BASE / 'regression' / work.name
        ctx.run([sys.executable, '-B', ctx.root / 'tools/regress_host13.py',
                 '--candidate-dir', candidate, '--work', work, '--out', output,
                 '--config', config], 'release13-regression')
        report = json.loads((output / 'summary.json').read_text())
        result = verify_regression(report, dex, ctx.root)
        result.update(freshSuitesExecuted=True, reusedObservationsForIdenticalDex=False,
                      evidenceDirectory=str(output))
        return report, result


def verify_canonical_baseline(baseline, reference_sha, class_count, label):
    canonical = baseline.get('canonicalizer', {})
    require(baseline.get('status') == 'PASS'
            and baseline.get('frozenReference', {}).get('sha256') == reference_sha
            and baseline.get('frozenReference', {}).get('classCount') == class_count
            and baseline.get('ownerSetEqual') is True
            and baseline.get('canonicalChangedOwners') == []
            and canonical.get('referenceOwnerAggregateSha256')
            and canonical['referenceOwnerAggregateSha256'] == canonical.get('rebuiltOwnerAggregateSha256')
            and all(baseline.get('dexFacts', {}).get(name) is True
                    for name in ('symbolsEqual', 'referencesEqual', 'budgetEqual')),
            label + ' canonical/DEX baseline differs from the frozen reference')


def retain_component_log(ctx, component, index, row):
    source = Path(row['log'])
    require(source.is_file(), 'Component command log missing after command: ' + str(source))
    logs = Path(ctx.work) / 'logs'
    logs.mkdir(parents=True, exist_ok=True)
    target = logs / (component + '-' + str(index) + '-' + row['label'] + '.log')
    if source.resolve() != target.resolve():
        shutil.copy2(source, target)
    return dict(row, log=str(target))


def retain_component_logs(ctx, child, component):
    run = child.run

    def run_and_retain(args, label, expected=0, env=None):
        try:
            output = run(args, label, expected, env)
        except BaseException:
            if child.commands:
                index = len(child.commands) - 1
                child.commands[index] = retain_component_log(ctx, component, index, child.commands[index])
            raise
        index = len(child.commands) - 1
        child.commands[index] = retain_component_log(ctx, component, index, child.commands[index])
        return output

    child.run = run_and_retain


def verify_file_records(records, label):
    require(records, label + ' identity records are empty')
    for name, row in records.items():
        path = Path(row['path'])
        require(path.is_file() and driver.sha(path) == row['sha256'], label + ' identity changed: ' + name)


def regression_snapshot(ctx):
    records = {group + '/' + name: {'path': str(path), 'sha256': driver.sha(path)}
               for group in ('tools', 'libraries') for name, path in getattr(ctx, group).items()}
    records.update({'dex2jar/' + path.name: {'path': str(path), 'sha256': driver.sha(path)}
                    for path in sorted(ctx.dex2jarLibraries.glob('*.jar'))})
    return {'sourceHashes': driver.source_inventory(ctx.root), 'tools': records,
            'dex2jarDirectory': str(ctx.dex2jarLibraries),
            'dex2jarJarNames': sorted(p.name for p in ctx.dex2jarLibraries.glob('*.jar'))}


def verify_regression_snapshot(snapshot, root):
    require(snapshot['sourceHashes'] == driver.source_inventory(root),
            'Core regression source snapshot changed')
    require(sorted(p.name for p in Path(snapshot['dex2jarDirectory']).glob('*.jar')) == snapshot['dex2jarJarNames'],
            'Core regression dex2jar library inventory changed')
    verify_file_records(snapshot['tools'], 'Core regression tool')


def verify_core_source(report, core, root, host_dex=None):
    core_sha = package_build13.sha(core)
    require(report.get('status') == 'PASS' and report.get('dexSha256') == core_sha,
            'Core source report differs from the exact release-consumed bytes')
    collection = report['collectionSource']
    require(collection.get('status') == 'PASS' and set(collection.get('completeSourceOwners', [])) == COLLECTION_OWNERS
            and set(collection.get('wrapperMethods', [])) == COLLECTION_WRAPPERS
            and collection.get('allFixedOwnersPreserved') is True
            and collection.get('facadeDeclarationsAndMetadataPreserved') is True
            and collection.get('facadeUnchangedMethodCount') == 11
            and collection.get('modelAbiPreserved') is True
            and set(collection['compilation'].get('owners', [])) == COLLECTION_OWNERS
            and collection['compilation'].get('sourceOwnerCount') == 2
            and collection['compilation'].get('compileOnlyStubsExcluded') is True
            and collection['sourceReferences'].get('status') == 'PASS',
            'Core collection source/ABI/reference preservation gate did not pass')
    verify_canonical_baseline(report['routeOnlyBaseline'], patch_core13.S1_BASELINE_SHA, 510, 'Route-only')
    verify_canonical_baseline(report['historyBaseline'], HISTORY_BASELINE_SHA, 511, 'Pre-history')
    history = report['historySource']
    require(history.get('status') == 'PASS' and set(history.get('completeSourceOwners', [])) == HISTORY_OWNERS
            and history.get('facadeOwner') == CACHE + 'RoomDataManger;'
            and set(history.get('wrapperMethods', [])) == HISTORY_WRAPPERS
            and history.get('facadeUnchangedMethodCount') == 12
            and history.get('facadeDeclarationsAndMetadataPreserved') is True
            and history.get('modelAbiPreserved') is True
            and set(history['compilation'].get('owners', [])) == HISTORY_OWNERS
            and history['compilation'].get('sourceOwnerCount') == 2
            and history['compilation'].get('compileOnlyStubsExcluded') is True
            and history['sourceReferences'].get('status') == 'PASS'
            and history['sourceReferences'].get('missingReferences', []) == [],
            'Core history source/ABI/reference preservation gate did not pass')
    baseline = report['historyBaseline']
    require(baseline.get('preHistoryRebuild', {}).get('classCount') == 511
            and baseline.get('comparedExistingClassCount') == 511
            and baseline.get('nonTargetOwnerCount') == 509
            and baseline.get('finalClassCount') == 512
            and set(baseline.get('allowedChangedExistingOwners', [])) ==
                {CACHE + 'VodRecord;', CACHE + 'RoomDataManger;'}
            and CACHE + 'RoomDataManger;' in baseline.get('actualChangedExistingOwners', [])
            and set(baseline.get('actualChangedExistingOwners', [])) <=
                {CACHE + 'VodRecord;', CACHE + 'RoomDataManger;'}
            and set(baseline.get('allowedAddedOwners', [])) == {CACHE + 'VodHistoryStore;'}
            and set(baseline.get('actualAddedOwners', [])) == {CACHE + 'VodHistoryStore;'}
            and baseline.get('facadeDeclarationsAndMetadataPreserved') is True
            and baseline.get('facadeUnchangedMethodCount') == 12
            and baseline.get('modelAbiPreserved') is True
            and baseline.get('allFixedOwnersPreserved') is True,
            'History baseline owner/method/non-target delta differs from the frozen contract')
    sourcebean_baseline = report['sourceBeanBaseline']
    verify_canonical_baseline(sourcebean_baseline, SOURCE_BEAN_BASELINE_SHA, 512, 'SourceBean')
    require(sourcebean_baseline.get('preSourceBeanRebuild', {}).get('classCount') == 512
            and sourcebean_baseline.get('comparedExistingClassCount') == 512
            and sourcebean_baseline.get('nonTargetOwnerCount') == 511
            and sourcebean_baseline.get('finalClassCount') == 512
            and set(sourcebean_baseline.get('allowedChangedExistingOwners', [])) == SOURCE_BEAN_OWNERS
            and set(sourcebean_baseline.get('actualChangedExistingOwners', [])) == SOURCE_BEAN_OWNERS
            and sourcebean_baseline.get('allowedAddedOwners') == []
            and sourcebean_baseline.get('actualAddedOwners') == []
            and sourcebean_baseline.get('modelAbiPreserved') is True
            and sourcebean_baseline.get('fieldCount') == 22
            and sourcebean_baseline.get('methodCount') == 42
            and sourcebean_baseline.get('classAndFieldMetadataPreserved') is True
            and sourcebean_baseline.get('fieldOrderPreserved') is True
            and sourcebean_baseline.get('allFixedOwnersPreserved') is True,
            'SourceBean baseline owner/ABI/non-target delta differs from the frozen contract')
    sourcebean = report['sourceBeanSource']
    require(sourcebean.get('status') == 'PASS'
            and set(sourcebean.get('completeSourceOwners', [])) == SOURCE_BEAN_OWNERS
            and sourcebean.get('ownerChangedOnly') is True
            and sourcebean.get('modelAbiPreserved') is True
            and sourcebean.get('compilation', {}).get('owners') == sorted(SOURCE_BEAN_OWNERS)
            and sourcebean.get('compilation', {}).get('sourceOwnerCount') == 1
            and sourcebean.get('compilation', {}).get('compileOnlyStubsExcluded') is True
            and sourcebean.get('sourceReferences', {}).get('status') == 'PASS'
            and sourcebean.get('sourceReferences', {}).get('missingReferences') == []
            and sourcebean.get('sourceBeanReferenceDexSha256') == SOURCE_BEAN_BASELINE_SHA,
            'SourceBean source/ABI/reference gate did not pass')
    sourcebean_reference = Path(report.get('sourceBeanReferenceArtifact', ''))
    require(sourcebean_reference.is_file()
            and package_build13.sha(sourcebean_reference.read_bytes()) == SOURCE_BEAN_BASELINE_SHA
            and report.get('sourceBeanReferenceDexSha256') == SOURCE_BEAN_BASELINE_SHA
            and Path(sourcebean.get('sourceBeanReferenceArtifact', '')).resolve() == sourcebean_reference.resolve(),
            'SourceBean reference artifact differs from the frozen baseline')
    require(report.get('fullSmaliReadbackMatches') is True,
            'Core full Smali readback differs from assembled owners')
    require(report['sourceSha256'] == patch_core13.source_snapshot(Path(root)),
            'Core source or compile stub changed before packaging')
    reference = Path(report['referenceArtifact'])
    require(reference.is_file() and package_build13.sha(reference.read_bytes()) == patch_core13.S1_BASELINE_SHA
            == report['referenceDexSha256'], 'Core reference bytes differ from S1-0')
    history_reference = Path(report['historyReferenceArtifact'])
    require(history_reference.is_file() and package_build13.sha(history_reference.read_bytes()) == HISTORY_BASELINE_SHA
            == report['historyReferenceDexSha256'], 'Core history reference bytes differ from S1-1')
    verify_file_records(report['tools'], 'Core compiler tool')
    if host_dex is not None:
        providers = history['sourceReferences'].get('providers', {})
        require(set(host_dex) == set(providers) == {'primary', 'secondary'},
                'History source references must bind both actual host DEX providers')
        for name, path in host_dex.items():
            require(Path(providers[name]['path']).resolve() == Path(path).resolve()
                    and providers[name]['sha256'] == driver.sha(path),
                    'History source host DEX provider changed: ' + name)
    return {'status': 'PASS', 'coreDexSha256': core_sha,
            'sourceSha256': dict(report['sourceSha256']), 'tools': report['tools'],
            'completeSourceOwners': sorted(COLLECTION_OWNERS | HISTORY_OWNERS | SOURCE_BEAN_OWNERS),
            'collectionOwners': sorted(COLLECTION_OWNERS), 'collectionWrappers': sorted(COLLECTION_WRAPPERS),
            'wrapperMethods': sorted(COLLECTION_WRAPPERS),
            'historyOwners': sorted(HISTORY_OWNERS), 'historyWrappers': sorted(HISTORY_WRAPPERS),
            'historyBaseline': baseline, 'historyReferenceDexSha256': HISTORY_BASELINE_SHA,
            'sourceBeanOwners': sorted(SOURCE_BEAN_OWNERS),
             'sourceBeanReferenceArtifact': str(sourcebean_reference),
             'sourceBeanReferenceDexSha256': SOURCE_BEAN_BASELINE_SHA,
             'sourceBeanBaseline': sourcebean_baseline, 'sourceBeanSource': sourcebean,
             'exactReleaseBytesVerified': True, 'coreBehaviorTestsExecuted': False}


def verify_target_origins(report, required_owners):
    for side in ('reference', 'candidate'):
        origin = report['actualCoreOrigins'][side]
        owners = origin['owners']
        require(len(owners) == len(set(owners)) and required_owners[side] <= set(owners)
                and set(owners) == set(origin['origin']),
                'Core target origin owner set differs: ' + side)
        jar = Path(origin['jar'])
        require(jar.is_file() and driver.sha(jar) == origin['actualJarSha256'],
                'Core target origin JAR changed: ' + side)
        with zipfile.ZipFile(jar) as archive:
            for owner, row in origin['origin'].items():
                smali = Path(row['smaliPath'])
                require(row.get('fullClassUntrimmed') is True
                        and isinstance(row.get('methodDeclarations'), list)
                        and smali.is_file() and driver.sha(smali) == row['smaliSha256']
                        and package_build13.sha(archive.read(owner + '.class')) == row['classBytecodeSha256'],
                        'Core target origin/full-class evidence differs: ' + side + '/' + owner)
                declarations = [match.group().splitlines()[0]
                                for match in patch_core13.methods(smali.read_text()).values()]
                require(row['methodDeclarations'] == declarations,
                        'Core target method declarations differ: ' + side + '/' + owner)


def run_core_regression(ctx, core_report, core):
    runner = ctx.root / 'host/tests/core_collect_check.py'
    require(runner.is_file(), 'Independent core collection runner is missing')
    report_path = ctx.out / 'reports/actual-core-regression.json'
    work = ctx.work / 'core-collect-regression'
    evidence = ctx.out / 'core-regression-evidence'
    config = ctx.out / 'reports/regression-paths.json'
    candidate = Path(core_report['artifact'])
    require(candidate.is_file() and package_build13.sha(candidate.read_bytes()) == package_build13.sha(core),
            'Core regression candidate file differs from release bytes')
    try:
        ctx.run([sys.executable, '-B', runner, '--reference-core', core_report['referenceArtifact'],
                 '--candidate-core', candidate, '--work', work, '--report', report_path,
                 '--history-reference', core_report['historyReferenceArtifact'],
                 '--config', config], 'release13-core-regression')
    finally:
        if work.is_dir():
            shutil.copytree(work, evidence)
    report = json.loads(report_path.read_text())
    require(report.get('status') == 'PASS' and report.get('calibrationOnly') is False,
            'Core regression is failed or calibration-only')
    require(report['referenceCore']['sha256'] == core_report['referenceDexSha256']
            and report['candidateCore']['sha256'] == package_build13.sha(core), 'Core regression input SHA differs')
    for name in ('independentExpected', 'differential', 'nonTargetPreservation', 'sqliteProbes'):
        require(report[name].get('status') == 'PASS', 'Core regression gate did not pass: ' + name)
    require(report.get('caseCount', 0) > 0 and report.get('stepCount', 0) > 0, 'Core regression is empty')
    expected_negatives = {'duplicate-refresh-time', 'false-key-wide-delete', 'false-clear-all', 'null-coalesced-to-empty', 'name-pic-swapped'}
    negatives = report['negativeControls']
    require({row['name'] for row in negatives} == expected_negatives and len(negatives) == 5
            and all(row['detected'] is True for row in negatives), 'Core negative controls did not detect semantic changes')
    require(report.get('historyReferenceDexSha256') == HISTORY_BASELINE_SHA
            and report.get('historyBaseline', {}).get('status') == 'PASS'
            and report.get('historySource', {}).get('dynamicCandidateDexSha256') == package_build13.sha(core)
            and report.get('historySource', {}).get('dynamicCandidateUnmodified') is True
            and report.get('historySource', {}).get('staticProjectionOnly') is True,
            'Collection history projection is not bound to unmodified final candidate bytes')
    common = {CACHE[1:] + name for name in ('RoomDataManger', 'VodCollect', 'VodCollectDao')}
    common |= {CACHE[1:] + 'RoomDataManger$' + str(index) for index in range(1, 5)}
    common |= {CACHE[1:] + '$$ExternalSynthetic$kp$' + name for name in
               ('113ec91f8c0326b50903821e102e6c9f', 'c63fa0ff873f0af69e07720813413a61')}
    verify_target_origins(report, {'reference': common, 'candidate': common | {CACHE[1:] + 'VodCollectStore'}})
    report.update(evidenceDirectory=str(evidence), originalWorkDirectory=str(work),
                  evidenceCopyPreservesOriginalRuntimePaths=True)
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    return {'status': 'PASS', 'candidateCoreSha256': report['candidateCore']['sha256'],
            'caseCount': report['caseCount'], 'stepCount': report['stepCount'],
            'independentExpected': True, 'differential': True, 'targetOriginsVerified': True,
            'negativeControlsDetected': len(negatives), 'sqliteEvidence': report['sqliteProbes']['evidenceType'],
            'actualDaoImplExecuted': report['sqliteProbes']['actualDaoImplExecuted'],
            'report': str(report_path), 'evidenceDirectory': str(evidence),
            'deviceTestsExecuted': False, 'boundaries': report['boundaries']}


def verify_history_regression(report, core_report, core, root):
    core_sha = package_build13.sha(core)
    require(report.get('status') == 'PASS' and report.get('calibrationOnly') is False
            and report['referenceCore']['sha256'] == core_report['historyReferenceDexSha256'] == HISTORY_BASELINE_SHA
            and report['candidateCore']['sha256'] == core_sha,
            'History regression reference/candidate identity or status differs')
    for name in ('independentExpected', 'differential', 'nonTargetPreservation', 'sqliteProbes'):
        require(report[name].get('status') == 'PASS', 'History regression gate did not pass: ' + name)
    require(report.get('caseCount', 0) > 0 and report.get('stepCount', 0) > 0,
            'History regression is empty')
    negatives = report['negativeControls']
    results = report['negativeControlResults']
    require(negatives.get('status') == 'PASS' and negatives.get('allDetected') is True
            and negatives.get('count') == len(HISTORY_NEGATIVES)
            and len(negatives.get('names', [])) == len(HISTORY_NEGATIVES)
            and set(negatives['names']) == HISTORY_NEGATIVES
            and len(results) == len(HISTORY_NEGATIVES)
            and {row['name'] for row in results} == HISTORY_NEGATIVES
            and all(row.get('detected') is True for row in results),
            'History negative controls did not detect all frozen semantic changes')
    source = report['historySource']
    require(source.get('dynamicCandidateDexSha256') == core_sha
            and source.get('dynamicCandidateUnmodified') is True
            and report['historyBaseline'].get('status') == 'PASS',
            'History behavior did not execute the unmodified final candidate')
    preserved = report['nonTargetPreservation']
    require(preserved.get('comparedClassCount') == 511
            and set(preserved.get('changedExistingOwners', [])) <=
                {CACHE[1:] + 'VodRecord', CACHE[1:] + 'RoomDataManger'}
            and set(preserved.get('candidateAddedOwners', [])) == {CACHE[1:] + 'VodHistoryStore'},
            'History regression non-target owner scope differs')
    targets = {CACHE[1:] + name for name in ('RoomDataManger', 'VodRecord', 'VodRecordDao')}
    verify_target_origins(report, {'reference': targets,
                                   'candidate': targets | {CACHE[1:] + 'VodHistoryStore'}})
    hashes = report['sourceHashes']
    require('host/tests/core_history_check.py' in hashes and hashes,
            'History regression has no bound runner source')
    for name, digest in hashes.items():
        path = Path(root) / name
        require(path.is_file() and driver.sha(path) == digest, 'History harness source changed: ' + name)
    inputs = report['inputsAndTools']
    require(inputs, 'History regression tool identity evidence is empty')
    for name, row in inputs.items():
        path = Path(row['path'])
        if path.is_dir():
            jars = sorted(path.glob('*.jar'))
            aggregate = package_build13.sha(b''.join(p.name.encode() + b'\0' + bytes.fromhex(driver.sha(p)) for p in jars))
            require(len(jars) == row['jarCount'] and aggregate == row['sha256'],
                    'History regression library set changed: ' + name)
        else:
            require(path.is_file() and driver.sha(path) == row['sha256'],
                    'History regression tool identity changed: ' + name)
    require(report['sqliteProbes'].get('evidenceType') == 'SQLite SQL-contract probe'
            and report['sqliteProbes'].get('actualDaoImplExecuted') is False,
            'History SQLite evidence boundary differs')
    return {'status': 'PASS', 'candidateCoreSha256': core_sha, 'referenceCoreSha256': HISTORY_BASELINE_SHA,
            'caseCount': report['caseCount'], 'stepCount': report['stepCount'],
            'independentExpected': True, 'differential': True, 'targetOriginsVerified': True,
            'negativeControlsDetected': len(results), 'sourceHashes': hashes, 'inputsAndTools': inputs,
            'sqliteEvidence': report['sqliteProbes']['evidenceType'], 'actualDaoImplExecuted': False,
            'deviceTestsExecuted': False, 'boundaries': report['boundaries']}


def run_history_regression(ctx, core_report, core):
    runner = ctx.root / 'host/tests/core_history_check.py'
    require(runner.is_file(), 'Independent core history runner is missing')
    report_path = ctx.out / 'reports/actual-history-regression.json'
    work, evidence = ctx.work / 'core-history-regression', ctx.out / 'history-regression-evidence'
    config = (ctx.out / 'reports/regression-paths.json').resolve()
    candidate = Path(core_report['artifact'])
    require(candidate.is_file() and driver.sha(candidate) == package_build13.sha(core),
            'History regression candidate file differs from release bytes')
    try:
        ctx.run([sys.executable, '-B', runner, '--reference-core', core_report['historyReferenceArtifact'],
                 '--candidate-core', candidate, '--work', work, '--report', report_path,
                 '--config', config], 'release13-history-regression')
    finally:
        if work.is_dir():
            shutil.copytree(work, evidence)
    report = json.loads(report_path.read_text())
    result = verify_history_regression(report, core_report, core, ctx.root)
    result.update(report=str(report_path), evidenceDirectory=str(evidence))
    report.update(evidenceDirectory=str(evidence), originalWorkDirectory=str(work),
                  evidenceCopyPreservesOriginalRuntimePaths=True)
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    return result


def verify_sourcebean_regression(report, core_report, core, root):
    core_sha = package_build13.sha(core)
    candidate = Path(core_report['artifact']).resolve()
    reference = Path(core_report['sourceBeanReferenceArtifact']).resolve()
    require(report.get('status') == 'PASS' and report.get('calibrationOnly') is False,
            'SourceBean behavior replay is failed or calibration-only')
    require(report.get('referenceCore', {}).get('path') and
            Path(report['referenceCore']['path']).resolve() == reference and
            report['referenceCore'].get('sha256') == SOURCE_BEAN_BASELINE_SHA and
            package_build13.sha(reference.read_bytes()) == SOURCE_BEAN_BASELINE_SHA,
            'SourceBean behavior reference differs from the frozen pre-source baseline')
    require(report.get('candidateCore', {}).get('path') and
            Path(report['candidateCore']['path']).resolve() == candidate and
            report['candidateCore'].get('sha256') == core_sha and
            package_build13.sha(candidate.read_bytes()) == core_sha,
            'SourceBean behavior candidate differs from the release-consumed core bytes')
    baseline = report.get('sourceBeanBaseline', {})
    require(baseline.get('status') == 'PASS' and baseline.get('owner') == SOURCE_BEAN_INTERNAL
            and baseline.get('referenceClassCount') == baseline.get('candidateClassCount') == 512
            and baseline.get('comparedClassCount') == 512 and baseline.get('nonTargetOwnerCount') == 511
            and baseline.get('changedExistingOwners') == [SOURCE_BEAN_INTERNAL]
            and baseline.get('candidateAddedOwners') == [] and baseline.get('modelAbiPreserved') is True
            and baseline.get('fieldCount') == 22 and baseline.get('methodCount') == 42,
            'SourceBean actual-DEX owner/ABI delta differs from the frozen contract')
    require(report.get('independentExpected', {}).get('status') == 'PASS'
            and report['independentExpected'].get('failures') == []
            and report.get('differential', {}).get('status') == 'PASS'
            and report['differential'].get('differences') == [],
            'SourceBean actual-bytecode behavior oracle or differential failed')
    case_count, step_count = report.get('caseCount', 0), report.get('stepCount', 0)
    require(case_count > 0 and step_count == case_count,
            'SourceBean actual-DEX behavior replay is empty or incomplete')
    negatives = report.get('negativeControls', {})
    rows = report.get('negativeControlResults', [])
    require(negatives.get('status') == 'PASS' and negatives.get('count') == len(SOURCE_BEAN_NEGATIVES)
            and negatives.get('allDetected') is True
            and set(negatives.get('names', [])) == SOURCE_BEAN_NEGATIVES
            and {row.get('name') for row in rows} == SOURCE_BEAN_NEGATIVES and len(rows) == len(SOURCE_BEAN_NEGATIVES)
            and all(row.get('detected') is True and row.get('candidateDexMutated') is False
                    and row.get('sourceCoreSha256') == SOURCE_BEAN_BASELINE_SHA for row in rows),
            'SourceBean actual-bytecode negative controls did not detect every mutation')
    source = report.get('sourceBeanSource', {})
    require(source.get('dynamicCandidateDexSha256') == core_sha and source.get('dynamicCandidateUnmodified') is True
            and source.get('completeDexReplay') is True and source.get('staticProjectionOnly') is False,
            'SourceBean behavior was not replayed from the unmodified complete candidate DEX')
    require(report.get('deviceTestsExecuted') is False and report.get('networkExecuted') is False
            and report.get('androidArtExecuted') is False,
            'SourceBean runner crossed its device/network/runtime boundary')
    require(set(report.get('sourceHashes', {})) == set(SOURCE_BEAN_RUNNER_SOURCES),
            'SourceBean runner source inventory is incomplete')
    for name, digest in report['sourceHashes'].items():
        path = Path(root) / name
        require(path.is_file() and driver.sha(path) == digest,
                'SourceBean runner source changed: ' + name)
    verify_target_origins(report, {'reference': {SOURCE_BEAN_INTERNAL}, 'candidate': {SOURCE_BEAN_INTERNAL}})
    origins = report['actualCoreOrigins']
    for side in ('reference', 'candidate'):
        expected_sha = SOURCE_BEAN_BASELINE_SHA if side == 'reference' else core_sha
        require(origins[side].get('fullDexSha256') == expected_sha
                and origins[side].get('completeDexReplay') is True,
                'SourceBean ' + side + ' origin did not use complete exact DEX bytes')
    gson = report.get('actualGson', {})
    gson_path = Path(gson.get('path', ''))
    require(gson_path.is_file() and driver.sha(gson_path) == gson.get('sha256'),
            'SourceBean runner Gson artifact changed')
    observations = report.get('behaviorObservations', {})
    require(set(observations) == {'reference', 'candidate'}, 'SourceBean observations omit a replay side')
    for side, row in observations.items():
        observation_path = Path(row.get('observations', ''))
        require(observation_path.is_file() and driver.sha(observation_path) == row.get('observationsSha256')
                and len(row.get('normalized', [])) == case_count
                and row.get('targetCodeSource') == str(Path(origins[side]['jar']).resolve())
                and row.get('gsonCodeSource') == str(gson_path.resolve())
                and row.get('isolatedPlatformParent') is True,
                'SourceBean ' + side + ' behavior observation provenance differs')
    for name, row in report.get('inputsAndTools', {}).items():
        path = Path(row['path'])
        if path.is_file():
            require(driver.sha(path) == row['sha256'], 'SourceBean runner input/tool changed: ' + name)
        else:
            jars = sorted(path.glob('*.jar'))
            digest = hashlib.sha256(
                b''.join(item.name.encode() + b'\0' + bytes.fromhex(driver.sha(item)) for item in jars)).hexdigest()
            require(path.is_dir() and len(jars) == row.get('jarCount') and digest == row['sha256'],
                    'SourceBean runner library inventory changed: ' + name)
    commands = report.get('commands', [])
    require(commands and all(row.get('exitCode') == 0 and row.get('timedOut') is False
                             and Path(row['log']).is_file() for row in commands),
            'SourceBean runner command evidence is incomplete')
    return {'status': 'PASS', 'candidateCoreSha256': core_sha, 'referenceCoreSha256': SOURCE_BEAN_BASELINE_SHA,
            'caseCount': case_count, 'stepCount': step_count, 'independentExpected': True, 'differential': True,
            'completeDexReplay': True, 'negativeControlsDetected': len(rows),
            'targetOriginsVerified': True, 'observationsBoundToExactDex': True,
            'deviceTestsExecuted': False, 'networkExecuted': False}


def run_sourcebean_regression(ctx, core_report, core):
    runner = ctx.root / 'host/tests/core_sourcebean_check.py'
    require(runner.is_file(), 'Independent SourceBean behavior runner is missing')
    report_path = ctx.out / 'reports/actual-sourcebean-regression.json'
    config = ctx.out / 'reports/regression-paths.json'
    candidate = Path(core_report['artifact'])
    require(candidate.is_file() and package_build13.sha(candidate.read_bytes()) == package_build13.sha(core),
            'SourceBean behavior candidate file differs from release bytes')
    require(Path(core_report['sourceBeanReferenceArtifact']).is_file(), 'Frozen SourceBean behavior reference is missing')
    with tempfile.TemporaryDirectory(prefix='rev-kore-sourcebean-final-', dir='/tmp') as directory:
        work = Path(directory).resolve()
        require(work.parent == Path('/tmp') and work.name.startswith('rev-kore-sourcebean-')
                and not any(work.iterdir()), 'SourceBean replay work path differs from the allocated empty directory')
        work.rmdir()
        evidence = ctx.out / 'sourcebean-regression-evidence' / work.name
        try:
            ctx.run([sys.executable, '-B', runner,
                     '--reference-core', core_report['sourceBeanReferenceArtifact'],
                     '--candidate-core', candidate, '--work', work, '--report', report_path,
                     '--config', config], 'release13-sourcebean-regression')
        finally:
            if work.is_dir():
                evidence.parent.mkdir(parents=True, exist_ok=True)
                shutil.copytree(work, evidence)
        report = json.loads(report_path.read_text())
        result = verify_sourcebean_regression(report, core_report, core, ctx.root)
        result.update(report=str(report_path), evidenceDirectory=str(evidence))
        report.update(evidenceDirectory=str(evidence), originalWorkDirectory=str(work),
                      evidenceCopyPreservesOriginalRuntimePaths=True)
        report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    return result


def verify_ui_source(report, ui, root):
    """Gate the source-config seam: the three owners exist only here, two methods delegate."""
    require(report.get('status') == 'PASS', 'UI source build did not pass')
    require(package_build13.sha(ui) == report['dexSha256'], 'UI bytes differ from the reported build')
    store = report.get('lineStore', {})
    require(store.get('preferenceKey') == 'api_line_list', 'Source-config preference key changed')
    require(set(store.get('owners', [])) == set(patch_ui13.LINE_STORE_OWNERS),
            'Source-config owner set differs from the staged seam')
    require(store.get('viewModelMethodsDelegating') == len(patch_ui13.LINE_STORE_METHODS),
            'ViewModel does not delegate both source-config methods')
    require({row['method'] for row in store.get('methodMigrations', [])} == SOURCELINE_VIEWMODEL_METHODS
            and all(row['resolution'] == 'source-owner-delegation' for row in store['methodMigrations']),
            'Source-config ViewModel migration set differs')
    for name in patch_ui13.LINE_STORE_JAVA:
        digest = report['sourceSha256'].get(name)
        require(digest is not None and package_build13.sha((Path(root) / name).read_bytes()) == digest,
                'Source-config Java input changed: ' + name)
    require(report['sourceSha256'].get(patch_ui13.HAWK_STUB) ==
            package_build13.sha((Path(root) / patch_ui13.HAWK_STUB).read_bytes()),
            'Source-config compile stub changed')
    reference = Path(store.get('preLineStoreDex', ''))
    require(reference.is_file() and package_build13.sha(reference.read_bytes()) == store.get('preLineStoreDexSha256'),
            'Pre-line-store reference DEX is missing or changed')
    counts = report['classCounts']
    require(counts['candidate'] == counts['upstream'] + len(patch_ui13.OWN_HELPERS) + len(patch_ui13.LINE_STORE_OWNERS),
            'UI class count is not upstream plus the reviewed helper and source-config owners')
    allowed = patch_ui13.allowed_added_owners()
    require(all(row.split('|', 2)[1].split('->', 1)[0] in allowed for row in report['addedDeclarations']),
            'UI added a declaration outside the reviewed owner set')
    require(all(value <= 65536 for value in report['budget'].values()), 'UI DEX budget exceeded')
    return {'status': 'PASS', 'uiDexSha256': report['dexSha256'],
            'uiDexPath': report['artifact'],
            'sourceConfigOwners': sorted(SOURCELINE_OWNERS),
            'viewModelDelegatingMethods': sorted(SOURCELINE_VIEWMODEL_METHODS),
            'preferenceKey': 'api_line_list',
            'preLineStoreDex': str(reference),
            'preLineStoreDexSha256': store['preLineStoreDexSha256'],
            'classCounts': counts, 'sourceJavaInputs': list(patch_ui13.LINE_STORE_JAVA),
            'deviceTestsExecuted': False}


def verify_sourceline_regression(report, ui_source, ui, root):
    """Reject a stale or unbound source-config replay."""
    require(report.get('status') == 'PASS', 'Source-config replay is not PASS')
    require(report['candidateUi']['sha256'] == package_build13.sha(ui) == ui_source['uiDexSha256'],
            'Source-config replay candidate differs from the built UI DEX')
    require(report['referenceUi']['sha256'] == ui_source['preLineStoreDexSha256'],
            'Source-config replay reference differs from the pre-line-store DEX')
    # The runner reports dotted class names; the build tracks type descriptors.
    reported = {'L' + name.replace('.', '/') + ';' for name in report.get('sourceOwners', [])}
    require(reported == SOURCELINE_OWNERS, 'Source-config replay owner set differs')
    require(report.get('behaviourChecks', 0) >= 20, 'Source-config replay executed too few checks')
    gates = report.get('structuralGates', {})
    require(set(gates.get('candidateViewModelDelegates', [])) == SOURCELINE_VIEWMODEL_METHODS,
            'Source-config replay did not observe both delegations')
    require(gates.get('candidateViewModelOnlyTwoMethodsChanged') is True
            and gates.get('referenceViewModelInlinePreferencePreserved') is True,
            'Source-config structural gate did not hold')
    controls = report.get('negativeControls', {})
    require(controls.get('count') == len(SOURCELINE_MUTANTS) and controls.get('allDetected') is True,
            'Source-config negative controls are incomplete')
    require({row['name'] for row in controls.get('results', [])} == SOURCELINE_MUTANTS,
            'Source-config negative control names differ')
    require(all(row['detected'] for row in controls['results']), 'A source-config mutant escaped')
    for name, row in report.get('inventory', {}).items():
        require(Path(row['path']).is_file() and package_build13.sha(Path(row['path']).read_bytes()) == row['sha256'],
                'Source-config replay tool changed: ' + name)
    for boundary in ('deviceTestsExecuted', 'androidArtExecuted', 'networkExecuted'):
        require(report.get(boundary) is False, 'Source-config replay crossed its boundary: ' + boundary)
    return {'status': 'PASS', 'behaviourChecks': report['behaviourChecks'],
            'negativeControlsDetected': controls['count'], 'candidateUiSha256': report['candidateUi']['sha256'],
            'referenceUiSha256': report['referenceUi']['sha256'], 'structuralGates': gates,
            'deviceTestsExecuted': False, 'androidArtExecuted': False, 'networkExecuted': False}


def run_sourceline_regression(ctx, ui_source, ui):
    runner = ctx.root / 'host/tests/core_sourceline_check.py'
    require(runner.is_file(), 'Independent source-config behavior runner is missing')
    report_path = ctx.out / 'reports/actual-sourceline-regression.json'
    config = ctx.out / 'reports/regression-paths.json'
    candidate = Path(ui_source['uiDexPath'])
    require(candidate.is_file() and package_build13.sha(candidate.read_bytes()) == package_build13.sha(ui)
            == ui_source['uiDexSha256'], 'Source-config candidate differs from UI bytes')
    reference = Path(ui_source['preLineStoreDex'])
    require(reference.is_file(), 'Pre-line-store reference DEX is missing before replay')
    with tempfile.TemporaryDirectory(prefix='rev-kore-sourceline-', dir='/tmp') as directory:
        work = Path(directory).resolve()
        require(work.parent == Path('/tmp') and work.name.startswith('rev-kore-sourceline-')
                and not any(work.iterdir()), 'Source-config work path differs from the allocated empty directory')
        work.rmdir()
        evidence = ctx.out / 'sourceline-regression-evidence' / work.name
        try:
            ctx.run([sys.executable, '-B', runner,
                     '--candidate-ui', ui_source['uiDexPath'], '--reference-ui', reference,
                     '--work', work, '--report', report_path, '--config', config],
                    'release13-sourceline-regression')
        finally:
            if work.is_dir():
                evidence.parent.mkdir(parents=True, exist_ok=True)
                shutil.copytree(work, evidence)
        report = json.loads(report_path.read_text())
        result = verify_sourceline_regression(report, ui_source, ui, ctx.root)
        result.update(report=str(report_path), evidenceDirectory=str(evidence))
        report.update(evidenceDirectory=str(evidence), originalWorkDirectory=str(work))
        report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    return result


def verify_packaged_core(result, core_source, collection, history, sourcebean):
    require(result['dexSha256']['core'] == core_source['coreDexSha256']
            == collection['candidateCoreSha256'] == history['candidateCoreSha256']
            == sourcebean['candidateCoreSha256'] and result['authentication']['finalHostAndCore'] is True,
            'Packaged/readback core differs from source-built and independently behavior-tested bytes')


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
            retain_component_logs(ctx, child, name)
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
                    if source.resolve() != log.resolve():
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
    host_dex = {'primary': ctx.out / 'dex/host13/classes.dex',
                'secondary': ctx.out / 'dex/host13/classes2.dex'}
    core, core_report = run_component('core13', lambda child: patch_core13.build_dex(child, prepared, host_dex=host_dex))
    core_source = verify_core_source(core_report, core, ctx.root, host_dex)
    ui, ui_report = run_component('ui13', lambda child: patch_ui13.build_dex(child, prepared))
    ui_source = verify_ui_source(ui_report, ui, ctx.root)
    dex = {**{name: path.read_bytes() for name, path in host_dex.items()}, 'core': core, 'ui': ui}
    regression_report, regression = run_regression(ctx, ctx.out / 'dex/host13', dex)
    (reports / 'actual-dex-regression.json').write_text(json.dumps(regression_report, ensure_ascii=False, indent=2) + '\n')
    snapshot = regression_snapshot(ctx)
    core_regression = run_core_regression(ctx, core_report, core)
    history_regression = run_history_regression(ctx, core_report, core)
    sourcebean_regression = run_sourcebean_regression(ctx, core_report, core)
    sourceline_regression = run_sourceline_regression(ctx, ui_source, ui)
    verify_regression_snapshot(snapshot, ctx.root)
    verify_core_source(core_report, core, ctx.root, host_dex)
    verify_ui_source(ui_report, ui, ctx.root)
    result = package_build13.package_release(ctx, dex)
    verify_packaged_core(result, core_source, core_regression, history_regression, sourcebean_regression)
    require(result['dexSha256']['ui'] == ui_source['uiDexSha256'],
            'Packaged UI DEX differs from the source-built and behavior-tested bytes')
    require(result['authentication']['finalUiAndMedia3'] is True, 'Packaged UI authentication failed')
    verify_core_source(core_report, core, ctx.root, host_dex)
    verify_ui_source(ui_report, ui, ctx.root)
    verify_regression_snapshot(snapshot, ctx.root)
    core_regression.update(releaseSnapshot=snapshot)
    history_regression.update(releaseSnapshot=snapshot)
    core_source.update(coreBehaviorTestsExecuted=True, coreHistoryBehaviorTestsExecuted=True,
                       coreSourceBeanBehaviorTestsExecuted=True,
                       packagedCoreBytesIdentical=True, authenticatedContainerReadback=True)
    result.update(regression=regression, coreRegression=core_regression,
                  historyRegression=history_regression, sourceBeanRegression=sourcebean_regression,
                  sourceLineRegression=sourceline_regression,
                  coreSource=core_source, uiSource=ui_source,
                  currentSourceRebuilt=True, sourceModules=11,
                  sourceModuleCountScope='Existing host module groups; source core owners are counted separately.',
                  sourceCoreClasses=5, coreCollectionWrapperMethods=4, coreHistoryWrapperMethods=3,
                  wholeRoomDataMangerSourceRestored=False, screenRawSmaliClasses=5,
                  versionsChangedFromPinnedOwnInputs=True)
    return result
