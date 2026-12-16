"""Replay complete Hotfix2/build.20 manager DEX with independent expectations."""
from __future__ import annotations

import json
import os
from pathlib import Path
import re
import sys
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import manager_check as old
from compatibility_check import ROOT, Runner, dependencies, require, sha

PREFIX = old.PREFIX
CANDIDATE_TARGETS = old.TARGETS + (
    PREFIX + 'PluginManagerViewModel$refreshInstalled$host$1',
    PREFIX + 'PluginManagerViewModel$installAll$2$WhenMappings',
    PREFIX + 'PluginManagerResult', PREFIX + 'PluginResultKind',
)
CALLBACK = re.compile(r'L(?:' + re.escape(PREFIX) + r'\$\$ExternalSynthetic\$[^;]+|okio/\$\$ExternalSynthetic\$[^;]+);')
REFERENCE_PRIMARY_SHA = '0108c099252d322f5fc647c92b0bad1e3d9f840dbe3d3fb4754804b730c50d8d'
JVM_ADAPTER = old.module('manager20_jvm_metadata', HERE.parent / 'screen-fixtures/jvm_adapter.py')


def adapt_metadata(source, target):
    """Represent the issued contradictory InnerClass annotation legally on the JVM."""
    owner = PREFIX + 'PluginManagerViewModel$installAll$2$WhenMappings'
    result = JVM_ADAPTER.repair_inner_metadata(source, target, owner)
    expected = {name + '.class' for name in (owner, PREFIX + 'PluginManagerViewModel$installAll$2',
                                            PREFIX + 'PluginManagerViewModel')}
    changes = result['changes']
    require(len(changes) == 3 and {row['container'] for row in changes} == expected,
            'Manager InnerClasses metadata inventory changed')
    require(all(row['innerClass'] == owner and row['oldFlags'] == 0x1419 and row['newFlags'] == 0x1409
                for row in changes), 'Manager metadata repair escaped exact access flags')
    by_container = {row['container']: row for row in changes}
    with zipfile.ZipFile(source) as before, zipfile.ZipFile(target) as after:
        require(before.namelist() == after.namelist(), 'Manager metadata repair changed class inventory')
        for name in before.namelist():
            a, b = before.read(name), after.read(name)
            require(len(a) == len(b), 'Manager metadata repair changed class length')
            offsets = [i for i, pair in enumerate(zip(a, b)) if pair[0] != pair[1]]
            allowed = [by_container[name]['offset'] + 1] if name in by_container else []
            require(offsets == allowed, 'Manager metadata repair changed bytes outside InnerClasses: ' + name)
    result.update(rawJar=str(source), repairedJar=str(target),
                  rawJarSha256=sha(source), repairedJarSha256=sha(target),
                  memberDeclarationsAndCodeBytesUnchanged=True, candidateDexChanged=False)
    return result


def scenario_names(source):
    match = re.search(r'\bNAMES\s*=\s*\{([^}]+)\};', Path(source).read_text())
    require(match is not None, 'Missing manager scenario inventory')
    names = json.loads('[' + match.group(1) + ']')
    require(names and len(names) == len(set(names)), 'Invalid manager scenario inventory')
    return names


def verify_cases(rows, side, expected_names=None):
    """Both sides must satisfy their own full expectations, even if equally wrong."""
    require(isinstance(rows, list) and rows, side + ': empty manager cases')
    if expected_names is not None:
        require([row.get('name') for row in rows] == list(expected_names), side + ': manager scenario inventory differs')
    failures, assertions, names = [], 0, set()
    for row in rows:
        name = row.get('name')
        require(isinstance(name, str) and name and name not in names, side + ': duplicate/missing case')
        names.add(name)
        actual, expected = row.get('actual'), row.get('expected')
        require(isinstance(actual, dict) and isinstance(expected, dict) and expected,
                side + ': missing independent expectations: ' + name)
        require(actual.keys() == expected.keys(), side + ': incomplete expectations: ' + name)
        for key, wanted in expected.items():
            assertions += 1
            if actual[key] != wanted:
                failures.append(dict(side=side, case=name, field=key, expected=wanted, actual=actual[key]))
    return failures, assertions


