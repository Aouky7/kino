#!/usr/bin/env python3
"""Replay complete five Screen targets from both actual DEX files, without rendering."""
from __future__ import annotations
import argparse
import importlib.util
import json
import os
from pathlib import Path
import re
import sys
import zipfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from compatibility_check import ROOT, HOST_SHA, REFERENCE_SHA, METHODS, Runner, dependencies, require, sha

PREFIX = 'com/github/tvbox/osc/mobile/plugins/manager/'
SCREEN = PREFIX + 'PluginManagerScreenKt'
SECONDARY = (SCREEN, SCREEN + '$PluginManagerScreen$1$1',
             SCREEN + '$PluginManagerScreen$2$1$1$1$1$1$1', SCREEN + '$WhenMappings')
PRIMARY = (PREFIX + 'ComposableSingletons$PluginManagerScreenKt',)
TARGETS = SECONDARY + PRIMARY
ENUMS = tuple(PREFIX + n for n in ('PluginOperation', 'PluginStatus'))
PRIMARY_SHA = '0108c099252d322f5fc647c92b0bad1e3d9f840dbe3d3fb4754804b730c50d8d'
COUNTS = {SECONDARY[0]: (2, 132), SECONDARY[1]: (2, 5), SECONDARY[2]: (7, 5),
          SECONDARY[3]: (2, 1), PRIMARY[0]: (15, 30)}


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def declaration(path, owner):
    text = path.read_text()
    fields = re.findall(r'^\.field (.+)$', text, re.M)
    methods = [block.splitlines()[0][8:] for block in METHODS.findall(text)]
    require((len(fields), len(methods)) == COUNTS[owner], 'Incomplete target: ' + owner)
    return dict(classDeclaration=re.search(r'^\.class (.+)$', text, re.M)[1], fields=fields,
                methods=methods, fieldCount=len(fields), methodCount=len(methods), smaliSha256=sha(path))


