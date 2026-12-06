#!/usr/bin/env python3
"""Check real MPV DEX isolation and reject three unrelated-change mutations."""
import copy
import importlib.util
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('viewport_package',HERE/'package.py')
package=importlib.util.module_from_spec(spec);spec.loader.exec_module(package)


def main():
    before=Path('/tmp/rev-kore-portrait-subtitles/input/mpv.dex').read_bytes()
    after=Path('/tmp/rev-kore-mpv-channel/adapter-worker/dex/classes.dex').read_bytes()
    report=package.verify_mpv(before,after)
    old,new=package.resolved.methods(before),package.resolved.methods(after)
    p='Lcom/koreplay/player/mpv/MpvPlayer'
    mutations=[]
    changed=copy.deepcopy(new);sig=p+';->selectTrack(II)V';body=changed[sig]
    changed[sig]=(*body[:3],body[3]+[('nop','')]);mutations.append(('unrelated-playback-edit',changed))
    changed=copy.deepcopy(new);del changed[p+';->selectTrack(II)V']
    mutations.append(('missing-public-method',changed))
    changed=copy.deepcopy(new);sig=next(iter(report['compilerAccessAliases']));body=changed[sig]
    changed[sig]=(*body[:3],body[3]+[('nop','')]);mutations.append(('modified-synthetic-bridge',changed))
    checks=[]
    for name,data in mutations:
        try:package.check_mpv_methods(old,data)
        except AssertionError:checks.append(name)
        else:raise AssertionError('Mutation accepted: '+name)
    report.update(baselineDexSha256=package.sha(before),candidateDexSha256=package.sha(after),
                  mutationChecksRejected=checks,harnessSha256=package.sha(Path(__file__).read_bytes()))
    (HERE/'reports/mpv-isolation.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({key:report[key] for key in ('baselineMethods','unchangedMethods','changedMethods','mutationChecksRejected')},indent=2))


if __name__=='__main__':main()
