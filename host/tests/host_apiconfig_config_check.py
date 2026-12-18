#!/usr/bin/env python3
"""Dual-DEX JVM replay of the host ApiConfig B5a config-parsing seam.

Reference: the B4-verified host20 primary DEX (00292cd1...).  Candidate: the same host20
build with the B5a host batch added, so only the 13 planned ApiConfig methods differ by
construction.  Both sides are disassembled, and the ApiConfig owner is sliced back out of
each side's own DEX, converted with dex2jar and frame-fixed into a single-class JAR; the
harness proves that ApiConfig's CodeSource is that JAR.  Gson comes from the pinned own
host APK library JAR and LiveChannelGroup from the pinned core20 JAR, and the helpers the
batch calls (AES, DefaultConfig, HistoryHelper, RegexUtils, ControlManager,
MediaUriResolver, android.util.Base64) are deterministic doubles compiled into the
harness class directory, so they shadow the JARs there and record every call.  Fixtures
and expectations are frozen inside ApiConfigConfigHarness, and a second differential
comparison requires every observation to be byte-identical between the two DEX builds.
The gate also replays both sides five times and requires all ten observation files to be
byte-identical.  Negative controls mutate only the disassembled reference tree.  No
Android device, network or plugin code is executed.

Only the owner under test is disassembled into the execution JAR.  The rest of the host
DEX is still disassembled in full for the binding check, so a change outside ApiConfig's
planned methods fails the batch.

Frame policy: both sides are converted with FrameFix's `interface-static` mode (class
version 49, no StackMapTable).  The harness runs with `-noverify`: ApiConfig references
Android and plugin types that are deliberately absent from the harness classpath, while
every executed path still resolves its classes at run time.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
import zipfile
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import core_search_check as search  # noqa: E402
import core_sourcelist_check as base  # noqa: E402
import core_sourcebean_check as sourcebean  # noqa: E402

require, sha = search.require, search.sha
HARNESS = HERE / 'host_apiconfig_config_jvm'
OWNER = 'com/github/tvbox/osc/api/ApiConfig'
REFERENCE_SHA = '00292cd11afdc531cc49ca13df59bc50aa7b001c8f1d2361cc5afbf42af156c7'
CORE_SHA = 'db15885ad8c10b52a39fae1cef886d38a01642df5b515eb4298cba48a9d0dac4'

B5A_OWNERS = {
    OWNER: {
        'closeQuietly(Ljava/io/Closeable;)V',
        'jarLoadWarning(Lcom/github/tvbox/osc/api/ApiConfig$LoadConfigCallback;'
        'Ljava/lang/String;)V',
        'clanContentFix(Ljava/lang/String;Ljava/lang/String;)Ljava/lang/String;',
        'trimJsonObject(Ljava/lang/String;)Ljava/lang/String;',
        'resetConfigData()V',
        'extractQuotedAttr(Ljava/lang/String;Ljava/lang/String;)Ljava/lang/String;',
        'clearApiLinesIfUnmatched(Ljava/lang/String;)V',
        'clanToAddress(Ljava/lang/String;)Ljava/lang/String;',
        'fixContentPath(Ljava/lang/String;Ljava/lang/String;)Ljava/lang/String;',
        'switchApiCollectionIfNeeded(Ljava/lang/String;Ljava/lang/String;)Z',
        'configUrl(Ljava/lang/String;)Ljava/lang/String;',
        'parseApiCollection(Ljava/lang/String;)Ljava/util/ArrayList;',
        'FindResult(Ljava/lang/String;Ljava/lang/String;)Ljava/lang/String;',
    },
}
# Filled from the candidate build: every planned method whose smali body actually changes.
B5A_CHANGED = dict(B5A_OWNERS)

TARGET_CLASSES = (
    'com.github.tvbox.osc.api.ApiConfig',
)
LIBRARY_CLASSES = (
    'com.google.gson.Gson',
    'com.google.gson.JsonParser',
    'com.google.gson.JsonObject',
    'com.google.gson.JsonArray',
    'com.google.gson.JsonElement',
)
CORE_CLASSES = (
    'com.github.tvbox.osc.bean.LiveChannelGroup',
)
SHADOWED_CLASSES = (
    'com.github.tvbox.osc.util.AES',
    'com.github.tvbox.osc.util.DefaultConfig',
    'com.github.tvbox.osc.util.HistoryHelper',
    'com.github.tvbox.osc.util.RegexUtils',
    'com.github.tvbox.osc.server.ControlManager',
    'com.github.tvbox.osc.player.MediaUriResolver',
    'android.util.Base64',
    'com.github.tvbox.osc.bean.SourceBean',
    'com.github.tvbox.osc.bean.IJKCode',
    'com.github.tvbox.osc.util.MD5',
    'com.github.tvbox.osc.util.LOG',
    'com.github.tvbox.osc.util.AdBlocker',
    'com.github.tvbox.osc.viewmodel.SourceViewModel',
    'com.orhanobut.hawk.Hawk',
    'android.os.Handler',
    'android.os.Looper',
    'android.text.TextUtils',
)

MUTANTS = {
    'apiconfig-parse-urls-key': (
        OWNER, 'parseApiCollection(Ljava/lang/String;)Ljava/util/ArrayList;',
        '    const-string v0, "urls"',
        '    const-string v0, "urlsX"'),
    'apiconfig-findresult-prefix': (
        OWNER, 'FindResult(Ljava/lang/String;Ljava/lang/String;)Ljava/lang/String;',
        '    const-string v2, "2423"',
        '    const-string v2, "2423X"'),
    'apiconfig-clan-scheme': (
        OWNER, 'clanToAddress(Ljava/lang/String;)Ljava/lang/String;',
        '    const-string p0, "clan://localhost/"',
        '    const-string p0, "clan://localXhost/"'),
    'apiconfig-fixpath-clan': (
        OWNER, 'fixContentPath(Ljava/lang/String;Ljava/lang/String;)Ljava/lang/String;',
        '    const-string v1, "clan://"',
        '    const-string v1, "clanX://"'),
    'apiconfig-jar-warning': (
        OWNER, 'jarLoadWarning(Lcom/github/tvbox/osc/api/ApiConfig$LoadConfigCallback;'
        'Ljava/lang/String;)V',
        '    const-string v0, "echo---jar ignored: "',
        '    const-string v0, "echo---jar ignoredX: "'),
}

SOURCE_FILES = (
    'host/tests/host_apiconfig_config_check.py',
    'host/tests/core_sourcebean_check.py',
    'host/tests/core_sourcelist_check.py',
    'host/tests/core_search_check.py',
    'host/tests/compatibility_check.py',
    'host/tests/jvm/FrameFix.java',
    'tools/test_host_apiconfig_config_check.py',
    'tools/b_host20.py',
    'tools/build_host20.py',
)

SUMMARY = re.compile(r'cases=(\d+) failures=(\d+)')


def source_hashes():
    paths = [ROOT / name for name in SOURCE_FILES]
    paths.extend(sorted(p for p in HARNESS.rglob('*.java')))
    paths.extend(sorted(p for p in (ROOT / 'b-src20/host-src').rglob('*.java')))
    paths.extend(sorted(p for p in (ROOT / 'b-src20/core-src/compile-stubs').rglob('*.java')))
    result = {}
    for path in paths:
        require(path.is_file(), 'Missing source for hashing: ' + str(path))
        result[path.relative_to(ROOT).as_posix()] = sha(path)
    return dict(sorted(result.items()))


def validate_origins(report, expected_source, expected_library, expected_core):
    require(isinstance(report, dict) and report.get('targetOriginsVerified') is True,
            'ApiConfigConfigHarness did not verify target origins')
    require(report.get('libraryOriginVerified') is True,
            'ApiConfigConfigHarness did not verify library origins')
    require(report.get('coreOriginVerified') is True,
            'ApiConfigConfigHarness did not verify core origins')
    require(report.get('harnessOriginVerified') is True,
            'ApiConfigConfigHarness did not verify its own origin')
    for name, expected in (('expectedSourceJar', expected_source),
                           ('expectedLibraryJar', expected_library),
                           ('expectedCoreJar', expected_core)):
        require(Path(report.get(name, '')).resolve() == expected.resolve(),
                'Harness ' + name + ' differs')
    origins = report.get('origins')
    require(isinstance(origins, dict)
            and set(origins) == set(TARGET_CLASSES) | set(LIBRARY_CLASSES) | set(CORE_CLASSES),
            'Harness origin class set differs')
    for name in TARGET_CLASSES:
        require(Path(origins[name]).resolve() == expected_source.resolve(),
                'Target origin differs for ' + name)
    for name in LIBRARY_CLASSES:
        require(Path(origins[name]).resolve() == expected_library.resolve(),
                'Library origin differs for ' + name)
    for name in CORE_CLASSES:
        require(Path(origins[name]).resolve() == expected_core.resolve(),
                'Core origin differs for ' + name)
    harness = report.get('harnessOrigins')
    require(isinstance(harness, dict) and set(harness) == set(SHADOWED_CLASSES),
            'Shadowed-class set differs')
    harness_dir = Path(report.get('harnessClassDir', ''))
    require(str(harness_dir) not in ('', '.'), 'Harness class location is missing')
    require(harness_dir.resolve() not in (expected_source.resolve(), expected_library.resolve(),
                                          expected_core.resolve()),
            'Harness classes resolve into a side JAR')
    for name, location in harness.items():
        require(Path(location).resolve() == harness_dir.resolve(),
                'Double resolves outside the harness directory: ' + name)
    return True


def convert_owner(runner, dex, owner, out, label):
    """Disassemble one owner from a DEX, reassemble, dex2jar and frame-fix it into a JAR.

    The owner under test is the only class that must come from its own DEX, and the
    origin check proves it does; slicing keeps the gate fast on a 9 MB host DEX.
    """
    out.mkdir(parents=True, exist_ok=False)
    smali = out / 'owner-smali'
    # The owner plus its nested types: the batch bodies name the callbacks in their
    # signatures, and javac must resolve those types from this side JAR.
    available = [line.strip()[1:-1] for line in
                 runner.run([runner.tools['baksmali'], 'list', 'classes', str(dex)],
                            label + '-list').splitlines() if line.strip().startswith('L')]
    selected = sorted({name for name in available
                       if name == owner or name.startswith(owner + '$')})
    require(owner in selected, 'Owner not found in ' + label + ' DEX')
    runner.run([runner.tools['baksmali'], 'disassemble', dex, '--classes',
                ','.join('L' + name + ';' for name in selected), '-o', smali, '-j', '1'],
               label + '-owner-disassemble')
    require((smali / (owner + '.smali')).is_file(), 'Owner not found in ' + label + ' DEX')
    dex_file = out / 'owner.dex'
    runner.run([runner.tools['smali'], 'assemble', smali, '-o', dex_file, '-j', '1'],
               label + '-owner-smali')
    converted = out / 'converted.jar'
    runner.run([runner.tools['bash'], runner.tools['dex2jar'], '--force', '-o', converted,
                dex_file], label + '-owner-dex2jar')
    require(not list(out.glob('*error*.zip')), 'dex2jar error archive: ' + label)
    jar = runner.run_frame(converted, out / 'actual.jar')
    with zipfile.ZipFile(jar) as archive:
        names = sorted(name[:-6] for name in archive.namelist() if name.endswith('.class'))
    require(names == sorted(name.replace('-', '_') for name in selected),
            'Owner JAR holds an unexpected class set: ' + repr(names))
    return dict(jar=jar, smali=(smali / (owner + '.smali')).read_text(), dexSha256=sha(dex),
                ownerCount=len(selected), owners=selected)


def convert_core(runner, dex, out, label):
    """Convert the whole pinned core DEX, which supplies the core origin class."""
    out.mkdir(parents=True, exist_ok=False)
    tree = out / 'smali'
    runner.run([runner.tools['baksmali'], 'disassemble', dex, '-o', tree, '-j', '2'],
               label + '-core-disassemble')
    dex_file = out / 'core.dex'
    runner.run([runner.tools['smali'], 'assemble', tree, '-o', dex_file, '-j', '1'],
               label + '-core-smali')
    converted = out / 'converted.jar'
    runner.run([runner.tools['bash'], runner.tools['dex2jar'], '--force', '-o', converted,
                dex_file], label + '-core-dex2jar')
    require(not list(out.glob('*error*.zip')), 'dex2jar error archive: ' + label)
    expected, renamed = sourcebean.converted_inventory(sourcebean.read_tree(tree))
    mapped = {name.replace('-', '_') for name in expected}
    sourcebean.check_jar_classes(converted, mapped)
    jar = runner.run_frame(converted, out / 'actual.jar')
    with zipfile.ZipFile(jar) as archive:
        names = {name[:-6] for name in archive.namelist() if name.endswith('.class')}
    require(CORE_CLASSES[0].replace('.', '/') in names,
            'Core JAR lacks the origin class: ' + CORE_CLASSES[0])
    return dict(jar=jar, classCount=len(names), dexSha256=sha(dex))


def compile_harness(runner, work, classpath, json_jar):
    classes = work / 'harness-classes'
    if classes.exists():
        import shutil
        shutil.rmtree(classes)
    classes.mkdir(parents=True)
    sources = sorted(str(path) for path in HARNESS.rglob('*.java'))
    require(sources, 'No B5a harness sources found')
    runner.javac(['-cp', os.pathsep.join((classpath, str(json_jar))),
                  '-d', str(classes)] + sources, 'javac-harness')
    for name in TARGET_CLASSES:
        require(not (classes / (name.replace('.', '/') + '.class')).exists(),
                'Target class shadowed in harness: ' + name)
    return classes


def run_java(runner, args, label):
    """Runner.run, but a non-zero exit is returned instead of raising: the harness exits 1
    exactly when an expectation fails, and its log is the evidence for that failure."""
    args = list(map(str, args))
    process = subprocess.run(args, cwd=ROOT, env=runner.env, text=True,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    log = runner.work / 'logs' / (label + '.log')
    log.write_text('$ ' + repr(args) + '\n' + process.stdout + '\n[exit code: '
                   + str(process.returncode) + ']\n')
    runner.commands.append({'label': label, 'exitCode': process.returncode, 'log': str(log)})
    return process.returncode, process.stdout


def emit_fixtures(runner, classes, source_jar, library_jar, core_jar, path):
    classpath = os.pathsep.join((str(classes), str(source_jar), str(library_jar), str(core_jar)))
    code, output = run_java(runner, [runner.tools['java'], '-ea', '-noverify', '-Xmx512m',
                                     '-cp', classpath, 'ApiConfigConfigHarness',
                                     '--emit-fixtures', str(path)], 'emit-fixtures')
    require(code == 0 and path.is_file(),
            'ApiConfigConfigHarness could not emit fixtures: ' + output)
    cases = json.loads(path.read_text(encoding='utf-8'))
    require(isinstance(cases, list) and cases, 'Emitted fixtures must be a non-empty case list')
    return cases


def run_harness(runner, classes, source_jar, library_jar, core_jar, fixtures, out, label,
                strict=True):
    out.mkdir(parents=True, exist_ok=False)
    result, origins = out / 'observations.json', out / 'origins.json'
    classpath = os.pathsep.join((str(classes), str(source_jar), str(library_jar),
                                 str(core_jar)))
    code, output = run_java(runner, [runner.tools['java'], '-ea', '-noverify', '-Xmx512m',
                                     '-cp', classpath, 'ApiConfigConfigHarness', str(fixtures),
                                     str(result), str(source_jar), str(library_jar),
                                     str(core_jar), str(origins)], label)
    summary = SUMMARY.search(output)
    require(summary is not None, label + ' printed no case/failure summary')
    count, failures = int(summary.group(1)), int(summary.group(2))
    require(result.is_file() and origins.is_file(), label + ' output missing')
    observations = json.loads(result.read_text(encoding='utf-8'))
    require(isinstance(observations, list), label + ' result is not a case list')
    validate_origins(json.loads(origins.read_text(encoding='utf-8')),
                     source_jar, library_jar, core_jar)
    if strict and (failures or code != 0):
        detail = [line for line in output.splitlines() if line.startswith('FAIL ')]
        raise ValueError(label + ' self-check failed: ' + str(failures) + ' of ' + str(count)
                         + ' cases; first failures: ' + repr(detail[:5]))
    return observations, dict(cases=count, failures=failures), code


def assertion_count(cases):
    return sum(len(case.get('expect') or {}) for case in cases)


def compare(cases, reference, candidate):
    require(isinstance(reference, list) and isinstance(candidate, list),
            'JVM results must be case lists')
    require(len(reference) == len(cases) and len(candidate) == len(cases),
            'JVM result count differs from case count')
    failures = []
    for index, case in enumerate(cases):
        for side, rows in (('reference', reference), ('candidate', candidate)):
            require(isinstance(rows[index], dict) and rows[index].get('name') == case['name'],
                    side + ' case order differs at index ' + str(index))
        if reference[index] != candidate[index]:
            failures.append(dict(case=case['name'], kind='differential',
                                 reference=reference[index], candidate=candidate[index]))
    return failures


def case_rows(cases, reference, candidate):
    return [dict(name=case['name'], entry=case['entry'],
                 identical=reference[index] == candidate[index],
                 exceptions=bool(reference[index].get('exception')),
                 expectations=len(case.get('expect') or {}))
            for index, case in enumerate(cases)]


def run_stability(runner, classes, fixture, work, reference, jars, library_jar, core_jar,
                  rounds=5):
    """Replay each side `rounds` times; all observation files must be byte-identical."""
    directory = work / 'stability'
    directory.mkdir(parents=True, exist_ok=False)
    files = []
    for side, jar in jars:
        for round_ in range(1, rounds + 1):
            label = 'stability-%s-%d' % (side, round_)
            observations, summary, _ = run_harness(
                runner, classes, jar, library_jar, core_jar, fixture, directory / label, label)
            require(summary['failures'] == 0,
                    label + ' self-check failed: ' + str(summary['failures']))
            require(observations == reference,
                    label + ' observations differ from the canonical reference replay')
            path = directory / label / 'observations.json'
            files.append(dict(label=label, path=str(path),
                              sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
    unique = sorted({row['sha256'] for row in files})
    require(len(unique) == 1, 'stability replays are not byte-identical: ' + repr(files))
    return dict(runsPerSide=rounds, observationFiles=len(files), byteIdentical=True,
                sha256=unique[0],
                command='java -ea -noverify -Xmx512m -cp <harness-classes>:<side.jar>:'
                        '<library.jar>:<core.jar> ApiConfigConfigHarness <fixtures.json> '
                        '<stability>/<side>-<n>/observations.json <side.jar> <library.jar>'
                        ' <core.jar> <origins.json>',
                files=files)


def splice_class(reference_jar, class_jar, owner, out):
    """Copy the reference JAR and replace one class with the mutant's converted class."""
    entry = owner + '.class'
    with zipfile.ZipFile(class_jar) as archive:
        names = sorted(name for name in archive.namelist() if name.endswith('.class'))
        require(names == [entry], 'Mutant class JAR holds unexpected classes: ' + repr(names))
        payload = archive.read(entry)
    with zipfile.ZipFile(reference_jar) as source, zipfile.ZipFile(out, 'w') as target:
        replaced = False
        for info in source.infolist():
            if info.filename == entry:
                target.writestr(info, payload)
                replaced = True
            else:
                target.writestr(info, source.read(info.filename))
        require(replaced, 'Reference JAR lacks the mutant class: ' + entry)
    return out


