#!/usr/bin/env python3
"""Bind build.20 host regressions to the unmodified candidate DEX pair."""
from __future__ import annotations

import argparse
import hashlib
import importlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
TESTS = ROOT / 'host/tests'
OUT = ROOT / 'out/upstream-build20-20261215/host20/regression'
sys.path[:0] = [str(TESTS), str(ROOT / 'tools')]
import build
import regress_host13 as legacy
from compatibility_check import require, sha

SUITES = legacy.SUITES
UNCHANGED = ('plugin_system',)
PARTITIONED = ('installer', 'runtime')
VERSION = 1006001
SIGNER = 'dc00781f56d0d448d54a156594604a5866a254cd06b0a31bcf7164c2c504579d'


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def source_hashes():
    paths = [p for p in TESTS.rglob('*') if p.is_file() and '__pycache__' not in p.parts]
    paths += [ROOT / ('tools/' + n) for n in ('regress_host20.py', 'test_regress_host20.py',
                                             'regress_host13.py', 'build.py', 'build20_config.py',
                                             'build-inputs.json')]
    return {p.relative_to(ROOT).as_posix(): sha(p) for p in paths if p.is_file()}


def candidate_pins(candidate, primary, secondary, report):
    require(report.get('status') == 'PASS' and report.get('versionCode') == VERSION and
            report.get('applicationId') == 'com.koreplay.ownapp' and
            report.get('signerSha256') == SIGNER, 'Wrong build.20 host report')
    result = {k: legacy.PINS[k] for k in ('referencePrimary', 'referenceSecondary')}
    for member, key, data in (('classes.dex', 'candidatePrimary', primary),
                              ('classes2.dex', 'candidateSecondary', secondary)):
        digest = hashlib.sha256(data).hexdigest()
        require(report.get('dex', {}).get(member, {}).get('sha256') == digest,
                'Build report does not bind candidate bytes: ' + member)
        path = candidate / member
        require(path.is_file() and sha(path) == digest, 'Candidate file differs: ' + member)
        result[key] = digest
    return result


def dependency_snapshot(settings):
    result = legacy.dependency_snapshot(settings)
    row = settings['manifest']['inputs']['host_upstream']
    result['inputs']['host_upstream'] = dict({k: v for k, v in row.items() if k != 'targets'},
                                            path=str(settings['inputs']['host_upstream']))
    return result


def regression_dependencies(settings):
    checked = legacy.regression_dependencies(settings)
    path = settings['inputs']['host_upstream']
    require(path.is_file() and sha(path) == settings['manifest']['inputs']['host_upstream']['sha256'],
            'Pinned official build.20 APK changed')
    checked['inputs/host_upstream'] = dict(path=str(path), sha256=sha(path))
    return checked


def suite_gate(name, result, expected_sha, *, candidate_parts=None, placement=None):
    require(result.get('status') == 'PASS', name + ': suite did not pass')
    require(result.get('candidateDexSha256') == expected_sha, name + ': wrong candidate DEX')
    require(result.get('referenceExpectationsMatch') is True and
            result.get('candidateExpectationsMatch', result.get('differentialMatch')) is True,
            name + ': independent expectations failed')
    require(result.get('targetOriginsVerified') is True, name + ': target origin gate missing')
    require(result.get('caseCount', 0) > 0 and result.get('assertionCount', 0) > 0,
            name + ': empty result')
    if name in PARTITIONED:
        from build20.partitioned import TARGETS
        require(candidate_parts is not None and set(candidate_parts) == {'classes.dex', 'classes2.dex'},
                name + ': expected candidate pair is missing')
        parts = result.get('candidateDexParts', {})
        require(set(parts) == set(candidate_parts), name + ': candidate pair evidence is incomplete')
        for member, digest in candidate_parts.items():
            row = parts[member]
            path = Path(row.get('path', ''))
            require(row.get('sha256') == digest and path.is_file() and sha(path) == digest,
                    name + ': candidate pair bytes differ: ' + member)
        require(result.get('candidatePrimaryDexSha256') == candidate_parts['classes.dex'] and
                result.get('candidateSecondaryDexSha256') == candidate_parts['classes2.dex'],
                name + ': candidate pair identity differs')
        require(placement is not None and result.get('candidateTargetPartitions') ==
                {owner: placement.get('L' + owner + ';') for owner in TARGETS[name]} and
                all(placement.get('L' + owner + ';') in candidate_parts for owner in TARGETS[name]),
                name + ': target partition evidence differs')
        require(result.get('fullClassSelectionVerified') is True and
                result.get('targetMethodsSliced') is False and result.get('candidateDexPatched') is False and
                result.get('candidateExecution') is True and result.get('calibrationOnly') is False and
                result.get('candidateExpectationsMatch') is True,
                name + ': complete candidate class execution is not established')


