#!/usr/bin/env python3
"""Compare issued and candidate PluginCompatibility DEX on a controlled JVM.

Only org.json is shimmed (JSR-353 adapter). The two target classes, guard lambda,
throw helpers and checkApi/validatePair dependency methods execute actual DEX
converted through smali/dex2jar/ASM. This is neither Android nor device testing.
No signing archive, private key, payload or user plugin is read.
"""
from __future__ import annotations

import argparse
import base64
import copy
import gzip
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import zipfile

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
COMMAND_SECONDS = 1800
CPU_SECONDS = 300
HOST_SHA = '9828a8c5a9bdbde42c76e844aeb1ac3cd9c5186ed65ecf192fe8cbc5136f89e5'
REFERENCE_SHA = '9acf693b318dce9a5f499a38c3d969b02351fa7ff1db306d297d6484bc9ddbbc'
OWNER = 'com/github/tvbox/osc/mobile/plugins/manager/PluginCompatibility'
TARGETS = (OWNER, OWNER + '$decoded$1')
DEPENDENCIES = (
    OWNER + '$checkGuard$guard$1',
    'coil3/$$ExternalSynthetic$kp$41e302a04a68f408d323fcdbd9699637',
    'kotlin/random/$$ExternalSynthetic$kp$50bb63f2296f76baadca87b9cd177708',
    'dev/chrisbanes/haze/glass/$$ExternalSynthetic$kp$9f9fe45c663db4057686b11ba15b4c25',
    'com/koreplay/plugins/open/OpenPluginLoader',
    'com/koreplay/plugins/open/OpenPlayers',
    'com/koreplay/plugins/open/OpenPlayers$Registration',
)
METHODS = re.compile(r'^\.method[^\n]*\n.*?^\.end method[^\n]*', re.M | re.S)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def packed(text):
    return base64.b64encode(gzip.compress(text.encode('utf-8'), mtime=0)).decode('ascii')