def reject_shadows(paths, forbidden):
    denied = {name + '.class' for name in forbidden}
    for path in paths:
        path = Path(path)
        names = ({p.relative_to(path).as_posix() for p in path.rglob('*.class')}
                 if path.is_dir() else old.class_names(path))
        require(not names.intersection(denied), 'Runtime dependency shadows actual DEX: ' + str(path))


def verify_origins(value, targets, common, target_jar, common_jar, kotlin, coroutines):
    require(value.get('targetOriginsVerified') is True, 'Manager runtime origin check missing')
    expected = {
        'origins': ({n.replace('/', '.') for n in targets}, target_jar),
        'commonOrigins': ({n.replace('/', '.') for n in common}, common_jar),
    }
    for key, (names, jar) in expected.items():
        rows = value.get(key, {})
        require(set(rows) == names, 'Incomplete manager ' + key)
        require(all(Path(p).resolve() == jar.resolve() for p in rows.values()), 'Wrong manager ' + key)
    libraries = {'kotlin.Unit': kotlin, 'kotlin.coroutines.jvm.internal.SuspendLambda': kotlin,
                 'kotlinx.coroutines.Dispatchers': coroutines,
                 'kotlinx.coroutines.flow.MutableStateFlow': coroutines,
                 'kotlinx.coroutines.CancellableContinuationImpl': coroutines}
    rows = value.get('libraryOrigins', {})
    require(set(rows) == set(libraries), 'Incomplete manager library origins')
    require(all(Path(rows[n]).resolve() == p.resolve() for n, p in libraries.items()), 'Wrong manager library origin')


def origin_negative_control(runner, command, side):
    """The real loader must reject a wrong target CodeSource before scenarios run."""
    negative = list(command)
    main = negative.index('ManagerHarness20' if side == 'candidate' else 'ManagerHarness')
    negative.insert(1, '-Dmanager.case=vm-init')
    main += 1
    negative[main + 1] = str(runner.work / (side + '-wrong-origin.json'))
    negative[main + 2] = negative[main + 3]
    label = side + '-manager20-wrong-origin'
    try:
        runner.run(negative, label)
    except ValueError:
        record = runner.commands[-1]
        text = Path(record['log']).read_text()
        require(record['label'] == label and record['exitCode'] != 0 and 'Wrong CodeSource:' in text,
                'Manager origin control failed for an unrelated reason')
        return dict(rejected=True, log=record['log'])
    raise ValueError('Manager loader accepted wrong target origin')


def select(runner, primary, secondary, owners, tree, label):
    """Select from both exact input files; fail on absent or duplicate definitions."""
    seen = set()
    for index, dex in enumerate((primary, secondary)):
        part = tree.parent / (tree.name + '-part-' + str(index))
        runner.disassemble(dex, owners, part, label + '-' + str(index))
        for source in part.rglob('*.smali'):
            name = source.relative_to(part).with_suffix('').as_posix()
            require(name in owners and name not in seen, 'Wrong/duplicate manager definition: ' + name)
            seen.add(name)
            dest = tree / (name + '.smali')
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(source.read_bytes())
    require(seen == set(owners), label + ': missing manager classes: ' + repr(sorted(set(owners) - seen)))


