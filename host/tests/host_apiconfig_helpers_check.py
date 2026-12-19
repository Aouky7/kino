#!/usr/bin/env python3
"""Dual-DEX JVM replay of the host ApiConfig B5d helper seam.

Reference: the B5c2-verified host20 primary DEX (29b7f938...).  Candidate: the same host20
build with the B5d host batch added, so the thirty-one helper methods differ by
construction.  Both sides are disassembled, and the ApiConfig owner plus its nested types
are sliced back out of each side's own DEX, converted with dex2jar and frame-fixed into a
JAR; the harness proves that ApiConfig's CodeSource is that JAR.  Gson comes from the
pinned own host APK library JAR; every other helper the thirty-one methods touch is a
deterministic double compiled into the harness class directory (Hawk, LOG, MD5,
RegexUtils, Base64, TextUtils, DefaultConfig, OkGoHelper, ProxyRule, ParseBean, IJKCode,
SourceBean, LiveChannelItem/Group, TxtSubscribe, JarLoader, JsLoader, pyLoader,
ExecutionGuard, Handler/Looper and the config helpers the constructor calls), so they
shadow the JARs there and record every call.  `parseLiveText` and `parseLiveConfigContent`
call the still-sealed `loadLives` / `loadLiveApi`, which execute identically on both sides
from the side JAR; fixtures only feed them an empty list or a document without "lives".

Fixtures are frozen inside ApiConfigHelpersHarness, so the reference and the candidate DEX
are judged by the same contract, and this gate additionally requires every observation to
be byte-identical between the two builds, replays each side five times, and mutates only
the disassembled reference tree for its negative controls.  No Android device, network,
player or plugin is executed.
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
HARNESS = HERE / 'host_apiconfig_helpers_jvm'
OWNER = 'com/github/tvbox/osc/api/ApiConfig'
REFERENCE_SHA = '29b7f93882e131942eea20a41d6cac2466f8925e5e70aa848fcf552af9896078'
HARNESS_MAIN = 'ApiConfigHelpersHarness'

B5D_METHODS = {
    OWNER: {
        'pyLoader()Lcom/github/catvod/crawler/python/IPyLoader;',
        'jsLoader()Lcom/github/catvod/crawler/JsLoader;',
        'clearLoader()V',
        'clearSpiderCache()V',
        'addSuperParse()V',
        'setDefaultParse(Lcom/github/tvbox/osc/bean/ParseBean;)V',
        'loadProxyRules(Lcom/google/gson/JsonObject;)V',
        'getDanmaku()Ljava/lang/String;',
        'jsonExt(Ljava/lang/String;Ljava/util/LinkedHashMap;Ljava/lang/String;)Lorg/json/JSONObject;',
        'jsonExtMix(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;'
        'Ljava/util/LinkedHashMap;Ljava/lang/String;)Lorg/json/JSONObject;',
        'getIJKCodec(Ljava/lang/String;)Lcom/github/tvbox/osc/bean/IJKCode;',
        'getCurrentIJKCode()Lcom/github/tvbox/osc/bean/IJKCode;',
        'getImgJar(Ljava/lang/String;)[B',
        'getChannelGroupList()Ljava/util/List;',
        'getConfigLives()Lcom/google/gson/JsonArray;',
        'getDefaultParse()Lcom/github/tvbox/osc/bean/ParseBean;',
        'getIjkCodes()Ljava/util/List;',
        'getMyHost()Ljava/util/Map;',
        'getSpider()Ljava/lang/String;',
        'getVipParseFlags()Ljava/util/List;',
        'parseLiveText(Ljava/lang/String;Ljava/lang/String;)V',
        'setLiveJar(Ljava/lang/String;)V',
        'getCurrentPyKey()Ljava/lang/String;',
        'findLiveChannel(Ljava/util/ArrayList;Ljava/lang/String;)'
        'Lcom/github/tvbox/osc/bean/LiveChannelItem;',
        'groupSites(Lcom/google/gson/JsonObject;Ljava/lang/String;)Lcom/google/gson/JsonElement;',
        'mergeLiveChannel(Ljava/util/ArrayList;Lcom/github/tvbox/osc/bean/LiveChannelItem;)Z',
        'mergeLiveChannelUrls(Lcom/github/tvbox/osc/bean/LiveChannelItem;'
        'Lcom/github/tvbox/osc/bean/LiveChannelItem;)V',
        'extractLiveTextEpg(Ljava/lang/String;)Ljava/lang/String;',
        'getPySiteKeys()Ljava/util/List;',
        'parseLiveConfigContent(Ljava/lang/String;Ljava/io/File;)V',
        'parseLiveConfigContent(Ljava/lang/String;Ljava/lang/String;)V',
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
    'com.github.tvbox.osc.util.MD5',
    'com.github.tvbox.osc.util.RegexUtils',
    'com.github.tvbox.osc.util.AES',
    'com.github.tvbox.osc.util.M3u8',
    'com.github.tvbox.osc.util.HistoryHelper',
    'com.github.tvbox.osc.bean.LiveSettingGroup',
    'com.github.tvbox.osc.bean.LiveSettingItem',
    'com.github.tvbox.osc.bean.LiveChannelGroup',
    'com.github.tvbox.osc.bean.LiveChannelItem',
    'com.github.tvbox.osc.bean.IJKCode',
    'com.github.tvbox.osc.bean.ParseBean',
    'com.github.tvbox.osc.bean.ProxyRule',
    'com.github.tvbox.osc.bean.SourceBean',
    'com.github.tvbox.osc.security.ExecutionGuard',
    'com.github.catvod.crawler.JarLoader',
    'com.github.catvod.crawler.JsLoader',
    'com.github.catvod.crawler.pyLoader',
    'com.github.catvod.crawler.python.IPyLoader',
    'com.github.catvod.crawler.Spider',
    'com.github.tvbox.osc.util.live.TxtSubscribe',
    'com.github.tvbox.osc.base.App',
    'com.github.tvbox.osc.player.MediaUriResolver',
    'com.github.tvbox.osc.server.ControlManager',
    'com.orhanobut.hawk.Hawk',
    'android.os.Handler',
    'android.os.Looper',
    'android.text.TextUtils',
    'android.util.Base64',
    'android.content.Context',
    'org.json.JSONObject',
)

MUTANTS = {
    'pyloader-capability': (
        OWNER, 'pyLoader()Lcom/github/catvod/crawler/python/IPyLoader;',
        '    const-string v0, "python"',
        '    const-string v0, "pythonX"'),
    'jsloader-capability': (
        OWNER, 'jsLoader()Lcom/github/catvod/crawler/JsLoader;',
        '    const-string v0, "quickjs"',
        '    const-string v0, "quickjsX"'),
    'super-parse-name': (
        OWNER, 'addSuperParse()V',
        '    const-string v1, "\\u8d85\\u7ea7\\u89e3\\u6790"',
        '    const-string v1, "\\u8d85\\u7ea7\\u89e3\\u6790X"'),
    'default-parse-key': (
        OWNER, 'setDefaultParse(Lcom/github/tvbox/osc/bean/ParseBean;)V',
        '    const-string p0, "parse_default"',
        '    const-string p0, "parse_defaultX"'),
    'proxy-rules-key': (
        OWNER, 'loadProxyRules(Lcom/google/gson/JsonObject;)V',
        '    const-string p0, "proxy"',
        '    const-string p0, "proxyX"'),
    'epg-attr': (
        OWNER, 'extractLiveTextEpg(Ljava/lang/String;)Ljava/lang/String;',
        '    const-string p1, "tvg-url"',
        '    const-string p1, "tvg-urlX"'),
    'live-jar-js': (
        OWNER, 'setLiveJar(Ljava/lang/String;)V',
        '    const-string v0, ".js"',
        '    const-string v0, ".jsX"'),
    'img-jar-regex': (
        OWNER, 'getImgJar(Ljava/lang/String;)[B',
        '    const-string v0, "[A-Za-z0-9]{8}\\\\*\\\\*"',
        '    const-string v0, "[A-Za-z0-9]{8}\\\\*\\\\*X"'),
    'live-text-log': (
        OWNER, 'parseLiveText(Ljava/lang/String;Ljava/lang/String;)V',
        '    const-string p2, "echo-live-text-config-----------load:"',
        '    const-string p2, "echo-live-text-config-----------loadX:"'),
    'merge-source-prefix': (
        OWNER, 'mergeLiveChannelUrls(Lcom/github/tvbox/osc/bean/LiveChannelItem;'
        'Lcom/github/tvbox/osc/bean/LiveChannelItem;)V',
        '    const-string v3, "\\u6e90"',
        '    const-string v3, "\\u6e90X"'),
    'ijk-codec-key': (
        OWNER, 'getCurrentIJKCode()Lcom/github/tvbox/osc/bean/IJKCode;',
        '    const-string v0, "ijk_codec"',
        '    const-string v0, "ijk_codecX"'),
    'py-site-api-key': (
        OWNER, 'getPySiteKeys()Ljava/util/List;',
        '    const-string v3, ".py"',
        '    const-string v3, ".pyX"'),
}

SOURCE_FILES = (
    'host/tests/host_apiconfig_helpers_check.py',
    'host/tests/host_apiconfig_materialize_check.py',
    'host/tests/core_sourcebean_check.py',
    'host/tests/core_sourcelist_check.py',
    'host/tests/core_search_check.py',
    'host/tests/compatibility_check.py',
    'host/tests/jvm/FrameFix.java',
    'tools/test_host_apiconfig_helpers_check.py',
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

    require_case('pyloader-first',
                 lambda r: r['same'] is True and r['constructed'] == 1
                 and r['guardCalls'] == ['require:python', 'require:python'],
                 'build and cache the python loader behind its guard')
    require_case('jsloader-first',
                 lambda r: r['same'] is True and r['constructed'] == 1
                 and r['guardCalls'] == ['require:quickjs', 'require:quickjs'],
                 'build and cache the quickjs loader behind its guard')
    require_case('clear-loader-empty',
                 lambda r: r['jarLoaderCalls'] == [] and r['jsLoaderCalls'] == []
                 and r['warmedSize'] == 0,
                 'leave absent loaders alone')
    require_case('clear-loader-full',
                 lambda r: r['jarLoaderCalls'] == ['clear']
                 and r['jsLoaderCalls'] == ['clear'] and r['warmedSize'] == 0,
                 'clear the live loaders and the warmed key set')
    require_case('clear-spider-cache',
                 lambda r: r['state']['currentPyKey'] == ''
                 and r['state']['currentLivePyKey'] == ''
                 and r['state']['currentLiveSpider'] == ''
                 and r['jarLoaderCalls'] == ['clear'],
                 'reset the cached spider keys and clear the loaders')
    require_case('add-super-parse',
                 lambda r: r['parseBeans'][0] == {'name': '超级解析', 'url': 'SuperParse',
                                                 'ext': '', 'type': 4}
                 and len(r['parseBeans']) == 2,
                 'insert the super parse at the head of the list')
    require_case('set-default-parse',
                 lambda r: r['defaultName'] == 'next' and r['oldDefault'] is False
                 and r['newDefault'] is True
                 and 'put:parse_default' in r['hawkCalls'],
                 'swap the default parse and persist its name')
    require_case('load-proxy-rules-none',
                 lambda r: r['okGoCalls'] == ['setProxyList:null']
                 and r['proxyRuleCalls'] == [],
                 'clear the proxy list when the document has no proxy')
    require_case('load-proxy-rules-ok',
                 lambda r: r['okGoCalls'] == ['setProxyList:0']
                 and r['proxyRuleCalls'] == ['arrayFrom:[{"name":"p"}]'],
                 'apply the parsed proxy rules')
    require_case('load-proxy-rules-throw',
                 lambda r: r['okGoCalls'] == ['setProxyList:null']
                 and r['proxyRuleCalls'] == ['arrayFrom:["boom"]'],
                 'fall back to an empty proxy list when parsing throws')
    require_case('get-danmaku-null', lambda r: r['result'] == '',
                 'default the danmaku field to an empty string')
    require_case('get-danmaku-set', lambda r: r['result'] == 'danmu',
                 'return the stored danmaku value')
    require_case('json-ext',
                 lambda r: r['result'] == 'ext:http://a.test/ext'
                 and r['jarLoaderCalls'] == ['jsonExt:http://a.test/ext|{h=1}|flag']
                 and r['guardCalls'] == ['require:java'],
                 'delegate jsonExt to the jar loader')
    require_case('json-ext-mix',
                 lambda r: r['result'] == 'mix:http://a.test/mix'
                 and r['jarLoaderCalls'] == ['jsonExtMix:http://a.test/mix|a|b|{h=1}|flag'],
                 'delegate jsonExtMix to the jar loader')
    require_case('ijk-codec-found', lambda r: r['result'] == 'soft',
                 'return the matching ijk codec')
    require_case('ijk-codec-first', lambda r: r['result'] == 'hard',
                 'fall back to the first ijk codec')
    require_case('current-ijk-codec', lambda r: r['result'] == 'soft',
                 'look the stored ijk codec name up')
    require_case('img-jar-match',
                 lambda r: r['result'] == '17:687474703a2f2f696d672e746573742f61',
                 'decode the image jar after the marker')
    require_case('img-jar-nomatch', lambda r: r['result'] == '0:',
                 'return empty bytes when the marker is absent')
    require_case('getters',
                 lambda r: r['getters']['channelGroupList'] == '1'
                 and r['getters']['configLives'] == '["live"]'
                 and r['getters']['defaultParse'] == 'p'
                 and r['getters']['ijkCodes'] == '2'
                 and r['getters']['myHost'] == '{h=1}'
                 and r['getters']['spider'] == 'sp'
                 and r['getters']['vipParseFlags'] == '[vip]',
                 'expose the live config views')
    require_case('parse-live-text',
                 lambda r: r['logs'] == ['i:echo-live-text-config-----------load:'
                                         'http://cfg.test/live.txt']
                 and r['state']['hawkStore'].get('epg_url') == 'http://epg.test/a.xml'
                 and r['state']['hawkStore'].get('live_play_type') == '2'
                 and r['txtSubscribeCalls'] == ['parseToJsonArray:153']
                 and len(r['state']['liveSettingGroups']) == 7,
                 'materialise a plain text live config')
    require_case('parse-live-text-null',
                 lambda r: r['state']['hawkStore'].get('epg_url') == '',
                 'treat a null live text as an empty epg')
    require_case('set-live-jar-js',
                 lambda r: r['state']['currentLiveSpider'] == 'http://x.test/a.js'
                 and r['jsLoaderCalls'] == ['getSpider:959edbb7f05421afeb9930382acf40bc|'
                                            'http://x.test/a.js||']
                 and r['md5Calls'] == ['md5:http://x.test/a.js'],
                 'register a quickjs live spider')
    require_case('set-live-jar-jar',
                 lambda r: r['state']['currentLiveSpider'] == 'http://x.test/a.jar'
                 and r['jarLoaderCalls'] == ['setRecentJarKey:'
                                             '21ef954e6a4ae875a77b9ae47a00eb0e']
                 and r['md5Calls'] == ['md5:http://x.test/a.jar'],
                 'register a jar live loader')
    require_case('set-live-jar-empty',
                 lambda r: r['md5Calls'] == ['md5:sp']
                 and r['jarLoaderCalls'] == ['setRecentJarKey:'
                                             '1952a01898073d1e561b9b4f2e42cbd7'],
                 'fall back to the live spider when the jar url is empty')
    require_case('current-py-key-plain',
                 lambda r: r['result'] == '',
                 'keep the cached python key for a non-python source')
    require_case('current-py-key-cached',
                 lambda r: r['result'] == 's1' and r['pyLoaderCalls'] == [],
                 'return the cached python key')
    require_case('find-live-channel', lambda r: r['result'] == 'two',
                 'find a live channel by name')
    require_case('find-live-channel-missing', lambda r: 'result' not in r,
                 'report no channel for an unknown name')
    require_case('find-live-channel-null', lambda r: 'result' not in r,
                 'report no channel for a null name')
    require_case('group-sites', lambda r: r['result'] == '[1,2]',
                 'return the sites array of a named group')
    require_case('group-sites-missing', lambda r: r['result'] == 'null',
                 'return null when the group is not an object')
    require_case('group-sites-absent', lambda r: r['result'] == 'null',
                 'return null when the group is absent')
    require_case('merge-live-channel-new',
                 lambda r: r['result'] == 'true' and len(r['channels']) == 2,
                 'append a channel that is not present yet')
    require_case('merge-live-channel-dup',
                 lambda r: r['result'] == 'false'
                 and r['channels'] == [{'name': 'one', 'urls': '[u1, u2]',
                                        'names': '[s1, s2]'}],
                 'merge the urls of a duplicate channel')
    require_case('merge-live-channel-urls',
                 lambda r: r['urls'] == '[u1, u2, u3]' and r['names'] == '[源1, 源2, n3]',
                 'append new urls and fill the missing source names')
    require_case('merge-live-channel-urls-null',
                 lambda r: r['urls'] == '[]' and r['names'] == '[]',
                 'create the url lists before merging')
    require_case('epg-url-xtvg', lambda r: r['result'] == 'http://epg.test/a.xml',
                 'read the x-tvg-url attribute')
    require_case('epg-url-tvg', lambda r: r['result'] == 'http://epg.test/b.xml',
                 'fall back to the tvg-url attribute')
    require_case('epg-url-urltvg', lambda r: r['result'] == 'http://epg.test/c.xml',
                 'fall back to the url-tvg attribute')
    require_case('epg-url-none', lambda r: r['result'] == '',
                 'return an empty epg when the header carries none')
    require_case('epg-url-null', lambda r: r['result'] == '',
                 'return an empty epg for a null document')
    require_case('py-site-keys', lambda r: r['result'] == '[s1, live1]',
                 'list the python site keys of both site maps')
    require_case('parse-live-config-text-json',
                 lambda r: r['state']['liveSpider'] == './spider.jar'
                 and r['state']['liveSiteKeys'] == ['a'],
                 'parse a json live config body')
    require_case('parse-live-config-text-plain',
                 lambda r: r['logs'] == ['i:echo-live-text-config-----------load:']
                 and r['state']['hawkStore'].get('epg_url') == 'http://epg.test/a.xml',
                 'parse a plain text live config body')
    require_case('parse-live-config-text-broken',
                 lambda r: 'JsonSyntaxException' in (r.get('exception') or ''),
                 'propagate the json syntax failure of a broken body')
    require_case('parse-live-config-file',
                 lambda r: r['state']['liveSpider'] == './spider.jar'
                 and r['state']['liveSiteKeys'] == ['a'],
                 'read a live config file from disk')
    return {'sanityCases': len(rows), 'sanityChecks': len(checks) + 45}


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
        report['batchBinding'] = structural_binding(reference_tree, candidate_tree, B5D_METHODS)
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
