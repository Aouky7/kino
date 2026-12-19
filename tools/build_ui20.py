#!/usr/bin/env python3
"""Build one Own UI20 DEX from a build preparation directory.

`patch_ui20.build_dex` is the integration seam; this runner only resolves the manifest,
calls it with the requested S1 UI batches and copies the resulting DEX next to its report
so a replay gate can take it as its candidate.

APK resources, authenticated plugin resealing and final APK signing belong to the caller.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'mpv-channel'))
sys.path.insert(0, str(ROOT / 'mpv-channel/open-plugins'))
import build as driver  # noqa: E402
import patch_ui20  # noqa: E402


def build_ui(ctx, inputs_dir, batches):
    """Build the UI DEX for `batches` and place it under ctx.out."""
    blob, report = patch_ui20.build_dex(ctx, Path(inputs_dir), s1_batches=list(batches))
    target = Path(ctx.out) / 'classes.dex'
    if target.exists():
        target.unlink()
    shutil.copyfile(Path(ctx.work) / 'classes.dex', target)
    report['artifact'] = str(target)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inputs', required=True, type=Path,
                        help='build preparation directory (input-record.json, new-ui, own-ui)')
    parser.add_argument('--work', required=True, type=Path)
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--s1-batches', default='',
                        help='comma separated UI batches, in build.13 order followed by the '
                             'phase B batches (see tools/s1_ui20.py)')
    parser.add_argument('--manifest', type=Path,
                        default=ROOT / 'tools/build-inputs20.json')
    args = parser.parse_args(argv)
    work, out = args.work.resolve(), args.out.resolve()
    if work.exists():
        raise SystemExit('UI work must be fresh: ' + str(work))
    batches = [name for name in (part.strip() for part in args.s1_batches.split(','))
               if name]
    ctx = driver.Context(driver.load_settings(manifest=args.manifest.resolve()), work, out)
    report = build_ui(ctx, args.inputs.resolve(), batches)
    print(json.dumps({key: report[key] for key in
                      ('status', 'dexSha256', 'bytes', 's1Batches', 'artifact')}, indent=2))
    return 0 if report.get('status') == 'PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())
