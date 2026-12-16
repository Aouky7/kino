"""Replay frozen Installer/runtime suites from their actual build.20 DEX partitions."""
from __future__ import annotations

import copy
from contextlib import redirect_stderr, redirect_stdout
import importlib.util
import json
from pathlib import Path
import re
import shutil
import traceback
import zipfile

import installer_check
import runtime_check
from compatibility_check import ROOT, METHODS, dependencies, require, sha

TARGETS = {'installer': installer_check.TARGETS, 'runtime': runtime_check.TARGETS}
CASE_COUNTS = {'installer': 65, 'runtime': 49}
MEMBERS = {'classes.dex': 'Primary', 'classes2.dex': 'Secondary'}
REFERENCE = {'Primary': installer_check.REFERENCE_SHA,
             'Secondary': '9acf693b318dce9a5f499a38c3d969b02351fa7ff1db306d297d6484bc9ddbbc'}
SIGNER = 'dc00781f56d0d448d54a156594604a5866a254cd06b0a31bcf7164c2c504579d'


def candidate_parts(inputs, host_report):
    require(host_report.get('status') == 'PASS' and host_report.get('versionCode') == 1006001 and
            host_report.get('applicationId') == 'com.koreplay.ownapp' and
            host_report.get('signerSha256') == SIGNER, 'Wrong build.20 host report')
    result = {}
    for member, split in MEMBERS.items():
        path = Path(inputs['candidate' + split]).resolve()
        require(path.is_file(), 'Missing candidate DEX: ' + member)
        digest = sha(path)
        require(host_report.get('dex', {}).get(member, {}).get('sha256') == digest,
                'Build report does not bind candidate DEX: ' + member)
        result[member] = dict(path=str(path), sha256=digest)
    require(result['classes.dex']['path'] != result['classes2.dex']['path'], 'Candidate DEX paths alias')
    return result


def source_snapshot(name, host_report):
    production = {'host/src/' + owner.split('$')[0] + '.java' for owner in TARGETS[name]}
    for relative in production:
        path = ROOT / relative
        require(path.is_file() and host_report.get('sourceSha256', {}).get(relative) == sha(path),
                'Build report production source hash differs: ' + relative)
    paths = [Path(__file__), ROOT / 'tools/test_partitioned20.py',
             ROOT / ('host/tests/' + name + '_check.py'), ROOT / 'host/tests/compatibility_check.py',
             ROOT / 'host/tests/jvm/FrameFix.java', ROOT / 'tools/build.py',
             ROOT / 'tools/build-inputs.json', ROOT / 'tools/build-inputs20.json',
             ROOT / ('host/tests/jvm/' + name.title() + 'Harness.java')]
    if name == 'installer':
        paths += sorted((ROOT / 'host/tests/jvm/org/json').glob('*.java'))
    paths += [ROOT / relative for relative in sorted(production)]
    return {path.relative_to(ROOT).as_posix(): sha(path) for path in paths}


def run_state(name, settings, inputs, host_report):
    parts = candidate_parts(inputs, host_report)
    report_path = Path(parts['classes.dex']['path']).with_name('host20-build.json')
    require(json.loads(report_path.read_text()) == host_report, 'Published host report differs')
    for split, digest in REFERENCE.items():
        require(sha(inputs['reference' + split]) == digest, 'Wrong issued reference DEX: ' + split)
    manifest = Path(settings.get('manifestPath', ROOT / 'tools/build-inputs20.json'))
    require(json.loads(manifest.read_text()) == settings['manifest'], 'Dependency manifest differs from settings')
    return dict(candidateDexParts=parts, buildReport=dict(path=str(report_path), sha256=sha(report_path)),
                sourceHashes=source_snapshot(name, host_report), inputsAndTools=dependencies(settings),
                referenceDexParts={member: dict(path=str(Path(inputs['reference' + split]).resolve()),
                                               sha256=sha(inputs['reference' + split]))
                                   for member, split in MEMBERS.items()},
                manifestSha256=sha(manifest), archive=str(settings['archive']),
                signerSha256=settings['manifest']['signerSha256'])


