#!/usr/bin/env python3
"""Dual-DEX JVM replay of the host ApiConfig B5f async fetch and jar download seam.

Reference: the B5e-verified host20 primary DEX (a8643401...).  Candidate: the same host20
build with the B5f host batch added, so the three submit methods differ by construction and
the six anonymous runnables (ApiConfig$3, $3$1, $4, $4$1, $5, $5$1) are replaced by named
inner classes.  Both sides are disassembled, and the ApiConfig owner plus its nested types
are sliced back out of each side's own DEX, converted with dex2jar and frame-fixed into a
JAR; the harness proves that ApiConfig's CodeSource is that JAR.  The okhttp3.Call
interface is taken from the pinned library DEX so dex2jar keeps `invoke-interface` in the
converted owner.  Gson comes from the pinned own host APK library JAR; every other helper
the runnables touch is a deterministic double compiled into the harness class directory
(Hawk, LOG, MD5, FileUtils, LocalConfigSources, TextUtils, Base64, DefaultConfig,
OkGoHelper, ProxyRule, ParseBean, IJKCode, SourceBean, LiveChannelItem/Group,
TxtSubscribe, JarLoader, JsLoader, pyLoader, ExecutionGuard, Handler/Looper, Activity,
the okhttp3 request/response doubles and the config helpers the constructor calls).

The two executors are replaced with a recording executor that runs each submitted runnable
inline, and the Handler double runs the posted result runnable inline too, so the callback
each runnable reports is observed directly; the okhttp3 doubles answer a scripted
status/body/exception, so no socket is ever opened.  Fixtures are frozen inside
ApiConfigAsyncHarness, so the reference and the candidate DEX are judged by the same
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
HARNESS = HERE / 'host_apiconfig_async_jvm'
OWNER = 'com/github/tvbox/osc/api/ApiConfig'
REFERENCE_SHA = 'a864340193c2a557f8a6d8947d8535c8cdd755e1f5de6961323cdde990545a56'
HARNESS_MAIN = 'ApiConfigAsyncHarness'

B5F_METHODS = {
    OWNER: {
        'fetchConfigAsync(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;'
        'Lcom/github/tvbox/osc/api/ApiConfig$ConfigFetchCallback;)V',
        'loadJarAsync(Ljava/io/File;Lcom/github/tvbox/osc/api/ApiConfig$JarLoadCallback;)V',
        'downloadJarAsync(Ljava/lang/String;ZLjava/io/File;'
        'Lcom/github/tvbox/osc/api/ApiConfig$JarDownloadCallback;)V',
    },
}
ADDED = {
    'com/github/tvbox/osc/api/ApiConfig$ConfigFetchRunnable',
    'com/github/tvbox/osc/api/ApiConfig$ConfigFetchResult',
    'com/github/tvbox/osc/api/ApiConfig$JarLoadRunnable',
    'com/github/tvbox/osc/api/ApiConfig$JarLoadResult',
    'com/github/tvbox/osc/api/ApiConfig$JarDownloadRunnable',
    'com/github/tvbox/osc/api/ApiConfig$JarDownloadResult',
}
RETIRED = {
    'com/github/tvbox/osc/api/ApiConfig$3',
    'com/github/tvbox/osc/api/ApiConfig$3$1',
    'com/github/tvbox/osc/api/ApiConfig$4',
    'com/github/tvbox/osc/api/ApiConfig$4$1',
    'com/github/tvbox/osc/api/ApiConfig$5',
    'com/github/tvbox/osc/api/ApiConfig$5$1',
}
# The pinned library DEX owns okhttp3; the converted owner needs the Call declaration so
# dex2jar keeps invoke-interface instead of guessing a class call.
EXTRA_CLASSES = ('okhttp3/Call',)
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
    'com.github.catvod.net.OkHttp',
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
    'okhttp3.Call',
    'okhttp3.OkHttpClient',
    'okhttp3.Request',
    'okhttp3.Response',
    'okhttp3.ResponseBody',
    'org.json.JSONObject',
)

MUTANTS = {
    'fetch-config-executor': (
        OWNER, 'fetchConfigAsync(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;'
        'Lcom/github/tvbox/osc/api/ApiConfig$ConfigFetchCallback;)V',
        '    iget-object v0, p0, Lcom/github/tvbox/osc/api/ApiConfig;->configLoadExecutor:'
        'Ljava/util/concurrent/ExecutorService;',
        '    iget-object v0, p0, Lcom/github/tvbox/osc/api/ApiConfig;->jarLoadExecutor:'
        'Ljava/util/concurrent/ExecutorService;'),
    'fetch-config-args': (
        OWNER, 'fetchConfigAsync(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;'
        'Lcom/github/tvbox/osc/api/ApiConfig$ConfigFetchCallback;)V',
        '    move-object v4, p1\n\n    move-object v3, p2',
        '    move-object v4, p2\n\n    move-object v3, p1'),
    'load-jar-executor': (
        OWNER, 'loadJarAsync(Ljava/io/File;Lcom/github/tvbox/osc/api/ApiConfig$JarLoadCallback;)'
        'V',
        '    iget-object v0, p0, Lcom/github/tvbox/osc/api/ApiConfig;->jarLoadExecutor:'
        'Ljava/util/concurrent/ExecutorService;',
        '    iget-object v0, p0, Lcom/github/tvbox/osc/api/ApiConfig;->configLoadExecutor:'
        'Ljava/util/concurrent/ExecutorService;'),
    'download-jar-executor': (
        OWNER, 'downloadJarAsync(Ljava/lang/String;ZLjava/io/File;'
        'Lcom/github/tvbox/osc/api/ApiConfig$JarDownloadCallback;)V',
        '    iget-object v0, p0, Lcom/github/tvbox/osc/api/ApiConfig;->jarLoadExecutor:'
        'Ljava/util/concurrent/ExecutorService;',
        '    iget-object v0, p0, Lcom/github/tvbox/osc/api/ApiConfig;->configLoadExecutor:'
        'Ljava/util/concurrent/ExecutorService;'),
    'download-jar-img-flag': (
        OWNER, 'downloadJarAsync(Ljava/lang/String;ZLjava/io/File;'
        'Lcom/github/tvbox/osc/api/ApiConfig$JarDownloadCallback;)V',
        '    move v5, p2',
        '    const/4 v5, 0x0'),
}

SOURCE_FILES = (
    'host/tests/host_apiconfig_async_check.py',
    'host/tests/host_apiconfig_materialize_check.py',
    'host/tests/core_sourcebean_check.py',
    'host/tests/core_sourcelist_check.py',
    'host/tests/core_search_check.py',
    'host/tests/compatibility_check.py',
    'host/tests/jvm/FrameFix.java',
    'tools/test_host_apiconfig_async_check.py',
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

    require_case('fetch-config-ok',
                 lambda r: r['callbackCalls'] == ['success:{"sites":[{"key":"a"}]}']
                 and r['configExecutorCalls'] == ['execute'] and r['jarExecutorCalls'] == []
                 and r['okhttpCalls'] == ['newCall:http://cfg.test/api.json?key=1|[]', 'execute']
                 and r['handlerPosts'] == 1,
                 'fetch the config, clean it and report success')
    require_case('fetch-config-http-error',
                 lambda r: r['callbackCalls'] == ['error:HTTP 404'],
                 'report the http status when the fetch fails')
    require_case('fetch-config-http-error-managed',
                 lambda r: r['callbackCalls']
                 == ['error:本地配置读取失败，请检查原文件和读取授权（HTTP 404）']
                 and r['localCalls'] == ['isManaged:http://cfg.test/api.json'],
                 'wrap the status for a managed local config')
    require_case('fetch-config-empty-body',
                 lambda r: r['callbackCalls'] == ['error:empty body'],
                 'report an empty response body')
    require_case('fetch-config-throw',
                 lambda r: r['callbackCalls'] == ['error:socket down'],
                 'report the exception message of a failed call')
    require_case('fetch-config-clan',
                 lambda r: r['callbackCalls'] == ['success:{"sites":[{"key":"a"}]}']
                 and r['okhttpCalls'] == ['newCall:http://cfg.test/clan/api.json|[]', 'execute'],
                 'fetch a clan config through its resolved address')
    require_case('load-jar-ok',
                 lambda r: r['callbackCalls'] == ['complete:true']
                 and r['jarExecutorCalls'] == ['execute']
                 and r['jarLoaderCalls'] == ['load:<cache>/jar-ok'],
                 'load the jar file and report success')
    require_case('load-jar-false',
                 lambda r: r['callbackCalls'] == ['complete:false'],
                 'report a refused jar load')
    require_case('load-jar-missing',
                 lambda r: r['callbackCalls'] == ['complete:false']
                 and r['jarLoaderCalls'] == [],
                 'skip the load when the file is absent')
    require_case('load-jar-throw',
                 lambda r: r['callbackCalls'] == ['complete:false']
                 and r['logs'] == ['e:echo---jar Loader threw exception: jar-load-boom'],
                 'log a throwing jar loader and report failure')
    require_case('download-jar-ok',
                 lambda r: r['callbackCalls'] == ['complete:downloaded.jar:']
                 and r['cacheExists'] is True and r['cacheSize'] == 9
                 and r['tmpExists'] is False
                 and r['okhttpCalls'] == ['newCall:http://jar.test/live.jar|'
                                           '[User-Agent:okhttp/3.15]', 'execute'],
                 'download the jar, replace the cache and report success')
    require_case('download-jar-http-error',
                 lambda r: r['callbackCalls'] == ['complete:null:HTTP 404']
                 and r['cacheExists'] is False,
                 'report the http status and keep no cache file')
    require_case('download-jar-empty-body',
                 lambda r: r['callbackCalls'] == ['complete:null:empty body'],
                 'report an empty download body')
    require_case('download-jar-img',
                 lambda r: r['callbackCalls'] == ['complete:downloaded.jar:']
                 and r['cacheSize'] == 17
                 and r['logs'] == ['i:echo---jar Response: '
                                   'abcdefgh**aHR0cDovL2ltZy50ZXN0L2E='],
                 'decode an img jar body into the cache')
    require_case('download-jar-img-empty',
                 lambda r: r['callbackCalls'] == ['complete:null:empty img jar']
                 and r['cacheExists'] is False,
                 'report an img body without the marker')
    require_case('download-jar-throw',
                 lambda r: r['callbackCalls'] == ['complete:null:socket down'],
                 'report the exception message of a failed download')
    require_case('download-jar-existing-tmp',
                 lambda r: r['callbackCalls'] == ['complete:downloaded.jar:']
                 and r['cacheExists'] is True and r['tmpExists'] is False,
                 'replace a stale temporary file before downloading')
    return {'sanityCases': len(rows), 'sanityChecks': len(checks) + 15}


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
        report['batchBinding'] = structural_binding(reference_tree, candidate_tree, B5F_METHODS)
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