def legacy_paths(settings):
    original = json.loads((ROOT / 'tools/build-inputs.json').read_text())
    return {g: {n: str(p) for n, p in settings[g].items() if n in original[g]}
            for g in ('inputs', 'tools', 'libraries')} | {
                n: str(settings[n]) for n in ('archive', 'dex2jarLibraries')}


def run_legacy(settings, name, reference, candidate, work, out, *, allow_failure=False):
    """Run an unchanged frozen suite with the caller's resolved dependency paths."""
    config = work.parent / 'legacy-paths.json'
    if not config.exists():
        save(config, legacy_paths(settings))
    path = out / (name + ('-legacy' if allow_failure else '') + '.json')
    command = [sys.executable, '-B', TESTS / (name + '_check.py'), '--reference-dex', reference,
               '--candidate-dex', candidate, '--work', work, '--report', path, '--config', config]
    with (out / (name + '.log')).open('x') as stream:
        proc = subprocess.run(list(map(str, command)), cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT)
        stream.write('\n[exit code: ' + str(proc.returncode) + ']\n')
    raw = json.loads(path.read_text()) if path.is_file() else {}
    require(allow_failure or proc.returncode == 0, name + ': frozen runner failed; see ' + str(path))
    raw['runnerExitCode'] = proc.returncode
    return raw


def archive_work(work, out, name):
    if not work.exists():
        return None
    resolved = work.resolve()
    require(resolved.parent.parent == Path('/tmp') and
            resolved.parent.name.startswith('rev-kore-host20-regression-') and resolved.name == name,
            'Suite archive cleanup escaped owned work')
    target = out / (name + '-work.tar.gz')
    require(not target.exists(), 'Suite archive already exists')
    with tarfile.open(target, 'w:gz') as archive:
        archive.add(resolved, arcname=name)
    record = dict(path=str(target), sha256=sha(target), bytes=target.stat().st_size)
    shutil.rmtree(resolved)
    return record


def archive_remaining_work(work, out):
    resolved = work.resolve()
    require(resolved.parent == Path('/tmp') and resolved.name.startswith('rev-kore-host20-regression-'),
            'Final cleanup escaped owned regression root')
    target = out / 'run-inputs-and-interrupted-work.tar.gz'
    require(not target.exists(), 'Final work archive already exists')
    with tarfile.open(target, 'w:gz') as archive:
        archive.add(resolved, arcname='run-inputs-and-interrupted-work')
    record = dict(path=str(target), sha256=sha(target), bytes=target.stat().st_size)
    shutil.rmtree(resolved)
    return record


def verify_run_state(inputs, pins, settings, consumed, checked, snapshot, build_path, build_sha):
    legacy.verify_inputs(inputs, pins)
    require(sha(build_path) == build_sha, 'Host build report changed during run')
    require(source_hashes() == snapshot, 'Regression source changed during run')
    require(dependency_snapshot(settings) == consumed, 'Consumed dependency configuration changed')
    current = dict(settings, manifest=json.loads(settings['manifestPath'].read_text()))
    require(dependency_snapshot(current) == consumed,
            'Pinned consumed dependency configuration changed during run')
    require(regression_dependencies(settings) == checked, 'Consumed dependency bytes changed')


