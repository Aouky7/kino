"""Replay the legacy screen reference and complete redesigned build.20 screen classes."""
from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import zipfile

from compatibility_check import ROOT, Runner, require, sha
import regress_host20 as gate

HERE = ROOT / 'host/tests'
P = 'com/github/tvbox/osc/mobile/plugins/manager/'
CONTENT = P + 'PluginManagerScreenContentKt'
TARGETS = (P + 'PluginManagerScreenKt', CONTENT, CONTENT + '$WhenMappings',
           CONTENT + '$InstalledFilterRow$1$1$1$1$1',
           CONTENT + '$InstalledFilterRow_aoAMqTM$lambda$1$0$$inlined$items$default$1',
           CONTENT + '$InstalledFilterRow_aoAMqTM$lambda$1$0$$inlined$items$default$3',
           CONTENT + '$InstalledFilterRow_aoAMqTM$lambda$1$0$$inlined$items$default$4',
           CONTENT + '$PluginManagerScreen$4$1',
           CONTENT + '$PluginManagerScreen$inspect$1$1$1')
CATALOG = 'com/koreplay/plugins/open/OpenPluginCatalog'


def validate_cases(cases):
    require(isinstance(cases, list) and cases, 'Screen observations are empty')
    seen, failures, assertions = set(), [], 0
    for row in cases:
        require(row['name'] not in seen, 'Duplicate screen observation')
        seen.add(row['name'])
        require(isinstance(row['expected'], dict) and row['expected'] and
                row['expected'].keys() == row['actual'].keys(), 'Incomplete screen expectation')
        for key, expected in row['expected'].items():
            assertions += 1
            if row['actual'][key] != expected:
                failures.append(dict(case=row['name'], field=key, actual=row['actual'][key], expected=expected))
    require(not failures, 'Build.20 screen independent expectations failed: ' + repr(failures[:5]))
    return assertions


