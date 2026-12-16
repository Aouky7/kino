"""Execute the unchanged model contract; check getter callers in the new screen."""
from __future__ import annotations

import json
import os
from pathlib import Path
import re
import zipfile

import models_check as legacy
from compatibility_check import ROOT, Runner, dependencies, require, sha
import build20_config as cfg

HERE = ROOT / 'host/tests'
SCREEN_OWNERS = (legacy.PREFIX + 'PluginManagerScreenKt',
                 legacy.PREFIX + 'PluginManagerScreenContentKt')


def getter_calls(texts, expected=None):
    if expected is None:
        expected = {'L' + legacy.PREFIX + name + ';->' + method + '()' + result
                    for name, methods in legacy.GETTERS.items() for method, result in methods}
    expected = set(expected)
    found = set()
    for text in texts:
        for block in legacy.METHODS.findall(text):
            for instruction in legacy.instructions(block):
                match = re.search(r'invoke-virtual(?:/range)? .*?, (L' +
                                  re.escape(legacy.PREFIX) + r'Plugin(?:Group|Spec);->get\w+\(\)\S+)',
                                  instruction)
                if match:
                    found.add(match[1])
    require(found == expected, 'Build.20 screen model getter ABI differs: ' + repr(sorted(found ^ expected)))
    return sorted(found)