def run_host_regressions(ctx, primary: bytes, secondary: bytes, host_report: dict,
                         candidate_dir: Path) -> tuple[dict, dict]:
    candidate = Path(candidate_dir).resolve()
    settings = {n: getattr(ctx, n) for n in ('root', 'inputs', 'tools', 'libraries', 'archive',
                                            'dex2jarLibraries', 'manifest')}
    settings['manifestPath'] = ROOT / 'tools/build-inputs20.json'
    pins = candidate_pins(candidate, primary, secondary, host_report)
    checked = regression_dependencies(settings)
    snapshot = source_hashes()
    consumed = dependency_snapshot(settings)
    OUT.mkdir(parents=True, exist_ok=True)
    out = Path(tempfile.mkdtemp(prefix='run-', dir=OUT))
    work = Path(tempfile.mkdtemp(prefix='rev-kore-host20-regression-'))
    inputs = {'candidatePrimary': candidate / 'classes.dex',
              'candidateSecondary': candidate / 'classes2.dex'}
    with zipfile.ZipFile(settings['inputs']['host']) as archive:
        for member, key in (('classes.dex', 'referencePrimary'), ('classes2.dex', 'referenceSecondary')):
            inputs[key] = work / ('reference-' + member)
            inputs[key].write_bytes(archive.read(member))
    legacy.verify_inputs(inputs, pins)
    report_path = candidate / 'host20-build.json'
    require(json.loads(report_path.read_text()) == host_report, 'Published host report differs')
    report = dict(status='RUNNING', inputs={n: dict(path=str(p), sha256=sha(p)) for n, p in inputs.items()},
                  sourceHashes=snapshot, tools=checked, dependencySnapshot=consumed,
                  buildReport=dict(path=str(report_path), sha256=sha(report_path)), suites={},
                  candidateDexPatched=False, deviceTestsExecuted=False, outputDirectory=str(out),
                  workDirectory=str(work))
    save(out / 'summary.json', report)
    try:
        for name in SUITES:
            split = 'Primary' if name in legacy.PRIMARY else 'Secondary'
            try:
                if name in UNCHANGED:
                    result = run_legacy(settings, name, inputs['reference' + split],
                                        inputs['candidate' + split], work / name, out)
                elif name in PARTITIONED:
                    adapter = importlib.import_module('build20.partitioned')
                    result = adapter.run(name, settings, inputs, host_report, work / name, out)
                else:
                    adapter = importlib.import_module('build20.adapters')
                    result = adapter.run_suite(name, settings, inputs, host_report, work / name, out)
                legacy.verify_suite_dependencies(result, checked)
                require(result.get('referenceDexSha256') == pins['reference' + split],
                        name + ': wrong reference DEX')
                suite_gate(name, result, pins['candidate' + split],
                           candidate_parts={member: pins[key] for member, key in
                                            (('classes.dex', 'candidatePrimary'),
                                             ('classes2.dex', 'candidateSecondary'))},
                           placement=host_report.get('placement'))
                report['suites'][name] = result
            except Exception as error:
                report['suites'][name] = dict(status='FAIL', error=type(error).__name__ + ': ' + str(error))
            finally:
                report['suites'][name]['archive'] = archive_work(work / name, out, name)
                save(out / 'summary.json', report)
            verify_run_state(inputs, pins, settings, consumed, checked, snapshot, report_path,
                             report['buildReport']['sha256'])
            print(json.dumps(dict(suite=name, status=report['suites'][name]['status'])), flush=True)
        report.update(inputsUnchanged=True, frozenSourcesUnchanged=True)
    except Exception as error:
        report['error'] = dict(type=type(error).__name__, message=str(error))
    finally:
        for name in SUITES:
            report['suites'].setdefault(name, dict(status='FAIL', error='Required suite was not executed'))
        try:
            report['remainingWorkArchive'] = archive_remaining_work(work, out)
            report['workCleaned'] = True
        except Exception as error:
            report['error'] = dict(type=type(error).__name__, message='Work preservation/cleanup: ' + str(error))
        try:
            legacy.verify_inputs({key: inputs[key] for key in ('candidatePrimary', 'candidateSecondary')}, pins)
            require(sha(report_path) == report['buildReport']['sha256'], 'Host build report changed at completion')
            require(source_hashes() == snapshot, 'Regression source changed at completion')
            require(regression_dependencies(settings) == checked, 'Dependency bytes changed at completion')
            current = dict(settings, manifest=json.loads(settings['manifestPath'].read_text()))
            require(dependency_snapshot(current) == consumed, 'Consumed configuration changed at completion')
        except Exception as error:
            report['error'] = dict(type=type(error).__name__, message=str(error))
        passed = sum(row['status'] == 'PASS' for row in report['suites'].values())
        report.update(status='PASS' if passed == len(SUITES) and 'error' not in report else 'FAIL',
                      passedSuiteCount=passed, failedSuiteCount=len(SUITES) - passed,
                      observationsBoundToExactDex=passed == len(SUITES) and 'error' not in report,
                      candidatePrimarySha256=pins['candidatePrimary'],
                      candidateSecondarySha256=pins['candidateSecondary'],
                      caseCount=sum(r.get('caseCount', 0) for r in report['suites'].values()),
                      assertionCount=sum(r.get('assertionCount', 0) for r in report['suites'].values()))
        save(out / 'summary.json', report)
    summary = {k: report[k] for k in ('status', 'passedSuiteCount', 'failedSuiteCount', 'caseCount',
                                    'assertionCount', 'candidatePrimarySha256', 'candidateSecondarySha256',
                                    'observationsBoundToExactDex')}
    summary.update(report=str(out / 'summary.json'), reportSha256=sha(out / 'summary.json'))
    return report, summary


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate-dir', type=Path, required=True)
    parser.add_argument('--config', type=Path)
    args = parser.parse_args(argv)
    settings = build.load_settings(args.config, manifest=ROOT / 'tools/build-inputs20.json')
    from types import SimpleNamespace
    candidate = args.candidate_dir.resolve()
    report, summary = run_host_regressions(SimpleNamespace(**settings),
        (candidate / 'classes.dex').read_bytes(), (candidate / 'classes2.dex').read_bytes(),
        json.loads((candidate / 'host20-build.json').read_text()), candidate)
    print(json.dumps(summary, indent=2))
    return 0 if report['status'] == 'PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())