def convert_single_class(runner, text, owner, directory, label, reference_jar,
                         library_jar, core_jar):
    """Assemble one class, convert it and splice it into a copy of the reference JAR."""
    directory.mkdir(parents=True, exist_ok=False)
    smali_dir = directory / 'smali'
    path = smali_dir / (owner + '.smali')
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')
    dex = directory / (label + '.dex')
    runner.run([runner.tools['smali'], 'assemble', str(smali_dir), '-o', str(dex), '-j', '1'],
               label + '-smali')
    converted = directory / 'converted.jar'
    runner.run([runner.tools['bash'], runner.tools['dex2jar'], '--force', '-o', str(converted),
                str(dex)], label + '-dex2jar')
    require(not list(directory.glob('*error*.zip')), 'dex2jar error archive: ' + label)
    class_jar = directory / 'class.jar'
    frame_cp = os.pathsep.join((runner.frame_cp, str(reference_jar), str(library_jar),
                                str(core_jar)))
    runner.run([runner.tools['java'], '-cp', frame_cp, 'FrameFix', str(converted),
                str(class_jar), 'interface-static'], label + '-frames')
    return splice_class(reference_jar, class_jar, owner, directory / 'actual.jar')


def build_mutant(runner, owner_text, reference_jar, kind, directory, library_jar, core_jar):
    owner, method, old, new = MUTANTS[kind]
    blocks = base._method_blocks(owner_text)
    require(method in blocks, 'Mutation method missing: ' + kind)
    require(blocks[method].count(old) == 1, 'Mutation anchor is not unique: ' + kind)
    mutated = owner_text.replace(blocks[method], blocks[method].replace(old, new, 1), 1)
    require(mutated != owner_text, 'Mutation did not change the tree: ' + kind)
    return convert_single_class(runner, mutated, owner, directory, 'mutant-' + kind,
                                reference_jar, library_jar, core_jar)