def fixtures():
    cases = []

    def add(name, method, args=None, result=None, exception=None, message=None, **extra):
        expected = {'accepted': exception is None}
        if exception:
            expected['exception'] = exception
            if message is not None:
                expected['message'] = message
        else:
            expected['result'] = result
        cases.append(dict(name=name, method=method, args=args or [], expected=expected, **extra))

    illegal = 'java.lang.IllegalArgumentException'
    malformed = 'org.json.JSONException'
    host = {'pluginSystem': {'schema': 2, 'hostApi': 3, 'keyId': 'synthetic-key',
            'exports': packed('host.A\nhost.B\n'), 'imports': {'alpha': packed('plugin.A\n')},
            'resources': packed('res.A\nres.B\n'),
            'categoryApis': {'runtime': 1, 'ui': 1, 'player': 1, 'extension': 1},
            'apis': {'alpha': 1}, 'extensionApi': 1}}
    plugin = {'schema': 2, 'pluginId': 'alpha', 'category': 'runtime',
              'compatibility': {'hostApiMin': 2, 'hostApiMax': 4, 'pluginApi': 1,
              'keyId': 'synthetic-key', 'imports': {'host': packed('host.A\n')},
              'exports': packed('plugin.A\nplugin.B\n'), 'resources': packed('res.A\n')}}
    add('check-valid', 'check', [plugin, host])
    changes = [
        ('plugin-schema', 'p', 'schema', 1, illegal, '此插件为旧测试格式，请更新一次插件；新版支持保留插件升级本体'),
        ('host-schema', 'h', 'pluginSystem.schema', 1, illegal, '请更新本体以支持此插件格式'),
        ('min-zero', 'p', 'compatibility.hostApiMin', 0, illegal, None),
        ('range-reversed', 'p', 'compatibility.hostApiMin', 5, illegal, None),
        ('host-below-min', 'h', 'pluginSystem.hostApi', 1, illegal, None),
        ('host-above-max', 'h', 'pluginSystem.hostApi', 5, illegal, None),
        ('plugin-api', 'p', 'compatibility.pluginApi', 2, illegal, '此插件分类接口版本不受本体支持'),
        ('key-id', 'p', 'compatibility.keyId', 'another-key', illegal, '此插件使用了不受支持的加密密钥版本'),
        ('host-symbol', 'p', 'compatibility.imports.host', packed('host.missing\n'), illegal, '插件需要的本体接口不可用，请更新此插件或本体'),
        ('plugin-export', 'p', 'compatibility.exports', packed('plugin.missing\n'), illegal, '插件缺少本体需要的接口，请更新此插件'),
        ('resource', 'p', 'compatibility.resources', packed('res.missing\n'), illegal, '插件需要的界面资源不可用，请更新此插件或本体'),
        ('corrupt-host-import', 'p', 'compatibility.imports.host', '!', illegal, None),
        ('bad-category', 'p', 'category', 'synthetic-unknown', illegal, None),
        ('bad-order-type', 'p', 'displayOrder', '1', illegal, None),
        ('bad-requires-type', 'p', 'requires', 'beta', illegal, None),
        ('bad-requires-id', 'p', 'requires', ['BAD'], illegal, None),
        ('bad-id', 'p', 'pluginId', 'UPPER', illegal, None),
    ]
    for name, side, key, value, exception, message in changes:
        p, h = copy.deepcopy(plugin), copy.deepcopy(host)
        obj = p if side == 'p' else h
        parts = key.split('.')
        for part in parts[:-1]:
            obj = obj[part]
        obj[parts[-1]] = value
        add('check-' + name, 'check', [p, h], exception=exception, message=message)
    for field in ('schema', 'compatibility'):
        p = copy.deepcopy(plugin)
        p.pop(field)
        add('check-missing-' + field, 'check', [p, host], exception=malformed)
    for boundary in (2, 4):
        h = copy.deepcopy(host)
        h['pluginSystem']['hostApi'] = boundary
        add('check-inclusive-' + str(boundary), 'check', [plugin, h])
    p, h = copy.deepcopy(plugin), copy.deepcopy(host)
    p['compatibility']['imports'].pop('host')
    p['compatibility'].pop('resources')
    h['pluginSystem']['imports'].clear()
    add('check-optional-empty-imports-resources', 'check', [p, h])
    p = copy.deepcopy(plugin)
    p['category'] = 'extension'
    add('check-extension-category', 'check', [p, host])
    p.pop('category')
    p['kind'] = 'extension'
    add('check-legacy-extension-kind', 'check', [p, host])
    p = copy.deepcopy(plugin)
    p.pop('category')
    add('check-legacy-id-api', 'check', [p, host])
    p = copy.deepcopy(plugin)
    p.update(builtWithHostVersion=99999999, displayOrder=-4, requires=['missing-but-syntactic'])
    add('check-independent-version', 'check', [p, host])
    add('check-null-plugin', 'check', [None, host], exception='java.lang.NullPointerException')
    add('check-null-host', 'check', [plugin, None], exception='java.lang.NullPointerException')

    consumer = {'pluginId': 'consumer', 'category': 'runtime',
                'compatibility': {'imports': {'provider': packed('provider.A\n')}}}
    provider = {'pluginId': 'provider', 'category': 'runtime',
                'compatibility': {'exports': packed('provider.A\nprovider.B\n')}}
    add('pair-valid', 'checkPair', [consumer, provider])
    bad = copy.deepcopy(provider)
    bad['compatibility']['exports'] = packed('provider.B\n')
    add('pair-missing', 'checkPair', [consumer, bad], exception=illegal,
        message='consumer 与 provider 插件接口不兼容，请更新受影响的插件')
    p = copy.deepcopy(consumer)
    p['compatibility']['imports'].clear()
    add('pair-no-import', 'checkPair', [p, bad])
    p = copy.deepcopy(provider)
    p['compatibility']['imports'] = {'consumer': packed('not-checked-in-reverse\n')}
    add('pair-directional', 'checkPair', [consumer, p])
    p = copy.deepcopy(provider)
    p['compatibility']['exports'] = '!'
    add('pair-malformed-provider', 'checkPair', [consumer, p], exception=illegal)
    add('pair-null', 'checkPair', [None, provider], exception='java.lang.NullPointerException')
    players = []
    for index, original in enumerate((consumer, provider)):
        player = copy.deepcopy(original)
        factory = 'synthetic.' + player['pluginId'].title() + 'Factory'
        descriptor = 'L' + factory.replace('.', '/') + ';'
        exports = 'C|' + descriptor + '|1|Ljava/lang/Object;|\n'
        exports += 'M|' + descriptor + '->create()Ljava/lang/Object;|9\nprovider.A\nplugin.A\n'
        player['category'] = 'player'
        player['player'] = {'engineId': 100 + index, 'factoryClass': factory}
        player['compatibility']['exports'] = packed(exports)
        players.append(player)
    add('pair-player-engines-distinct', 'checkPair', players)
    conflicting = copy.deepcopy(players)
    conflicting[1]['player']['engineId'] = 100
    add('pair-player-engines-conflict', 'checkPair', conflicting, exception=illegal,
        message='Player engineId 100 conflicts: consumer / provider')
    bad_registration = copy.deepcopy(players)
    bad_registration[0]['player']['engineId'] = '100'
    add('pair-registration-before-imports', 'checkPair', bad_registration, exception=illegal,
        message='consumer: player.engineId must be an integer')
    player = copy.deepcopy(plugin)
    player.update(category='player', player=players[0]['player'])
    player['compatibility']['exports'] = players[0]['compatibility']['exports']
    add('check-player-registration', 'check', [player, host])
    player_bad = copy.deepcopy(player)
    player_bad['compatibility']['exports'] = packed('plugin.A\n')
    add('check-player-export-registration', 'check', [player_bad, host], exception=illegal,
        message='alpha: factory class and public static create must be exported by this plugin')

    guard_plugin = {'pluginId': 'alpha', 'guardSha256': 'synthetic-sha'}
    path = 'lib/arm64-v8a/libmobile_guard.so'
    guard = {'files': [{'path': 'unrelated', 'sha256': 'ignored'}, {'path': path, 'sha256': 'synthetic-sha'}]}
    add('guard-match', 'checkGuard$app_mobile', [guard_plugin, guard, 'arm64-v8a'])
    for name, metadata, abi in [
        ('missing', {'files': []}, 'arm64-v8a'),
        ('hash', {'files': [{'path': path, 'sha256': 'other'}]}, 'arm64-v8a'),
        ('abi', guard, 'armeabi-v7a'),
        ('first-duplicate-wins', {'files': [{'path': path, 'sha256': 'other'}, {'path': path, 'sha256': 'synthetic-sha'}]}, 'arm64-v8a'),
    ]:
        add('guard-' + name, 'checkGuard$app_mobile', [guard_plugin, metadata, abi], exception=illegal,
            message='alpha 插件与当前本体的原生库不匹配，请从同一发布页选择对应架构的插件')
    add('guard-malformed-file', 'checkGuard$app_mobile', [guard_plugin, {'files': [1]}, 'arm64-v8a'], exception=malformed)
    add('guard-no-files', 'checkGuard$app_mobile', [guard_plugin, {}, 'arm64-v8a'], exception=malformed)
    add('guard-null-abi', 'checkGuard$app_mobile', [guard_plugin, guard, None], exception='java.lang.NullPointerException')

    for name, required, provided, exception in [
        ('subset', packed('A\n'), packed('A\nB\n'), None),
        ('missing', packed('A\n'), packed('B\n'), illegal),
        ('empty', '', '!', None),
        ('null', None, None, None),
        ('empty-decoded', packed(''), packed(''), None),
        ('provider-decoded-first', packed(''), '!', illegal),
        ('line-exact', packed('M|Lx;->a()V|1\n'), packed('M|Lx;->a()V|9\n'), illegal),
    ]:
        add('symbols-' + name, 'checkSymbols', [required, provided, 'synthetic-symbol-message'], exception=exception,
            message='synthetic-symbol-message' if name in ('missing', 'line-exact') else None)
    for name, text, result in [
        ('empty', '', []), ('lines', 'B\nA\nA\n\n', ['A', 'B']),
        ('crlf', 'A\r\nB\rC\n', ['A', 'B', 'C']),
        ('spaces', ' A \n\t\n', ['\t', ' A ']), ('unicode', '中文\nΩ\n', ['Ω', '中文']),
    ]:
        add('decode-' + name, 'decode', [packed(text)], result=result)
    for name, encoded, exception in [
        ('raw-empty', '', 'java.io.EOFException'), ('base64', '!', illegal),
        ('not-gzip', base64.b64encode(b'plain').decode(), 'java.util.zip.ZipException'),
        ('truncated-gzip', base64.b64encode(gzip.compress(b'A\n')[:-4]).decode(), 'java.io.EOFException'),
        ('base64-newline', packed('A\n') + '\n', illegal),
        ('null', None, 'java.lang.NullPointerException'),
    ]:
        add('decode-' + name, 'decode', [encoded], exception=exception)
    invalid_utf8 = base64.b64encode(gzip.compress(b'\xff\n')).decode()
    add('decode-invalid-utf8-replaced', 'decode', [invalid_utf8], result=['\ufffd'])
    add('symbols-direct', 'symbols', [packed('B\nA\n')], result=['A', 'B'])
    cache_result = {key: True for key in ('hitIdentity', 'hitMutationVisible', 'accessPromotes', 'oldestEvicted',
                    'evictionRecreates', 'decodeBypassesCache', 'failureNotCached')}
    cache_result.update(sizeAt32=32, sizeAfter33=32)
    add('cache-access-order-and-mutation', 'cache', result=cache_result)
    bridge_keys = ('nonStringKeyHidden', 'wrongValueHidden', 'typedGet', 'getOrDefault', 'typedDefault',
                   'views', 'typedViews', 'wrongRemoveHidden', 'typedRemove', 'remove', 'typedRemoveOne')
    add('cache-helper-bridges', 'bridges', result=dict.fromkeys(bridge_keys, True))
    for kind, result, exception in [
        ('encoded-at', None, 'java.util.zip.ZipException'), ('encoded-over', None, illegal),
        ('characters-at', 1, None), ('characters-over', None, illegal),
        ('entries-at', 1000000, None), ('entries-over-empty', None, illegal), ('entries-over-duplicate', None, illegal),
    ]:
        add('decode-limit-' + kind, 'limit', result=result, exception=exception, kind=kind,
            message='插件接口信息过大' if exception == illegal else None)
    require(len({case['name'] for case in cases}) == len(cases), 'Duplicate fixture names')
    return cases


