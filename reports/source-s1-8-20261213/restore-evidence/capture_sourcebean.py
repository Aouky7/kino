#!/usr/bin/env python3
"""Re-run the core pipeline and capture the pre-sourcebean assemble blob to test byte reproducibility."""
import sys
from pathlib import Path

ROOT = Path('/root/workspace/kore-own-stage1/.agents/worktrees/add-mpv-channel')
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'mpv-channel'),
                str(ROOT / 'mpv-channel/open-plugins'), str(ROOT / 'native-recovery')]
import build as driver          # noqa: E402
import patch_core13 as core     # noqa: E402

OUT = Path('/tmp/rev-kore-s18-restore/capture-sb')
if OUT.exists():
    raise SystemExit('capture dir already exists')
(OUT / 'out').mkdir(parents=True)
INPUTS = Path('/tmp/rev-kore-release13-s1-8/release13/inputs')

settings = driver.load_settings(None)
ctx = driver.Context(settings, OUT / 'work', OUT / 'out')
original = core.compare_model_baseline


def capture(ctx_, blob, tree, work, reference_path, reference_sha, label, rebuild_key):
    if label != 'sourcebean':
        return original(ctx_, blob, tree, work, reference_path, reference_sha, label, rebuild_key)
    target = OUT / 'captured-sourcebean.dex'
    target.write_bytes(blob)
    print('captured', label, len(blob), core.digest(blob), str(target), flush=True)
    print('reference sha recorded by the run:', reference_sha, flush=True)
    raise SystemExit(0)


core.compare_model_baseline = capture
try:
    core.build_dex(ctx, INPUTS)
except SystemExit:
    pass