def require_origins(rows, actual):
    require({row['class'] for row in rows} == set(TARGETS) and len(rows) == len(TARGETS),
            'Screen origin inventory differs')
    require(all(Path(row['origin']).resolve() == actual.resolve() for row in rows), 'Screen origin differs')


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def run(settings, inputs, host_report, work, out):
    require(not work.exists(), 'Screen work directory must be new')
    require(host_report.get('status') == 'PASS', 'Complete host report did not pass')
    for member, key in (('classes.dex', 'candidatePrimary'), ('classes2.dex', 'candidateSecondary')):
        require(host_report.get('dex', {}).get(member, {}).get('sha256') == sha(inputs[key]),
                'Screen host report does not bind actual input: ' + member)
    work.mkdir(parents=True)
    config = work / 'legacy-paths.json'
    gate.save(config, gate.legacy_paths(settings))
    reference_path = out / 'screen-reference.json'
    command = [sys.executable, '-B', HERE / 'screen_check.py',
               '--reference-dex', inputs['referenceSecondary'], '--candidate-dex', inputs['referenceSecondary'],
               '--reference-primary-dex', inputs['referencePrimary'],
               '--candidate-primary-dex', inputs['referencePrimary'], '--config', config,
               '--work', work / 'legacy-reference', '--report', reference_path]
    with (out / 'screen-reference.log').open('x') as stream:
        process = subprocess.run(list(map(str, command)), cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT)
        stream.write('\n[exit code: ' + str(process.returncode) + ']\n')
    reference = json.loads(reference_path.read_text()) if reference_path.is_file() else {}
    gate.suite_gate('screen-reference', reference, sha(inputs['referenceSecondary']))
    require(process.returncode == 0, 'Legacy screen reference calibration failed')
    checked = gate.legacy.regression_dependencies(settings)
    gate.legacy.verify_suite_dependencies(reference, checked)
    for name in ('logs', 'tmp', 'frame-classes', 'shape-generator', 'shape-classes', 'boundary-src',
                 'boundary-classes', 'harness-classes', 'selected'):
        (work / name).mkdir()
    runner = Runner(settings, work)
    adapter = module('screen20_jvm_adapter', HERE / 'screen-fixtures/jvm_adapter.py')
    hierarchy = adapter.dex_hierarchy((inputs['candidatePrimary'], inputs['candidateSecondary']))
    require({owner for owner in hierarchy if owner.startswith(CONTENT)} == set(TARGETS) - {TARGETS[0]},
            'Build.20 complete screen target inventory changed')
    report = dict(status='FAIL', candidateDexSha256=sha(inputs['candidateSecondary']),
                  referenceDexSha256=sha(inputs['referenceSecondary']), inputsAndTools=checked,
                  candidatePrimaryDexSha256=sha(inputs['candidatePrimary']),
                  referencePrimaryDexSha256=sha(inputs['referencePrimary']),
                  candidateDexPatched=False, deviceTestsExecuted=False, boundaries=[
                      'Legacy screen expectations calibrate against the actual pinned Hotfix2 pair.',
                      'All nine redesigned build.20 screen classes are selected completely from the actual candidate pair.',
                      'Candidate formats, state accessors, direct-link busy/blank/error branches, clears and group delegation execute.',
                      'The catalog group methods are an explicit fixture; actual catalog semantics are covered by the catalog suite.',
                      'Other Compose and Android types retain hierarchy only. Rendering, lifecycle and unexecuted coroutine bodies remain outside this headless coverage.',
                      'Only documented DEX-to-JVM access/InnerClasses repairs apply to test copies; input DEX bytes remain unchanged.'
                  ])
    try:
        asm = settings['dex2jarLibraries'] / 'asm-9.5.jar'
        runner.run([runner.tools['javac'], '--release', '8', '-cp', asm, '-d', work / 'frame-classes',
                    HERE / 'jvm/FrameFix.java'], 'screen20-frames-javac')
        runner.frame_cp = os.pathsep.join(map(str, (work / 'frame-classes', asm)))
        tree = work / 'selected/smali'
        for split in ('Primary', 'Secondary'):
            actual_names = set(adapter.dex_hierarchy((inputs['candidate' + split],)))
            names = sorted(set(TARGETS) & actual_names)
            if names:
                runner.disassemble(inputs['candidate' + split], names, tree, 'screen20-' + split.lower() + '-select')
        require({p.relative_to(tree).with_suffix('').as_posix() for p in tree.rglob('*.smali')} == set(TARGETS),
                'Incomplete actual screen classes')
        actual = runner.convert(tree, work / 'selected', 'screen20-candidate')
        fixed = work / 'candidate-metadata.jar'
        report['jvmMetadataRepairs'] = adapter.repair_inner_metadata(actual, fixed, CONTENT + '$WhenMappings')
        shapes = adapter.write_shapes((tree,), hierarchy, set(TARGETS) | {CATALOG}, work / 'shapes.tsv')
        report['typeShapeBoundaries'] = shapes
        runner.run([runner.tools['javac'], '--release', '8', '-cp', asm, '-d', work / 'shape-generator',
                    HERE / 'screen-fixtures/ShapeBoundaries.java'], 'screen20-shape-generator-javac')
        runner.run([runner.tools['java'], '-cp', os.pathsep.join(map(str, (work / 'shape-generator', asm))),
                    'ShapeBoundaries', work / 'shapes.tsv', work / 'shape-classes'], 'screen20-type-shapes')
        source = work / 'boundary-src' / (CATALOG + '.java')
        source.parent.mkdir(parents=True)
        source.write_text('''package com.koreplay.plugins.open;
import java.util.*;
public final class OpenPluginCatalog {
 public static List<String> groupTitles(){return Arrays.asList("界面","运行环境","播放引擎","扩展功能","其他插件");}
 public static String group(String id){return "boundary:"+id;}
 public static String orderKey(String id){return "boundary-order:"+id;}
}
''')
        runner.run([runner.tools['javac'], '--release', '8', '-encoding', 'UTF-8', '-d', work / 'boundary-classes',
                    source], 'screen20-boundaries-javac')
        runner.run([runner.tools['javac'], '--release', '8', '-encoding', 'UTF-8', '-cp',
                    settings['libraries']['json'], '-d', work / 'harness-classes',
                    Path(__file__).with_name('ScreenHarness20.java')], 'screen20-harness-javac')
        kotlin = work / 'kotlin-public.jar'
        runner.run([runner.tools['java'], '-cp', runner.frame_cp, 'FrameFix', settings['libraries']['kotlin'],
                    kotlin, 'public'], 'screen20-kotlin-access')
        for path in (work / 'shape-classes', work / 'boundary-classes', work / 'harness-classes',
                     settings['tools']['android'], kotlin, settings['libraries']['coroutines'],
                     settings['libraries']['json']):
            if path.is_dir():
                names = {p.relative_to(path).as_posix() for p in path.rglob('*.class')}
            else:
                with zipfile.ZipFile(path) as z:
                    names = set(z.namelist())
            require(not names & {name + '.class' for name in TARGETS}, 'Screen target shadow: ' + str(path))
        class_list = work / 'target-classes.txt'
        class_list.write_text('\n'.join(TARGETS) + '\n')
        observations_path = work / 'candidate-results.json'
        runner.run([runner.tools['java'], '-ea', '-Xmx256m', '-cp',
                    os.pathsep.join(map(str, (work / 'harness-classes', settings['libraries']['json']))),
                    'ScreenHarness20', fixed, work / 'shape-classes', work / 'boundary-classes',
                    settings['tools']['android'], kotlin, settings['libraries']['coroutines'],
                    settings['libraries']['json'], observations_path, class_list], 'screen20-candidate-jvm')
        observations = json.loads(observations_path.read_text())
        require(observations.get('targetOriginsVerified') is True, 'Screen target origin gate absent')
        require_origins(observations['origins'], fixed)
        assertions = validate_cases(observations['cases'])
        report.update(status='PASS', referenceExpectationsMatch=True, candidateExpectationsMatch=True,
                      targetOriginsVerified=True, caseCount=reference['caseCount'] + len(observations['cases']),
                      assertionCount=reference['assertionCount'] + assertions, candidate=observations,
                      referenceReportSha256=sha(reference_path), fullClassSelectionVerified=True,
                      targetMethodsSliced=False, targetClassCount=len(TARGETS))
    except Exception as error:
        report['error'] = type(error).__name__ + ': ' + str(error)
        raise
    finally:
        report['commands'] = runner.commands
        sources = (Path(__file__), Path(__file__).with_name('ScreenHarness20.java'),
                   HERE / 'screen_check.py', HERE / 'jvm/ScreenHarness.java', HERE / 'jvm/FrameFix.java',
                   HERE / 'screen-fixtures/jvm_adapter.py', HERE / 'screen-fixtures/ShapeBoundaries.java')
        report['testSources'] = {p.relative_to(ROOT).as_posix(): sha(p) for p in sources}
        (out / 'screen.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    return report
