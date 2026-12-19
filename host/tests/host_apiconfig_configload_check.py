#!/usr/bin/env python3
"""Dual-DEX JVM replay of the host ApiConfig B5e config-loading seam.

Reference: the B5d-verified host20 primary DEX (609a159e...).  Candidate: the same host20
build with the B5e host batch added, so the eight config-loading methods differ by
construction and the two anonymous fetch callbacks (ApiConfig$1, ApiConfig$2) are replaced
by named inner classes.  Both sides are disassembled, and the ApiConfig owner plus its
nested types are sliced back out of each side's own DEX, converted with dex2jar and
frame-fixed into a JAR; the harness proves that ApiConfig's CodeSource is that JAR.  Gson
comes from the pinned own host APK library JAR; every other helper the eight methods touch
is a deterministic double compiled into the harness class directory (Hawk, LOG, MD5,
FileUtils, LocalConfigSources, TextUtils, Base64, DefaultConfig, OkGoHelper, ProxyRule,
ParseBean, IJKCode, SourceBean, LiveChannelItem/Group, TxtSubscribe, JarLoader, JsLoader,
pyLoader, ExecutionGuard, Handler/Looper, Activity and the config helpers the constructor
calls), so they shadow the JARs there and record every call.

`loadConfig` and `loadLiveConfig` hand their fetch callback to the still-sealed
`fetchConfigAsync`, which posts a runnable to `configLoadExecutor`.  The harness replaces
that field with a recording executor that never runs the runnable (so no OkHttp request
happens) and reads the callback out of the captured runnable to drive its success/error
branches; both sides keep the same sealed ApiConfig$3.  Fixtures are frozen inside
ApiConfigConfigLoadHarness, so the reference and the candidate DEX are judged by the same
contract, and this gate additionally requires every observation to be byte-identical
between the two builds, replays each side five times, and mutates only the disassembled
reference tree for its negative controls.  No Android device, network, player or plugin is
executed.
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
HARNESS = HERE / 'host_apiconfig_configload_jvm'
OWNER = 'com/github/tvbox/osc/api/ApiConfig'
REFERENCE_SHA = '609a159e8aaeec7098754a03683b0945048f6ba39ef4f2284780142fae51baa7'
HARNESS_MAIN = 'ApiConfigConfigLoadHarness'

B5E_METHODS = {
    OWNER: {
        'loadConfig(ZLcom/github/tvbox/osc/api/ApiConfig$LoadConfigCallback;'
        'Landroid/app/Activity;)V',
        'loadLiveConfig(ZLcom/github/tvbox/osc/api/ApiConfig$LoadConfigCallback;)V',
        'getCSP(Lcom/github/tvbox/osc/bean/SourceBean;)Lcom/github/catvod/crawler/Spider;',
        'getPyCSP(Ljava/lang/String;)Lcom/github/catvod/crawler/Spider;',
        'getJsCSP(Ljava/lang/String;)Lcom/github/catvod/crawler/Spider;',
        'getLiveCSP(Ljava/lang/String;)Lcom/github/catvod/crawler/Spider;',
        'setNodeSpiderFactory(Lcom/github/tvbox/osc/api/ApiConfig$NodeSpiderFactory;)V',
        'getParseBeanList()Ljava/util/List;',
    },
}
ADDED = {
    'com/github/tvbox/osc/api/ApiConfig$ConfigLoadCallbackImpl',
    'com/github/tvbox/osc/api/ApiConfig$LiveConfigLoadCallbackImpl',
}
RETIRED = {
    'com/github/tvbox/osc/api/ApiConfig$1',
    'com/github/tvbox/osc/api/ApiConfig$2',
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
    'android.app.Activity',
    'android.content.Context',
    'android.os.Handler',
    'android.os.Looper',
    'android.text.TextUtils',
    'android.util.Base64',
    'com.github.catvod.crawler.JarLoader',
    'com.github.catvod.crawler.JsLoader',
    'com.github.catvod.crawler.Spider',
    'com.github.catvod.crawler.pyLoader',
    'com.github.catvod.crawler.python.IPyLoader',
    'com.github.tvbox.osc.base.App',
    'com.github.tvbox.osc.bean.IJKCode',
    'com.github.tvbox.osc.bean.LiveChannelGroup',
    'com.github.tvbox.osc.bean.LiveChannelItem',
    'com.github.tvbox.osc.bean.LiveSettingGroup',
    'com.github.tvbox.osc.bean.LiveSettingItem',
    'com.github.tvbox.osc.bean.ParseBean',
    'com.github.tvbox.osc.bean.ProxyRule',
    'com.github.tvbox.osc.bean.SourceBean',
    'com.github.tvbox.osc.player.MediaUriResolver',
    'com.github.tvbox.osc.security.ExecutionGuard',
    'com.github.tvbox.osc.server.ControlManager',
    'com.github.tvbox.osc.util.AES',
    'com.github.tvbox.osc.util.AdBlocker',
    'com.github.tvbox.osc.util.DefaultConfig',
    'com.github.tvbox.osc.util.FileUtils',
    'com.github.tvbox.osc.util.HistoryHelper',
    'com.github.tvbox.osc.util.LOG',
    'com.github.tvbox.osc.util.LocalConfigSources',
    'com.github.tvbox.osc.util.M3u8',
    'com.github.tvbox.osc.util.MD5',
    'com.github.tvbox.osc.util.OkGoHelper',
    'com.github.tvbox.osc.util.RegexUtils',
    'com.github.tvbox.osc.util.VideoParseRuler',
    'com.github.tvbox.osc.util.WebSniffRules',
    'com.github.tvbox.osc.util.live.TxtSubscribe',
    'com.github.tvbox.osc.viewmodel.SourceViewModel',
    'com.orhanobut.hawk.Hawk',
    'org.json.JSONObject',
)

MUTANTS = {
    'load-config-api-key': (
        OWNER, 'loadConfig(ZLcom/github/tvbox/osc/api/ApiConfig$LoadConfigCallback;'
        'Landroid/app/Activity;)V',
        '    const-string v0, "api_url"',
        '    const-string v0, "api_urlX"'),
    'load-config-error-code': (
        OWNER, 'loadConfig(ZLcom/github/tvbox/osc/api/ApiConfig$LoadConfigCallback;'
        'Landroid/app/Activity;)V',
        '    const-string p0, "-1"',
        '    const-string p0, "-1X"'),
    'load-live-config-key': (
        OWNER, 'loadLiveConfig(ZLcom/github/tvbox/osc/api/ApiConfig$LoadConfigCallback;)V',
        '    const-string v0, "live_api_url"',
        '    const-string v0, "live_api_urlX"'),
    'load-live-config-log': (
        OWNER, 'loadLiveConfig(ZLcom/github/tvbox/osc/api/ApiConfig$LoadConfigCallback;)V',
        '    const-string v0, "echo-load live config "',
        '    const-string v0, "echo-load live config X"'),
    'get-csp-js': (
        OWNER, 'getCSP(Lcom/github/tvbox/osc/bean/SourceBean;)'
        'Lcom/github/catvod/crawler/Spider;',
        '    const-string v2, ".js"',
        '    const-string v2, ".jsX"'),
    'get-csp-js-query': (
        OWNER, 'getCSP(Lcom/github/tvbox/osc/bean/SourceBean;)'
        'Lcom/github/catvod/crawler/Spider;',
        '    const-string v2, ".js?"',
        '    const-string v2, ".js?X"'),
    'get-js-csp-ext': (
        OWNER, 'getJsCSP(Ljava/lang/String;)Lcom/github/catvod/crawler/Spider;',
        '    const-string v1, ""',
        '    const-string v1, "X"'),
    'get-live-csp-js': (
        OWNER, 'getLiveCSP(Ljava/lang/String;)Lcom/github/catvod/crawler/Spider;',
        '    const-string v0, ".js"',
        '    const-string v0, ".jsX"'),
}

SOURCE_FILES = (
    'host/tests/host_apiconfig_configload_check.py',
    'host/tests/host_apiconfig_materialize_check.py',
    'host/tests/core_sourcebean_check.py',
    'host/tests/core_sourcelist_check.py',
    'host/tests/core_search_check.py',
    'host/tests/compatibility_check.py',
    'host/tests/jvm/FrameFix.java',
    'tools/test_host_apiconfig_configload_check.py',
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
    """The candidate must differ from its baseline only in the planned bodies, plus the
    declared class-set delta (the named callbacks that replace the anonymous ones)."""
    planned = {key: set(value) for key, value in planned.items()}
    before, after = set(reference_tree), set(candidate_tree)
    require(after - before == ADDED, 'Candidate added classes differ from the plan: '
            + repr(sorted((after - before) ^ ADDED)))
    require(before - after == RETIRED, 'Candidate retired classes differ from the plan: '
            + repr(sorted((before - after) ^ RETIRED)))
    changed = []
    for owner in sorted(before - RETIRED):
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
            'addedClasses': sorted(ADDED),
            'retiredClasses': sorted(RETIRED),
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

    config_url = 'http://cfg.test/api.json'
    live_url = 'http://cfg.test/live.json'
    fetch = ['execute:com.github.tvbox.osc.api.ApiConfig$3']

    require_case('load-config-empty',
                 lambda r: r['callbackCalls'] == ['error:-1']
                 and r['hawkCalls'] == ['get:api_url'] and r['executorCalls'] == [],
                 'fail fast when no api url is stored')
    require_case('load-config-cached',
                 lambda r: r['callbackCalls'] == ['success'] and r['executorCalls'] == []
                 and r['md5Calls'] == ['encode:' + config_url, 'md5:' + config_url]
                 and r['localCalls'] == ['isManaged:' + config_url],
                 'parse the cached config without fetching')
    require_case('load-config-fetch',
                 lambda r: r['executorCalls'] == fetch and r['callbackCalls'] == []
                 and r['md5Calls'] == ['encode:' + config_url, 'md5:' + config_url],
                 'hand the fetch to the config executor')
    require_case('load-config-callback-success',
                 lambda r: r['callbackCalls'] == ['success']
                 and r['fileCalls'] == ['saveCache:0313c6a6a50e7bb52560eddaa0b5a685:60'],
                 'parse the fetched body, cache it and report success')
    require_case('load-config-callback-switched',
                 lambda r: r['callbackCalls'] == ['error:接口已切换'],
                 'refuse a body that arrives after the api url moved on')
    require_case('load-config-callback-switch-api',
                 lambda r: r['callbackCalls'] == ['error:配置解析失败'],
                 'take the api-collection switch branch of the fetch callback')
    require_case('load-config-callback-error',
                 lambda r: r['callbackCalls'] == ['error:拉取配置失败\ntimeout'],
                 'report a fetch failure with the message')
    require_case('load-config-callback-error-cached',
                 lambda r: r['callbackCalls'] == ['success']
                 and r['executorCalls'] == fetch,
                 'fall back to the cached config when the fetch fails')
    require_case('load-live-config-empty',
                 lambda r: r['callbackCalls'] == ['error:-1']
                 and r['hawkCalls'] == ['get:live_api_url', 'get:api_url'],
                 'fail fast when neither live nor api url is stored')
    require_case('load-live-config-fetch',
                 lambda r: r['executorCalls'] == fetch
                 and r['logs'] == ['i:echo-load live config ' + live_url],
                 'log and hand the live fetch to the config executor')
    require_case('load-live-config-cached',
                 lambda r: r['callbackCalls'] == ['success'] and r['executorCalls'] == []
                 and r['state']['loadedLiveConfigUrl'] == live_url
                 and r['state']['liveChannelGroupCount'] == 1,
                 'parse the cached live config without fetching')
    require_case('load-live-config-callback-success',
                 lambda r: r['callbackCalls'] == ['success']
                 and r['fileCalls'] == ['saveCache:c0a268668abdfb41dec5d2e4f79d525f:127']
                 and r['state']['loadedLiveConfigUrl'] == live_url,
                 'parse the fetched live body, cache it and report success')
    require_case('load-live-config-callback-success-bad',
                 lambda r: r['callbackCalls'] == ['error:直播配置解析失败']
                 and r['state']['loadedLiveConfigUrl'] == '',
                 'reject a live body that yields no channel group')
    require_case('load-live-config-callback-error',
                 lambda r: r['callbackCalls'] == ['error:直播配置拉取失败\ntimeout'],
                 'report a live fetch failure with the message')
    require_case('load-live-config-callback-error-cached',
                 lambda r: r['callbackCalls'] == ['success']
                 and r['state']['loadedLiveConfigUrl'] == live_url,
                 'fall back to the cached live config when the fetch fails')
    require_case('load-live-config-callback-error-managed',
                 lambda r: r['callbackCalls'] == ['error:直播配置拉取失败\ntimeout']
                 and r['state']['loadedLiveConfigUrl'] == '',
                 'skip the cache for a managed local live source')
    require_case('get-csp-node',
                 lambda r: r['result'] == 'true' and r['nodeCalls'] == ['create:k'],
                 'route a node source to the node spider factory')
    require_case('get-csp-js',
                 lambda r: r['result'] == 'false'
                 and r['jsLoaderCalls'] == ['getSpider:k|http://a.test/a.js|ext|jar'],
                 'route a js source to the quickjs loader')
    require_case('get-csp-js-query',
                 lambda r: r['jsLoaderCalls'] == ['getSpider:k|http://a.test/a.js?v=1|ext|jar'],
                 'route a js source with a query to the quickjs loader')
    require_case('get-csp-jar',
                 lambda r: r['jarLoaderCalls'] == ['getSpider:k|http://a.test/a.jar|ext|jar'],
                 'route any other source to the jar loader')
    require_case('get-js-csp',
                 lambda r: r['jsLoaderCalls'] == ['getSpider:ec817d7c6b23093cc72005b0e2fc4ade|'
                                                   'http://a.test/live.js||']
                 and r['state']['currentLiveSpider'] == 'http://a.test/live.js'
                 and r['md5Calls'] == ['md5:http://a.test/live.js'],
                 'build a quickjs live spider')
    require_case('get-live-csp-js',
                 lambda r: r['jsLoaderCalls'] == ['getSpider:ec817d7c6b23093cc72005b0e2fc4ade|'
                                                   'http://a.test/live.js||']
                 and r['state']['currentLiveSpider'] == 'http://a.test/live.js',
                 'dispatch a .js live url to the quickjs loader')
    require_case('parse-bean-list', lambda r: r['result'] == '1',
                 'expose the parse bean list')
    require_case('set-node-factory', lambda r: r['result'] == 'true',
                 'store the node spider factory')
    return {'sanityCases': len(rows), 'sanityChecks': len(checks) + 22}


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
        report['batchBinding'] = structural_binding(reference_tree, candidate_tree, B5E_METHODS)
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
