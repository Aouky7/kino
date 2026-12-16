"""Bounded actual-DEX build.20 downloader replay; never compile production code."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import zipfile

import downloader_check as legacy
from compatibility_check import ROOT, Runner, dependencies, METHODS, require, sha

PREFIX = legacy.PREFIX
CANCEL_FACTORY = PREFIX + '$$ExternalSynthetic$kp$c5b6eb96555ceb4fac6f8baf295a1fb5'
TARGETS20 = legacy.TARGETS + (PREFIX + 'PluginDownloaderKt',
                            PREFIX + 'PluginDownloader$download$4$1$1',
                            PREFIX + 'PluginDownloader$download$5$1', CANCEL_FACTORY)
EXTRA_CASES = {'callback-signatures', 'cancel-blocking-rendezvous',
               'cancel-runnable-error', 'cancel-executor-identity', 'cancel-finished-timeout'}


def check_case_scope(cases):
    names = [case['name'] for case in cases]
    original = (ROOT / 'host/tests/jvm/DownloaderHarness.java').read_text()
    declared = re.search(r'static final String\[\] NAMES=\{([^}]+)\};', original)
    require(declared is not None, 'Legacy downloader case inventory missing')
    baseline = json.loads('[' + declared[1] + ']')
    require(len(baseline) == 55 and len(names) == len(set(names)) == 60 and
            names[:55] == baseline and set(names[55:]) == EXTRA_CASES,
            'Downloader requires all 55 legacy and five executor cases')


def compare(reference, candidate):
    """Check each version's explicit oracle; async cancellation is allowed to differ."""
    require(reference and len(reference) == len(candidate), 'Downloader case count differs')
    require([c['name'] for c in reference] == [c['name'] for c in candidate], 'Downloader case order differs')
    require(len({c['name'] for c in reference}) == len(reference), 'Duplicate downloader case')
    failures, count = [], 0
    for label, cases in (('reference', reference), ('candidate', candidate)):
        for case in cases:
            require(case['actual'] and case['actual'].keys() == case['expected'].keys(),
                    'Incomplete independent downloader expectation: ' + case['name'])
            for field, expected in case['expected'].items():
                count += 1
                actual = case['actual'][field]
                if actual != expected:
                    failures.append(dict(kind=label + '-expectation', case=case['name'],
                                         field=field, expected=expected, actual=actual))
    return failures, count


def reject_shadows(paths, forbidden):
    for path in paths:
        path = Path(path)
        names = ({p.relative_to(path).as_posix() for p in path.rglob('*.class')}
                 if path.is_dir() else legacy.class_names(path))
        require(not names.intersection(forbidden), 'Downloader class shadow: ' + str(path))


