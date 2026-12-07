#!/usr/bin/env python3
"""Replay complete issued/candidate Group and Spec DEX; never compile production Java.

Catalog construction executes issued Catalog bytecode with explicit presentation/
platform boundaries. Screen getter uses and constructor order are static DEX checks,
not Compose rendering or evidence of identical complete instruction sequences.
"""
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
from plugin_system_check import STUBS

PREFIX = 'com/github/tvbox/osc/mobile/plugins/manager/'
TARGETS = tuple(PREFIX + n for n in ('PluginGroup', 'PluginSpec'))
CATALOG = 'com/koreplay/plugins/open/OpenPluginCatalog'
COMMON = tuple(CATALOG + suffix for suffix in ('', '$1', '$Cached', '$Entry'))
PRESERVED = tuple(PREFIX + n for n in ('PluginManagerScreenKt', 'PluginManagerScreenKt$WhenMappings',
                                     'PluginOperation', 'PluginStatus'))
STRING = 'Ljava/lang/String;'
ICON = 'Landroidx/compose/ui/graphics/vector/ImageVector;'
FIELDS = {'PluginGroup': [('title', STRING), ('hint', STRING), ('plugins', 'Ljava/util/List;')],
          'PluginSpec': [('id', STRING), ('description', STRING), ('icon', ICON)]}
GETTERS = {'PluginGroup': [('getTitle', STRING), ('getHint', STRING), ('getPlugins', 'Ljava/util/List;')],
           'PluginSpec': [('getId', STRING), ('getDescription', STRING), ('getIcon', ICON)]}


def instructions(block):
    return [line.split(' #', 1)[0].strip() for line in block.splitlines()[1:]
            if line.strip() and not line.lstrip().startswith(('.', '#', ':'))]


def inspect_model(path):
    text = path.read_text()
    name = path.stem
    owner = PREFIX + name
    require(re.search(r'^\.class public final L' + re.escape(owner) + r';$', text, re.M), name + ' class flags')
    require('.super Ljava/lang/Object;' in text, name + ' superclass')
    fields = re.findall(r'^\.field (.+)$', text, re.M)
    require(sorted(fields) == sorted('private final ' + f + ':' + t for f, t in FIELDS[name]), name + ' fields')
    blocks = METHODS.findall(text)
    signature = '<init>(' + ''.join(t for _, t in FIELDS[name]) + ')V'
    expected = ['public constructor ' + signature] + ['public final ' + f + '()' + t for f, t in GETTERS[name]]
    require(sorted(b.splitlines()[0][8:] for b in blocks) == sorted(expected), name + ' methods')
    ctor = next(b for b in blocks if b.splitlines()[0].endswith(signature))
    ins = instructions(ctor)
    registers = re.search(r'\.(registers|locals) (\d+)', ctor)
    require(registers is not None, name + ' registers')
    base = int(registers[2]) - (4 if registers[1] == 'registers' else 0)
    aliases = {'p' + str(i): i for i in range(4)}
    aliases.update({'v' + str(base + i): i for i in range(4)})
    checks, stores, super_positions, check_positions, store_positions = [], [], [], [], []
    for index, line in enumerate(ins):
        move = re.fullmatch(r'move-object(?:/from16|/16)? (\w+), (\w+)', line)
        check = re.fullmatch(r'invoke-virtual(?:/range)? \{(\w+)(?: \.\. \w+)?\}, Ljava/lang/Object;->getClass\(\)Ljava/lang/Class;', line)
        store = re.fullmatch(r'iput-object (\w+), (\w+), L' + re.escape(owner) + r';->(\w+):(.+)', line)
        if move:
            require(move[2] in aliases, name + ' unknown move source')
            aliases[move[1]] = aliases[move[2]]
        elif check:
            checks.append(aliases.get(check[1])); check_positions.append(index)
        elif store:
            require(aliases.get(store[2]) == 0, name + ' store receiver')
            stores.append([aliases.get(store[1]), store[3], store[4]]); store_positions.append(index)
        elif re.fullmatch(r'invoke-direct(?:/range)? \{\w+(?: \.\. \w+)?\}, Ljava/lang/Object;-><init>\(\)V', line):
            super_positions.append(index)
        else:
            require(line in ('return-void', 'nop'), name + ' unexpected constructor instruction: ' + line)
    require(checks == [1, 2, 3], name + ' getClass parameter order')
    require(stores == [[i, f, t] for i, (f, t) in enumerate(FIELDS[name], 1)], name + ' original-reference stores')
    require(len(super_positions) == 1 and max(check_positions) < min(store_positions), name + ' constructor ordering')
    return dict(fields=fields, methods=[b.splitlines()[0][8:] for b in blocks],
                constructorGetClassParameters=checks, constructorStores=stores,
                objectInitInstructionIndex=super_positions[0], getClassInstructionIndexes=check_positions,
                objectInitBeforeNullChecks=super_positions[0] < min(check_positions),
                constructorInstructions=ins, smaliSha256=sha(path))