def slice_methods(text, roots):
    """Keep unchanged method text and its same-class call closure; discard unused Android entry points."""
    owner = re.search(r'^\.class[^\n]* (L[^;]+;)', text, re.M).group(1)
    blocks = METHODS.findall(text)
    by_name = {}
    for block in blocks:
        name = block.splitlines()[0].rsplit(' ', 1)[-1].split('(', 1)[0]
        by_name.setdefault(name, []).append(block)
    selected = set(roots) | ({'<clinit>'} if '<clinit>' in by_name else set())
    pending = list(selected)
    while pending:
        name = pending.pop()
        require(name in by_name, 'Missing dependency method: ' + owner + '->' + name)
        for block in by_name[name]:
            for called in re.findall(re.escape(owner) + r'->([^\s(]+)\(', block):
                if called not in selected:
                    selected.add(called)
                    pending.append(called)
    return text[:text.index('.method')] + '\n\n'.join(
        block for block in blocks if block.splitlines()[0].rsplit(' ', 1)[-1].split('(', 1)[0] in selected) + '\n'


def cpu_limit():
    """Bound child CPU time so a runaway loop dies without depending on wall clock.

    Wall-clock deadlines are unreliable on a suspended device; the CPU limit keeps
    the guard meaningful while COMMAND_SECONDS only backstops a blocked child."""
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (CPU_SECONDS, CPU_SECONDS + 5))