def run(settings, inputs, host_report, work, out):
    reference, candidate = inputs['referenceSecondary'], inputs['candidateSecondary']
    require(sha(reference) == legacy.REFERENCE_SHA, 'Model reference DEX differs')
    require(host_report['dex']['classes2.dex']['sha256'] == sha(candidate), 'Model candidate digest differs')
    require(not work.exists(), 'Model work directory must be new')
    work.mkdir(parents=True)
    for name in ('logs', 'tmp', 'frame-classes', 'common', 'harness-src', 'harness-classes'):
        (work / name).mkdir()
    runner = Runner(settings, work)
    report = dict(status='FAIL', referenceDexSha256=sha(reference), candidateDexSha256=sha(candidate),
                  inputsAndTools=dependencies(settings), deviceTestsExecuted=False,
                  candidateDexPatched=False, boundaries=[
                      'Two complete Group/Spec target classes execute from each actual secondary DEX.',
                      'The pinned Hotfix2 Catalog constructs the actual models; platform, state and presentation are fixtures.',
                      'New manager screen/content getter calls are checked statically against the actual model ABI.',
                      'The model comparison does not require the redesigned screen to equal the legacy screen.',
                      'Fresh parentless classloaders verify target, Catalog and fixture origins; no Android/ART or rendering.'
                  ])
    try:
        asm = settings['dex2jarLibraries'] / 'asm-9.5.jar'
        runner.run([runner.tools['javac'], '--release', '8', '-cp', asm, '-d', work / 'frame-classes',
                    HERE / 'jvm/FrameFix.java'], 'models20-frames-javac')
        runner.frame_cp = os.pathsep.join(map(str, (work / 'frame-classes', asm)))
        catalogs = {}
        for label, dex in (('reference', reference), ('candidate', candidate)):
            common_dir = work / 'common' / label
            common_dir.mkdir()
            common_tree = common_dir / 'smali'
            runner.disassemble(dex, legacy.COMMON, common_tree, 'models20-' + label + '-catalog')
            require({p.relative_to(common_tree).with_suffix('').as_posix() for p in common_tree.rglob('*.smali')}
                    == set(legacy.COMMON), 'Model Catalog class set differs: ' + label)
            catalogs[label] = runner.convert(common_tree, common_dir, 'models20-' + label + '-catalog')
        actual, declarations = {}, {}
        for label, dex in (('reference', reference), ('candidate', candidate)):
            dest = work / label
            dest.mkdir()
            tree = dest / 'smali'
            runner.disassemble(dex, legacy.TARGETS, tree, 'models20-' + label + '-select')
            require({p.relative_to(tree).with_suffix('').as_posix() for p in tree.rglob('*.smali')}
                    == set(legacy.TARGETS), 'Model target class set differs: ' + label)
            declarations[label] = {owner: legacy.inspect_model(tree / (owner + '.smali'))
                                   for owner in legacy.TARGETS}
            actual[label] = runner.convert(tree, dest, 'models20-' + label)
        callers = work / 'screen-callers'
        runner.disassemble(candidate, SCREEN_OWNERS, callers, 'models20-screen-callers')
        require({p.relative_to(callers).with_suffix('').as_posix() for p in callers.rglob('*.smali')}
                == set(SCREEN_OWNERS), 'Build.20 screen caller inventory differs')
        upstream = settings['inputs']['host_upstream']
        require(sha(upstream) == cfg.BUILD20['host']['sha256'], 'Official screen caller APK differs')
        official_callers = work / 'official-screen-callers'
        with zipfile.ZipFile(upstream) as archive:
            for member in ('classes.dex', 'classes2.dex'):
                selected = work / ('official-' + member)
                selected.write_bytes(archive.read(member))
                runner.disassemble(selected, SCREEN_OWNERS, official_callers,
                                   'models20-official-callers-' + member.replace('.', '-'))
        require({p.relative_to(official_callers).with_suffix('').as_posix()
                 for p in official_callers.rglob('*.smali')} == set(SCREEN_OWNERS),
                'Official screen caller inventory differs')
        # Build.20 uses ManagedPluginItem in the redesigned screen, retaining these public model types.
        report['officialScreenGetterInvocations'] = getter_calls(
            (p.read_text() for p in official_callers.rglob('*.smali')), expected=())
        report['screenGetterInvocations'] = getter_calls(
            (p.read_text() for p in callers.rglob('*.smali')), expected=())
        report['legacyModelGetterUseRetiredByUpstream'] = True
        excluded = {owner + '.java' for owner in legacy.TARGETS}
        stubs = {name: text for name, text in legacy.STUBS.items() if name not in excluded}
        stubs['androidx/compose/ui/graphics/vector/ImageVector.java'] = '''package androidx.compose.ui.graphics.vector;
import java.util.*;
public final class ImageVector {
 public static final List<ImageVector> created = new ArrayList<ImageVector>();
 public final String label;
 public ImageVector(String label) { this.label=label; created.add(this); }
}'''
        for name, text in stubs.items():
            path = work / 'harness-src' / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text + '\n')
        classes = work / 'harness-classes'
        runner.run([runner.tools['javac'], '--release', '8', '-encoding', 'UTF-8', '-cp',
                    settings['libraries']['json'], '-d', classes, HERE / 'jvm/ModelsHarness.java',
                    *sorted((work / 'harness-src').rglob('*.java')),
                    *sorted((HERE / 'jvm/org/json').glob('*.java'))], 'models20-harness-javac')
        forbidden = {owner + '.class' for owner in legacy.TARGETS + legacy.COMMON}
        for path in (classes, *catalogs.values(), settings['libraries']['json'], settings['libraries']['kotlin']):
            if path.is_dir():
                entries = {p.relative_to(path).as_posix() for p in path.rglob('*.class')}
            else:
                with zipfile.ZipFile(path) as archive:
                    entries = set(archive.namelist())
            allowed = {owner + '.class' for owner in legacy.COMMON} if path in catalogs.values() else set()
            require(not (entries & forbidden) - allowed, 'Model target/common shadow: ' + str(path))
        observations, origins = {}, {}
        for label in ('reference', 'candidate'):
            result = work / (label + '-results.json')
            common = catalogs[label]
            runner.run([runner.tools['java'], '-ea', '-Xmx256m', '-cp',
                        os.pathsep.join(map(str, (classes, settings['libraries']['json']))),
                        'ModelsHarness', actual[label], common, classes, settings['libraries']['json'],
                        settings['libraries']['kotlin'], work / (label + '-cases'), result],
                       'models20-' + label + '-jvm')
            observed = json.loads(result.read_text())
            require(observed.get('targetOriginsVerified') is True, 'Model target origin gate missing')
            observations[label], origins[label] = observed['cases'], observed['origins']
        failures, assertions = legacy.compare(observations['reference'], observations['candidate'])
        runner.run([runner.tools['javac'], '--release', '8', '-encoding', 'UTF-8', '-cp',
                    settings['libraries']['json'], '-d', classes,
                    Path(__file__).with_name('CatalogHooks20.java')], 'models20-catalog-hooks-javac')
        hooks_path = work / 'candidate-catalog-hooks.json'
        runner.run([runner.tools['java'], '-ea', '-Xmx256m', '-cp',
                    os.pathsep.join(map(str, (classes, settings['libraries']['json']))), 'CatalogHooks20',
                    actual['candidate'], catalogs['candidate'], classes, settings['libraries']['json'],
                    settings['libraries']['kotlin'], work / 'catalog-hook-files', hooks_path],
                   'models20-catalog-hooks-jvm')
        hooks = json.loads(hooks_path.read_text())
        from build20.screen import validate_cases
        hook_assertions = validate_cases(hooks['cases'])
        require(hooks.get('targetOriginsVerified') is True, 'Actual Catalog origin check absent')
        report.update(status='FAIL' if failures else 'PASS', caseCount=len(observations['reference']),
                      assertionCount=assertions + hook_assertions, failures=failures,
                      referenceExpectationsMatch=not any(r['kind'] == 'reference-expectation' for r in failures),
                      candidateExpectationsMatch=not failures, differentialMatch=not failures,
                      targetOriginsVerified=True, targetDeclarations=declarations, origins=origins,
                      observations=observations, targetMethodsSliced=False, fullClassSelectionVerified=True,
                      actualCandidateCatalogHooks=hooks)
        report['caseCount'] += len(hooks['cases'])
        require(not failures, 'Build.20 model expectations failed: ' + repr(failures[:4]))
    except Exception as error:
        report.update(error=type(error).__name__ + ': ' + str(error))
        raise
    finally:
        report['commands'] = runner.commands
        sources = (Path(__file__), Path(__file__).with_name('CatalogHooks20.java'),
                   HERE / 'build20/screen.py', HERE / 'models_check.py', HERE / 'jvm/ModelsHarness.java',
                   HERE / 'jvm/FrameFix.java', HERE / 'compatibility_check.py', HERE / 'plugin_system_check.py',
                   *sorted((HERE / 'jvm/org/json').glob('*.java')))
        report['testSources'] = {p.relative_to(ROOT).as_posix(): sha(p) for p in sources}
        (out / 'models.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    return report
