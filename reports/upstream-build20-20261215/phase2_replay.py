#!/usr/bin/env python3
"""Run one build.20 phase-2 S1 replay batch gate.

For batch k the reference is the phase-2 reference chain prefix k-1 and the
candidate is prefix k. The batch's host checker runs its double-DEX behaviour
replay (and its negative controls) on that pair. Every report is written under
out/upstream-build20-20261217/phase2-replay/<kind>/<batch>/.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CHAIN = ROOT / 'out/upstream-build20-20261217/phase2-reference-chain'
OUT = ROOT / 'out/upstream-build20-20261217/phase2-replay'

# batch -> (checker, candidate prefix index, extra checker flags, work dir prefix)
CORE = {
    'S1-1': ('core_collect_check.py', 1, [], 'rev-kore-p2-collect-'),
    'S1-2': ('core_history_check.py', 2, [], 'rev-kore-p2-history-'),
    'S1-3': ('core_sourcebean_check.py', 3, [], 'rev-kore-sourcebean-p2-'),
    'S1-4b': ('core_search_check.py', 4, ['--negatives'], 'rev-kore-p2-search-'),
    'S1-6': ('core_search_check.py', 5, ['--negatives'], 'rev-kore-p2-search-'),
    'S1-10': ('core_appdata_check.py', 6, [], 'rev-kore-p2-appdata-'),
    'S1-11': ('core_historyhelper_check.py', 7, [], 'rev-kore-p2-historyhelper-'),
    'S1-12': ('core_roomdata_check.py', 8, [], 'rev-kore-p2-roomdata-'),
    'S1-13': ('core_vodinfo_check.py', 9, [], 'rev-kore-vodinfo-p2-'),
    'S1-14': ('core_playabledetail_check.py', 10, ['--negatives'], 'rev-kore-p2-playabledetail-'),
}
UI = {
    'S1-3': ('core_sourceline_check.py', 1, [], 'rev-kore-sourceline-p2-'),
    'S1-4a': ('ui_source_visibility_check.py', 2, [], 'rev-kore-ui-source-visibility-p2-'),
    'S1-5': ('ui_search_scheduler_check.py', 3, ['--negatives'], 'rev-kore-ui-search-scheduler-p2-'),
    'S1-6b': ('ui_search_history_check.py', 4, ['--negatives'], 'rev-kore-ui-search-history-p2-'),
    'S1-7b': ('ui_search_aggregate_check.py', 5, ['--negatives'], 'rev-kore-ui-search-aggregate-p2-'),
    'S1-8': ('ui_search_prefs_check.py', 6, ['--negatives'], 'rev-kore-ui-search-prefs-p2-'),
    'S1-9': ('ui_search_state_check.py', 7, ['--negatives'], 'rev-kore-ui-search-state-p2-'),
}
KINDS = {'core': CORE, 'ui': UI}

# Checkers that name their DEX inputs -dex instead of -core / -ui.
DEX_CHECKERS = {
    'core_search_check.py',
    'ui_search_scheduler_check.py', 'ui_search_history_check.py', 'ui_search_aggregate_check.py',
    'ui_search_prefs_check.py', 'ui_search_state_check.py',
}
# build.20 resolves nodejs sources through the spider branch; the opt-in cases
# exercise that path without changing the frozen build.13 51-case contract.
NODEJS_CASES = {'S1-4b', 'S1-6'}
# These checkers have no frozen reference identity, so they take no
# --expected-reference-sha256 override.
NO_REFERENCE_SHA = {
    'core_appdata_check.py', 'core_historyhelper_check.py', 'core_roomdata_check.py',
    'core_sourceline_check.py', 'ui_source_visibility_check.py',
}
# These checkers require the report to live inside their own /tmp/rev-kore-* scope.
TMP_REPORT = {'core_vodinfo_check.py'}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def run(kind, batch, log):
    checker, index, flags, work_prefix = KINDS[kind][batch]
    chain = CHAIN / kind
    reference, candidate = chain / ('prefix-%02d.dex' % (index - 1)), chain / ('prefix-%02d.dex' % index)
    work = Path('/tmp') / (work_prefix + batch.lower())
    out = OUT / kind / batch
    final_report = out / (Path(checker).stem + '.json')
    out.mkdir(parents=True, exist_ok=True)
    if work.exists():
        raise SystemExit('Work directory already exists, remove it first: ' + str(work))
    if final_report.exists():
        raise SystemExit('Report already exists, remove it first: ' + str(final_report))
    report = Path('/tmp') / (work.name + '-report.json') if checker in TMP_REPORT else final_report
    if report.exists():
        raise SystemExit('Temporary report already exists, remove it first: ' + str(report))
    if checker in DEX_CHECKERS:
        ref_flag, can_flag = '--reference-dex', '--candidate-dex'
    elif kind == 'core':
        ref_flag, can_flag = '--reference-core', '--candidate-core'
    else:
        ref_flag, can_flag = '--reference-ui', '--candidate-ui'
    command = [sys.executable, '-B', str(ROOT / 'host/tests' / checker),
               ref_flag, str(reference), can_flag, str(candidate),
               '--work', str(work), '--report', str(report)]
    if batch in NODEJS_CASES and kind == 'core':
        command += ['--nodejs-cases']
    if checker not in NO_REFERENCE_SHA:
        command += ['--expected-reference-sha256', sha(reference)]
    command += flags
    print('RUN', kind, batch, checker, 'prefix-%02d -> prefix-%02d' % (index - 1, index), flush=True)
    start = time.time()
    process = subprocess.run(command, cwd=str(ROOT), text=True, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT)
    elapsed = round(time.time() - start, 1)
    Path(log).parent.mkdir(parents=True, exist_ok=True)
    Path(log).write_text(process.stdout, encoding='utf-8')
    if report != final_report and report.is_file():
        shutil.copyfile(report, final_report)
    status = None
    if final_report.is_file():
        status = json.loads(final_report.read_text(encoding='utf-8')).get('status')
    print(json.dumps(dict(kind=kind, batch=batch, checker=checker, exit=process.returncode,
                          status=status, seconds=elapsed, report=str(final_report), log=str(log)),
                     ensure_ascii=False), flush=True)
    return 0 if process.returncode == 0 and status == 'PASS' else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('kind', choices=sorted(KINDS))
    parser.add_argument('batch')
    args = parser.parse_args()
    if args.batch not in KINDS[args.kind]:
        raise SystemExit('Unknown batch: ' + args.batch)
    log = OUT / args.kind / args.batch / 'run.log'
    return run(args.kind, args.batch, log)


if __name__ == '__main__':
    raise SystemExit(main())