def compare(before, after):
    require(before and len(before) == len(after), 'JVM case count differs')
    failures, count = [], 0
    for a, b in zip(before, after):
        require(a['name'] == b['name'] and a['expected'] == b['expected'], 'JVM definitions differ')
        for key, expected in a['expected'].items():
            count += 1
            if a['actual'].get(key) != expected:
                failures.append(dict(kind='reference-expectation', case=a['name'], field=key,
                                     expected=expected, actual=a['actual'].get(key)))
        count += 1
        if a != b:
            failures.append(dict(kind='differential', case=a['name'], reference=a, candidate=b))
    return failures, count


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('reference-dex', 'candidate-dex', 'reference-primary-dex', 'candidate-primary-dex', 'work', 'report'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--config', type=Path)
    args = parser.parse_args(argv)
    settings = module('screen_build_settings', ROOT / 'tools/build.py').load_settings(args.config)
    reference, candidate, ref_primary, can_primary, work, report_path = (
        getattr(args, name).resolve() for name in ('reference_dex', 'candidate_dex', 'reference_primary_dex',
                                                  'candidate_primary_dex', 'work', 'report'))
    inputs = dict(reference=reference, candidate=candidate, referencePrimary=ref_primary, candidatePrimary=can_primary)
    require(all(p.is_file() for p in inputs.values()), 'All four DEX inputs must exist')
    require(sha(reference) == REFERENCE_SHA and sha(ref_primary) == PRIMARY_SHA, 'Reference must be issued Hotfix2 DEX pair')
    require(not work.exists() and not report_path.exists(), 'Work and report must be new')
    require(report_path not in inputs.values(), 'Report overlaps an input')
    require(ROOT not in work.parents or ROOT / 'build' in work.parents, 'In-tree intermediates belong in build/')
    checked = dependencies(settings)
    for group, name in (('tools', 'android'), ('libraries', 'coroutines')):
        path = settings[group][name]
        require(sha(path) == settings['manifest'][group][name]['sha256'], 'Pinned dependency mismatch: ' + name)
        checked[group + '/' + name] = dict(path=str(path), sha256=sha(path))
    adapter = module('screen_jvm_adapter', HERE / 'screen-fixtures/jvm_adapter.py')
    boundary = module('screen_boundaries', HERE / 'screen-fixtures/boundaries.py')
    work.mkdir(parents=True)
    for name in ('logs', 'tmp', 'frame-classes', 'shape-generator', 'shape-classes', 'harness-classes', 'boundary-classes', 'boundary-src'):
        (work / name).mkdir()
    runner = Runner(settings, work)
    report = dict(status='FAIL', referenceApkSha256=HOST_SHA,
                  referenceDexSha256=sha(reference), candidateDexSha256=sha(candidate),
                  referencePrimaryDexSha256=sha(ref_primary), candidatePrimaryDexSha256=sha(can_primary),
                  inputs={name: dict(path=str(p), sha256=sha(p)) for name, p in inputs.items()},
                  inputsAndTools=checked, deviceTestsExecuted=False,
                  boundaries=[
                      'Complete five target classes are converted from each actual DEX pair; no production Java is compiled and no target method is sliced.',
                      'Only the contradictory abstract+final WhenMappings InnerClasses flags are changed after FrameFix; exact offsets and byte preservation are recorded.',
                      'Non-target type shapes preserve the issued DEX class/interface inheritance; only declared State/Composer/keyboard interface calls have executable proxy boundaries.',
                      'ManagerState, InstalledPlugin and Spec are explicit controlled data boundaries; PluginOperation and PluginStatus execute each actual side DEX.',
                      'Kotlin and coroutines are pinned real libraries; an isolated stdlib copy exposes only StringsKt__StringsKt class access for R8 direct calls, preserving every method body and all other library bytes. Android API jar supplies types only. Composer false/throw cases are headless skip paths.',
                      'Primary singleton and both coroutines are loaded/reflected completely with actual origins, but their initializers/bodies are not behavior-covered.',
                      'No Material rendering, Snapshot recomposition, Android/ART, real clipboard, UI lifecycle, network, plugin authentication or installation is exercised.'])
    try:
        asm = settings['dex2jarLibraries'] / 'asm-9.5.jar'
        runner.run([runner.tools['javac'], '--release', '8', '-cp', asm, '-d', work / 'frame-classes', HERE / 'jvm/FrameFix.java'], 'javac-frames')
        runner.frame_cp = os.pathsep.join(map(str, (work / 'frame-classes', asm)))
        actual, declarations, repairs, trees = {}, {}, {}, {}
        for label, secondary, primary in (('reference', reference, ref_primary), ('candidate', candidate, can_primary)):
            actual[label], declarations[label], repairs[label], trees[label] = {}, {}, {}, []
            for split, dex, owners in (('secondary', secondary, SECONDARY + ENUMS), ('primary', primary, PRIMARY)):
                dest = work / (label + '-' + split)
                dest.mkdir()
                tree = dest / 'smali'
                runner.disassemble(dex, owners, tree, label + '-' + split + '-select')
                found = {p.relative_to(tree).with_suffix('').as_posix() for p in tree.rglob('*.smali')}
                require(found == set(owners), label + '/' + split + ' class set mismatch')
                for owner in owners:
                    if owner in TARGETS:
                        declarations[label][owner] = declaration(tree / (owner + '.smali'), owner)
                converted = runner.convert(tree, dest, label + '-' + split)
                fixed = dest / 'metadata-fixed.jar'
                repairs[label][split] = adapter.repair_inner_metadata(converted, fixed, SCREEN + '$WhenMappings')
                actual[label][split] = fixed
                trees[label].append(tree)
        for owner in TARGETS:
            a, b = declarations['reference'][owner], declarations['candidate'][owner]
            require(all(a[k] == b[k] for k in ('classDeclaration', 'fields', 'methods')), 'Target declaration drift: ' + owner)
        hierarchy = adapter.dex_hierarchy((reference, ref_primary))
        excluded = set(TARGETS + ENUMS) | boundary.OWNERS
        shapes = adapter.write_shapes(trees['reference'], hierarchy, excluded, work / 'shapes.tsv')
        report.update(targetDeclarations=declarations, targetMethodCounts={label: 173 for label in actual},
                      targetFieldCounts={label: 28 for label in actual}, jvmMetadataRepairs=repairs,
                      typeShapeBoundaries=shapes,
                      fullClassSelectionVerified=True, targetMethodsSliced=False,
                      targetCanonicalMatch=all(declarations['reference'][o]['smaliSha256'] == declarations['candidate'][o]['smaliSha256'] for o in TARGETS))
        runner.run([runner.tools['javac'], '--release', '8', '-cp', asm, '-d', work / 'shape-generator',
                    HERE / 'screen-fixtures/ShapeBoundaries.java'], 'javac-shape-generator')
        runner.run([runner.tools['java'], '-cp', os.pathsep.join(map(str, (work / 'shape-generator', asm))),
                    'ShapeBoundaries', work / 'shapes.tsv', work / 'shape-classes'], 'generate-type-shapes')
        for name, text in boundary.SOURCES.items():
            path = work / 'boundary-src' / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text + '\n')
        runner.run([runner.tools['javac'], '--release', '8', '-encoding', 'UTF-8', '-d', work / 'boundary-classes',
                    *sorted((work / 'boundary-src').rglob('*.java'))], 'javac-executable-boundaries')
        runner.run([runner.tools['javac'], '--release', '8', '-encoding', 'UTF-8', '-cp', settings['libraries']['json'],
                    '-d', work / 'harness-classes', HERE / 'jvm/ScreenHarness.java'], 'javac-harness')
        forbidden = {owner + '.class' for owner in TARGETS + ENUMS}
        libraries = [work / 'shape-classes', work / 'boundary-classes', work / 'harness-classes',
                     settings['tools']['android'], settings['libraries']['kotlin'], settings['libraries']['coroutines'], settings['libraries']['json']]
        for path in libraries:
            if path.is_dir():
                entries = {p.relative_to(path).as_posix() for p in path.rglob('*.class')}
            else:
                with zipfile.ZipFile(path) as archive:
                    entries = set(archive.namelist())
            require(not entries & forbidden, 'Target/enum shadow in ' + str(path))
        kotlin = work / 'kotlin-stdlib-accessible.jar'
        report['externalKotlinAccessRepair'] = adapter.expose_kotlin_strings(settings['libraries']['kotlin'], kotlin)
        report['externalKotlinAccessRepair'].update(inputSha256=sha(settings['libraries']['kotlin']), outputSha256=sha(kotlin))
        observations, origins, executed = {}, {}, {}
        for label in ('reference', 'candidate'):
            output = work / (label + '-results.json')
            runner.run([runner.tools['java'], '-ea', '-Xmx256m', '-cp',
                        os.pathsep.join(map(str, (work / 'harness-classes', settings['libraries']['json']))),
                        'ScreenHarness', actual[label]['secondary'], actual[label]['primary'],
                        work / 'shape-classes', work / 'boundary-classes', settings['tools']['android'],
                        kotlin, settings['libraries']['coroutines'], settings['libraries']['json'], output], label + '-jvm')
            data = json.loads(output.read_text())
            require(data['targetOriginsVerified'] is True and len(data['origins']) == 5, label + ' target origins')
            observations[label], origins[label], executed[label] = data['cases'], data['origins'], data['executedEntrypoints']
        failures, count = compare(observations['reference'], observations['candidate'])
        report.update(status='FAIL' if failures else 'PASS', caseCount=len(observations['reference']), assertionCount=count,
                      failures=failures, differentialMatch=observations['reference'] == observations['candidate'],
                      referenceExpectationsMatch=not any(r['kind'] == 'reference-expectation' for r in failures),
                      targetOriginsVerified=True, targetClassOrigins=origins, origins=origins,
                      executedEntrypoints=executed, cases=[dict(row, candidate=observations['candidate'][i])
                                                         for i, row in enumerate(observations['reference'])])
        require(not failures, 'Screen regression: ' + str(len(failures)) + ' failed comparisons')
    except Exception as error:
        report['error'] = str(error)
        raise
    finally:
        sources = (Path(__file__), HERE / 'jvm/ScreenHarness.java', HERE / 'compatibility_check.py', HERE / 'jvm/FrameFix.java',
                   ROOT / 'tools/build.py', ROOT / 'tools/build-inputs.json', *sorted((HERE / 'screen-fixtures').glob('*')))
        report['testSources'] = {str(p.relative_to(ROOT)): sha(p) for p in sources if p.is_file()}
        report['commands'] = runner.commands
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({k: report[k] for k in ('status', 'caseCount', 'assertionCount', 'differentialMatch',
                                           'referenceExpectationsMatch', 'targetOriginsVerified')}))
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (ValueError, OSError, RuntimeError) as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(1)
