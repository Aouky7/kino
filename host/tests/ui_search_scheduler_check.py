#!/usr/bin/env python3
"""Behaviour replay of the UI SearchViewModel scheduler seam on a controlled JVM.

The released UI DEX (reference and candidate) is sliced down to the SearchViewModel owner and
its continuation/composite companions, reassembled, converted with dex2jar and frame-fixed, so
`submitTask`, `takeNextTask`, `startNextTask`, `markFinished` and `finishIfDone` execute their
real bytecode. Android, coroutines, OkGo and JsLoader are test doubles. This is neither Android
nor device testing, and no network, dispatcher or plugin is executed.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import re
import shutil
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import core_sourcebean_check as sourcebean  # noqa: E402

require, sha = sourcebean.require, sourcebean.sha
HARNESS = HERE / 'ui_search_scheduler_jvm'
OWNER = 'com/github/tvbox/osc/mobile/data/SearchViewModel'
OWNERS = (
    OWNER,
    OWNER + '$Companion',
    OWNER + '$SearchTask',
    OWNER + '$submitTask$1',
    'com/github/tvbox/osc/mobile/data/SearchUiState',
    'com/github/tvbox/osc/mobile/data/TrendingState',
    'com/github/tvbox/osc/mobile/data/$$ExternalSynthetic$kp$8d52c23d3fe8407334e8d3738e536788',
    'com/github/tvbox/osc/mobile/data/$$ExternalSynthetic$kp$fc82335ca2f766847841fb6db3fc2284',
)
MIGRATED = {OWNER, 'com/github/tvbox/osc/mobile/data/SearchUiState'}
METHODS = (
    'submitTask(Lcom/github/tvbox/osc/mobile/data/SearchViewModel$SearchTask;)Z',
    'takeNextTask(Ljava/lang/String;)Lcom/github/tvbox/osc/mobile/data/SearchViewModel$SearchTask;',
    'startNextTask(Ljava/lang/String;)Z',
    'markFinished(Ljava/lang/String;Ljava/lang/String;)Z',
    'finishIfDone(Ljava/lang/String;)V',
)
# release13-final-4 UI DEX: the frozen base this batch must leave untouched outside the five methods.
REFERENCE_SHA = '5d202c5e7f69813c73586ad9e6898b38eac74c6f4e00fcdfa96a734a597bea2b'
SDKS = (29, 34, 35)
RUNNER_SOURCES = ('host/tests/ui_search_scheduler_check.py', 'host/tests/jvm/FrameFix.java')


def max_threads(sdk):
    return 24 if sdk >= 35 else 18 if sdk >= 30 else 12


def task(key, token='t-main', word='\u5173\u952e\u8bcd', name=None):
    return dict(key=key, name=name or ('Source ' + key), word=word, token=token)


def case(name, steps, tasks, pending=(), waiting=(), started_keys=(), started_tasks=(),
         jobs=(), scheduler=True, token='t-main', searching=True, failures=0):
    return dict(name=name, currentToken=token, tasks=tasks, pending=list(pending), waiting=list(waiting),
                startedKeys=list(started_keys), startedTasks=list(started_tasks), jobs=list(jobs),
                scheduler=scheduler, state=dict(searching=searching, failures=failures), steps=steps)


def build_cases(sdk):
    limit = max_threads(sdk)
    a, b, c = task('a'), task('b'), task('c')
    other = task('a', token='t-old')
    full = [task('cap-%d' % index) for index in range(limit)]
    under = full[:-1]
    cases = [
        case('submit-missing-key', [dict(op='submit', task='a')], [a]),
        case('submit-token-mismatch', [dict(op='submit', task='a')], [a], pending=['a'], token='t-new'),
        case('submit-accepted', [dict(op='submit', task='a')], [a], pending=['a']),
        case('submit-accepted-no-scheduler', [dict(op='submit', task='a')], [a], pending=['a'], scheduler=False),
        case('submit-at-capacity', [dict(op='submit', task='a')], [a] + full, pending=['a'],
             started_tasks=[t['key'] for t in full]),
        case('submit-under-capacity', [dict(op='submit', task='a')], [a] + under, pending=['a'],
             started_tasks=[t['key'] for t in under]),
        case('take-stale-token', [dict(op='takeNext', token='t-main')],
             [a, task('b', token='t-old')], pending=['a', 'b'], waiting=['b', 'a'], token='t-main'),
        case('take-released-key', [dict(op='takeNext', token='t-main')], [a], waiting=['a']),
        case('take-already-started', [dict(op='takeNext', token='t-main')], [a, b], pending=['a', 'b'],
             started_keys=['a'], waiting=['a', 'b']),
        case('take-empty', [dict(op='takeNext', token='t-main')], []),
        case('take-mixed-order', [dict(op='takeNext', token='t-main')], [a, b, c],
             pending=['a', 'b', 'c'], waiting=['b', 'a', 'c']),
        case('start-token-mismatch', [dict(op='startNext', token='t-old')], [a], pending=['a'], waiting=['a']),
        case('start-accepted', [dict(op='startNext', token='t-main')], [a], pending=['a'], waiting=['a']),
        case('start-capacity-requeue', [dict(op='startNext', token='t-main')], [a, b] + full,
             pending=['a', 'b'], waiting=['a', 'b'], started_tasks=[t['key'] for t in full]),
        case('start-empty', [dict(op='startNext', token='t-main')], []),
        case('mark-finished', [dict(op='markFinished', key='a', token='t-main')], [a], pending=['a']),
        case('mark-finished-repeat', [dict(op='markFinished', key='a', token='t-main'),
                                      dict(op='markFinished', key='a', token='t-main')], [a], pending=['a']),
        case('mark-finished-stale-token', [dict(op='markFinished', key='a', token='t-old')], [a], pending=['a']),
        case('mark-finished-empty-key', [dict(op='markFinished', key='', token='t-main')], [], pending=['']),
        case('finish-pending-remains', [dict(op='finishIfDone', token='t-main')], [a], pending=['a']),
        case('finish-complete', [dict(op='finishIfDone', token='t-main')], []),
        case('finish-complete-no-scheduler', [dict(op='finishIfDone', token='t-main')], [], scheduler=False),
        case('finish-cas-retry', [dict(op='finishIfDone', token='t-main')], [], failures=2),
        case('finish-stale-token', [dict(op='finishIfDone', token='t-old')], []),
        case('sequence-submit-take-start-finish',
             [dict(op='submit', task='a'), dict(op='takeNext', token='t-main'),
              dict(op='startNext', token='t-main'), dict(op='markFinished', key='a', token='t-main'),
              dict(op='finishIfDone', token='t-main')],
             [a], pending=['a'], waiting=['a'], searching=True),
    ]
    return cases


def simulate(case, sdk):
    """Python mirror of the five methods; independent of the DEX under test."""
    limit = max_threads(sdk)
    pending = set(case['pending'])
    waiting = list(case['waiting'])
    started_keys = set(case['startedKeys'])
    started_tasks = set(case['startedTasks'])
    jobs = set(case['jobs'])
    token = case['currentToken']
    scheduler = case['scheduler']
    searching = case['state']['searching']
    failures = case['state']['failures']
    cas_attempts = 0
    scheduler_calls = []
    network = []
    rows, events = [], []

    def do_submit(key):
        if key in pending and token_task_token(key) == token:
            if len(started_tasks) >= limit:
                return False
            started_tasks.add(key)
            jobs.add(key)
            events.append('launch:%s$submitTask$1:3' % OWNER)
            if scheduler:
                events.append('scheduler.schedule.3000')
                events.append('scheduler.schedule.15000')
                scheduler_calls.extend(['schedule:3000:' + key, 'schedule:15000:' + key])
            return True
        return False

    def token_task_token(key):
        for spec in case['tasks']:
            if spec['key'] == key:
                return spec['token']
        return None

    def do_take():
        while waiting:
            key = waiting.pop(0)
            if token_task_token(key) != token:
                continue
            if key not in pending:
                continue
            if key not in started_keys:
                started_keys.add(key)
                return key
        return None

    for step in case['steps']:
        op = step['op']
        if op == 'submit':
            rows.append(dict(op=op, **{'return': do_submit(step['task'])}))
        elif op == 'takeNext':
            rows.append(dict(op=op, task=do_take()))
        elif op == 'startNext':
            if step['token'] != token:
                rows.append(dict(op=op, **{'return': False}))
            else:
                key = do_take()
                if key is None:
                    rows.append(dict(op=op, **{'return': False}))
                elif not do_submit(key):
                    started_keys.discard(key)
                    waiting.insert(0, key)
                    rows.append(dict(op=op, **{'return': False}))
                else:
                    rows.append(dict(op=op, **{'return': True}))
        elif op == 'markFinished':
            if step['token'] == token and step['key']:
                rows.append(dict(op=op, **{'return': step['key'] in pending}))
                pending.discard(step['key'])
            else:
                rows.append(dict(op=op, **{'return': False}))
        elif op == 'finishIfDone':
            if step['token'] != token or pending:
                rows.append(dict(op=op))
            else:
                searching = False
                cas_attempts += 1 + failures
                if scheduler:
                    scheduler_calls.append('shutdownNow')
                    events.append('scheduler.shutdownNow')
                network.extend(['cancelTag:detail_fallback_search', 'JsLoader.stopSearch'])
                rows.append(dict(op=op))
        else:
            raise ValueError('unknown op ' + op)
    return dict(steps=rows,
                final=dict(pending=sorted(pending), waiting=waiting,
                           startedKeys=sorted(started_keys), startedTasks=sorted(started_tasks),
                           jobs=sorted(jobs), searching=searching, casAttempts=cas_attempts,
                           scheduler=scheduler_calls, network=network))


def compact(observation):
    steps = []
    for row in observation.get('steps', []):
        entry = {'op': row.get('op')}
        if 'return' in row:
            entry['return'] = row['return']
        if 'task' in row:
            entry['task'] = row.get('task')
        steps.append(entry)
    final = observation.get('final', {})
    scheduler = list(final.get('scheduler') or [])
    view = {'steps': steps,
            'final': {key: final.get(key) for key in ('pending', 'waiting', 'startedKeys', 'startedTasks',
                                                     'jobs', 'searching', 'casAttempts', 'network')}}
    view['final']['scheduler'] = scheduler
    if observation.get('exception'):
        view['exception'] = observation['exception']
    return view


class Runner(sourcebean.Runner):
    def javac(self, args, label):
        return self.run([self.tools['javac'], '-source', '8', '-target', '8', '-encoding', 'UTF-8'] + list(args), label)

    def run_frame(self, converted, out, mode='interface-static'):
        args = [self.tools['java'], '-cp', self.frame_cp, 'FrameFix', converted, out]
        if mode:
            args.append(mode)
        self.run(args, 'frames-' + Path(out).stem)
        return out


def select(runner, dex, out, label):
    out.mkdir(parents=True, exist_ok=False)
    tree = out / 'smali'
    runner.run([runner.tools['baksmali'], 'disassemble', '-a', '26', '-j', '2', '--classes',
                ','.join('L' + owner + ';' for owner in OWNERS), '-o', tree, dex],
               label + '-select')
    text = sourcebean.read_tree(tree)
    require(set(text) == set(OWNERS), 'Selected owner set differs: ' + repr(sorted(set(text) ^ set(OWNERS))))
    return text


def convert(runner, tree, out, label):
    out.mkdir(parents=True, exist_ok=False)
    staged = out / 'smali'
    for name, text in tree.items():
        path = staged / (name + '.smali')
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')
    dex = out / 'selected.dex'
    runner.run([runner.tools['smali'], 'assemble', '-a', '26', '-j', '2', '-o', dex, staged], label + '-smali')
    converted = out / 'converted.jar'
    runner.run([runner.tools['bash'], runner.tools['dex2jar'], '--force', '-o', converted, dex],
               label + '-dex2jar')
    require(not list(out.glob('*error*.zip')), 'dex2jar error archive: ' + label)
    expected = set(tree)
    sourcebean.check_jar_classes(converted, expected)
    jar = runner.run_frame(converted, out / 'actual.jar')
    sourcebean.check_jar_classes(jar, expected)
    return dict(jar=jar, dex=dex, tree=tree, dexSha256=sha(dex))


def compile_harness(runner, work, classpath):
    classes = work / 'harness-classes'
    if classes.exists():
        shutil.rmtree(classes)
    classes.mkdir(parents=True)
    sources = sorted(str(path) for path in HARNESS.rglob('*.java'))
    require(sources, 'No harness sources found')
    runner.javac(['-cp', classpath, '-d', str(classes)] + sources, 'javac-harness')
    return classes


def replay(runner, classes, jar, cases, sdk, out, label, kotlin, json_jar):
    fixture = out.parent / (label + '-fixtures.json')
    fixture.parent.mkdir(parents=True, exist_ok=True)
    fixture.write_text(json.dumps(dict(sdkInt=sdk, cases=cases), ensure_ascii=False,
                                  separators=(',', ':')) + '\n', encoding='utf-8')
    result = out.parent / (label + '-results.json')
    runner.run([runner.tools['java'], '-ea', '-Xverify:none', '-Xmx512m', '-cp',
                os.pathsep.join([str(classes), str(kotlin), str(json_jar)]),
                'SchedulerHarness', str(fixture), str(result), str(jar)], label + '-jvm')
    return json.loads(result.read_text())


def compare(cases, reference, candidate, sdk):
    failures, assertions = [], 0
    for case, ref, cand in zip(cases, reference, candidate):
        require(ref.get('name') == cand.get('name') == case['name'], 'JVM case order differs')
        wanted = simulate(case, sdk)
        assertions += len(wanted['steps']) + len(wanted['final'])
        for field in ('steps', 'final'):
            if compact(ref)[field] != wanted[field]:
                failures.append(dict(case=case['name'], kind='reference-expectation', field=field,
                                     expected=wanted[field], actual=compact(ref)[field]))
        assertions += 1
        if compact(ref) != compact(cand):
            failures.append(dict(case=case['name'], kind='differential',
                                 reference=compact(ref), candidate=compact(cand)))
    return failures, assertions


def mutate(tree, kind):
    text = tree[OWNER]
    anchors = {
        'capacity-inverted': ('submitTask(Lcom/github/tvbox/osc/mobile/data/SearchViewModel$SearchTask;)Z',
                             r'if-lt (v\d+), (v\d+), (:\w+)', r'if-ge \1, \2, \3'),
        'take-token-not-compared': ('takeNextTask(Ljava/lang/String;)Lcom/github/tvbox/osc/mobile/data/SearchViewModel$SearchTask;',
                                    r'(\s*)if-nez (v\d+), (:\w+)', r'\1if-eqz \2, \3'),
        'mark-finished-adds': ('markFinished(Ljava/lang/String;Ljava/lang/String;)Z',
                              r'(Ljava/util/Set;->)remove(\(Ljava/lang/Object;\)Z)', r'\1add\2'),
        'finish-keeps-searching': ('finishIfDone(Ljava/lang/String;)V',
                                   r'0x7fffb', '0x7ffff'),
    }
    require(kind in anchors, 'unknown mutation ' + kind)
    identity, pattern, replacement = anchors[kind]
    header = '.method public final ' + identity
    start = text.index(header)
    end = text.index('.end method', start)
    body = text[start:end]
    found = re.search(pattern, body)
    require(found is not None, 'mutation anchor is missing: ' + kind)
    changed_body = body[:found.start()] + re.sub(pattern, replacement, body[found.start():found.end()], count=1) + body[found.end():]
    require(changed_body != body, 'mutation did not change the method: ' + kind)
    return dict(tree, **{OWNER: text[:start] + changed_body + text[end:]})


def sha_of_json(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('reference-dex', 'work', 'report'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--candidate-dex', type=Path)
    parser.add_argument('--config', type=Path)
    parser.add_argument('--expected-reference-sha256', default=REFERENCE_SHA)
    parser.add_argument('--negatives', action='store_true')
    parser.add_argument('--resume', action='store_true')
    args = parser.parse_args(argv)
    spec = importlib.util.spec_from_file_location('search_scheduler_build_settings', ROOT / 'tools/build.py')
    build = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(build)
    settings = build.load_settings(args.config)
    reference_dex, work, report_path = args.reference_dex.resolve(), args.work.resolve(), args.report.resolve()
    candidate_dex = args.candidate_dex.resolve() if args.candidate_dex else reference_dex
    require(reference_dex.is_file() and candidate_dex.is_file(), 'Both DEX inputs must exist')
    require(sha(reference_dex) == args.expected_reference_sha256,
            'Reference DEX is not the frozen pre-search-view UI DEX this batch starts from')
    require(args.resume or not work.exists(), 'Work directory must be new: ' + str(work))
    require(not report_path.exists(), 'Report must be new: ' + str(report_path))
    require(ROOT not in work.parents or ROOT / 'build' in work.parents, 'In-tree intermediates belong in build/')
    work.mkdir(parents=True, exist_ok=args.resume)
    (work / 'logs').mkdir(exist_ok=args.resume)
    (work / 'tmp').mkdir(exist_ok=args.resume)
    runner = Runner(settings, work)
    kotlin = settings['libraries']['kotlin']
    json_jar = settings['libraries']['json']
    source_hashes = {name: sha(ROOT / name) for name in
                     sorted(set(RUNNER_SOURCES) | {p.relative_to(ROOT).as_posix() for p in HARNESS.rglob('*.java')})}
    report = dict(status='FAIL', referenceDexSha256=sha(reference_dex),
                  candidateDexSha256=sha(candidate_dex), owners=list(OWNERS),
                  migratedMethods=list(METHODS), deviceTestsExecuted=False, networkExecuted=False,
                  pluginExecuted=False, dispatcherExecuted=False,
                  boundaries=['Only the UI SearchViewModel scheduler methods execute real DEX bytecode; '
                              'Android Handler/Looper/Build, coroutines, OkGo and JsLoader are doubles.',
                              'The reference side is the frozen release13-final-4 UI DEX; the candidate defaults to it.',
                              'No device, ART, real coroutine dispatcher, network, plugin or Compose rendering is exercised.',
                              'Scheduling is recorded, not executed: advance/timeout/publishResult stay out of this batch.',
                              'Class verification is off because the owner\'s eager pre-50 verifier would need the whole '
                              'app type graph; only the five migrated methods execute.'])
    try:
        frame_classes = work / 'frame-classes'
        frame_classes.mkdir(exist_ok=args.resume)
        asm = settings['dex2jarLibraries'] / 'asm-9.5.jar'
        runner.javac(['-cp', str(asm), '-d', str(frame_classes), str(HERE / 'jvm/FrameFix.java')], 'javac-frame-fix')
        classes = compile_harness(runner, work, os.pathsep.join((str(kotlin), str(json_jar))))
        runner.frame_cp = os.pathsep.join(map(str, (frame_classes, asm, classes)))
        reference_tree = select(runner, reference_dex, work / 'reference-select', 'reference')
        candidate_tree = select(runner, candidate_dex, work / 'candidate-select', 'candidate')
        changed = [name for name in reference_tree if reference_tree[name] != candidate_tree[name]]
        require(not changed or set(changed) <= MIGRATED,
                'Candidate changed a non-target owner: ' + repr(changed))
        reference = convert(runner, reference_tree, work / 'reference-convert', 'reference')
        candidate = convert(runner, candidate_tree, work / 'candidate-convert', 'candidate')
        all_cases, all_reference, all_candidate, assertions = [], [], [], 0
        for sdk in SDKS:
            cases = build_cases(sdk)
            ref = replay(runner, classes, reference['jar'], cases, sdk, work / ('replay-%d' % sdk), 'reference-%d' % sdk, kotlin, json_jar)
            cand = replay(runner, classes, candidate['jar'], cases, sdk, work / ('replay-%d' % sdk), 'candidate-%d' % sdk, kotlin, json_jar)
            failures, count = compare(cases, ref, cand, sdk)
            if failures:
                report['failures'] = failures
                raise ValueError('SearchViewModel scheduler replay differs: ' + failures[0]['case'])
            assertions += count
            all_cases.append(dict(sdkInt=sdk, cases=cases))
            all_reference.extend(ref)
            all_candidate.extend(cand)
        report.update(status='PASS', cases=sum(len(group['cases']) for group in all_cases),
                      assertions=assertions,
                      caseCount=sum(len(group['cases']) for group in all_cases),
                      assertionCount=assertions, referenceSubsetDexSha256=reference['dexSha256'],
                      candidateSubsetDexSha256=candidate['dexSha256'],
                      classCount=len(OWNERS), referenceJarSha256=sha(reference['jar']),
                      candidateJarSha256=sha(candidate['jar']),
                      targetOwnerChanged=bool(changed), changedOwners=changed,
                      sourceHashes=source_hashes,
                      fixtureSha256=sha_of_json(all_cases))
        if args.negatives:
            negatives = []
            for kind in ('capacity-inverted', 'take-token-not-compared', 'mark-finished-adds', 'finish-keeps-searching'):
                mutant_tree = mutate(candidate_tree, kind)
                mutant = convert(runner, mutant_tree, work / ('mutant-' + kind), 'mutant-' + kind)
                differences = []
                for group in all_cases:
                    ref = replay(runner, classes, reference['jar'], group['cases'], group['sdkInt'],
                                 work / ('mutant-replay-%d' % group['sdkInt']),
                                 'mutant-%s-reference-%d' % (kind, group['sdkInt']), kotlin, json_jar)
                    cand = replay(runner, classes, mutant['jar'], group['cases'], group['sdkInt'],
                                  work / ('mutant-replay-%d' % group['sdkInt']),
                                  'mutant-%s-candidate-%d' % (kind, group['sdkInt']), kotlin, json_jar)
                    failures, _ = compare(group['cases'], ref, cand, group['sdkInt'])
                    differences.extend(failure['case'] for failure in failures)
                require(differences, 'Negative control was not detected: ' + kind)
                negatives.append(dict(mutation=kind, detected=True, cases=sorted(set(differences)),
                                      dexSha256=sha(mutant['dex'])))
            report['negatives'] = negatives
        report['status'] = 'PASS'
    finally:
        body = json.dumps(report, ensure_ascii=False, indent=2) + '\n'
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(body, encoding='utf-8')
    print(json.dumps({key: report[key] for key in report if key not in ('failures', 'negatives')}, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