def run(settings, inputs, host_report, work, out):
    work, out = Path(work), Path(out)
    inputs = {name: Path(value).resolve() for name, value in inputs.items()}
    require(not work.exists(), 'Downloader work must be fresh')
    require(not (out / 'downloader.json').exists(), 'Downloader report must be fresh')
    require(host_report.get('status') == 'PASS', 'Downloader requires a passing host build report')
    for name in ('referencePrimary', 'referenceSecondary', 'candidatePrimary', 'candidateSecondary'):
        require(inputs[name].is_file(), 'Missing downloader input: ' + name)
    require(sha(inputs['referenceSecondary']) == legacy.REFERENCE_SHA, 'Downloader reference DEX differs')
    for member, split in (('classes.dex', 'Primary'), ('classes2.dex', 'Secondary')):
        require(host_report['dex'][member]['sha256'] == sha(inputs['candidate' + split]),
                'Downloader candidate digest differs: ' + member)
        with zipfile.ZipFile(settings['inputs']['host']) as archive:
            require(hashlib.sha256(archive.read(member)).hexdigest() == sha(inputs['reference' + split]),
                    'Downloader reference APK member differs: ' + member)
    require(ROOT not in work.parents or ROOT / 'build' in work.parents,
            'Downloader intermediates inside the checkout belong in build/')
    checked = dependencies(settings)
    coroutines = settings['libraries']['coroutines']
    require(sha(coroutines) == legacy.COROUTINES_SHA ==
            settings['manifest']['libraries']['coroutines']['sha256'], 'Pinned real coroutines changed')
    checked['libraries/coroutines'] = dict(path=str(coroutines), sha256=sha(coroutines))
    initial_inputs = {name: sha(path) for name, path in inputs.items()}
    work.mkdir(parents=True)
    for name in ('logs', 'tmp', 'frame-classes', 'harness-classes'):
        (work / name).mkdir()
    runner = Runner(settings, work)
    report = dict(status='FAIL', referenceDexSha256=sha(inputs['referenceSecondary']),
                  candidateDexSha256=sha(inputs['candidateSecondary']),
                  referenceExpectationsMatch=False, candidateExpectationsMatch=False,
                  targetOriginsVerified=False, caseCount=0, assertionCount=0,
                  inputsAndTools=checked, deviceTestsExecuted=False, candidateDexPatched=False,
                  inputs={name: dict(path=str(path), sha256=initial_inputs[name]) for name, path in inputs.items()},
                  boundaries=[
                      'Six complete legacy and ten complete build.20 classes are selected from actual input DEX; no production source or target stubs are compiled.',
                      'Only selected-copy smali assembly, dex2jar translation and ASM frame/visibility repair are used; all four supplied input DEX remain unchanged.',
                      'Shipped pinned Hotfix2 OkHttp/Okio plus their R8 helper closure execute with real pinned Kotlin 2.2.10 and coroutines 1.10.2.',
                      'Each case uses a fresh parentless classloader with target/common/Kotlin/coroutine origins and archive shadow checks.',
                      'Call.Factory, Call and body delivery are programmed; host filesystem IO, continuations, Job cancellation and NonCancellable finished-waiting execute for real.',
                      'Build.20 cancellation runs its shipped Kt executor, thread factory, Runnable and 1500ms finished-wait timeout with bounded latches; no sleep-based scheduling assertions.',
                      'Reference and candidate each have explicit expected behavior; async behavior is not required to match inline legacy cancellation.',
                      'No Android/ART, device storage, sockets, DNS, TLS, redirects, real network scheduling, startup or S1 verification is claimed.',
                  ])
    try:
        asm = settings['dex2jarLibraries'] / 'asm-9.5.jar'
        runner.run([runner.tools['javac'], '--release', '8', '-cp', asm, '-d', work / 'frame-classes',
                    ROOT / 'host/tests/jvm/FrameFix.java'], 'downloader20-frames-javac')
        runner.frame_cp = os.pathsep.join(map(str, (work / 'frame-classes', asm)))
        kotlin = work / 'kotlin-public.jar'
        runner.run([runner.tools['java'], '-cp', runner.frame_cp, 'FrameFix',
                    settings['libraries']['kotlin'], kotlin, 'public'], 'downloader20-kotlin-visibility')
        common, common_names = legacy.common_classes(runner, inputs['referenceSecondary'], settings, work)
        actual, inventories, counts = {}, {}, {}
        for label, targets in (('reference', legacy.TARGETS), ('candidate', TARGETS20)):
            dest = work / label
            dest.mkdir()
            located = {}
            for split in ('Primary', 'Secondary'):
                text = runner.run([runner.tools['baksmali'], 'list', 'classes', inputs[label + split]],
                                  'downloader20-' + label + '-' + split.lower() + '-inventory')
                names = {line[1:-1] for line in text.splitlines() if line.startswith('L') and line.endswith(';')}
                require(not names.intersection(located), 'Duplicate class across downloader DEX pair')
                located.update({name: split for name in names})
            require(set(targets) <= located.keys(), 'Missing complete downloader target class: ' + label)
            require(all(located[name] == 'Secondary' for name in targets), 'Downloader target DEX partition differs')
            downloader_names = {name for name in located if name.startswith(PREFIX + 'PluginDownloader')}
            require(downloader_names == set(targets) - {PREFIX + 'PluginDownloadProgress', CANCEL_FACTORY},
                    'Unexpected downloader class closure: ' + label)
            tree = dest / 'smali'
            runner.disassemble(inputs[label + 'Secondary'], targets, tree, 'downloader20-' + label + '-select')
            texts = {p.relative_to(tree).with_suffix('').as_posix(): p.read_text() for p in tree.rglob('*.smali')}
            require(texts.keys() == set(targets), 'Complete downloader class set differs: ' + label)
            counts[label] = {name: len(METHODS.findall(text)) for name, text in texts.items()}
            require(all(counts[label].values()), 'Empty downloader target class')
            if label == 'reference':
                require(sum(counts[label].values()) == 26, 'Legacy complete downloader method inventory differs')
            else:
                require(sum(counts[label].values()) == 38, 'Build.20 complete downloader method inventory differs')
                validate_build20(texts)
            inventories[label] = {name: dict(partition=located[name], smaliSha256=hashlib.sha256(text.encode()).hexdigest())
                                  for name, text in texts.items()}
            actual[label] = runner.convert(tree, dest, 'downloader20-' + label)
        harness = work / 'harness-classes'
        cp = os.pathsep.join(map(str, (actual['reference'], common, kotlin, coroutines, settings['libraries']['json'])))
        runner.run([runner.tools['javac'], '--release', '8', '-encoding', 'UTF-8', '-cp', cp, '-d', harness,
                    Path(__file__).with_name('DownloaderHarness20.java')], 'downloader20-harness-javac')
        forbidden = {name + '.class' for name in TARGETS20 + tuple(common_names)}
        reject_shadows((harness, kotlin, coroutines, settings['libraries']['json']), forbidden)
        reject_shadows((common,), {name + '.class' for name in TARGETS20})
        require(legacy.class_names(common) == {name + '.class' for name in common_names},
                'HTTP common archive inventory changed')
        observations, origins = {}, {}
        for label in ('reference', 'candidate'):
            result = work / (label + '-results.json')
            cp = os.pathsep.join(map(str, (harness, actual[label], common, kotlin, coroutines, settings['libraries']['json'])))
            runner.run([runner.tools['java'], '-ea', '-Xmx256m', '-Dkotlinx.coroutines.debug=off',
                        '-Ddownloader.variant=' + label, '-cp', cp, 'DownloaderHarness20', result,
                        actual[label], common, kotlin, coroutines, work / label / 'files'],
                       'downloader20-' + label + '-jvm')
            value = json.loads(result.read_text())
            require(value.get('targetOriginsVerified') is True, 'Downloader origin verification missing')
            check_case_scope(value['cases'])
            observations[label], origins[label] = value['cases'], value['origins']
        control = work / 'negative-origins.json'
        runner.run([runner.tools['java'], '-ea', '-Xmx256m', '-Ddownloader.variant=candidate',
                    '-Ddownloader.negative-origins=true', '-cp', cp, 'DownloaderHarness20', control,
                    actual['candidate'], common, kotlin, coroutines, work / 'negative-files'],
                   'downloader20-negative-origins')
        rejected = json.loads(control.read_text())['rejectedOrigins']
        require(rejected == [(PREFIX + 'PluginDownloader').replace('/', '.'), 'okhttp3.Request',
                             'kotlin.Unit', 'kotlinx.coroutines.Job'], 'Downloader origin negative controls failed')
        failures, assertions = compare(observations['reference'], observations['candidate'])
        require({name: sha(path) for name, path in inputs.items()} == initial_inputs, 'Downloader input DEX changed')
        report.update(status='FAIL' if failures else 'PASS', caseCount=len(observations['candidate']),
                      assertionCount=assertions + len(rejected), failures=failures, observations=observations, classOrigins=origins,
                      referenceExpectationsMatch=not any(f['kind'] == 'reference-expectation' for f in failures),
                      candidateExpectationsMatch=not any(f['kind'] == 'candidate-expectation' for f in failures),
                      targetOriginsVerified=True, inputsUnchanged=True, targetMethodCounts=counts,
                      targetInventory=inventories, commonClassNames=common_names,
                      negativeControls=dict(rejectedClassOrigins=rejected),
                      targetMethodsSliced=False, fullClassSelectionVerified=True,
                      differentialMatch=observations['reference'] == observations['candidate'])
        require(not failures, 'Build.20 downloader expectations failed: ' + repr(failures[:4]))
    except Exception as error:
        report['error'] = type(error).__name__ + ': ' + str(error)
        raise
    finally:
        report['commands'] = runner.commands
        sources = (Path(__file__), Path(__file__).with_name('DownloaderHarness20.java'),
                   ROOT / 'host/tests/downloader_check.py', ROOT / 'host/tests/compatibility_check.py',
                   ROOT / 'host/tests/jvm/FrameFix.java', ROOT / 'host/tests/jvm/DownloaderHarness.java')
        report['testSources'] = {p.relative_to(ROOT).as_posix(): sha(p) for p in sources}
        out.mkdir(parents=True, exist_ok=True)
        (out / 'downloader.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    return report


def validate_build20(texts):
    require(set(texts) == set(TARGETS20), 'Build.20 downloader class closure differs')
    handler = texts[PREFIX + 'PluginDownloader$download$4$1']
    runnable = texts[PREFIX + 'PluginDownloader$download$4$1$1']
    executor = texts[PREFIX + 'PluginDownloaderKt']
    factory = texts[CANCEL_FACTORY]
    callback = texts[PREFIX + 'PluginDownloader$download$4$2']
    callback_signature = ('<init>(Ljava/io/File;Lkotlinx/coroutines/CompletableDeferred;'
                          'Lkotlinx/coroutines/CancellableContinuation;L' + PREFIX +
                          'PluginDownloader;Lkotlin/jvm/functions/Function1;)V')
    handler_signature = '<init>(L' + PREFIX + 'PluginDownloader;Lokhttp3/Call;)V'
    for text, expected, label in ((handler, handler_signature, 'cancellation handler'),
                                  (callback, callback_signature, 'response callback')):
        require(re.findall(r'^\.method public constructor (\S+)', text, re.M) == [expected],
                'Build.20 ' + label + ' constructor ABI differs')
    require('access$getPluginCancelExecutor$p()Ljava/util/concurrent/ExecutorService;' in handler and
            'Ljava/util/concurrent/Executor;->execute(Ljava/lang/Runnable;)V' in handler,
            'Build.20 cancellation handler does not schedule the shipped executor')
    require('Lokhttp3/Call;->cancel()V' in runnable and '.catchall' in runnable,
            'Build.20 cancellation Runnable boundary differs')
    require('newCachedThreadPool(Ljava/util/concurrent/ThreadFactory;)' in executor and
            '"plugin-cancel"' in executor and '->setDaemon(Z)V' in executor,
            'Build.20 cancellation daemon executor differs')
    require('.implements Ljava/util/concurrent/ThreadFactory;' in factory and
            'PluginDownloaderKt;->$r8$lambda$' in factory,
            'Build.20 cancellation thread factory differs')
    waiter = texts[PREFIX + 'PluginDownloader$download$5']
    require('const-wide/16 v1, 0x5dc' in waiter and
            'TimeoutKt;->withTimeoutOrNull(JLkotlin/jvm/functions/Function2;Lkotlin/coroutines/Continuation;)' in waiter,
            'Build.20 cancellation finished-wait timeout differs')