def run(settings, inputs, host_report, work, out):
    work, out = Path(work).resolve(), Path(out).resolve()
    output = out / 'manager.json'
    require(not work.exists() and not output.exists(), 'Manager work/report must be fresh')
    require(ROOT not in work.parents or ROOT / 'build' in work.parents, 'Manager intermediates belong in build/ or /tmp')
    for key in ('referencePrimary', 'referenceSecondary', 'candidatePrimary', 'candidateSecondary'):
        require(Path(inputs[key]).is_file(), 'Missing manager input: ' + key)
    require(sha(inputs['referencePrimary']) == REFERENCE_PRIMARY_SHA and
            sha(inputs['referenceSecondary']) == old.REFERENCE_SHA, 'Manager reference is not pinned Hotfix2')
    for member, key in (('classes.dex', 'candidatePrimary'), ('classes2.dex', 'candidateSecondary')):
        require(host_report.get('status') == 'PASS' and host_report.get('dex', {}).get(member, {}).get('sha256') == sha(inputs[key]),
                'Host report does not bind manager input: ' + member)
    checked = dependencies(settings)
    coroutines = settings['libraries'].get('coroutines', old.COROUTINES)
    require(coroutines.is_file() and sha(coroutines) == old.COROUTINES_SHA, 'Pinned real coroutines changed')
    require(settings['manifest']['libraries'].get('coroutines', {}).get('sha256') == old.COROUTINES_SHA,
            'Pinned coroutines manifest missing')
    checked['libraries/coroutines'] = dict(path=str(coroutines), sha256=old.COROUTINES_SHA)
    work.mkdir(parents=True)
    (work / 'logs').mkdir()
    (work / 'tmp').mkdir()
    runner = Runner(settings, work)
    report = dict(status='FAIL', referenceDexSha256=sha(inputs['referenceSecondary']),
                  candidateDexSha256=sha(inputs['candidateSecondary']),
                  referencePrimaryDexSha256=sha(inputs['referencePrimary']),
                  candidatePrimaryDexSha256=sha(inputs['candidatePrimary']),
                  referenceExpectationsMatch=False, candidateExpectationsMatch=False,
                  targetOriginsVerified=False, caseCount=0, assertionCount=0,
                  inputsAndTools=checked, candidateDexPatched=False, deviceTestsExecuted=False,
                  inputs={key: dict(path=str(path), sha256=sha(path)) for key, path in inputs.items()},
                  boundaries=[
                      'Complete selected actual Hotfix2/build.20 DEX targets and actual model/callback helpers execute; no production manager Java is compiled or substituted.',
                      'Build.20 PluginManagerResult is the actual operation-result model, with twelve-field State and the host-identity coroutine; each side has independent expectations.',
                      'Pinned Kotlin stdlib (visibility-opened test copy) and real coroutines execute StateFlow/CAS, Jobs, withContext(IO), suspension, continuation resume and cancellation.',
                      'Android/lifecycle, installer IO, market host identity/network messages, downloader transport, and Own catalog title/failure services are explicit fixtures; manager delegation is observed.',
                      'Fresh parentless loader for every scenario, exact origin maps and classpath shadow rejection; no device, Android Main/Compose, signing, networking or concurrency stress claim.',
                      'JVM-only metadata adapter clears contradictory final bit in exactly three WhenMappings InnerClasses rows (0x1419 to 0x1409); all class headers, members and Code bytes stay identical, and actual input DEX is untouched.',
                      'Late progress expectations differ deliberately: Hotfix2 updates progress after IDLE; the unchanged official build.20 callback requires DOWNLOADING and preserves the IDLE state object/progress.',
                  ])
    try:
        require((HERE / 'ManagerHarness20.java').is_file() and (HERE / 'manager_boundaries.py').is_file(),
                'Build.20 executable harness/fixtures not yet present')
        frames = work / 'frame-classes'
        frames.mkdir()
        asm = settings['dex2jarLibraries'] / 'asm-9.5.jar'
        runner.run([runner.tools['javac'], '--release', '8', '-cp', asm, '-d', frames,
                    HERE.parent / 'jvm/FrameFix.java'], 'manager20-javac-frames')
        runner.frame_cp = os.pathsep.join(map(str, (frames, asm)))
        kotlin = work / 'kotlin-public.jar'
        runner.run([runner.tools['java'], '-cp', runner.frame_cp, 'FrameFix',
                    settings['libraries']['kotlin'], kotlin, 'public'], 'manager20-kotlin-visibility')
        observations, counts, controls, failures, repairs = {}, {}, {}, [], {}
        report.update(observations=observations, targetMethodCounts=counts, originNegativeControls=controls,
                      jvmMetadataRepairs=repairs)
        for side, targets in (('reference', old.TARGETS), ('candidate', CANDIDATE_TARGETS)):
            dest = work / side
            dest.mkdir()
            tree = dest / 'smali'
            select(runner, inputs[side + 'Primary'], inputs[side + 'Secondary'], targets, tree, side + '-manager20-targets')
            counts[side] = {p.relative_to(tree).as_posix(): len(old.METHODS.findall(p.read_text())) for p in tree.rglob('*.smali')}
            actual = runner.convert(tree, dest, side + '-manager20')
            if side == 'candidate':
                legal = dest / 'metadata-legal.jar'
                repairs[side] = adapt_metadata(actual, legal)
                actual = legal
            helpers = set(old.COMMON_PRIMARY[:1] + old.COMMON_SECONDARY[:2])
            if side == 'candidate':
                helpers.add('com/github/tvbox/osc/mobile/plugins/market/MarketHostIdentity')
            for source in tree.rglob('*.smali'):
                helpers.update(x[1:-1] for x in CALLBACK.findall(source.read_text()))
            common = dest / 'common'
            common.mkdir()
            select(runner, inputs[side + 'Primary'], inputs[side + 'Secondary'], helpers, common / 'smali', side + '-manager20-helpers')
            common_jar = runner.convert(common / 'smali', common, side + '-manager20-common')
            boundaries = old.module('manager20_' + side + '_boundaries',
                HERE / 'manager_boundaries.py' if side == 'candidate' else HERE.parent / 'manager-fixtures/boundaries.py')
            source_root = dest / 'boundary-src'
            for name, text in boundaries.STUBS.items():
                path = source_root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text + '\n')
            harness = dest / 'harness-classes'
            harness.mkdir()
            cp = os.pathsep.join(map(str, (actual, common_jar, kotlin, coroutines, settings['libraries']['json'])))
            harness_source = HERE / 'ManagerHarness20.java' if side == 'candidate' else HERE.parent / 'jvm/ManagerHarness.java'
            runner.run([runner.tools['javac'], '--release', '8', '-encoding', 'UTF-8', '-cp', cp,
                        '-d', harness, *sorted(source_root.rglob('*.java')), harness_source], side + '-manager20-javac')
            model = harness / (old.COMMON_PRIMARY[0] + '.class')
            require(model.is_file(), 'Compile-only InstalledPlugin absent')
            model.unlink()
            reject_shadows([harness, kotlin, coroutines, settings['libraries']['json']], set(targets) | helpers)
            reject_shadows([common_jar], targets)
            reject_shadows([actual], helpers)
            target_output = dest / 'results.json'
            runtime = os.pathsep.join(map(str, (harness, actual, common_jar, kotlin, coroutines, settings['libraries']['json'])))
            main = 'ManagerHarness20' if side == 'candidate' else 'ManagerHarness'
            command = [runner.tools['java'], '-ea', '-Xmx256m', '-Dkotlinx.coroutines.debug=off', '-cp', runtime,
                       main, target_output, actual, common_jar, kotlin, coroutines, dest / 'files',
                       ','.join(n.replace('/', '.') for n in sorted(helpers)),
                       ','.join(n.replace('/', '.') for n in targets)]
            controls[side] = origin_negative_control(runner, command, side)
            runner.run(command, side + '-manager20-jvm')
            value = json.loads(target_output.read_text())
            verify_origins(value, targets, helpers, actual, common_jar, kotlin, coroutines)
            observations[side] = value
            bad, assertions = verify_cases(value['cases'], side, scenario_names(harness_source))
            failures.extend(bad)
            report[side + 'ExpectationsMatch'] = not bad
            report['assertionCount'] += assertions
            report['caseCount'] += len(value['cases'])
        report.update(status='FAIL' if failures else 'PASS', targetOriginsVerified=True, failures=failures)
        require(not failures, 'Manager independent expectations failed: ' + repr(failures[:5]))
    except Exception as error:
        report['error'] = type(error).__name__ + ': ' + str(error)
        raise
    finally:
        report['commands'] = runner.commands
        sources = (Path(__file__), HERE / 'ManagerHarness20.java', HERE / 'manager_boundaries.py',
                    HERE.parent / 'manager_check.py', HERE.parent / 'jvm/ManagerHarness.java',
                    HERE.parent / 'manager-fixtures/boundaries.py', HERE.parent / 'jvm/FrameFix.java',
                    HERE.parent / 'screen-fixtures/jvm_adapter.py')
        report['testSources'] = {str(p.relative_to(ROOT)): sha(p) for p in sources if p.is_file()}
        out.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    return report