class Runner:
    def __init__(self, settings, work):
        self.settings, self.work, self.commands = settings, work, []
        self.tools = settings['tools']
        self.env = dict(os.environ, JAVA_HOME=str(self.tools['java'].resolve().parent.parent),
                        PATH=str(self.tools['java'].parent) + os.pathsep + os.environ.get('PATH', ''),
                        TMPDIR=str(work / 'tmp'), PYTHONDONTWRITEBYTECODE='1',
                        JAVA_TOOL_OPTIONS='-Djava.io.tmpdir="' + str(work / 'tmp') + '"')
        self.env.pop('_JAVA_OPTIONS', None)
        self.env.pop('JDK_JAVA_OPTIONS', None)

    def run(self, args, label):
        args = list(map(str, args))
        process = subprocess.run(args, cwd=ROOT, env=self.env, text=True,
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        log = self.work / 'logs' / (label + '.log')
        log.write_text('$ ' + repr(args) + '\n' + process.stdout + '\n[exit code: ' + str(process.returncode) + ']\n')
        self.commands.append({'label': label, 'exitCode': process.returncode, 'log': str(log)})
        require(process.returncode == 0, 'Command failed: ' + label + '; see ' + str(log))
        require('There is already a label' not in process.stdout and not re.search(r'\[\d+,\d+\]', process.stdout),
                'Assembler diagnostic: ' + label + '; see ' + str(log))
        return process.stdout.strip()

    def disassemble(self, dex, owners, output, label):
        self.run([self.tools['baksmali'], 'disassemble', dex, '--classes',
                  ','.join('L' + owner + ';' for owner in owners), '-o', output, '-j', '2'], label)

    def convert(self, tree, destination, label):
        dex = destination / 'selected.dex'
        self.run([self.tools['smali'], 'assemble', tree, '-o', dex, '-j', '1'], label + '-smali')
        converted = destination / 'converted.jar'
        self.run([self.tools['bash'], self.tools['dex2jar'], '--force', '-o', converted, dex], label + '-dex2jar')
        require(not list(destination.glob('*error*.zip')), 'dex2jar error archive: ' + label)
        expected = {path.relative_to(tree).with_suffix('.class').as_posix() for path in tree.rglob('*.smali')}
        with zipfile.ZipFile(converted) as archive:
            require({name for name in archive.namelist() if name.endswith('.class')} == expected,
                    'Converted class set differs: ' + label)
        fixed = destination / 'actual.jar'
        self.run([self.tools['java'], '-cp', self.frame_cp, 'FrameFix', converted, fixed], label + '-frames')
        return fixed


def dependencies(settings):
    spec, checked = settings['manifest'], {}
    for group, names in [('tools', ('java', 'javac', 'bash', 'smali', 'baksmali', 'dex2jar')),
                         ('libraries', ('json', 'kotlin', 'smali', 'baksmali', 'dexlib2')),
                         ('inputs', ('host',))]:
        for name in names:
            require(name in spec[group], 'Add pinned ' + group + '/' + name + ' to tools/build-inputs.json')
            path = settings[group][name]
            require(path.is_file(), 'Missing ' + group + '/' + name + ': ' + str(path))
            digest = sha(path)
            require(digest == spec[group][name]['sha256'], 'SHA-256 mismatch: ' + group + '/' + name)
            checked[group + '/' + name] = {'path': str(path), 'sha256': digest}
    directory = settings['dex2jarLibraries']
    jars = sorted(directory.glob('*.jar'))
    digest = hashlib.sha256()
    for path in jars:
        digest.update(path.name.encode() + b'\0' + bytes.fromhex(sha(path)))
    lock = spec['dex2jarLibraries']
    require(len(jars) == lock['jarCount'] and digest.hexdigest() == lock['sha256'], 'dex2jar library set changed')
    checked['dex2jarLibraries'] = {'path': str(directory), 'jarCount': len(jars), 'sha256': digest.hexdigest()}
    require(sha(settings['inputs']['host']) == HOST_SHA, 'Dependency APK is not the issued Hotfix2 APK')
    require((directory / 'asm-9.5.jar').is_file(), 'Pinned dex2jar set lacks asm-9.5.jar')
    return checked


def compare(cases, before, after):
    require(len(before) == len(after) == len(cases), 'JVM case count differs')
    failures = []
    assertions = 0
    for fixture, reference, candidate in zip(cases, before, after):
        require(reference.get('name') == candidate.get('name') == fixture['name'], 'JVM case order differs')
        for key, value in fixture['expected'].items():
            assertions += 1
            if reference.get(key) != value:
                failures.append({'case': fixture['name'], 'kind': 'reference-expectation',
                                 'field': key, 'expected': value, 'actual': reference.get(key)})
        assertions += 1
        if reference != candidate:
            failures.append({'case': fixture['name'], 'kind': 'differential', 'reference': reference, 'candidate': candidate})
    return failures, assertions


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('reference-dex', 'candidate-dex', 'work', 'report'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--config', type=Path)
    args = parser.parse_args(argv)
    spec = importlib.util.spec_from_file_location('host_compat_build_settings', ROOT / 'tools/build.py')
    build = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(build)
    settings = build.load_settings(args.config)
    reference, candidate, work, report_path = (getattr(args, name).resolve() for name in
                                               ('reference_dex', 'candidate_dex', 'work', 'report'))
    require(reference.is_file() and candidate.is_file(), 'Both input DEX files must exist')
    require(sha(reference) == REFERENCE_SHA, 'Reference DEX is not issued Hotfix2 classes2.dex')
    require(not work.exists(), 'Work directory must be new: ' + str(work))
    require(not report_path.exists(), 'Report must be new: ' + str(report_path))
    require(report_path not in (reference, candidate), 'Report overlaps an input')
    require(ROOT not in work.parents or ROOT / 'build' in work.parents, 'In-tree intermediates belong in build/')
    checked = dependencies(settings)
    work.mkdir(parents=True)
    (work / 'logs').mkdir()
    (work / 'tmp').mkdir()
    runner = Runner(settings, work)
    report = {'status': 'FAIL', 'referenceDexSha256': sha(reference), 'candidateDexSha256': sha(candidate),
              'referenceApkSha256': HOST_SHA, 'inputsAndTools': checked, 'deviceTestsExecuted': False,
              'boundaries': [
                  'Both target classes are selected from each actual DEX; no compatibility Java source is compiled by this test.',
                  'Common dependency bytecode comes from the pinned issued APK, sliced to checkApi/validatePair method closures.',
                  'org.json is a JSR-353-backed test adapter, not Android org.json; malformed JSON messages describe that adapter.',
                  'Kotlin stdlib class visibility is opened in a separate test copy for R8 multifile references.',
                  'dex2jar classes use ASM COMPUTE_MAXS and Java 5 class format; JVM verification remains enabled.',
                  'NPE messages are normalized; explicit validation and compression messages are compared exactly.',
                  'No Android startup, native identity, signing, user plugin payload, device execution or concurrency scheduling is exercised.',
              ]}
    try:
        asm = settings['dex2jarLibraries'] / 'asm-9.5.jar'
        frame_classes = work / 'frame-classes'
        frame_classes.mkdir()
        runner.run([runner.tools['javac'], '--release', '8', '-cp', asm, '-d', frame_classes,
                    HERE / 'jvm/FrameFix.java'], 'javac-frame-fix')
        runner.frame_cp = os.pathsep.join(map(str, (frame_classes, asm)))
        kotlin = work / 'kotlin-public.jar'
        runner.run([runner.tools['java'], '-cp', runner.frame_cp, 'FrameFix', settings['libraries']['kotlin'],
                    kotlin, 'public'], 'kotlin-test-visibility')
        common = work / 'common'
        common.mkdir()
        common_tree = common / 'smali'
        common_tree.mkdir()
        found = set()
        with zipfile.ZipFile(settings['inputs']['host']) as apk:
            for name in ('classes.dex', 'classes2.dex'):
                path = common / name
                path.write_bytes(apk.read(name))
                selection = common / name.replace('.dex', '-selected')
                runner.disassemble(path, DEPENDENCIES, selection, 'deps-' + name.replace('.', '-'))
                for source in selection.rglob('*.smali'):
                    relative = source.relative_to(selection)
                    require(relative.as_posix() not in found, 'Duplicate dependency class')
                    found.add(relative.as_posix())
                    text = source.read_text()
                    if source.stem == 'OpenPluginLoader':
                        text = slice_methods(text, {'checkApi'})
                    if source.stem == 'OpenPlayers':
                        text = slice_methods(text, {'validatePair', 'validateRegistration', 'access$000', 'access$100', 'access$200'})
                    target = common_tree / relative
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_text(text)
                path.unlink()
        require(found == {owner + '.smali' for owner in DEPENDENCIES}, 'Missing issued dependency class')
        common_jar = runner.convert(common_tree, common, 'deps')
        actual = {}
        class_counts = {}
        for label, dex in (('reference', reference), ('candidate', candidate)):
            destination = work / label
            destination.mkdir()
            tree = destination / 'smali'
            runner.disassemble(dex, TARGETS, tree, label + '-select')
            files = sorted(tree.rglob('*.smali'))
            require({path.relative_to(tree).as_posix() for path in files} == {owner + '.smali' for owner in TARGETS},
                    label + ' DEX lacks target classes')
            class_counts[label] = {path.relative_to(tree).as_posix(): len(METHODS.findall(path.read_text())) for path in files}
            actual[label] = runner.convert(tree, destination, label)
        classes = work / 'harness-classes'
        classes.mkdir()
        classpath = os.pathsep.join(map(str, (settings['libraries']['json'], kotlin, common_jar)))
        runner.run([runner.tools['javac'], '--release', '8', '-encoding', 'UTF-8', '-cp', classpath, '-d', classes,
                    HERE / 'jvm/CompatibilityHarness.java',
                    *sorted((HERE / 'jvm/org/json').glob('*.java'))], 'javac-harness')
        cases = fixtures()
        fixture_path = work / 'fixtures.json'
        fixture_path.write_text(json.dumps([{key: value for key, value in case.items() if key != 'expected'}
                                           for case in cases], ensure_ascii=False, separators=(',', ':')) + '\n')
        observations = {}
        for label in ('reference', 'candidate'):
            output = work / (label + '-results.json')
            runner.run([runner.tools['java'], '-ea', '-Xmx384m', '-cp',
                        os.pathsep.join(map(str, (classes, actual[label]))) + os.pathsep + classpath,
                        'CompatibilityHarness', fixture_path, output], label + '-jvm')
            observations[label] = json.loads(output.read_text())
        failures, assertion_count = compare(cases, observations['reference'], observations['candidate'])
        report.update(status='FAIL' if failures else 'PASS', caseCount=len(cases), assertionCount=assertion_count,
                      differentialMatch=observations['reference'] == observations['candidate'],
                      referenceExpectationsMatch=not any(row['kind'] == 'reference-expectation' for row in failures),
                      targetMethodCounts=class_counts, dependencyClassCount=len(found),
                      fixtureSha256=sha(fixture_path), failures=failures,
                      cases=[dict(row, candidate=observations['candidate'][index]) for index, row in enumerate(observations['reference'])])
        require(not failures, 'Compatibility regression: ' + str(len(failures)) + ' failed comparisons')
    except Exception as error:
        report['error'] = str(error)
        raise
    finally:
        report['commands'] = runner.commands
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({'status': report['status'], 'caseCount': report['caseCount'],
                      'assertionCount': report['assertionCount'], 'report': str(report_path)}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (ValueError, RuntimeError, OSError) as error:
        print('COMPATIBILITY_CHECK_FAILED: ' + str(error), file=sys.stderr)
        raise SystemExit(1)
