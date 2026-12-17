#!/usr/bin/env python3
"""Combine the 17 build.20 phase-2 S1 batch replay reports into one summary.

Reads the per-batch checker reports and the reference-chain prefix reports
under out/upstream-build20-20261217/, verifies that every report is PASS and
that its chain prefix DEX hashes match, then writes `summary.json` and a short
`README.md` beside the replay reports. Nothing is rebuilt or executed.
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CHAIN = ROOT / 'out/upstream-build20-20261217/phase2-reference-chain'
REPLAY = ROOT / 'out/upstream-build20-20261217/phase2-replay'
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import phase2_replay as driver


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def neg_count(report):
    value = report.get('negativeControls')
    if isinstance(value, dict):
        if isinstance(value.get('count'), int):
            return value['count'], value
        results = value.get('results')
        if isinstance(results, list):
            return len(results), value
    if isinstance(value, list):
        return len(value), value
    if isinstance(value, int):
        return value, value
    for key in ('negatives', 'negativeControlResults'):
        if isinstance(report.get(key), list):
            return len(report[key]), report[key]
    return 0, None


def summary_fields(report):
    out = {}
    for key in ('caseCount', 'cases', 'stepCount', 'assertionCount', 'behaviourChecks',
                'behaviorChecks', 'checkCount', 'comparisonCount'):
        value = report.get(key)
        if isinstance(value, int) and not isinstance(value, bool):
            out[key] = value
    if 'caseCount' not in out:
        for key in ('caseNames', 'fixtureInventory', 'stepNames'):
            if isinstance(report.get(key), list) and report[key]:
                out['caseCount'] = len(report[key])
                break
    if 'caseCount' not in out:
        for key in ('behaviourChecks', 'behaviorChecks'):
            if key in out:
                out['caseCount'] = out[key]
                break
    return out


def main():
    summary = {
        'schemaVersion': 1,
        'status': 'FAIL',
        'phase2': True,
        'checkedAt': datetime.now(timezone.utc).isoformat(),
        'scope': ('Static/JVM double-DEX replay of each S1 batch between consecutive '
                  'reference-chain prefixes; no device, network or playback execution.'),
        'batches': {'core': [], 'ui': []},
        'totals': {'coreBatches': 0, 'uiBatches': 0, 'passed': 0, 'failed': 0},
    }
    all_pass = True
    for kind, batches in (('core', driver.CORE), ('ui', driver.UI)):
        prefixes = sorted((CHAIN / kind).glob('prefix-*.json'))
        for index, batch in enumerate(driver.KINDS[kind]):
            checker = driver.KINDS[kind][batch][0]
            report_path = REPLAY / kind / batch / (Path(checker).stem + '.json')
            ref_report = CHAIN / kind / ('prefix-%02d.json' % index)
            cand_report = CHAIN / kind / ('prefix-%02d.json' % (index + 1))
            row = {'batch': batch, 'checker': checker, 'report': str(report_path),
                   'referencePrefix': index, 'candidatePrefix': index + 1}
            if not (report_path.is_file() and ref_report.is_file() and cand_report.is_file()):
                row['status'] = 'MISSING_REPORT'
                all_pass = False
                summary['batches'][kind].append(row)
                continue
            ref_meta = json.loads(ref_report.read_text(encoding='utf-8'))
            cand_meta = json.loads(cand_report.read_text(encoding='utf-8'))
            ref_dex = CHAIN / kind / ('prefix-%02d.dex' % index)
            cand_dex = CHAIN / kind / ('prefix-%02d.dex' % (index + 1))
            ref_sha, cand_sha = sha(ref_dex), sha(cand_dex)
            row.update(referencePrefixDexSha256=ref_sha, candidatePrefixDexSha256=cand_sha,
                       referenceChainReportSha256=ref_meta.get('dexSha256'),
                       candidateChainReportSha256=cand_meta.get('dexSha256'))
            text = report_path.read_text(encoding='utf-8')
            report = json.loads(text)
            row.update(reportSha256=scrutinize(report_path), reportStatus=report.get('status'))
            row.update(summary_fields(report))
            count, negative = neg_count(report)
            row['negativeControls'] = count
            row['chainPrefixHashesBound'] = (ref_sha in text and cand_sha in text and
                                             ref_meta.get('dexSha256') == ref_sha and
                                             cand_meta.get('dexSha256') == cand_sha)
            row['status'] = ('PASS' if report.get('status') == 'PASS' and
                             row['chainPrefixHashesBound'] else 'FAIL')
            if row['status'] != 'PASS':
                all_pass = False
            summary['batches'][kind].append(row)
    for kind in ('core', 'ui'):
        rows = summary['batches'][kind]
        summary['totals'][kind + 'Batches'] = len(rows)
        summary['totals']['passed'] += sum(row.get('status') == 'PASS' for row in rows)
        summary['totals']['failed'] += sum(row.get('status') != 'PASS' for row in rows)
    summary['totals']['negativeControls'] = sum(
        row.get('negativeControls', 0) for kind in ('core', 'ui') for row in summary['batches'][kind])
    summary['status'] = 'PASS' if all_pass and summary['totals']['failed'] == 0 else 'FAIL'
    (REPLAY / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2) + '\n',
                                         encoding='utf-8')
    lines = ['# build.20 phase-2 S1 replay summary', '',
             'Generated from the per-batch checker reports; static/JVM double-DEX replay only, '
             'no device or network execution.', '',
             'Status: **%s** (%d/%d batches passed, %d negative controls detected).' %
             (summary['status'], summary['totals']['passed'],
              summary['totals']['passed'] + summary['totals']['failed'],
              summary['totals']['negativeControls']), '']
    for kind in ('core', 'ui'):
        lines += ['## %s' % kind.capitalize(), '',
                  '| batch | checker | prefix pair | status | cases | checks/assertions | negatives |',
                  '| --- | --- | --- | --- | ---: | ---: | ---: |']
        for row in summary['batches'][kind]:
            cases = row.get('caseCount', '')
            assertions = row.get('assertionCount', row.get('stepCount', ''))
            lines.append('| %s | %s | %02d -> %02d | %s | %s | %s | %s |' % (
                row['batch'], row['checker'], row['referencePrefix'], row['candidatePrefix'],
                row['status'], cases, assertions, row.get('negativeControls', '')))
        lines.append('')
    lines += ['Summary file SHA-256: `%s`' % sha(REPLAY / 'summary.json'), '']
    (REPLAY / 'README.md').write_text('\n'.join(lines), encoding='utf-8')
    print(json.dumps({'status': summary['status'], 'totals': summary['totals']}, indent=2))
    return 0 if summary['status'] == 'PASS' else 1


def scrutinize(path):
    return sha(path)


if __name__ == '__main__':
    raise SystemExit(main())