def copy_selection(selections, output, expected, parts):
    """Validate all locations before copying any complete, unedited target class."""
    require(not output.exists(), 'Target selection directory must be new')
    located = {}
    for member, tree in selections.items():
        for path in sorted(tree.rglob('*.smali')):
            owner = path.relative_to(tree).with_suffix('').as_posix()
            require(owner in expected, 'Unexpected selected target: ' + owner)
            require(owner not in located, 'Duplicate target across DEX pair: ' + owner)
            require(expected[owner] == member, 'Wrong target DEX placement: ' + owner)
            declarations = re.findall(r'^\.class[^\n]* (L[^;\s]+;)[ \t]*$', path.read_text(), re.M)
            require(declarations == ['L' + owner + ';'], 'Selected target declaration differs: ' + owner)
            count = len(METHODS.findall(path.read_text()))
            require(count > 0, 'Empty target class: ' + owner)
            located[owner] = (member, path, count)
    require(located.keys() == expected.keys(), 'Missing complete target classes')
    output.mkdir(parents=True)
    records = {}
    for owner, (member, source, count) in sorted(located.items()):
        target = output / (owner + '.smali')
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
        records[owner] = dict(member=member, inputDexSha256=parts[member]['sha256'],
                              sourceSmaliPath=str(source), sourceSmaliSha256=sha(source),
                              copiedSmaliPath=str(target), copiedSmaliSha256=sha(target), methodCount=count)
    verify_selection(output, records)
    return records


def verify_selection(tree, records):
    require({p.relative_to(tree).with_suffix('').as_posix() for p in tree.rglob('*.smali')} == records.keys(),
            'Complete target selection changed')
    for owner, row in records.items():
        require(sha(row['sourceSmaliPath']) == row['sourceSmaliSha256'] ==
                sha(tree / (owner + '.smali')) == row['copiedSmaliSha256'],
                'Complete target Smali changed: ' + owner)


def verify_expectations(name, before, after, fixtures=None):
    require(isinstance(before, list) and before and len(before) == len(after), 'JVM case count differs')
    expected_rows = fixtures if name == 'installer' else before
    require(expected_rows is not None and len(expected_rows) == len(before), 'Missing original expectations')
    names = [row['name'] for row in expected_rows]
    require(len(set(names)) == len(names), 'Duplicate original case name')
    assertions = 0
    for fixture, reference, candidate in zip(expected_rows, before, after):
        require(reference.get('name') == candidate.get('name') == fixture['name'], 'JVM case order differs')
        expected = fixture['expected']
        require(isinstance(expected, dict) and expected, 'Empty original expectation')
        if name == 'runtime':
            require(reference['expected'] == candidate['expected'], 'Runtime emitted expectations differ')
        for side, row in (('reference', reference), ('candidate', candidate)):
            actual = row if name == 'installer' else row['actual']
            if name == 'runtime':
                require(actual.keys() == expected.keys(), 'Incomplete runtime observation: ' + side)
            for field, value in expected.items():
                require(field in actual and actual[field] == value,
                        side + ' independent expectation failed: ' + fixture['name'] + '/' + field)
                assertions += 1
    return assertions


def verify_origins(name, work, settings, observations):
    targets = set(TARGETS[name])
    forbidden = {owner + '.class' for owner in targets}
    for side in ('reference', 'candidate'):
        value = observations[side]
        require(value.get('targetOriginsVerified') is True, 'Legacy target origin gate missing')
        jar = (work / side / 'actual.jar').resolve()
        with zipfile.ZipFile(jar) as archive:
            names = [n for n in archive.namelist() if n.endswith('.class')]
        require(len(names) == len(set(names)) and set(names) == forbidden, 'Actual target JAR class set differs')
        origins = value['origins']
        normalized = {(('com/github/tvbox/osc/mobile/plugins/' + owner) if name == 'installer'
                       else owner.replace('.', '/')): Path(path).resolve() for owner, path in origins.items()}
        require(normalized.keys() == targets and all(p == jar for p in normalized.values()),
                'Actual target CodeSource differs: ' + side)
    for path in (work / 'harness-classes', work / 'common/actual.jar', work / 'kotlin-public.jar',
                 settings['libraries']['json']):
        if path.is_dir():
            names = {p.relative_to(path).as_posix() for p in path.rglob('*.class')}
        else:
            with zipfile.ZipFile(path) as archive:
                names = set(archive.namelist())
        require(not names & forbidden, 'Dependency/harness shadows target: ' + str(path))


