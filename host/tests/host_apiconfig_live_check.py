#!/usr/bin/env python3
"""Dual-DEX JVM replay of the host ApiConfig B5c2 live-config materialisation seam.

Reference: the B5c1-verified host20 primary DEX (2b736039...).  Candidate: the same host20
build with the B5c2 host batch added, so the twelve live-config materialisation methods
differ by construction.  Both sides are disassembled, and the ApiConfig owner plus its
nested types are sliced back out of each side's own DEX, converted with dex2jar and
frame-fixed into a JAR; the harness proves that ApiConfig's CodeSource is that JAR.  Gson
comes from the pinned own host APK library JAR; every other helper the twelve methods
touch is a deterministic double compiled into the harness class directory (Hawk, LOG,
TextUtils, Base64, DefaultConfig, LiveSettingGroup/Item, LiveChannelGroup, Handler/Looper
and the config helpers the constructor calls), so they shadow the JARs there and record
every call.  `parseLiveJson` calls the still-sealed `loadLiveApi`, which executes
identically on both sides from the side JAR; fixtures only exercise its type "0" path.

Fixtures are frozen inside ApiConfigLiveHarness, so the reference and the candidate DEX are
judged by the same contract, and this gate additionally requires every observation to be
byte-identical between the two builds, replays each side five times, and mutates only the
disassembled reference tree for its negative controls.  No Android device, network, player,
plugin or live-config loader is executed.

Frame policy: both sides are converted with FrameFix's `interface-static` mode (class
version 49, no StackMapTable).  The harness runs with `-noverify`: ApiConfig references
Android and plugin types that are deliberately absent from the harness classpath, while
every executed path still resolves its classes at run time.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import core_search_check as search  # noqa: E402
import core_sourcelist_check as base  # noqa: E402
import host_apiconfig_materialize_check as materialize  # noqa: E402

require, sha = search.require, search.sha
HARNESS = HERE / 'host_apiconfig_live_jvm'
OWNER = 'com/github/tvbox/osc/api/ApiConfig'
REFERENCE_SHA = '2b736039321008b95b91bd3f644dae4d593b26566171132f6809123dc651c044'
HARNESS_MAIN = 'ApiConfigLiveHarness'

B5C2_METHODS = {
    OWNER: {
        'initLiveSettings()V',
        'refreshLiveApiHistoryItems()V',
        'parseLiveSites(Lcom/google/gson/JsonObject;)V',
        'parseLiveJson(Ljava/lang/String;Ljava/lang/String;)V',
        'liveSite(Ljava/lang/String;)Lcom/google/gson/JsonObject;',
        'hasLiveConfigResult()Z',
        'isLiveJsonContent(Ljava/lang/String;)Z',
        'isLiveSpiderApi(Ljava/lang/String;)Z',
        'getLiveConnectTimeoutSeconds()I',
        'getLiveGroupIndexKey()Ljava/lang/String;',
        'getLiveGroupIndex()I',
        'setLiveGroupIndex(I)V',
    },
}
TARGET_CLASSES = (
    'com.github.tvbox.osc.api.ApiConfig',
)
LIBRARY_CLASSES = (
    'com.google.gson.Gson',
    'com.google.gson.JsonObject',
    'com.google.gson.JsonArray',
    'com.google.gson.JsonElement',
    'com.google.gson.JsonParser',
)
SHADOWED_CLASSES = (
    'com.github.tvbox.osc.util.LOG',
    'com.github.tvbox.osc.util.DefaultConfig',
    'com.github.tvbox.osc.util.AdBlocker',
    'com.github.tvbox.osc.util.OkGoHelper',
    'com.github.tvbox.osc.util.VideoParseRuler',
    'com.github.tvbox.osc.util.WebSniffRules',
    'com.github.tvbox.osc.viewmodel.SourceViewModel',
    'com.github.tvbox.osc.bean.LiveSettingGroup',
    'com.github.tvbox.osc.bean.LiveSettingItem',
    'com.github.tvbox.osc.bean.LiveChannelGroup',
    'com.orhanobut.hawk.Hawk',
    'android.os.Handler',
    'android.os.Looper',
    'android.text.TextUtils',
    'android.util.Base64',
)

MUTANTS = {
    'init-settings-ratio': (
        OWNER, 'initLiveSettings()V',
        '    const-string v5, "16:9"',
        '    const-string v5, "16:9X"'),
    'parse-sites-key': (
        OWNER, 'parseLiveSites(Lcom/google/gson/JsonObject;)V',
        '    const-string v1, "key"',
        '    const-string v1, "keyX"'),
    'parse-json-lives-key': (
        OWNER, 'parseLiveJson(Ljava/lang/String;Ljava/lang/String;)V',
        '    const-string v0, "lives"',
        '    const-string v0, "livesX"'),
    'parse-json-hosts-key': (
        OWNER, 'parseLiveJson(Ljava/lang/String;Ljava/lang/String;)V',
        '    const-string p1, "hosts"',
        '    const-string p1, "hostsX"'),
    'live-json-bom': (
        OWNER, 'isLiveJsonContent(Ljava/lang/String;)Z',
        '    const-string p1, "\\ufeff"',
        '    const-string p1, "\\ufeffX"'),
    'live-spider-py': (
        OWNER, 'isLiveSpiderApi(Ljava/lang/String;)Z',
        '    const-string p0, ".py"',
        '    const-string p0, ".pyX"'),
    'timeout-key': (
        OWNER, 'getLiveConnectTimeoutSeconds()I',
        '    const-string v1, "live_connect_timeout"',
        '    const-string v1, "live_connect_timeoutX"'),
    'history-key': (
        OWNER, 'refreshLiveApiHistoryItems()V',
        '    const-string v2, "live_api_history"',
        '    const-string v2, "live_api_historyX"'),
}

SOURCE_FILES = (
    'host/tests/host_apiconfig_live_check.py',
    'host/tests/host_apiconfig_materialize_check.py',
    'host/tests/core_sourcebean_check.py',
    'host/tests/core_sourcelist_check.py',
    'host/tests/core_search_check.py',
    'host/tests/compatibility_check.py',
    'host/tests/jvm/FrameFix.java',
    'tools/test_host_apiconfig_live_check.py',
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


def load_settings(config=None):
    spec = importlib.util.spec_from_file_location('host_build', ROOT / 'tools/build.py')
    build = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(build)
    return build.load_settings(config)


def structural_binding(reference_tree, candidate_tree, planned):
    """The candidate must differ from its baseline only in the planned method bodies."""
    planned = {key: set(value) for key, value in planned.items()}
    require(set(reference_tree) == set(candidate_tree),
            'Candidate class set differs from the reference baseline')
    changed = []
    for owner in sorted(reference_tree):
        old, new = reference_tree[owner], candidate_tree[owner]
        if old == new:
            require(owner not in planned, 'Planned owner is unchanged: ' + owner)
            continue
        require(owner in planned, 'Unplanned owner changed in candidate: ' + owner)
        old_rows, new_rows = _method_blocks(old), _method_blocks(new)
        require(sorted(old_rows) == sorted(new_rows), 'Owner method set changed: ' + owner)
        differing = sorted(name for name in old_rows if old_rows[name] != new_rows[name])
        require(differing == sorted(planned[owner]),
                'Changed methods differ for ' + owner + ': ' + repr(differing))
        changed.append(owner)
    require(set(changed) == set(planned), 'Changed owner set differs from plan')
    return {'changedOwners': changed,
            'changedMethodCount': sum(len(rows) for rows in planned.values()),
            'nonTargetOwnersByteIdentical': True}


def _method_blocks(text):
    blocks = {}
    for match in re.finditer(r'^\.method [^\n]* ([^ \n]+)\n.*?^\.end method[ \t]*$', text,
                             re.M | re.S):
        blocks[match.group(1)] = match.group()
    return blocks


def validate_origins(report, expected_source, expected_library):
    require(isinstance(report, dict) and report.get('targetOriginsVerified') is True,
            'ApiConfigLoaderHarness did not verify target origins')
    require(report.get('libraryOriginVerified') is True,
            'ApiConfigLoaderHarness did not verify library origins')
    require(report.get('harnessOriginVerified') is True,
            'ApiConfigLoaderHarness did not verify its own origin')
    for name, expected in (('expectedSourceJar', expected_source),
                           ('expectedLibraryJar', expected_library)):
        require(Path(report.get(name, '')).resolve() == expected.resolve(),
                'Harness ' + name + ' differs')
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
    harness_dir = Path(report.get('harnessClassDir', ''))
    require(str(harness_dir) not in ('', '.'), 'Harness class location is missing')
    require(harness_dir.resolve() not in (expected_source.resolve(), expected_library.resolve()),
            'Harness classes resolve into a side JAR')
    for name, location in harness.items():
        require(Path(location).resolve() == harness_dir.resolve(),
                'Double resolves outside the harness directory: ' + name)
    return True


def compile_harness(runner, work, classpath, json_jar):
    classes = work / 'harness-classes'
    if classes.exists():
        import shutil
        shutil.rmtree(classes)
    classes.mkdir(parents=True)
    sources = sorted(str(path) for path in HARNESS.rglob('*.java'))
    require(sources, 'No B5c2 harness sources found')
    runner.javac(['-cp', os.pathsep.join((classpath, str(json_jar))),
                  '-d', str(classes)] + sources, 'javac-harness')
    for name in TARGET_CLASSES:
        require(not (classes / (name.replace('.', '/') + '.class')).exists(),
                'Target class shadowed in harness: ' + name)
    return classes


def run_java(runner, args, label):
    args = list(map(str, args))
    process = subprocess.run(args, cwd=ROOT, env=runner.env, text=True,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    log = runner.work / 'logs' / (label + '.log')
    log.write_text('$ ' + repr(args) + '\n' + process.stdout + '\n[exit code: '
                   + str(process.returncode) + ']\n')
    runner.commands.append({'label': label, 'exitCode': process.returncode, 'log': str(log)})
    return process.returncode, process.stdout


def emit_fixtures(runner, classes, source_jar, library_jar, path):
    classpath = os.pathsep.join((str(classes), str(source_jar), str(library_jar)))
    code, output = run_java(runner, [runner.tools['java'], '-ea', '-noverify', '-Xmx512m',
                                     '-cp', classpath, HARNESS_MAIN,
                                     '--emit-fixtures', str(path)], 'emit-fixtures')
    require(code == 0 and path.is_file(),
            'ApiConfigLoaderHarness could not emit fixtures: ' + output)
    cases = json.loads(path.read_text(encoding='utf-8'))
    require(isinstance(cases, list) and cases, 'Emitted fixtures must be a non-empty case list')
    return cases


def run_harness(runner, classes, source_jar, library_jar, fixtures, out, label, strict=True):
    out.mkdir(parents=True, exist_ok=False)
    result, origins = out / 'observations.json', out / 'origins.json'
    classpath = os.pathsep.join((str(classes), str(source_jar), str(library_jar)))
    code, output = run_java(runner, [runner.tools['java'], '-ea', '-noverify', '-Xmx512m',
                                     '-cp', classpath, HARNESS_MAIN, str(fixtures),
                                     str(result), str(source_jar), str(library_jar),
                                     str(origins)], label)
    summary = SUMMARY.search(output)
    require(summary is not None, label + ' printed no case/failure summary')
    count, failures = int(summary.group(1)), int(summary.group(2))
    require(result.is_file() and origins.is_file(), label + ' output missing')
    observations = json.loads(result.read_text(encoding='utf-8'))
    require(isinstance(observations, list), label + ' result is not a case list')
    validate_origins(json.loads(origins.read_text(encoding='utf-8')), source_jar, library_jar)
    if strict and (failures or code != 0):
        raise ValueError(label + ' self-check failed: ' + str(failures) + ' of ' + str(count))
    return observations, dict(cases=count, failures=failures), code


def compare(cases, reference, candidate):
    failures = []
    require(len(reference) == len(candidate) == len(cases), 'Replay case counts differ')
    for index, case in enumerate(cases):
        if reference[index] != candidate[index]:
            left, right = reference[index], candidate[index]
            differing = sorted(key for key in set(left) | set(right)
                               if left.get(key) != right.get(key))
            failures.append({'case': case['name'], 'fields': differing})
    return failures


def check_expectations(observations):
    """Sanity checks: the fixtures must actually reach the paths they claim to cover."""
    rows = {row['name']: row for row in observations}
    checks = []

    def require_case(name, predicate, detail):
        require(name in rows, 'Missing case: ' + name)
        require(predicate(rows[name]), 'Case ' + name + ' did not ' + detail)

    require_case('init-live-settings-fresh',
                 lambda r: len(r['state']['liveSettingGroups']) == 7
                 and r['state']['liveSettingGroups'][1][1] == ['默认', '16:9', '4:3', '填充', '原始', '裁剪']
                 and r['state']['liveSettingGroups'][0][1] == [],
                 'build the seven live setting groups')
    require_case('init-live-settings-history',
                 lambda r: r['state']['liveSettingGroups'][6][1] == ['h1', 'h2'],
                 'fill the history group from Hawk')
    require_case('refresh-no-groups',
                 lambda r: r['state']['liveSettingGroups'] == [] and r['hawkCalls'] == [],
                 'stop early when the group list is short')
    require_case('refresh-after-init',
                 lambda r: r['state']['liveSettingGroups'][6][1] == ['h1', 'h2']
                 and r['hawkCalls'] == ['get:live_api_history'],
                 'refresh the history group')
    require_case('parse-live-sites',
                 lambda r: r['state']['liveSiteKeys'] == ['a', 'b', 'site.xyz'],
                 'index the valid live sites')
    require_case('parse-live-sites-none',
                 lambda r: r['state']['liveSiteKeys'] == [],
                 'clear the site map when the document has no sites')
    require_case('parse-live-json',
                 lambda r: r['state']['liveSpider'] == './spider.jar'
                 and r['state']['liveSettingGroups'][5][1] == ['one', '线路2']
                 and r['state']['myHosts'] == {'k1': 'v1', 'k2': 'v2'}
                 and r['state']['liveChannelGroups'] == ['http://127.0.0.1:9978/proxy?do=live'
                         '&type=txt&ext=aHR0cDovL2xpdmUudGVzdC9vbmU=']
                 and 'i:echo-api-live-config-----------load' in r['logs'],
                 'materialise the live document')
    require_case('parse-live-json-no-lives',
                 lambda r: r['state']['liveSettingGroups'][5][1] == []
                 and r['state']['liveChannelGroups'] == []
                 and r['state']['myHosts'] == {'h': '1'},
                 'skip the live api when the document has no lives')
    require_case('parse-live-json-index-clamp',
                 lambda r: r['state']['liveChannelGroups'] == ['http://127.0.0.1:9978/proxy?do=live'
                         '&type=txt&ext=aHR0cDovL2xpdmUudGVzdC9vbmU='],
                 'clamp an out-of-range live group index to zero')
    require_case('parse-live-json-index-used',
                 lambda r: r['state']['liveChannelGroups'] == ['http://127.0.0.1:9978/proxy?do=live'
                         '&type=txt&ext=aHR0cDovL2xpdmUudGVzdC90d28='],
                 'use the stored live group index')
    require_case('live-site-exact',
                 lambda r: r['result'] is not None and 'https://a.test/api' in r['result'],
                 'return the exact live site')
    require_case('live-site-suffix',
                 lambda r: r['result'] is not None and 'https://c.test/api' in r['result'],
                 'return a live site by suffix')
    require_case('live-site-missing',
                 lambda r: 'result' not in r,
                 'return null for an unknown live site')
    require_case('live-site-empty',
                 lambda r: 'result' not in r,
                 'return null for an empty live site key')
    require_case('has-live-config-result-empty', lambda r: r['result'] == 'false',
                 'report no live config result on an empty list')
    require_case('has-live-config-result-group', lambda r: r['result'] == 'true',
                 'report a live config result once a group exists')
    require_case('is-live-json-content-object', lambda r: r['result'] == 'true',
                 'recognise a JSON object body')
    require_case('is-live-json-content-bom', lambda r: r['result'] == 'true',
                 'strip the BOM before testing the body')
    require_case('is-live-json-content-array', lambda r: r['result'] == 'false',
                 'reject a JSON array body')
    require_case('is-live-json-content-null', lambda r: r['result'] == 'false',
                 'reject a null body')
    require_case('is-live-spider-api-py', lambda r: r['result'] == 'true',
                 'recognise a python live spider')
    require_case('is-live-spider-api-jar', lambda r: r['result'] == 'false',
                 'reject a jar live spider')
    require_case('live-connect-timeout-default', lambda r: r['result'] == '10',
                 'default the live connect timeout')
    require_case('live-connect-timeout-set', lambda r: r['result'] == '20',
                 'scale the stored live connect timeout')
    require_case('live-group-index-key-empty', lambda r: r['result'] == 'live_group_index',
                 'fall back to the plain live group index key')
    require_case('live-group-index-key-url',
                 lambda r: r['result'] == 'live_group_index_http://x.test/live.json',
                 'qualify the live group index key with the live api url')
    require_case('live-group-index-default', lambda r: r['result'] == '0',
                 'default the live group index to zero')
    require_case('live-group-index-set', lambda r: r['result'] == '2',
                 'read the stored live group index')
    require_case('set-live-group-index',
                 lambda r: r['state']['hawkStore'].get('live_group_index') == '3',
                 'store the live group index under the plain key')
    return {'sanityCases': len(rows), 'sanityChecks': len(checks) + 29}


def run_stability(runner, classes, fixture, work, reference, sides, library_jar):
    observed = {}
    for index in range(5):
        for name, jar in sides:
            out = work / ('stability-%s-%d' % (name, index))
            rows, _, _ = run_harness(runner, classes, jar, library_jar, fixture, out,
                                     'stability-%s-%d' % (name, index))
            observed[(name, index)] = json.dumps(rows, ensure_ascii=False, sort_keys=True)
    unique = set(observed.values())
    require(len(unique) == 1, 'Stability replays differ: ' + str(len(unique)) + ' distinct results')
    import hashlib
    return {'replaysPerSide': 5, 'totalReplays': len(observed), 'distinctResults': len(unique),
            'sha256': hashlib.sha256(json.dumps(sorted(unique)).encode()).hexdigest()}


def build_mutant(runner, owner_text, reference_jar, kind, directory, library_jar):
    owner, method, old, new = MUTANTS[kind]
    blocks = _method_blocks(owner_text)
    require(method in blocks, 'Mutation method missing: ' + kind)
    require(blocks[method].count(old) == 1, 'Mutation anchor is not unique: ' + kind)
    mutated = owner_text.replace(blocks[method], blocks[method].replace(old, new, 1), 1)
    require(mutated != owner_text, 'Mutation did not change the tree: ' + kind)
    return materialize.convert_single_class(runner, mutated, owner, directory,
                                            'mutant-' + kind, reference_jar,
                                            library_jar, library_jar)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reference-host', required=True, type=Path)
    parser.add_argument('--candidate-host', type=Path)
    parser.add_argument('--work', required=True, type=Path)
    parser.add_argument('--report', required=True, type=Path)
    parser.add_argument('--config', type=Path)
    parser.add_argument('--negatives', action='store_true')
    parser.add_argument('--expected-reference-sha256')
    args = parser.parse_args(argv)
    reference_dex = args.reference_host.resolve()
    candidate_dex = (args.candidate_host or args.reference_host).resolve()
    work, report_path = args.work.resolve(), args.report.resolve()
    base.validate_locations(reference_dex, candidate_dex, work, report_path)
    report = base.initial_report()
    report['sourceHashes'] = source_hashes()
    report['boundaries'] = [
        'Both host DEX inputs are fully disassembled for the binding check; only the'
        ' ApiConfig owner and its nested types are sliced back out of each side into the'
        ' execution JAR, and the harness proves ApiConfig reports that JAR as CodeSource.',
        'Gson reports the pinned own host APK library JAR; every helper the twelve methods'
        ' touch (Hawk, LOG, TextUtils, Base64, DefaultConfig, LiveSettingGroup/Item,'
        ' LiveChannelGroup, Handler/Looper and the config helpers the constructor calls)'
        ' loads from deterministic doubles in the harness directory, which record every call.',
        '`parseLiveJson` calls the still-sealed `loadLiveApi`, which runs identically on both'
        ' sides from the side JAR; fixtures only exercise its type "0" path, which touches no'
        ' player, plugin or network.',
        'The harness runs with -noverify because ApiConfig references Android and plugin'
        ' types that are absent from the harness classpath; every executed path still'
        ' resolves its classes at run time.',
        'Stability: each side is replayed five times and all ten observation files must be'
        ' byte-identical, so a single lucky pass cannot carry the differential verdict.',
        'Negative controls mutate only the disassembled reference tree; neither input DEX'
        ' is modified.  No Android ART, device, network, plugin provider or UI is executed.',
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
                'Reference host DEX is not the B5b-verified host20 baseline')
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
        report['batchBinding'] = structural_binding(reference_tree, candidate_tree, B5C2_METHODS)
        reference_owner = materialize.convert_owner(runner, reference_dex, OWNER,
                                                    work / 'reference-owner', 'reference')
        candidate_owner = materialize.convert_owner(runner, candidate_dex, OWNER,
                                                    work / 'candidate-owner', 'candidate')
        provided = set(reference_tree) | set(candidate_tree)
        libraries = search.extract_libraries(runner, apk, work / 'libraries', provided)
        library_jar = Path(libraries['jar'])
        json_jar = Path(settings['libraries']['json']).resolve()
        classes = compile_harness(runner, work,
                                  os.pathsep.join((str(library_jar),
                                                   str(reference_owner['jar']))), json_jar)
        fixture = work / 'fixtures.json'
        cases = emit_fixtures(runner, classes, reference_owner['jar'], library_jar, fixture)
        reference, ref_summary, _ = run_harness(
            runner, classes, reference_owner['jar'], library_jar, fixture,
            work / 'reference', 'replay-reference')
        candidate, cand_summary, _ = run_harness(
            runner, classes, candidate_owner['jar'], library_jar, fixture,
            work / 'candidate', 'replay-candidate')
        sanity = check_expectations(reference)
        failures = compare(cases, reference, candidate)
        report.update(caseCount=len(cases), fixtureSha256=sha(fixture), failures=failures,
                      sanity=sanity,
                      replays={
                          'reference': dict(dexSha256=reference_sha,
                                            jarSha256=sha(reference_owner['jar']),
                                            harnessFailures=ref_summary['failures'],
                                            targetOriginsVerified=True),
                          'candidate': dict(dexSha256=candidate_sha,
                                            jarSha256=sha(candidate_owner['jar']),
                                            harnessFailures=cand_summary['failures'],
                                            targetOriginsVerified=True)},
                      cases=[{'name': row['name'], 'entry': row['entry'],
                              'result': row.get('result'), 'logs': row.get('logs', []),
                              'state': row.get('state')} for row in reference])
        report['stability'] = run_stability(
            runner, classes, fixture, work, reference,
            (('reference', reference_owner['jar']), ('candidate', candidate_owner['jar'])),
            library_jar)
        if args.negatives:
            controls = []
            for kind in MUTANTS:
                directory = work / ('mutant-' + kind)
                mutant_jar = build_mutant(runner, reference_owner['smali'],
                                          reference_owner['jar'], kind, directory,
                                          library_jar)
                observed, mutant_summary, _ = run_harness(
                    runner, classes, mutant_jar, library_jar, fixture,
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
        require(not failures, 'B5c2 replay regression: ' + str(len(failures))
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
                      'negativeControls': len(report.get('negativeControls', [])),
                      'report': str(report_path)}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
