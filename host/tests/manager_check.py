#!/usr/bin/env python3
"""Run all fifteen actual manager DEX classes with pinned real Kotlin/coroutines."""
from __future__ import annotations
import argparse
import importlib.util
import json
import os
from pathlib import Path
import sys
import zipfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from compatibility_check import ROOT, HOST_SHA, METHODS, Runner, dependencies, require, sha

REFERENCE_SHA = '9acf693b318dce9a5f499a38c3d969b02351fa7ff1db306d297d6484bc9ddbbc'
PREFIX = 'com/github/tvbox/osc/mobile/plugins/manager/'
SUFFIXES = ('download$1', 'install$1', 'installAll$2', 'installAll$2$installed$1',
            'installPackage$1', 'installPackage$installed$1', 'perform$2', 'refresh$1',
            'refreshInstalled$1', 'refreshInstalled$installed$1', 'remove$1', 'remove$1$removed$1')
TARGETS = tuple(PREFIX + x for x in ('PluginManagerState', 'PluginManagerViewModel', 'PluginManagerViewModelKt')) + tuple(
    PREFIX + 'PluginManagerViewModel$' + x for x in SUFFIXES)
COMMON_PRIMARY = ('com/github/tvbox/osc/mobile/plugins/PluginPackageInstaller$InstalledPlugin',
    PREFIX + '$$ExternalSynthetic$kp$d63479d191aaa0bce7afd4885be9136d',
    PREFIX + '$$ExternalSynthetic$kp$5fe12945d17a9525e3afdb75227552d1')
COMMON_SECONDARY = (PREFIX + 'PluginDownloadProgress', PREFIX + 'PluginOperation',
    'okio/$$ExternalSynthetic$kp$b9fadf21bdf53103713d4f881ce784bf')
COMMON = COMMON_PRIMARY + COMMON_SECONDARY
COROUTINES = Path('/root/.gradle/caches/modules-2/files-2.1/org.jetbrains.kotlinx/kotlinx-coroutines-core-jvm/1.10.2/4a9f78ef49483748e2c129f3d124b8fa249dafbf/kotlinx-coroutines-core-jvm-1.10.2.jar')
COROUTINES_SHA = '5ca175b38df331fd64155b35cd8cae1251fa9ee369709b36d42e0a288ccce3fd'


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


def class_names(path):
    with zipfile.ZipFile(path) as z:
        return {n for n in z.namelist() if n.endswith('.class')}


