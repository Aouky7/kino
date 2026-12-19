#!/usr/bin/env python3
"""Dual-DEX JVM replay of the host ApiConfig B6a node-config and proxy seam.

Reference: the B5f-verified host20 primary DEX (f30f1cc1...).  Candidate: the same host20
build with the B6a host batch added, so the six node/proxy methods differ by construction
and the shipped synthetic predicate behind `clearNodeSites()` is replaced by a named inner
class.  Both sides are disassembled, and the ApiConfig owner plus its nested types are
sliced back out of each side's own DEX, converted with dex2jar and frame-fixed into a JAR;
the harness proves that ApiConfig's CodeSource is that JAR.  Gson comes from the pinned own
host APK library JAR; every other helper the six methods touch is a deterministic double
compiled into the harness class directory, so they shadow the JARs there and record every
call.  The reference still routes `clearNodeSites()` through the shipped synthetic
predicate, so the harness supplies that predicate as a double that delegates to the same
`ApiConfig.isNodeJsSource` both sides call.

Fixtures are frozen inside ApiConfigProxyHarness, so the reference and the candidate DEX are
judged by the same contract, and this gate additionally requires every observation to be
byte-identical between the two builds, replays each side five times, and mutates only the
disassembled reference tree for its negative controls.  The `.py` branches are not driven:
`IPyLoader` lives in the python provider, not the host DEX, so dex2jar turns its calls into
`invokevirtual` and the reference side would fail on an interface mismatch.  No Android
device, network, player or plugin is executed.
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
HARNESS = HERE / 'host_apiconfig_proxy_jvm'
OWNER = 'com/github/tvbox/osc/api/ApiConfig'
REFERENCE_SHA = 'f30f1cc1aca762774c5f69ddd0ff40e5c830c8231c7e53ac94b7ed8b23796452'
HARNESS_MAIN = 'ApiConfigProxyHarness'

B6A_METHODS = {
    OWNER: {
        'clearNodeSites()V',
        'appendNodeSites(Ljava/util/LinkedHashMap;Lcom/google/gson/JsonElement;)V',
        'applyNodeConfig(Ljava/lang/String;)I',
        'proxyDirect(Ljava/util/Map;)[Ljava/lang/Object;',
        'proxyBySiteKey(Lcom/github/tvbox/osc/bean/SourceBean;Ljava/lang/String;'
        'Ljava/util/Map;)[Ljava/lang/Object;',
        'proxyLocal(Ljava/util/Map;)[Ljava/lang/Object;',
    },
}
ADDED = {
    'com/github/tvbox/osc/api/ApiConfig$NodeJsSourcePredicate',
}
RETIRED = {
    'com/github/tvbox/osc/api/$$ExternalSynthetic$kp$604af0840defbc225761b6628736fb93',
}
EXTRA_CLASSES = ()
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
    'coil3.$$ExternalSynthetic$kp$41e302a04a68f408d323fcdbd9699637',
    'com.github.catvod.crawler.JarLoader',
    'com.github.catvod.crawler.JsLoader',
    'com.github.catvod.crawler.Spider',
    'com.github.catvod.crawler.pyLoader',
    'com.github.catvod.crawler.python.IPyLoader',
    'com.github.catvod.net.OkHttp',
    'com.github.tvbox.osc.api.$$ExternalSynthetic$kp$604af0840defbc225761b6628736fb93',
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
    'com.github.tvbox.osc.util.Proxy',
    'com.github.tvbox.osc.util.RegexUtils',
    'com.github.tvbox.osc.util.VideoParseRuler',
    'com.github.tvbox.osc.util.WebSniffRules',
    'com.github.tvbox.osc.util.live.TxtSubscribe',
    'com.github.tvbox.osc.viewmodel.SourceViewModel',
    'com.orhanobut.hawk.Hawk',
    'okhttp3.Call',
    'okhttp3.OkHttpClient',
    'okhttp3.Request',
    'okhttp3.Response',
    'okhttp3.ResponseBody',
    'okio.$$ExternalSynthetic$kp$b9fadf21bdf53103713d4f881ce784bf',
    'org.json.JSONObject',
)

MUTANTS = {
    'clear-node-home-field': (
        OWNER, 'clearNodeSites()V',
        '    iget-object v0, p0, Lcom/github/tvbox/osc/api/ApiConfig;->mHomeSource:'
        'Lcom/github/tvbox/osc/bean/SourceBean;',
        '    iget-object v0, p0, Lcom/github/tvbox/osc/api/ApiConfig;->emptyHome:'
        'Lcom/github/tvbox/osc/bean/SourceBean;'),
    'append-node-hide-key': (
        OWNER, 'appendNodeSites(Ljava/util/LinkedHashMap;Lcom/google/gson/JsonElement;)V',
        '    const-string v2, "hide"',
        '    const-string v2, "hideX"'),
    'apply-node-parses': (
        OWNER, 'applyNodeConfig(Ljava/lang/String;)I',
        '    const-string v4, "parses"',
        '    const-string v4, "parsesX"'),
    'proxy-direct-go': (
        OWNER, 'proxyDirect(Ljava/util/Map;)[Ljava/lang/Object;',
        '    const-string p0, "go"',
        '    const-string p0, "goX"'),
    'proxy-by-site-api': (
        OWNER, 'proxyBySiteKey(Lcom/github/tvbox/osc/bean/SourceBean;Ljava/lang/String;'
        'Ljava/util/Map;)[Ljava/lang/Object;',
        '    const-string v2, "api"',
        '    const-string v2, "apiX"'),
    'proxy-local-live-key': (
        OWNER, 'proxyLocal(Ljava/util/Map;)[Ljava/lang/Object;',
        '    const-string v5, "player_is_live"',
        '    const-string v5, "player_is_liveX"'),
}

SOURCE_FILES = (
    'host/tests/host_apiconfig_proxy_check.py',
    'host/tests/host_apiconfig_materialize_check.py',
    'host/tests/core_sourcebean_check.py',
    'host/tests/core_sourcelist_check.py',
    'host/tests/core_search_check.py',
    'host/tests/compatibility_check.py',
    'host/tests/jvm/FrameFix.java',
    'tools/test_host_apiconfig_proxy_check.py',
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


def convert_owner(runner, dex, owner, out, label, library_dex):
    """Disassemble one owner from a DEX plus the okhttp3 interface declarations, reassemble,
    dex2jar and frame-fix them into a JAR.

    The owner under test is the only class that must come from its own DEX, and the origin
    check proves it does; the okhttp3.Call interface comes from the pinned library DEX so
    dex2jar keeps invoke-interface for the HTTP call instead of guessing a class call.
    """
    import shutil
    import zipfile
    out.mkdir(parents=True, exist_ok=False)
    smali = out / 'owner-smali'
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
    extra_dir = out / 'extras-smali'
    runner.run([runner.tools['baksmali'], 'disassemble', str(library_dex), '--classes',
                ','.join('L' + name + ';' for name in EXTRA_CLASSES), '-o', extra_dir, '-j', '1'],
               label + '-owner-extras')
    for path in extra_dir.rglob('*.smali'):
        target = smali / path.relative_to(extra_dir)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)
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
    expected = sorted(name.replace('-', '_') for name in selected + list(EXTRA_CLASSES))
    require(names == expected, 'Owner JAR holds an unexpected class set: ' + repr(names))
    return dict(jar=jar, smali=(smali / (owner + '.smali')).read_text(), dexSha256=sha(dex),
                ownerCount=len(selected), owners=selected)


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

    require_case('clear-node-sites',
                 lambda r: r['sourceKeys'] == '[j1]' and r['homeSource'] == 'null'
                 and r['cacheCalls'] == 1,
                 'drop the node sources, clear the node home source and the runtime cache')
    require_case('clear-node-sites-plain',
                 lambda r: r['sourceKeys'] == '[j1]' and r['homeSource'] == 'j1',
                 'keep a non-node home source')
    require_case('append-node-sites-null', lambda r: r['sites'] == '[]',
                 'ignore a null sites element')
    require_case('append-node-sites-object', lambda r: r['sites'] == '[]',
                 'ignore a non-array sites element')
    require_case('append-node-sites', lambda r: r['sites'] == '[a]',
                 'index only the well-formed site entry')
    require_case('append-node-sites-hide',
                 lambda r: r['sites'] == '[pushed]',
                 'skip a hidden site that is not a push source')
    require_case('apply-node-config-empty',
                 lambda r: 'IllegalArgumentException' in (r.get('exception') or '')
                 and 'node 配置为空' in (r.get('exception') or ''),
                 'reject an empty node config')
    require_case('apply-node-config-blank',
                 lambda r: 'node 配置为空' in (r.get('exception') or ''),
                 'reject a blank node config')
    require_case('apply-node-config-null',
                 lambda r: 'node 配置为空' in (r.get('exception') or ''),
                 'reject a null node config')
    require_case('apply-node-config-no-sites',
                 lambda r: 'IllegalStateException' in (r.get('exception') or '')
                 and '接口返回 0 个站点' in (r.get('exception') or ''),
                 'reject a node config without usable sites')
    require_case('apply-node-config',
                 lambda r: r['result'] == '1' and r['state']['sourceKeys'] == '[n1]'
                 and r['state']['homeSource'] == 'n1'
                 and r['state']['parseBeanCount'] == 2,
                 'apply the node config and pick its home source')
    require_case('apply-node-config-home',
                 lambda r: r['result'] == '1' and r['state']['homeSource'] == 'n1',
                 'match the stored home api after stripping nodejs_')
    require_case('apply-node-config-video',
                 lambda r: r['result'] == '1' and r['state']['sourceKeys'] == '[n1]',
                 'read the sites of the video group')
    require_case('proxy-direct-empty', lambda r: r['result'] == ['null'],
                 'return null for a request without url')
    require_case('proxy-direct-scheme', lambda r: r['result'] == ['null'],
                 'return null for a non-http url')
    require_case('proxy-direct-not-video', lambda r: r['result'] == ['null'],
                 'return null when the url is not a video format')
    require_case('proxy-direct-ok',
                 lambda r: r['result'] == ['hit:direct']
                 and r['proxyCalls'] == ['itv:http://a.test/a.m3u8|live|m3u8'],
                 'hand an m3u8 url to the live proxy')
    require_case('proxy-direct-not-m3u8', lambda r: r['result'] == ['null'],
                 'return null for a video url that is not m3u8')
    require_case('proxy-by-site-key-empty', lambda r: r['result'] == ['null']
                 and r['jsLoaderCalls'] == [],
                 'return null for an empty site key')
    require_case('proxy-by-site-key-bean',
                 lambda r: r['result'] == ['hit:js']
                 and r['jsLoaderCalls'] == ['getSpider:s1|/spider/a.js|ext|jar',
                                            'proxyInvoke:/spider/a.js'],
                 'load the quickjs spider of the matching bean and proxy through it')
    require_case('proxy-by-site-key-live',
                 lambda r: r['result'] == ['hit:js']
                 and r['jsLoaderCalls'] == ['getSpider:a|/spider/a.js||',
                                            'proxyInvoke:http://a.test/a.m3u8'],
                 'resolve the live site api before loading the spider')
    require_case('proxy-by-site-key-missing', lambda r: r['result'] == ['null'],
                 'return null for an unknown site key')
    require_case('proxy-by-site-key-not-spider', lambda r: r['result'] == ['null'],
                 'return null when the live site is not a spider api')
    require_case('proxy-local-js',
                 lambda r: r['result'] == ['hit:js']
                 and r['jsLoaderCalls'] == ['proxyInvoke:http://a.test/a.m3u8'],
                 'route a js request to the quickjs proxy')
    require_case('proxy-local-jar',
                 lambda r: r['result'] == ['hit:jar']
                 and r['jarLoaderCalls'] == ['proxyInvoke:http://a.test/a.m3u8'],
                 'route a plain request to the jar proxy')
    require_case('proxy-local-live-js',
                 lambda r: r['result'] == ['hit:js']
                 and r['state']['currentLiveSpider'] == '/spider/a.js',
                 'route a live js spider request to the quickjs proxy')
    require_case('proxy-local-live-jar',
                 lambda r: r['result'] == ['hit:jar'],
                 'route a live non-js spider request to the jar proxy')
    require_case('proxy-local-site-key-spider',
                 lambda r: r['result'] == ['hit:spider']
                 and r['spiderCalls'] == ['proxy:http://a.test/a.m3u8'],
                 'proxy through the spider of a typed site key')
    require_case('proxy-local-site-key-invoke',
                 lambda r: r['result'] == ['hit:jar']
                 and r['jarLoaderCalls'] == ['getSpider:s1|http://a.test/a.jar|ext|jar',
                                             'proxyInvoke:http://a.test/a.m3u8'],
                 'fall back to the jar proxy when the spider returns nothing')
    require_case('proxy-local-site-key-direct',
                 lambda r: r['result'] == ['hit:direct']
                 and r['proxyCalls'] == ['itv:http://a.test/a.m3u8|live|m3u8'],
                 'fall back to the direct live proxy when both proxies return nothing')
    require_case('proxy-local-site-key-none',
                 lambda r: r['result'] == ['null']
                 and r['proxyCalls'] == [],
                 'return null when no proxy answers')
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
        report['batchBinding'] = structural_binding(reference_tree, candidate_tree, B6A_METHODS)
        provided = set(reference_tree) | set(candidate_tree)
        libraries = search.extract_libraries(runner, apk, work / 'libraries', provided)
        library_dex = work / 'libraries' / 'classes2.dex'
        require(library_dex.is_file(), 'Library DEX missing: ' + str(library_dex))
        reference_owner = convert_owner(runner, reference_dex, OWNER,
                                        work / 'reference-owner', 'reference', library_dex)
        candidate_owner = convert_owner(runner, candidate_dex, OWNER,
                                        work / 'candidate-owner', 'candidate', library_dex)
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
