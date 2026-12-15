import sys
from pathlib import Path
ROOT = Path('/tmp/rev-kore-s18-restore/wt-66b4933')
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'mpv-channel'),
                str(ROOT / 'mpv-channel/open-plugins'), str(ROOT / 'native-recovery')]
import build as driver
import patch_core13 as core
OUT = Path('/tmp/rev-kore-s18-restore/capture-old')
if OUT.exists():
    raise SystemExit('exists')
(OUT / 'out').mkdir(parents=True)
settings = driver.load_settings(None)
ctx = driver.Context(settings, OUT / 'work', OUT / 'out')

def capture(ctx_, blob, tree, work):
    target = OUT / 'prehistory-old.dex'
    target.write_bytes(blob)
    print('captured', len(blob), core.digest(blob), flush=True)
    raise SystemExit(0)

core.compare_history_baseline = capture
try:
    core.build_dex(ctx, Path('/tmp/rev-kore-release13-s1-8/release13/inputs'))
except SystemExit:
    pass