def load_legacy(name):
    spec = importlib.util.spec_from_file_location('partitioned20_' + name, ROOT / ('host/tests/' + name + '_check.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    require(module.TARGETS == TARGETS[name], 'Frozen target set differs')
    return module


def run(name, settings, inputs, host_report, work, out):
    require(name in TARGETS, 'Unknown partitioned suite: ' + name)
    work, out = Path(work).resolve(), Path(out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    report_path, raw_path = out / (name + '.json'), out / (name + '-partitioned-raw.json')
    config, log = out / (name + '-partitioned-paths.json'), out / (name + '.log')
    require(not any(p.exists() for p in (work, report_path, raw_path, config, log)), 'Partitioned outputs must be new')
    result = dict(status='FAIL', candidateDexPatched=False, targetMethodsSliced=False,
                  fullClassSelectionVerified=False, candidateExecution=False, calibrationOnly=False,
                  candidateExpectationsMatch=False, deviceTestsExecuted=False)
    initial, selections, fixture_cases = None, {}, []
    try:
        initial = run_state(name, settings, inputs, host_report)
        result.update(initial)
        result.update(referenceDexSha256=REFERENCE['Primary'],
                      candidateDexSha256=initial['candidateDexParts']['classes.dex']['sha256'],
                      candidatePrimaryDexSha256=initial['candidateDexParts']['classes.dex']['sha256'],
                      candidateSecondaryDexSha256=initial['candidateDexParts']['classes2.dex']['sha256'])
        placement = {owner: host_report.get('placement', {}).get('L' + owner + ';') for owner in TARGETS[name]}
        require(all(member in MEMBERS for member in placement.values()), 'Missing reported target placement')
        module = load_legacy(name)
        base_runner = module.Runner

        class PartitionRunner(base_runner):
            def disassemble(self, dex, owners, output, label):
                if label not in ('candidate-select', 'reference-select'):
                    return super().disassemble(dex, owners, output, label)
                side = label.split('-')[0]
                require(tuple(owners) == TARGETS[name] and side not in selections, 'Unexpected target selection call')
                require(Path(dex).resolve() == Path(inputs[side + 'Primary']).resolve(), 'Legacy target input differs')
                selected = {}
                parts = initial[side + 'DexParts']
                members = MEMBERS if side == 'candidate' else {'classes.dex': 'Primary'}
                for member, split in members.items():
                    path = inputs[side + split]
                    require(sha(path) == parts[member]['sha256'], 'DEX changed before target selection')
                    destination = output.parent / ('selected-' + member)
                    super().disassemble(path, owners, destination, label + '-' + member.replace('.', '-'))
                    selected[member] = destination
                expected = placement if side == 'candidate' else {owner: 'classes.dex' for owner in owners}
                selections[side] = copy_selection(selected, output, expected, parts)

            def convert(self, tree, destination, label):
                if label in ('reference', 'candidate'):
                    require(label in selections, 'Unverified target conversion')
                    verify_selection(tree, selections[label])
                return super().convert(tree, destination, label)

        module.Runner = PartitionRunner
        if name == 'installer':
            original_fixtures = module.fixtures

            def capture_fixtures(settings, directory):
                cases, signing = original_fixtures(settings, directory)
                require(not fixture_cases, 'Installer fixtures generated more than once')
                fixture_cases.extend(copy.deepcopy(cases))
                return cases, signing

            module.fixtures = capture_fixtures
        original_manifest = json.loads((ROOT / 'tools/build-inputs.json').read_text())
        paths = {group: {key: str(path) for key, path in settings[group].items() if key in original_manifest[group]}
                 for group in ('inputs', 'tools', 'libraries')}
        paths.update(archive=str(settings['archive']), dex2jarLibraries=str(settings['dex2jarLibraries']))
        config.write_text(json.dumps(paths, indent=2) + '\n')
        config_sha = sha(config)
        with log.open('x') as stream:
            exit_code = 1
            try:
                with redirect_stdout(stream), redirect_stderr(stream):
                    exit_code = module.main(['--reference-dex', str(inputs['referencePrimary']),
                        '--candidate-dex', str(inputs['candidatePrimary']), '--work', str(work),
                        '--report', str(raw_path), '--config', str(config)])
            except Exception:
                traceback.print_exc(file=stream)
                raise
            finally:
                stream.write('\n[exit code: ' + str(exit_code) + ']\n')
        raw = json.loads(raw_path.read_text())
        result.update(raw)
        require(exit_code == 0 and raw.get('status') == 'PASS', 'Frozen legacy suite did not pass')
        require(raw.get('inputsAndTools') == initial['inputsAndTools'], 'Legacy consumed different dependencies')
        require(raw.get('referenceDexSha256') == REFERENCE['Primary'] and
                raw.get('candidateDexSha256') == result['candidatePrimaryDexSha256'], 'Raw DEX binding differs')
        require(raw.get('caseCount') == CASE_COUNTS[name] and raw.get('assertionCount', 0) > 0,
                'Frozen complete case scope differs')
        require(raw.get('referenceExpectationsMatch') is True and raw.get('differentialMatch') is True,
                'Frozen independent expectations/differential failed')
        require(set(selections) == {'reference', 'candidate'}, 'Incomplete actual target selection')
        observations = {side: json.loads((work / (side + '-results.json')).read_text())
                        for side in ('reference', 'candidate')}
        assertions = verify_expectations(name, observations['reference']['cases'], observations['candidate']['cases'], fixture_cases)
        verify_origins(name, work, settings, observations)
        for side in ('reference', 'candidate'):
            verify_selection(work / side / 'smali', selections[side])
            require(sum(c['label'] == side + '-jvm' and c['exitCode'] == 0 for c in raw['commands']) == 1,
                    'Missing complete actual JVM execution: ' + side)
        require(sha(config) == config_sha, 'Legacy dependency path configuration changed')
        result.update(status='PASS', candidateExpectationsMatch=True, candidateExecution=True,
                      fullClassSelectionVerified=True, candidateTargetPartitions={o: r['member'] for o, r in selections['candidate'].items()},
                      targetSmaliSources=selections, independentExpectationAssertionCount=assertions,
                      assertionCount=raw['assertionCount'] + assertions, rawLegacyStatus=raw['status'])
        result['boundaries'] = [
            'Complete reference targets execute issued primary DEX; complete candidate targets are copied unchanged from both verified actual DEX partitions into a test-only JAR.',
            *raw['boundaries'][1:],
            'candidateDexSha256 retains the primary argument convention; candidateDexParts binds both unmodified input files. selected.dex/actual.jar are derived test artifacts, never candidate identities.',
            'Original Installer fixtures and complete runtime harness expectations are checked independently on both sides; partition selection does not relax case expectations.'
        ]
    except Exception as error:
        result.update(status='FAIL', error=type(error).__name__ + ': ' + str(error), candidateExpectationsMatch=False)
    finally:
        if selections:
            result['targetSmaliSources'] = selections
        if initial is not None:
            try:
                require(run_state(name, settings, inputs, host_report) == initial,
                        'Partitioned input/source/build report/dependency state changed during replay')
                result.update(inputsUnchanged=True, testSourcesUnchanged=True, buildReportUnchanged=True,
                              dependenciesUnchanged=True)
            except Exception as error:
                result.update(status='FAIL', error=type(error).__name__ + ': ' + str(error),
                              candidateExpectationsMatch=False)
        if raw_path.is_file():
            result['rawLegacyReport'] = dict(path=str(raw_path), sha256=sha(raw_path))
        report_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    return result