def load_settings(config=None):
    spec = importlib.util.spec_from_file_location('host_build', ROOT / 'tools/build.py')
    build = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(build)
    return build.load_settings(config)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reference-host', required=True, type=Path)
    parser.add_argument('--candidate-host', type=Path)
    parser.add_argument('--core', required=True, type=Path,
                        help='phase-2 final core20 DEX used as the pinned core JAR')
    parser.add_argument('--work', required=True, type=Path)
    parser.add_argument('--report', required=True, type=Path)
    parser.add_argument('--config', type=Path)
    parser.add_argument('--negatives', action='store_true')
    parser.add_argument('--expected-reference-sha256')
    args = parser.parse_args(argv)
    reference_dex = args.reference_host.resolve()
    candidate_dex = (args.candidate_host or args.reference_host).resolve()
    core_dex = args.core.resolve()
    work, report_path = args.work.resolve(), args.report.resolve()
    base.validate_locations(reference_dex, candidate_dex, work, report_path)
    require(core_dex.is_file(), 'Core DEX input missing: ' + str(core_dex))
    report = base.initial_report()
    report['sourceHashes'] = source_hashes()
    report['boundaries'] = [
        'Both host DEX inputs are fully disassembled for the binding check; only the'
        ' ApiConfig owner is sliced back out of each side into the execution JAR, and the'
        ' harness proves ApiConfig reports that JAR as CodeSource.',
        'Gson reports the pinned own host APK library JAR; LiveChannelGroup reports the'
        ' pinned core20 JAR; the helpers under test load from deterministic doubles in the'
        ' harness directory, which record every call.',
        'Fixtures and expectations are frozen inside ApiConfigConfigHarness; Python'
        ' additionally requires every observation to be identical between the two builds.',
        'The bodies under test are pure string/collection transforms plus Hawk bookkeeping:'
        ' no threads, threads pools, network or Android ART are involved, so there is no'
        ' event-stream phase and no quiescence stage.',
        'The harness runs with -noverify because ApiConfig references Android and plugin'
        ' types that are absent from the harness classpath; every executed path still'
        ' resolves its classes at run time.',
        'Stability: each side is replayed five times and all ten observation files must be'
        ' byte-identical, so a single lucky pass cannot carry the differential verdict.',
        'Negative controls mutate only the disassembled reference tree; neither input DEX'
        ' is modified. No Android ART, device, network, plugin provider or UI is executed.',
    ]
    runner = None
    try:
        settings = load_settings(args.config)
        apk = Path(settings['inputs']['host']).resolve()
        require(apk.is_file(), 'Dependency APK missing: ' + str(apk))
        reference_sha, candidate_sha = sha(reference_dex), sha(candidate_dex)
        core_sha, apk_sha = sha(core_dex), sha(apk)
        report.update(referenceDexSha256=reference_sha, candidateDexSha256=candidate_sha,
                      coreDexSha256=core_sha, dependencyApkSha256=apk_sha)
        require(reference_sha == (args.expected_reference_sha256 or REFERENCE_SHA),
                'Reference host DEX is not the B4-verified host20 baseline')
        require(core_sha == CORE_SHA, 'Core DEX is not the phase-2 final core20 baseline')
        work.mkdir(parents=True)
        (work / 'logs').mkdir()
        (work / 'tmp').mkdir()
        runner = search.Runner(settings, work)
        frame_classes = work / 'frame-classes'
        frame_classes.mkdir()
        asm = Path(settings['dex2jarLibraries']).resolve() / 'asm-9.5.jar'
        runner.javac(['-cp', str(asm), '-d', str(frame_classes),
                      str(HERE / 'jvm/FrameFix.java')], 'javac-frame-fix')
        runner.frame_cp = os.pathsep.join(map(str, (frame_classes, asm)))
        reference_tree = search.Runner.disassemble(
            runner, reference_dex, work / 'reference-tree', 'reference-tree')
        candidate_tree = search.Runner.disassemble(
            runner, candidate_dex, work / 'candidate-tree', 'candidate-tree')
        report['batchBinding'] = base.structural_binding(
            reference_tree, candidate_tree, B5A_CHANGED)
        reference_owner = convert_owner(runner, reference_dex, OWNER,
                                        work / 'reference-owner', 'reference')
        candidate_owner = convert_owner(runner, candidate_dex, OWNER,
                                        work / 'candidate-owner', 'candidate')
        core = convert_core(runner, core_dex, work / 'core', 'core')
        provided = set(reference_tree) | set(candidate_tree)
        libraries = search.extract_libraries(runner, apk, work / 'libraries', provided)
        library_jar = Path(libraries['jar'])
        core_jar = Path(core['jar'])
        json_jar = Path(settings['libraries']['json']).resolve()
        classes = compile_harness(runner, work,
                                  os.pathsep.join((str(library_jar), str(core_jar),
                                                   str(reference_owner['jar']))), json_jar)
        fixture = work / 'fixtures.json'
        cases = emit_fixtures(runner, classes, reference_owner['jar'], library_jar, core_jar,
                             fixture)
        reference, ref_summary, _ = run_harness(
            runner, classes, reference_owner['jar'], library_jar, core_jar, fixture,
            work / 'reference', 'replay-reference')
        candidate, cand_summary, _ = run_harness(
            runner, classes, candidate_owner['jar'], library_jar, core_jar, fixture,
            work / 'candidate', 'replay-candidate')
        failures = compare(cases, reference, candidate)
        report.update(caseCount=len(cases), assertionCount=assertion_count(cases),
                      fixtureSha256=sha(fixture), failures=failures,
                      replays={
                          'reference': dict(dexSha256=reference_sha,
                                            jarSha256=sha(reference_owner['jar']),
                                            harnessFailures=ref_summary['failures'],
                                            targetOriginsVerified=True),
                          'candidate': dict(dexSha256=candidate_sha,
                                            jarSha256=sha(candidate_owner['jar']),
                                            harnessFailures=cand_summary['failures'],
                                            targetOriginsVerified=True)},
                      cases=case_rows(cases, reference, candidate))
        report['stability'] = run_stability(
            runner, classes, fixture, work, reference,
            (('reference', reference_owner['jar']), ('candidate', candidate_owner['jar'])),
            library_jar, core_jar)
        if args.negatives:
            baseline_dir = work / 'mutant-baseline'
            baseline_jar = convert_single_class(
                runner, reference_owner['smali'], OWNER, baseline_dir, 'mutant-baseline',
                reference_owner['jar'], library_jar, core_jar)
            baseline_observed, baseline_summary, _ = run_harness(
                runner, classes, baseline_jar, library_jar, core_jar, fixture,
                baseline_dir / 'run', 'replay-mutant-baseline', strict=False)
            require(baseline_observed == reference and baseline_summary['failures'] == 0,
                    'Unmutated single-class conversion differs from the reference replay')
            report['mutantBaseline'] = dict(identical=True,
                                            harnessFailures=baseline_summary['failures'])
            controls = []
            for kind in MUTANTS:
                directory = work / ('mutant-' + kind)
                mutant_jar = build_mutant(runner, reference_owner['smali'],
                                          reference_owner['jar'], kind, directory,
                                          library_jar, core_jar)
                observed, mutant_summary, _ = run_harness(
                    runner, classes, mutant_jar, library_jar, core_jar, fixture,
                    directory / 'run', 'replay-mutant-' + kind, strict=False)
                diverged = [cases[index]['name'] for index in range(len(cases))
                            if observed[index] != reference[index]]
                require(diverged, 'Negative control survived: ' + kind)
                controls.append(dict(name=kind, detected=True,
                                     harnessFailures=mutant_summary['failures'],
                                     divergedCount=len(diverged),
                                     divergedCases=diverged[:6]))
            report['negativeControls'] = controls
        report['status'] = 'FAIL' if failures else 'PASS'
        require(not failures, 'B5a replay regression: ' + str(len(failures))
                + ' failed comparisons')
    except Exception as error:
        report['error'] = type(error).__name__ + ': ' + str(error)
        raise
    finally:
        report['commands'] = runner.commands if runner is not None else []
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n',
                               encoding='utf-8')
    print(json.dumps({'status': report['status'], 'caseCount': report.get('caseCount'),
                      'assertionCount': report.get('assertionCount'),
                      'negativeControls': len(report.get('negativeControls', [])),
                      'report': str(report_path)}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    sys.exit(main())