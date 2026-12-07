#!/usr/bin/env python3
"""Replay the six complete issued/candidate downloader classes on a controlled JVM."""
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
TARGETS = (PREFIX + 'PluginDownloader', PREFIX + 'PluginDownloadProgress') + tuple(
    PREFIX + 'PluginDownloader$download$' + suffix for suffix in ('1', '4$1', '4$2', '5'))
COROUTINES_SHA = '5ca175b38df331fd64155b35cd8cae1251fa9ee369709b36d42e0a288ccce3fd'
THROW_HELPER = 'coil3/$$ExternalSynthetic$kp$41e302a04a68f408d323fcdbd9699637'
TYPES = re.compile(r'L([A-Za-z0-9_$/-]+);')


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


def class_names(path):
    with zipfile.ZipFile(path) as z:
        return {n for n in z.namelist() if n.endswith('.class')}


def common_classes(runner, reference, settings, work):
    """Use the shipped HTTP libraries and their exact R8 helper class closure."""
    primary = work / 'issued-primary.dex'
    with zipfile.ZipFile(settings['inputs']['host']) as z:
        primary.write_bytes(z.read('classes.dex'))
    locations = {}
    for label, dex in (('primary', primary), ('secondary', reference)):
        names = runner.run([runner.tools['baksmali'], 'list', 'classes', dex], 'inventory-' + label)
        for descriptor in names.splitlines():
            if descriptor.startswith('L') and descriptor.endswith(';'):
                locations[descriptor[1:-1]] = (label, dex)
    selected = {n for n in locations if n.startswith(('okhttp3/', 'okio/'))} | {THROW_HELPER}
    common = work / 'common'
    common.mkdir()
    tree = common / 'smali'
    done = set()
    for round_no in range(12):
        missing = selected - done
        if not missing:
            break
        require(missing <= locations.keys(), 'Issued HTTP dependency missing')
        for label in ('primary', 'secondary'):
            owners = sorted(n for n in missing if locations[n][0] == label)
            if owners:
                runner.disassemble(locations[owners[0]][1], owners, tree, 'common-' + label + '-' + str(round_no))
        done |= missing
        for owner in missing:
            text = (tree / (owner + '.smali')).read_text()
            selected.update(n for n in TYPES.findall(text) if '$$ExternalSynthetic' in n)
    require(selected == done, 'HTTP helper closure did not converge')
    require(not selected.intersection(TARGETS), 'Common library shadows target')
    # dex2jar maps Java-illegal dependency symbols; enforce the complete exact mapping.
    dex, converted, fixed = (common / n for n in ('selected.dex', 'converted.jar', 'actual.jar'))
    runner.run([runner.tools['smali'], 'assemble', tree, '-o', dex, '-j', '2'], 'common-smali')
    runner.run([runner.tools['bash'], runner.tools['dex2jar'], '--force', '-o', converted, dex], 'common-dex2jar')
    require(not list(common.glob('*error*.zip')), 'HTTP dex2jar error archive')
    names = sorted(n.replace('-', '_') for n in selected)
    require(class_names(converted) == {n + '.class' for n in names}, 'HTTP conversion class set differs')
    runner.run([runner.tools['java'], '-cp', runner.frame_cp, 'FrameFix', converted, fixed], 'common-frames')
    return fixed, names


