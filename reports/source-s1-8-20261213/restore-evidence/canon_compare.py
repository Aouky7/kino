import json, sys, subprocess, hashlib
from pathlib import Path
ROOT = Path('/root/workspace/kore-own-stage1/.agents/worktrees/add-mpv-channel')
sys.path[:0] = [str(ROOT/'tools')]
from build_host13 import canonical_smali
ref = json.load(open(ROOT/'out/source-s1-7b-20261213/release13/release13/dex/core13/history-baseline.json'))
ref_rows = ref['canonicalizer']['perOwnerSha256']['reference']

def rows_for(dex, work):
    work = Path(work); 
    if not work.exists():
        subprocess.run(['/usr/bin/baksmali','disassemble','-a','26','-j','2','-o',str(work),str(dex)], check=True)
    rows = {}
    for path in work.rglob('*.smali'):
        name = path.relative_to(work).as_posix()
        canon = canonical_smali(path.read_text(encoding='utf-8'))
        rows[name] = hashlib.sha256(json.dumps(canon, ensure_ascii=False, sort_keys=True, separators=(',',':')).encode()).hexdigest()
    return rows

for label, dex, work in [('current', '/tmp/rev-kore-s18-restore/capture/captured-history.dex', '/tmp/rev-kore-s18-restore/canon-current'),
                        ('old', '/tmp/rev-kore-s18-restore/capture-old/prehistory-old.dex', '/tmp/rev-kore-s18-restore/canon-old')]:
    rows = rows_for(dex, work)
    same = set(ref_rows) == set(rows)
    diff = sorted(o for o in ref_rows.keys() & rows.keys() if ref_rows[o] != rows[o])
    print(label, 'owners', len(rows), 'ref', len(ref_rows), 'ownerSetEqual', same, 'differing', len(diff), diff[:5])
