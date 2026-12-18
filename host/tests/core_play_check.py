#!/usr/bin/env python3
"""Dual-DEX JVM replay of the SourceViewModel B3 playback / push-URL seam.

Reference: the B2-verified Core DEX (B1a+B1b+B2).  Candidate: the B1a+B1b+B2+B3 Core DEX.
Both are disassembled, dex2jar-converted and frame-fixed into separate JARs; SourceViewModel,
its `$21`/`$21$1`/`$22`/`$23`/`$24`/`$PushUrl` classes, DefaultConfig and the beans execute
from each side's own JAR.  Android, LiveData, OkGo, Spider, ApiConfig and Hawk are doubles;
the Thunder provider, the catvod OkHttp helper and the Android Uri helper are harness
shadows; Gson comes from the pinned APK.  The fixtures and their expected observations are
frozen inside PlayHarness itself, so both sides are judged by the same contract; a second,
differential comparison requires every observation field to be byte-identical between the
two DEX builds.  Events are split by thread role (`events.main` for the replay driver,
`events.pool` for the threads the bodies hand work to), because the getPlay spider worker
answers on `spThreadPool` and posts through a handler, so the interleaving of the two is a
genuine race while each thread's own order is not.  The recorded OkGo traffic is split along
the same seam.  The gate also replays both sides five times each and requires all ten
observation files to be byte-identical.  Negative controls mutate only the disassembled
reference tree.  No Android device, network or plugin code is executed.

The one wall-clock value the bodies print (`elapsedMs=<digits>` inside traces) is normalised
to `elapsedMs=*`; every other event is compared verbatim.  `playRequestSeq` starts at zero
for each case because every case builds a fresh view-model, so the `seq=` field the getPlay
trace carries stays comparable between runs.

Frame policy: both sides are converted with FrameFix's `interface-static` mode, which emits
class version 49 (no StackMapTable) and lets the JVM use the inferencing verifier.  Version
52 with computed frames was rejected for this DEX: the getPlay worker merges a Spider and a
JSONObject local across an exception handler whose types are only known to the doubles.
Version 49 still fully verifies the bytecode; the frame-fix step remains mandatory for the
interface call-site repair.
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

require, sha = search.require, search.sha
VM = 'com/github/tvbox/osc/viewmodel/'
OWNER = VM + 'SourceViewModel'
HARNESS = HERE / 'core_sourcelist_jvm'
# The B2-verified candidate; the B3 gate replays forward from it.
REFERENCE_SHA = 'e8bce446438d48ca239ffda70264edbc826df0a7583a2ef73c954c10dc000c05'

PLAY_OWNERS = {
    VM + 'SourceViewModel': {
        'getPlay(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;'
        'Ljava/lang/String;Ljava/lang/String;)V',
        'postPlayResult(ILorg/json/JSONObject;)V',
        'normalizePlayerResult(Lorg/json/JSONObject;)Lorg/json/JSONObject;',
        'mergePushHeaders(Lorg/json/JSONObject;'
        'Lcom/github/tvbox/osc/viewmodel/SourceViewModel$PushUrl;)V',
        'parseMarkedHeaders(Lcom/github/tvbox/osc/viewmodel/SourceViewModel$PushUrl;)Z',
        'createDirectPlayResult(Ljava/lang/String;'
        'Lcom/github/tvbox/osc/viewmodel/SourceViewModel$PushUrl;'
        'Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;)Lorg/json/JSONObject;',
        'createPushPlayResult(Ljava/lang/String;'
        'Lcom/github/tvbox/osc/viewmodel/SourceViewModel$PushUrl;'
        'Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;)Lorg/json/JSONObject;',
        'createPushDetail(Ljava/lang/String;Ljava/lang/String;)'
        'Lcom/github/tvbox/osc/bean/AbsXml;',
        'createPushUrl(Ljava/lang/String;)Lcom/github/tvbox/osc/viewmodel/SourceViewModel$PushUrl;',
        'parsePushUrl(Ljava/lang/String;)Lcom/github/tvbox/osc/viewmodel/SourceViewModel$PushUrl;',
        'decodePushUrl(Ljava/lang/String;)Ljava/lang/String;',
        'getFixUrl(Ljava/lang/String;)Ljava/lang/String;',
        'getFixUrl(Ljava/lang/String;J)Ljava/lang/String;',
        'getFixUrlDirect(Ljava/lang/String;)Ljava/lang/String;',
        'containsHttpPushUrl(Ljava/lang/String;)Z',
        'isHttpPushUrl(Ljava/lang/String;)Z',
        'isCastPushUrl(Ljava/lang/String;)Z',
        'isDirectPushVideo(Ljava/lang/String;)Z',
        'isPushFallback(Ljava/lang/String;Lcom/github/tvbox/osc/bean/SourceBean;)Z',
        'shouldDirectPlay(Lcom/github/tvbox/osc/bean/SourceBean;Ljava/lang/String;)Z',
        'shouldSniffPushUrl(Ljava/lang/String;)Z',
    },
    VM + 'SourceViewModel$PushUrl': {'<init>()V'},
    VM + 'SourceViewModel$21': {
        '<init>(Lcom/github/tvbox/osc/viewmodel/SourceViewModel;'
        'Lcom/github/tvbox/osc/bean/SourceBean;Ljava/lang/String;Ljava/lang/String;'
        'Ljava/lang/String;Lcom/github/tvbox/osc/viewmodel/SourceViewModel$PushUrl;'
        'Ljava/lang/String;Ljava/lang/String;IJLorg/json/JSONObject;)V',
        'run()V'},
    VM + 'SourceViewModel$21$1': {
        '<init>(Lcom/github/tvbox/osc/viewmodel/SourceViewModel$21;)V',
        'call()Ljava/lang/String;'},
    VM + 'SourceViewModel$22': {
        '<init>(Lcom/github/tvbox/osc/viewmodel/SourceViewModel;'
        'Lcom/github/tvbox/osc/bean/SourceBean;Ljava/lang/String;'
        'Lcom/github/tvbox/osc/viewmodel/SourceViewModel$PushUrl;'
        'Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;IJLorg/json/JSONObject;)V',
        'convertResponse(Lokhttp3/Response;)Ljava/lang/String;',
        'onError(Lcom/lzy/okgo/model/Response;)V',
        'onSuccess(Lcom/lzy/okgo/model/Response;)V'},
    VM + 'SourceViewModel$23': {
        '<init>(Lcom/github/tvbox/osc/viewmodel/SourceViewModel;ILorg/json/JSONObject;)V',
        'run()V'},
    VM + 'SourceViewModel$24': {
        '<init>(Lcom/github/tvbox/osc/viewmodel/SourceViewModel;'
        'Ljava/lang/String;Ljava/lang/String;)V',
        'call()Ljava/lang/String;'},
}

# Mirrors PlayHarness.TARGET_CLASSES / LIBRARY_CLASSES / SHADOWED_CLASSES.
TARGET_CLASSES = (
    'com.github.tvbox.osc.viewmodel.SourceViewModel',
    'com.github.tvbox.osc.viewmodel.SourceViewModel$21',
    'com.github.tvbox.osc.viewmodel.SourceViewModel$21$1',
    'com.github.tvbox.osc.viewmodel.SourceViewModel$22',
    'com.github.tvbox.osc.viewmodel.SourceViewModel$23',
    'com.github.tvbox.osc.viewmodel.SourceViewModel$24',
    'com.github.tvbox.osc.viewmodel.SourceViewModel$PushUrl',
    'com.github.tvbox.osc.util.DefaultConfig',
    'com.github.tvbox.osc.bean.AbsXml',
    'com.github.tvbox.osc.bean.Movie',
    'com.github.tvbox.osc.bean.Movie$Video',
    'com.github.tvbox.osc.bean.Movie$Video$UrlBean',
    'com.github.tvbox.osc.bean.Movie$Video$UrlBean$UrlInfo',
    'com.github.tvbox.osc.bean.Movie$Video$UrlBean$UrlInfo$InfoBean',
    'com.github.tvbox.osc.bean.SourceBean',
)
LIBRARY_CLASSES = ('com.google.gson.Gson',)
SHADOWED_CLASSES = (
    'com.github.tvbox.osc.util.thunder.Thunder',
    'com.github.tvbox.osc.util.thunder.Thunder$ThunderCallback',
    'com.github.catvod.net.OkHttp',
    'android.net.Uri',
    'com.github.tvbox.osc.api.ApiConfig',
    'com.github.tvbox.osc.util.LOG',
    'com.github.catvod.crawler.Spider',
)

# Each anchor must occur exactly once inside its own method block; the mutant re-assembles
# only the reference tree, so neither input DEX is modified.
PLAY = ('getPlay(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;'
        'Ljava/lang/String;Ljava/lang/String;)V')
PUSH_PLAY = ('createPushPlayResult(Ljava/lang/String;'
             'Lcom/github/tvbox/osc/viewmodel/SourceViewModel$PushUrl;'
             'Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;)Lorg/json/JSONObject;')
MARKED = 'parseMarkedHeaders(Lcom/github/tvbox/osc/viewmodel/SourceViewModel$PushUrl;)Z'
DECODE = 'decodePushUrl(Ljava/lang/String;)Ljava/lang/String;'
NORMALISE = 'normalizePlayerResult(Lorg/json/JSONObject;)Lorg/json/JSONObject;'
MUTANTS = {
    'play-push-scheme': (
        VM + 'SourceViewModel', PLAY,
        '    const-string v3, "push://"',
        '    const-string v3, "push://X"'),
    'play-direct-flag': (
        VM + 'SourceViewModel', PUSH_PLAY,
        '    const-string p3, "\\u76f4\\u8fde"',
        '    const-string p3, "\\u76f4\\u8fdeX"'),
    'push-marked-headers': (
        VM + 'SourceViewModel', MARKED,
        '    const-string p0, "@Headers="',
        '    const-string p0, "@HeadersX="'),
    'push-decode-base64': (
        VM + 'SourceViewModel', DECODE,
        '    const-string p1, "b64:"',
        '    const-string p1, "b64:X"'),
    'player-video-scheme': (
        VM + 'SourceViewModel', NORMALISE,
        '    const-string v4, "video://"',
        '    const-string v4, "videoX://"'),
}

SOURCE_FILES = (
    'host/tests/core_play_check.py',
    'host/tests/core_detail_check.py',
    'host/tests/core_summary_check.py',
    'host/tests/core_sourcelist_check.py',
    'host/tests/core_search_check.py',
    'host/tests/core_sourcebean_check.py',
    'host/tests/compatibility_check.py',
    'host/tests/jvm/FrameFix.java',
    'tools/test_core_play_check.py',
)

SUMMARY = re.compile(r'cases=(\d+) failures=(\d+)')


def source_hashes():
    paths = [ROOT / name for name in SOURCE_FILES]
    paths.extend(sorted(p for p in HARNESS.rglob('*.java')))
    result = {}
    for path in paths:
        require(path.is_file(), 'Missing source for hashing: ' + str(path))
        result[path.relative_to(ROOT).as_posix()] = sha(path)
    return dict(sorted(result.items()))


def validate_origins(report, expected_source, expected_library):
    require(isinstance(report, dict) and report.get('targetOriginsVerified') is True,
            'PlayHarness did not verify target origins')
    require(report.get('libraryOriginVerified') is True,
            'PlayHarness did not verify library origins')
    require(report.get('harnessOriginVerified') is True,
            'PlayHarness did not verify its own shadow origins')
    require(Path(report.get('expectedSourceJar', '')).resolve() == expected_source.resolve(),
            'Harness expected source JAR differs')
    require(Path(report.get('expectedLibraryJar', '')).resolve() == expected_library.resolve(),
            'Harness expected library JAR differs')
    origins = report.get('origins')
    require(isinstance(origins, dict)
            and set(origins) == set(TARGET_CLASSES) | set(LIBRARY_CLASSES),
            'Harness origin class set differs')
    for name in TARGET_CLASSES:
        require(Path(origins[name]).resolve() == expected_source.resolve(),
                'Target origin differs for ' + name)
    for name in LIBRARY_CLASSES:
        require(Path(origins[name]).resolve() == expected_library.resolve(),
                'Library origin differs for ' + name)
    harness = report.get('harnessOrigins')
    require(isinstance(harness, dict) and set(harness) == set(SHADOWED_CLASSES),
            'Shadowed-class set differs')
    for name in SHADOWED_CLASSES:
        location = Path(harness[name]).resolve()
        require(location not in (expected_source.resolve(), expected_library.resolve()),
                'Shadow class resolved into a side JAR: ' + name)
    return True


def compile_harness(runner, work, classpath, json_jar):
    classes = work / 'harness-classes'
    if classes.exists():
        import shutil
        shutil.rmtree(classes)
    classes.mkdir(parents=True)
    sources = sorted(str(path) for path in HARNESS.rglob('*.java'))
    require(sources, 'No B2 harness sources found')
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


def emit_fixtures(runner, classes, library_jar, path):
    code, output = run_java(runner, [runner.tools['java'], '-ea', '-Xmx512m',
                                     '-cp', os.pathsep.join((str(classes), str(library_jar))),
                                     'PlayHarness', '--emit-fixtures', str(path)],
                            'emit-fixtures')
    require(code == 0 and path.is_file(), 'PlayHarness could not emit fixtures: ' + output)
    cases = json.loads(path.read_text(encoding='utf-8'))
    require(isinstance(cases, list) and cases, 'Emitted fixtures must be a non-empty case list')
    return cases


def run_harness(runner, classes, source_jar, library_jar, fixtures, out, label, json_jar,
                expected_source, expected_library, strict=True):
    out.mkdir(parents=True, exist_ok=False)
    result, origins = out / 'observations.json', out / 'origins.json'
    classpath = os.pathsep.join([str(classes), str(source_jar), str(library_jar), str(json_jar)])
    code, output = run_java(runner, [runner.tools['java'], '-ea', '-Xmx512m', '-cp', classpath,
                                     'PlayHarness', str(fixtures), str(result),
                                     str(expected_source), str(expected_library), str(origins)],
                            label)
    summary = SUMMARY.search(output)
    require(summary is not None, label + ' printed no case/failure summary')
    count, failures = int(summary.group(1)), int(summary.group(2))
    require(result.is_file() and origins.is_file(), label + ' output missing')
    observations = json.loads(result.read_text(encoding='utf-8'))
    require(isinstance(observations, list), label + ' result is not a case list')
    validate_origins(json.loads(origins.read_text(encoding='utf-8')),
                     expected_source, expected_library)
    if strict and (failures or code != 0):
        detail = [line for line in output.splitlines() if line.startswith('FAIL ')]
        raise ValueError(label + ' self-check failed: ' + str(failures) + ' of ' + str(count)
                         + ' cases; first failures: ' + repr(detail[:5]))
    return observations, dict(cases=count, failures=failures), code


def assertion_count(cases):
    total = 0
    for case in cases:
        total += len(case.get('expect') or {})
        total += len(case.get('eventsContain') or [])
        total += len(case.get('eventsExclude') or [])
        total += len(case.get('requestsContain') or [])
    return total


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


def recorded_items(observation, groups, flat):
    """Count a thread-role split field, falling back to the pre-split flat list.

    Observations written before the split carry one flat `events` / `requests` list; the
    report keeps summarising those correctly instead of silently counting zero.
    """
    present = [observation.get(group) for group in groups if observation.get(group) is not None]
    if present:
        return sum(len(items) for items in present)
    return len(observation.get(flat) or [])


def case_rows(cases, reference, candidate):
    return [dict(name=case['name'], entry=case['entry'],
                 identical=reference[index] == candidate[index],
                 postValueCount=reference[index].get('postValueCount'),
                 events=recorded_items(reference[index], ('events.main', 'events.pool'), 'events'),
                 requests=recorded_items(reference[index],
                                         ('requestsMain', 'requestsPool'), 'requests'))
            for index, case in enumerate(cases)]


def run_stability(runner, classes, fixture, work, reference, jars, library_jar, json_jar,
                  rounds=5):
    """Replay each side `rounds` times; all observation files must be byte-identical.

    A single differential replay passing proves the two DEX builds agree once, not that
    they always agree.  This stage keeps every observation on disk as the evidence.
    """
    directory = work / 'stability'
    directory.mkdir(parents=True, exist_ok=False)
    files = []
    for side, jar in jars:
        for round_ in range(1, rounds + 1):
            label = 'stability-%s-%d' % (side, round_)
            observations, summary, _ = run_harness(
                runner, classes, jar, library_jar, fixture, directory / label, label,
                json_jar, jar, library_jar)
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
                command='java -ea -Xmx512m -cp <harness-classes>:<side.jar>:<libraries.jar>'
                        ' PlayHarness <fixtures.json> '
                        '<stability>/<side>-<n>/observations.json <side.jar> <libraries.jar>',
                files=files)


def build_mutant(runner, reference_tree, kind, directory):
    owner, method, old, new = MUTANTS[kind]
    require(owner in reference_tree, 'Mutation owner missing: ' + kind)
    text = reference_tree[owner]
    blocks = base._method_blocks(text)
    require(method in blocks, 'Mutation method missing: ' + kind)
    require(blocks[method].count(old) == 1, 'Mutation anchor is not unique: ' + kind)
    tree = dict(reference_tree)
    tree[owner] = text.replace(blocks[method], blocks[method].replace(old, new, 1), 1)
    require(tree[owner] != text, 'Mutation did not change the tree: ' + kind)
    directory.mkdir(parents=True, exist_ok=False)
    smali_dir = directory / 'smali'
    for name, body in tree.items():
        path = smali_dir / (name + '.smali')
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding='utf-8')
    dex = directory / 'mutant.dex'
    runner.run([runner.tools['smali'], 'assemble', str(smali_dir), '-o', str(dex), '-j', '1'],
               'mutant-smali-' + kind)
    converted = directory / 'converted.jar'
    runner.run([runner.tools['bash'], runner.tools['dex2jar'], '--force', '-o', str(converted),
                str(dex)], 'mutant-dex2jar-' + kind)
    require(not list(directory.glob('*error*.zip')), 'dex2jar error archive: ' + kind)
    return dex, runner.run_frame(converted, directory / 'actual.jar')


def load_settings(config=None):
    spec = importlib.util.spec_from_file_location('detail_build', ROOT / 'tools/build.py')
    build = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(build)
    return build.load_settings(config)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reference-core', required=True, type=Path)
    parser.add_argument('--candidate-core', type=Path)
    parser.add_argument('--work', required=True, type=Path)
    parser.add_argument('--report', required=True, type=Path)
    parser.add_argument('--config', type=Path)
    parser.add_argument('--negatives', action='store_true')
    parser.add_argument('--expected-reference-sha256')
    args = parser.parse_args(argv)
    reference_dex = args.reference_core.resolve()
    candidate_dex = (args.candidate_core or args.reference_core).resolve()
    work, report_path = args.work.resolve(), args.report.resolve()
    base.validate_locations(reference_dex, candidate_dex, work, report_path)
    report = base.initial_report()
    report['sourceHashes'] = source_hashes()
    report['boundaries'] = [
        'Each side is fully disassembled, reassembled, dex2jar-converted and frame-fixed'
        ' from its own Core DEX at class version 49 (inferencing verifier, no StackMapTable).',
        'SourceViewModel, its $21/$21$1/$22/$23/$24/$PushUrl classes, DefaultConfig and the'
        ' beans report that side JAR as CodeSource; Gson reports the APK library JAR.',
        'Thunder, catvod OkHttp, Android Uri, ApiConfig, LOG and Spider are harness shadows,'
        ' proven NOT to load from either JAR; Android/LiveData/OkGo/Hawk are doubles from'
        ' host/tests/core_sourcelist_jvm.',
        'Fixtures and expectations are frozen inside PlayHarness; Python additionally'
        ' requires every observation to be identical between the two DEX builds.',
        'Events are grouped by thread role (events.main / events.pool) and compared per'
        ' group; the flat cross-thread arrival order is a race and is never compared.',
        'Recorded HTTP traffic is split the same way (requestsMain / requestsPool); each'
        ' group is one thread\'s exact ordered list and both are compared.',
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
        reference_sha, candidate_sha, apk_sha = sha(reference_dex), sha(candidate_dex), sha(apk)
        report.update(referenceDexSha256=reference_sha, candidateDexSha256=candidate_sha,
                      dependencyApkSha256=apk_sha)
        require(reference_sha == (args.expected_reference_sha256 or REFERENCE_SHA),
                'Reference core DEX is not the B2-verified baseline')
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
        reference_core = search.convert_dex(runner, reference_dex, work / 'reference-core',
                                            'reference')
        candidate_core = search.convert_dex(runner, candidate_dex, work / 'candidate-core',
                                            'candidate')
        report['batchBinding'] = base.structural_binding(
            reference_core['tree'], candidate_core['tree'], PLAY_OWNERS)
        provided = set(reference_core['tree']) | set(candidate_core['tree'])
        libraries = search.extract_libraries(runner, apk, work / 'libraries', provided)
        reference_jar = work / 'reference-core' / 'actual.jar'
        candidate_jar = work / 'candidate-core' / 'actual.jar'
        library_jar = Path(libraries['jar'])
        for label, core, expected_jar in (('reference', reference_core, reference_jar),
                                          ('candidate', candidate_core, candidate_jar)):
            require(Path(core['jar']).resolve() == expected_jar.resolve(),
                    label + ' replay uses a different JAR than its converted DEX')
        json_jar = Path(settings['libraries']['json']).resolve()
        classes = compile_harness(runner, work,
                                  os.pathsep.join((str(library_jar), str(reference_jar))), json_jar)
        fixture = work / 'fixtures.json'
        cases = emit_fixtures(runner, classes, library_jar, fixture)
        reference, ref_summary, _ = run_harness(
            runner, classes, reference_jar, library_jar, fixture, work / 'reference',
            'replay-reference', json_jar, reference_jar, library_jar)
        candidate, cand_summary, _ = run_harness(
            runner, classes, candidate_jar, library_jar, fixture, work / 'candidate',
            'replay-candidate', json_jar, candidate_jar, library_jar)
        failures = compare(cases, reference, candidate)
        assertions = assertion_count(cases) + len(cases)
        report.update(caseCount=len(cases), assertionCount=assertions, fixtureSha256=sha(fixture),
                      failures=failures,
                      replays={
                          'reference': dict(dexSha256=reference_sha, jarSha256=sha(reference_jar),
                                            harnessFailures=ref_summary['failures'],
                                            targetOriginsVerified=True),
                          'candidate': dict(dexSha256=candidate_sha, jarSha256=sha(candidate_jar),
                                            harnessFailures=cand_summary['failures'],
                                            targetOriginsVerified=True)},
                      cases=case_rows(cases, reference, candidate))
        report['stability'] = run_stability(
            runner, classes, fixture, work, reference,
            (('reference', reference_jar), ('candidate', candidate_jar)),
            library_jar, json_jar)
        if args.negatives:
            controls = []
            for kind in MUTANTS:
                directory = work / ('mutant-' + kind)
                _, mutant_jar = build_mutant(runner, reference_core['tree'], kind, directory)
                observed, mutant_summary, _ = run_harness(
                    runner, classes, mutant_jar, library_jar, fixture, directory / 'run',
                    'replay-mutant-' + kind, json_jar, mutant_jar, library_jar, strict=False)
                diverged = [cases[index]['name'] for index in range(len(cases))
                            if observed[index] != reference[index]]
                require(diverged, 'Negative control survived: ' + kind)
                controls.append(dict(name=kind, detected=True,
                                     harnessFailures=mutant_summary['failures'],
                                     divergedCount=len(diverged),
                                     divergedCases=diverged[:6]))
            report['negativeControls'] = controls
        report['status'] = 'FAIL' if failures else 'PASS'
        require(not failures, 'B3 replay regression: ' + str(len(failures))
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