def compare(before, after):
    require(before and len(before) == len(after), 'JVM case count differs')
    failures, assertions = [], 0
    for reference, candidate in zip(before, after):
        require(reference['name'] == candidate['name'], 'JVM case order differs')
        require(reference['actual'].keys() == reference['expected'].keys(), 'Incomplete expectation')
        for field, wanted in reference['expected'].items():
            assertions += 1
            if reference['actual'][field] != wanted:
                failures.append(dict(case=reference['name'], kind='reference-expectation', field=field,
                                     expected=wanted, actual=reference['actual'][field]))
        assertions += 1
        if reference != candidate:
            failures.append(dict(case=reference['name'], kind='differential', reference=reference, candidate=candidate))
    return failures, assertions


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    for n in ('reference-dex', 'candidate-dex', 'work', 'report'):
        p.add_argument('--' + n, type=Path, required=True)
    p.add_argument('--config', type=Path)
    args = p.parse_args(argv)
    settings = module('manager_settings', ROOT / 'tools/build.py').load_settings(args.config)
    reference, candidate, work, output = (getattr(args, n).resolve() for n in
                                        ('reference_dex', 'candidate_dex', 'work', 'report'))
    require(reference.is_file() and candidate.is_file(), 'Both input DEX files must exist')
    require(sha(reference) == REFERENCE_SHA, 'Reference must be fixed Hotfix2 classes2.dex')
    require(not work.exists() and not output.exists(), 'Work directory and report must be new')
    require(output not in (reference, candidate), 'Report overlaps input')
    require(ROOT not in work.parents or ROOT / 'build' in work.parents, 'In-tree intermediates belong in build/')
    checked = dependencies(settings)
    coroutines = settings['libraries'].get('coroutines', COROUTINES)
    require(coroutines.is_file() and sha(coroutines) == COROUTINES_SHA, 'Pinned real coroutines library changed')
    lock = settings['manifest']['libraries'].get('coroutines')
    require(lock is not None and lock['sha256'] == COROUTINES_SHA, 'Add pinned libraries/coroutines to build inputs')
    checked['libraries/coroutines'] = dict(path=str(coroutines), sha256=COROUTINES_SHA)
    sources_used = [Path(__file__), HERE / 'jvm/ManagerHarness.java', HERE / 'jvm/FrameFix.java',
                    HERE / 'compatibility_check.py', HERE / 'manager-fixtures/boundaries.py',
                    HERE / 'manager-fixtures/mutate_default_loading.py']
    work.mkdir(parents=True)
    (work / 'logs').mkdir()
    (work / 'tmp').mkdir()
    runner = Runner(settings, work)
    report = dict(status='FAIL', referenceDexSha256=sha(reference), candidateDexSha256=sha(candidate),
        referenceApkSha256=HOST_SHA, inputsAndTools=checked, deviceTestsExecuted=False,
        testSources={str(x.relative_to(ROOT)): sha(x) for x in sources_used},
        boundaries=[
            'All fifteen complete targets are selected from each actual classes2.dex, assembled and converted; production Java is never compiled by this runner.',
            'Six fixed common classes come from the issued primary/secondary DEX: InstalledPlugin, operation/progress models, two original R8 callbacks and original illegal-label throw helper.',
            'Fresh parentless URLClassLoader per scenario; every target, common class, Kotlin and coroutine origin is checked. Target/common shadowing is rejected in every runtime classpath member.',
            'Pinned external Kotlin stdlib 2.2.10 (visibility-opened test copy) and coroutines-core-jvm 1.10.2 execute real StateFlow/CAS, launch/Job, withContext(IO), suspension, continuation resume and cancellation. These are not the APK-extracted libraries.',
            'Android Application/Context/cache and Uri equality/fromFile, lifecycle ViewModel/scope are explicit fixtures. The scope uses a deterministic queue dispatcher, not Android Main or Compose runtime.',
            'Installer list/install/uninstall execute controlled IO requests; installed data uses the full issued model. Downloader suspends using real CancellableContinuationImpl and emits the original callback. HTTP, package verification, signing, authentication, native identity and device storage are outside these observations.',
            'Catalog title/remember/failures and Bootstrap pluginFailures are programmable boundaries; manager delegation/ordering is covered, not those dependencies production behavior.',
            'Compile-only nested InstalledPlugin declaration is removed before execution, then common CodeSource is required. No fixture replaces any manager target.',
            'Real IO threads rendezvous on bounded requests, while a deterministic lifecycle dispatcher makes the suspended manager state observable; this is bounded scheduling coverage rather than concurrency stress or device acceptance.',
        ])
    try:
        asm = settings['dex2jarLibraries'] / 'asm-9.5.jar'
        frames = work / 'frame-classes'
        frames.mkdir()
        runner.run([runner.tools['javac'], '--release', '8', '-cp', asm, '-d', frames, HERE / 'jvm/FrameFix.java'], 'javac-frames')
        runner.frame_cp = os.pathsep.join(map(str, (frames, asm)))
        kotlin = work / 'kotlin-public.jar'
        runner.run([runner.tools['java'], '-cp', runner.frame_cp, 'FrameFix', settings['libraries']['kotlin'], kotlin, 'public'], 'kotlin-visibility')
        primary = work / 'issued-primary.dex'
        with zipfile.ZipFile(settings['inputs']['host']) as z:
            primary.write_bytes(z.read('classes.dex'))
        common = work / 'common'
        common.mkdir()
        runner.disassemble(primary, COMMON_PRIMARY, common / 'smali', 'common-primary-select')
        runner.disassemble(reference, COMMON_SECONDARY, common / 'smali', 'common-secondary-select')
        require({x.relative_to(common / 'smali').with_suffix('').as_posix() for x in (common / 'smali').rglob('*.smali')} == set(COMMON), 'Fixed common class set differs')
        common_jar = runner.convert(common / 'smali', common, 'common')
        actual, counts = {}, {}
        for label, dex in (('reference', reference), ('candidate', candidate)):
            dest = work / label
            dest.mkdir()
            tree = dest / 'smali'
            runner.disassemble(dex, TARGETS, tree, label + '-select')
            files = sorted(tree.rglob('*.smali'))
            require({x.relative_to(tree).with_suffix('').as_posix() for x in files} == set(TARGETS), label + ' target set differs')
            counts[label] = {x.relative_to(tree).as_posix(): len(METHODS.findall(x.read_text())) for x in files}
            actual[label] = runner.convert(tree, dest, label)
        require(sum(counts['reference'].values()) == 98, 'Issued method inventory drift')
        boundary_src = work / 'boundary-src'
        for name, text in module('manager_boundaries', HERE / 'manager-fixtures/boundaries.py').STUBS.items():
            path = boundary_src / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text + '\n')
        harness = work / 'harness-classes'
        harness.mkdir()
        cp = os.pathsep.join(map(str, (actual['reference'], common_jar, kotlin, coroutines, settings['libraries']['json'])))
        runner.run([runner.tools['javac'], '--release', '8', '-encoding', 'UTF-8', '-cp', cp, '-d', harness,
                    *sorted(boundary_src.rglob('*.java')), HERE / 'jvm/ManagerHarness.java'], 'javac-harness')
        compile_model = harness / (COMMON_PRIMARY[0] + '.class')
        require(compile_model.is_file(), 'Compile-only model absent')
        compile_model.unlink()
        forbidden = {x + '.class' for x in TARGETS + COMMON}
        require(not any((harness / x).exists() for x in forbidden), 'Harness shadows actual DEX')
        for jar in (common_jar, kotlin, coroutines, settings['libraries']['json']):
            denied = {x + '.class' for x in TARGETS} if jar == common_jar else forbidden
            require(not class_names(jar) & denied, 'Dependency shadows actual DEX: ' + str(jar))
        results, origins, common_origins, library_origins = {}, {}, {}, {}
        for label in ('reference', 'candidate'):
            target_output = work / (label + '-results.json')
            runtime_cp = os.pathsep.join(map(str, (harness, actual[label], common_jar, kotlin, coroutines, settings['libraries']['json'])))
            runner.run([runner.tools['java'], '-ea', '-Xmx256m', '-Dkotlinx.coroutines.debug=off', '-cp', runtime_cp,
                        'ManagerHarness', target_output, actual[label], common_jar, kotlin, coroutines, work / label / 'files'], label + '-jvm')
            v = json.loads(target_output.read_text())
            require(v['targetOriginsVerified'] is True, 'Origin check missing')
            results[label], origins[label] = v['cases'], v['origins']
            common_origins[label], library_origins[label] = v['commonOrigins'], v['libraryOrigins']
        failures, assertions = compare(results['reference'], results['candidate'])
        report.update(status='FAIL' if failures else 'PASS', caseCount=len(results['reference']), assertionCount=assertions,
            differentialMatch=results['reference'] == results['candidate'],
            referenceExpectationsMatch=not any(x['kind'] == 'reference-expectation' for x in failures),
            targetOriginsVerified=True, targetClassOrigins=origins, commonClassOrigins=common_origins,
            libraryClassOrigins=library_origins, targetMethodCounts=counts, failures=failures,
            cases=[dict(v, candidate=results['candidate'][i]['actual']) for i, v in enumerate(results['reference'])])
        require(not failures, 'Manager regression: ' + str(len(failures)) + ' failed comparisons')
    except Exception as error:
        report['error'] = str(error)
        raise
    finally:
        report['commands'] = runner.commands
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({k: report[k] for k in ('status', 'caseCount', 'assertionCount', 'differentialMatch', 'referenceExpectationsMatch', 'targetOriginsVerified')}))
    return report


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(1)