def compare(before, after):
    require(before and len(before) == len(after), 'JVM case count differs')
    failures, assertions = [], 0
    for original, candidate in zip(before, after):
        require(original['name'] == candidate['name'], 'JVM case order differs')
        require(original['actual'].keys() == original['expected'].keys(), 'Incomplete independent expectation')
        for key, value in original['expected'].items():
            assertions += 1
            if original['actual'][key] != value:
                failures.append(dict(case=original['name'], kind='reference-expectation', field=key,
                                     expected=value, actual=original['actual'][key]))
        assertions += 1
        if original != candidate:
            failures.append(dict(case=original['name'], kind='differential', reference=original, candidate=candidate))
    return failures, assertions


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('reference-dex', 'candidate-dex', 'work', 'report'):
        parser.add_argument('--' + name, required=True, type=Path)
    parser.add_argument('--config', type=Path)
    args = parser.parse_args(argv)
    settings = module('downloader_settings', ROOT / 'tools/build.py').load_settings(args.config)
    reference, candidate, work, output = (getattr(args, n).resolve() for n in ('reference_dex', 'candidate_dex', 'work', 'report'))
    require(reference.is_file() and candidate.is_file(), 'Both DEX inputs must exist')
    require(sha(reference) == REFERENCE_SHA, 'Reference must be fixed Hotfix2 classes2.dex')
    require(not work.exists() and not output.exists(), 'Work directory and report must be new')
    require(output not in (reference, candidate), 'Report overlaps input')
    require(ROOT not in work.parents or ROOT / 'build' in work.parents, 'In-tree intermediates belong in build/')
    checked = dependencies(settings)
    coroutines = settings['libraries']['coroutines']
    require(sha(coroutines) == COROUTINES_SHA and settings['manifest']['libraries']['coroutines']['sha256'] == COROUTINES_SHA,
            'Pinned real coroutine library changed')
    checked['libraries/coroutines'] = dict(path=str(coroutines), sha256=COROUTINES_SHA)
    sources = [Path(__file__), HERE / 'jvm/DownloaderHarness.java', HERE / 'jvm/FrameFix.java',
               HERE / 'compatibility_check.py', HERE / 'downloader-fixtures/mutate_limit.py']
    work.mkdir(parents=True)
    (work / 'logs').mkdir()
    (work / 'tmp').mkdir()
    runner = Runner(settings, work)
    report = dict(status='FAIL', referenceDexSha256=sha(reference), candidateDexSha256=sha(candidate),
        referenceApkSha256=HOST_SHA, inputsAndTools=checked, deviceTestsExecuted=False,
        testSources={str(p.relative_to(ROOT)): sha(p) for p in sources}, boundaries=[
            'All six complete target classes are selected from each actual DEX; this runner never compiles production Java.',
            'Shipped OkHttp/Okio classes and their original R8 helper closure are selected from the fixed APK and converted without replacing their method bodies.',
            'Each scenario runs in a fresh parentless URLClassLoader; target, HTTP common and real Kotlin/coroutine origins are checked, and target/common shadowing is rejected.',
            'Pinned real external Kotlin stdlib 2.2.10 (visibility-opened test copy) and coroutines-core-jvm 1.10.2 execute actual continuation, Job, cancellation, CompletableDeferred and NonCancellable suspension/resume; they are not APK-extracted runtime libraries.',
            'A programmable Call.Factory/Call and ResponseBody/BufferedSource provide callbacks and stream failures without sockets. URL parsing, Request/Response/MediaType and downloader callback bytecode are shipped classes.',
            'Real host temporary files and file streams execute; device storage, Android/ART, DNS, TLS, redirects and real transport scheduling are not exercised.',
            'Progress uses real System.nanoTime; assertions require initial/final and valid ordering rather than assuming an exact number of timing-dependent intermediate callbacks.',
        ])
    try:
        asm = settings['dex2jarLibraries'] / 'asm-9.5.jar'
        frames = work / 'frame-classes'
        frames.mkdir()
        runner.run([runner.tools['javac'], '--release', '8', '-cp', asm, '-d', frames, HERE / 'jvm/FrameFix.java'], 'javac-frames')
        runner.frame_cp = os.pathsep.join(map(str, (frames, asm)))
        kotlin = work / 'kotlin-public.jar'
        runner.run([runner.tools['java'], '-cp', runner.frame_cp, 'FrameFix', settings['libraries']['kotlin'], kotlin, 'public'], 'kotlin-visibility')
        common, common_names = common_classes(runner, reference, settings, work)
        report['commonClassNames'] = common_names
        actual, counts = {}, {}
        for label, dex in (('reference', reference), ('candidate', candidate)):
            dest = work / label
            dest.mkdir()
            tree = dest / 'smali'
            runner.disassemble(dex, TARGETS, tree, label + '-select')
            files = sorted(tree.rglob('*.smali'))
            require({p.relative_to(tree).with_suffix('').as_posix() for p in files} == set(TARGETS), 'Exact six target classes required')
            counts[label] = {p.relative_to(tree).as_posix(): len(METHODS.findall(p.read_text())) for p in files}
            require(sum(counts[label].values()) == 26, 'Complete downloader method inventory differs')
            actual[label] = runner.convert(tree, dest, label)
        harness = work / 'harness-classes'
        harness.mkdir()
        cp = os.pathsep.join(map(str, (actual['reference'], common, kotlin, coroutines, settings['libraries']['json'])))
        runner.run([runner.tools['javac'], '--release', '8', '-encoding', 'UTF-8', '-cp', cp, '-d', harness, HERE / 'jvm/DownloaderHarness.java'], 'javac-harness')
        forbidden = {n + '.class' for n in TARGETS + tuple(common_names)}
        require(not any((harness / n).exists() for n in forbidden), 'Harness shadows DEX target/common')
        for jar in (common, kotlin, coroutines, settings['libraries']['json']):
            denied = {n + '.class' for n in TARGETS} if jar == common else forbidden
            require(not class_names(jar).intersection(denied), 'Library shadows DEX class: ' + str(jar))
        results, origins = {}, {}
        for label in ('reference', 'candidate'):
            result_path = work / (label + '-results.json')
            cp = os.pathsep.join(map(str, (harness, actual[label], common, kotlin, coroutines, settings['libraries']['json'])))
            runner.run([runner.tools['java'], '-ea', '-Xmx256m', '-Dkotlinx.coroutines.debug=off', '-cp', cp,
                        'DownloaderHarness', result_path, actual[label], common, kotlin, coroutines, work / label / 'files'], label + '-jvm')
            value = json.loads(result_path.read_text())
            require(value['targetOriginsVerified'] is True, 'Class origin verification missing')
            results[label], origins[label] = value['cases'], value['origins']
        failures, assertions = compare(results['reference'], results['candidate'])
        report.update(status='FAIL' if failures else 'PASS', caseCount=len(results['reference']), assertionCount=assertions,
            differentialMatch=results['reference'] == results['candidate'], referenceExpectationsMatch=not any(x['kind'] == 'reference-expectation' for x in failures),
            targetOriginsVerified=True, classOrigins=origins, targetMethodCounts=counts, failures=failures,
            cases=[dict(v, candidate=results['candidate'][i]['actual']) for i, v in enumerate(results['reference'])])
        require(not failures, 'Downloader regression: ' + str(len(failures)) + ' failed comparisons')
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
