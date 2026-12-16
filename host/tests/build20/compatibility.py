"""Actual compatibility DEX with explicit static-final normalization expectations."""
import json
from compatibility_check import Runner, packed, require, sha
import regress_host20 as gate


def fixtures():
    cases = []
    def add(name, method, args, reference, candidate):
        cases.append(dict(name=name, method=method, args=args,
                          expected=dict(reference=reference, candidate=candidate)))
    ok = lambda value=None: dict(accepted=True, result=value)
    bad = dict(accepted=False, exception='java.lang.IllegalArgumentException', message='symbol mismatch')
    for name, text, normalized in (
        ('static-final', 'M|Lx;->a()V|25', 'M|Lx;->a()V|9'),
        ('static-final-other-flags', 'M|Lx;->a()V|4121', 'M|Lx;->a()V|4105'),
        ('static-only', 'M|Lx;->a()V|9', 'M|Lx;->a()V|9'),
        ('instance-final', 'M|Lx;->a()V|17', 'M|Lx;->a()V|17'),
        ('field', 'F|Lx;->a:I|25', 'F|Lx;->a:I|25'),
        ('invalid-flags', 'M|Lx;->a()V|bad', 'M|Lx;->a()V|bad'),
        ('overflow-flags', 'M|Lx;->a()V|2147483648', 'M|Lx;->a()V|2147483648'),
        ('missing-separator', 'M|', 'M|'),
    ):
        add('canonical-' + name, 'canonicalSymbol', [text],
            dict(accepted=False, exception='java.lang.NoSuchMethodException'), ok(normalized))
        add('decode-' + name, 'decode', [packed(text + '\n')], ok([text]), ok([normalized]))
        add('symbols-' + name, 'symbols', [packed(text + '\n')], ok([text]), ok([normalized]))
    for name, left, right, ref_ok, can_ok in (
        ('final-required', 'M|Lx;->a()V|25', 'M|Lx;->a()V|9', False, True),
        ('final-provided', 'M|Lx;->a()V|9', 'M|Lx;->a()V|25', False, True),
        ('instance-final-distinct', 'M|Lx;->a()V|17', 'M|Lx;->a()V|1', False, False),
        ('field-final-distinct', 'F|Lx;->a:I|25', 'F|Lx;->a:I|9', False, False),
        ('access-still-distinct', 'M|Lx;->a()V|25', 'M|Lx;->a()V|10', False, False),
    ):
        add(name, 'checkSymbols', [packed(left + '\n'), packed(right + '\n'), 'symbol mismatch'],
            ok() if ref_ok else bad, ok() if can_ok else bad)
    return cases


def verify_cases(cases, observations):
    failures, assertions = [], 0
    for side in ('reference', 'candidate'):
        rows = observations[side]
        require(len(rows) == len(cases), 'Normalization case count differs')
        for fixture, row in zip(cases, rows):
            require(row['name'] == fixture['name'], 'Normalization case order differs')
            for key, value in fixture['expected'][side].items():
                assertions += 1
                if row.get(key) != value:
                    failures.append(dict(side=side, case=fixture['name'], field=key,
                                         expected=value, actual=row.get(key)))
    require(not failures, 'Normalization independent expectations failed: ' + repr(failures[:4]))
    return assertions


def run(settings, inputs, host_report, work, out):
    raw = gate.run_legacy(settings, 'compatibility', inputs['referenceSecondary'],
                          inputs['candidateSecondary'], work, out, allow_failure=True)
    gate.legacy.result_gate('compatibility', raw['runnerExitCode'], raw, sha(inputs['candidateSecondary']))
    origins = gate.legacy.compatibility_origins(settings, work, raw)
    cases = fixtures()
    path = work / 'normalization-fixtures.json'
    gate.save(path, [{k: v for k, v in row.items() if k != 'expected'} for row in cases])
    runner = Runner(settings, work)
    observations = {}
    for side in ('reference', 'candidate'):
        command = gate.legacy.read_java_command(work, side)
        output = work / (side + '-normalization-results.json')
        command[-2:] = [str(path), str(output)]
        runner.run(command, side + '-normalization-jvm')
        observations[side] = json.loads(output.read_text())
    assertions = verify_cases(cases, observations)
    result = dict(raw, status='PASS', targetOriginsVerified=True,
                  targetClassOrigins=origins['origins'], candidateExpectationsMatch=True,
                  candidateDexPatched=False, normalizationCases=cases,
                  normalizationObservations=observations, normalizationFixtureSha256=sha(path),
                  caseCount=raw['caseCount'] + len(cases), assertionCount=raw['assertionCount'] + assertions,
                  commands=raw['commands'] + origins['commands'] + runner.commands)
    result['boundaries'] += ['Static-final normalization is compared to separate reference/build.20 expectations; all other symbol flags remain significant.']
    gate.save(out / 'compatibility.json', result)
    return result
