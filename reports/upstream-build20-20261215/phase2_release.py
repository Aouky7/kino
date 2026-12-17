#!/usr/bin/env python3
"""Run the phase-2 cumulative build.20 S1 release build in a fresh work/out pair.

This is the phase-2 counterpart of `tools/build.py build release20`: it reuses
the pinned release20 manifest and the phase-one orchestrator, but selects all
S1 replay batches so Core and UI are rebuilt cumulatively from the S1 sources
and gated by the phase-2 component checks before the nine host suites run.
The default `tools/build.py build release20` path remains phase-one only.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import shutil
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT), str(ROOT / 'mpv-channel'),
                str(ROOT / 'mpv-channel/open-plugins'), str(ROOT / 'native-recovery')]
import build as driver
import build_release20 as release
import s1_core20
import s1_ui20


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work', type=Path, required=True, help='New temporary build root')
    parser.add_argument('--out', type=Path, required=True, help='New artifact/report root')
    parser.add_argument('--manifest', type=Path, default=ROOT / 'tools/build-inputs20.json')
    args = parser.parse_args(argv)
    require = release.require
    require(tuple(s1_core20.BATCH_ORDER) == release.S1_CORE_BATCHES and
            tuple(s1_ui20.UI_BATCH_ORDER) == release.S1_UI_BATCHES,
            'S1 batch order differs from the release gate constants')
    batches = release.S1_ALL_BATCHES
    settings = driver.load_settings(manifest=args.manifest.resolve())
    work, out = args.work.resolve(), args.out.resolve()
    driver.validate_destinations(ROOT, work, out, settings)
    identity = driver.preflight(settings, ['release20'])
    sources = driver.source_inventory(ROOT)
    work.mkdir(parents=True)
    out.mkdir(parents=True)
    record = {
        'schemaVersion': 1, 'status': 'building', 'package': settings['manifest']['package'],
        'startedAt': datetime.now(timezone.utc).isoformat(), 'targets': {},
        'inputsAndTools': identity, 'sourceSha256': sources,
        'manifestSha256': driver.sha(settings['manifestPath']),
        'workDirectory': str(work), 'outputDirectory': str(out),
        'engineeringRebuildOnly': True, 'versionsIncremented': False,
        'installedAutomatically': False, 'deviceTestsExecuted': False,
        'phase1Only': False, 's1SourcesUsed': True, 's1Batches': batches,
    }
    target_out = out / 'release20'
    target_out.mkdir()
    result = {'status': 'building'}
    record['targets']['release20'] = result
    ctx = driver.Context(settings, work / 'release20', target_out)
    try:
        result.update(release.build(ctx, s1_batches=batches), status='passed')
        record['versionsIncremented'] = bool(result.get('versionsChangedFromPinnedOwnInputs'))
        if sources != driver.source_inventory(ROOT):
            raise RuntimeError('Source files changed during the build')
        record['status'] = 'passed'
    except Exception as exc:
        result.update(status='failed', error=str(exc))
        record.update(status='failed', error=str(exc))
        raise
    finally:
        logs = target_out / 'logs'
        if not logs.exists() and (ctx.work / 'logs').exists():
            shutil.copytree(ctx.work / 'logs', logs)
        result['commands'] = [dict(command, log=str(logs / Path(command['log']).name))
                              for command in ctx.commands]
        (target_out / 'build-record.json').write_text(
            json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        record['finishedAt'] = datetime.now(timezone.utc).isoformat()
        (out / 'build-record.json').write_text(
            json.dumps(record, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'status': 'passed', 'targets': ['release20'],
                      'record': str(out / 'build-record.json')}, indent=2))
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(json.dumps({'status': 'failed', 'error': type(exc).__name__ + ': ' + str(exc)},
                         ensure_ascii=False), file=sys.stderr)
        raise