def screen_abi(path):
    rows = []
    for block in METHODS.findall(path.read_text()):
        caller = block.splitlines()[0][8:]
        for line in instructions(block):
            match = re.search(r'invoke-virtual(?:/range)? .*?, (L' + re.escape(PREFIX) + r'Plugin(?:Group|Spec);->get\w+\(\)\S+)', line)
            if match:
                rows.append(dict(caller=caller, target=match[1]))
    expected = {'L' + PREFIX + name + ';->' + method + '()' + result
                for name, methods in GETTERS.items() for method, result in methods}
    require({r['target'] for r in rows} == expected, 'Screen does not cover the six exact getter descriptors')
    return rows


def compare(before, after):
    require(isinstance(before, list) and before and len(before) == len(after), 'JVM case count differs')
    failures, count = [], 0
    for a, b in zip(before, after):
        require(a['name'] == b['name'] and a['expected'] == b['expected'], 'JVM case definitions differ')
        for key, value in a['expected'].items():
            count += 1
            if a['actual'].get(key) != value:
                failures.append(dict(case=a['name'], kind='reference-expectation', field=key,
                                     expected=value, actual=a['actual'].get(key)))
        count += 1
        if a != b:
            failures.append(dict(case=a['name'], kind='differential', reference=a, candidate=b))
    return failures, count


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('reference-dex', 'candidate-dex', 'work', 'report'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--config', type=Path)
    args = parser.parse_args(argv)
    spec = importlib.util.spec_from_file_location('models_build_settings', ROOT / 'tools/build.py')
    build = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(build)
    settings = build.load_settings(args.config)
    reference, candidate, work, report_path = (getattr(args, name).resolve() for name in
                                               ('reference_dex', 'candidate_dex', 'work', 'report'))
    require(reference.is_file() and candidate.is_file(), 'Both input DEX files must exist')
    require(sha(reference) == REFERENCE_SHA, 'Reference DEX is not issued Hotfix2 classes2.dex')
    require(not work.exists() and not report_path.exists(), 'Work and report must be new')
    require(report_path not in (reference, candidate), 'Report overlaps input')
    require(ROOT not in work.parents or ROOT / 'build' in work.parents, 'In-tree intermediates belong in build/')
    checked = dependencies(settings)
    work.mkdir(parents=True)
    for directory in ('logs', 'tmp', 'frame-classes', 'common', 'harness-src', 'harness-classes'):
        (work / directory).mkdir()
    runner = Runner(settings, work)
    report = dict(status='FAIL', referenceDexSha256=sha(reference), candidateDexSha256=sha(candidate),
                  referenceApkSha256=HOST_SHA, inputsAndTools=checked, deviceTestsExecuted=False,
                  boundaries=[
                      'Two complete model targets execute each side actual DEX; no production Java compiled.',
                      'Constructors are statically checked for parameter 1/2/3 getClass and three original-reference stores.',
                      'Object.<init> location is recorded, not required identical; multi-null execution alone does not prove check order.',
                      'Issued complete Catalog bytecode constructs real side-specific models; InstalledPlugin, State, platform and ImageVector are controlled boundaries.',
                      'Original Screen getter call descriptors and unchanged canonical Smali of Screen/enums/WhenMappings are static checks, not Compose execution.',
                      'No Android/ART, rendering, real plugin authentication, network, signing or installation is exercised.'])
    try:
        asm = settings['dex2jarLibraries'] / 'asm-9.5.jar'
        runner.run([runner.tools['javac'], '--release', '8', '-cp', asm, '-d', work / 'frame-classes',
                    HERE / 'jvm/FrameFix.java'], 'javac-frames')
        runner.frame_cp = os.pathsep.join(map(str, (work / 'frame-classes', asm)))
        common_tree = work / 'common/smali'
        runner.disassemble(reference, COMMON, common_tree, 'issued-catalog-select')
        require({p.relative_to(common_tree).with_suffix('').as_posix() for p in common_tree.rglob('*.smali')} == set(COMMON), 'Catalog class set')
        common = runner.convert(common_tree, work / 'common', 'issued-catalog')
        report['issuedCatalogDexSha256'] = REFERENCE_SHA
        actual, declarations, statics, origins = {}, {}, {}, {}
        for label, dex in (('reference', reference), ('candidate', candidate)):
            dest = work / label
            dest.mkdir()
            tree = dest / 'smali'
            runner.disassemble(dex, TARGETS + PRESERVED, tree, label + '-select')
            found = {p.relative_to(tree).with_suffix('').as_posix() for p in tree.rglob('*.smali')}
            require(found == set(TARGETS + PRESERVED), label + ' missing target/static class')
            declarations[label] = {owner: inspect_model(tree / (owner + '.smali')) for owner in TARGETS}
            statics[label] = dict(screenGetterInvocations=screen_abi(tree / (PRESERVED[0] + '.smali')),
                                  preservedSha256={owner: sha(tree / (owner + '.smali')) for owner in PRESERVED})
            static_tree = dest / 'static-smali'
            for owner in PRESERVED:
                path = static_tree / (owner + '.smali')
                path.parent.mkdir(parents=True, exist_ok=True)
                (tree / (owner + '.smali')).rename(path)
            actual[label] = runner.convert(tree, dest, label)
        require(statics['reference'] == statics['candidate'], 'Preserved Screen/enum/WhenMappings bytecode changed')
        report.update(targetDeclarations=declarations, staticChecks=statics, targetMethodCounts={'reference': 8, 'candidate': 8},
                      targetFieldCounts={'reference': 6, 'candidate': 6}, constructorOrderVerified=True,
                      screenGetterAbiVerified=True, preservedEnumsAndScreenVerified=True)
        # Reuse presentation/platform boundaries, explicitly excluding both actual model targets.
        excluded = {owner + '.java' for owner in TARGETS}
        boundary_sources = {path: text for path, text in STUBS.items() if path not in excluded}
        boundary_sources['androidx/compose/ui/graphics/vector/ImageVector.java'] = '''package androidx.compose.ui.graphics.vector;
import java.util.*;
public final class ImageVector {
 public static final List<ImageVector> created = new ArrayList<ImageVector>();
 public final String label;
 public ImageVector(String label) { this.label=label; created.add(this); }
}'''
        for name, text in boundary_sources.items():
            path = work / 'harness-src' / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text + '\n')
        classes = work / 'harness-classes'
        runner.run([runner.tools['javac'], '--release', '8', '-encoding', 'UTF-8', '-cp', settings['libraries']['json'],
                    '-d', classes, HERE / 'jvm/ModelsHarness.java',
                    *sorted((work / 'harness-src').rglob('*.java')), *sorted((HERE / 'jvm/org/json').glob('*.java'))], 'javac-harness')
        forbidden = {owner + '.class' for owner in TARGETS + COMMON}
        libraries = [common, settings['libraries']['json'], settings['libraries']['kotlin']]
        for path in [classes, *libraries]:
            if path.is_dir():
                entries = {p.relative_to(path).as_posix() for p in path.rglob('*.class')}
            else:
                with zipfile.ZipFile(path) as archive:
                    entries = set(archive.namelist())
            permitted = {owner + '.class' for owner in COMMON} if path == common else set()
            require(not (entries & forbidden) - permitted, 'Target/common class shadow in ' + str(path))
        observations = {}
        for label in ('reference', 'candidate'):
            output = work / (label + '-results.json')
            runner.run([runner.tools['java'], '-ea', '-Xmx256m', '-cp',
                        os.pathsep.join(map(str, (classes, settings['libraries']['json']))),
                        'ModelsHarness', actual[label], common, classes, settings['libraries']['json'],
                        settings['libraries']['kotlin'], work / (label + '-cases'), output], label + '-jvm')
            data = json.loads(output.read_text())
            observations[label] = data['cases']
            origins[label] = data['origins']
            require(data['targetOriginsVerified'] is True, label + ' target origin gate')
        failures, count = compare(observations['reference'], observations['candidate'])
        report.update(status='FAIL' if failures else 'PASS', caseCount=len(observations['reference']), assertionCount=count,
                      targetOriginsVerified=True, origins=origins, failures=failures,
                      differentialMatch=observations['reference'] == observations['candidate'],
                      referenceExpectationsMatch=not any(r['kind'] == 'reference-expectation' for r in failures),
                      cases=[dict(row, candidate=observations['candidate'][i]) for i, row in enumerate(observations['reference'])],
                      testSources={str(p.relative_to(ROOT)): sha(p) for p in
                                   (Path(__file__), HERE / 'jvm/ModelsHarness.java', HERE / 'compatibility_check.py',
                                    HERE / 'plugin_system_check.py', HERE / 'jvm/FrameFix.java',
                                    HERE / 'models-fixtures/mutate_getter.py', ROOT / 'tools/build.py',
                                    ROOT / 'tools/build-inputs.json', *sorted((HERE / 'jvm/org/json').glob('*.java')))})
        require(not failures, 'Models regression: ' + str(len(failures)) + ' failed comparisons')
    except Exception as error:
        report['error'] = str(error)
        raise
    finally:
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
