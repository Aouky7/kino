#!/usr/bin/env python3
"""Resolve every UI instruction and reject edits outside CaptionViewport.update."""
import copy
import importlib.util
import json
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
PROJECT=HERE.parent
sys.path[:0]=[str(HERE),str(PROJECT)]
from prepare import WORK,INPUTS,sha
from package_subtitles import dex_facts,preserved_declarations,symbol_id
spec=importlib.util.spec_from_file_location('resolved_ui',PROJECT/'native-panel/verify.py')
resolved=importlib.util.module_from_spec(spec);spec.loader.exec_module(resolved)
P='Lcom/github/tvbox/osc/mobile/ui/player/CaptionViewport'
UPDATE=P+';->update(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;)V'


def check_methods(old,new):
    assert old.keys()<=new.keys(),'Existing UI method removed'
    changed=sorted(k for k in old if old[k]!=new[k])
    assert changed==[UPDATE],'Unexpected UI method changes: '+repr(changed)
    added=sorted(new.keys()-old.keys())
    assert added and all(k.startswith((P+';->',P+'$Watcher;->')) for k in added),'Unexpected helper method'
    return changed,added


def verify(before,after):
    assert sha(before)==INPUTS['ui'][2],'Wrong issued baseline'
    old,new=resolved.methods(before),resolved.methods(after)
    changed,added=check_methods(old,new)
    bf,af=dex_facts(before,'viewport-refresh/baseline'),dex_facts(after,'viewport-refresh/candidate')
    declarations=preserved_declarations('ui',bf['symbols'],af['symbols'])
    own={symbol_id(s) for s in af['symbols']}
    external=af['references']-bf['references']-own
    assert all(s.split('|',1)[1].startswith(('Landroid/','Ljava/','Ldalvik/')) for s in external),'New external plugin reference'
    mutations=[]
    target='Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->updateScale(I)V'
    bad=copy.deepcopy(new);body=bad[target];bad[target]=(*body[:3],body[3]+[('nop','')]);mutations.append(('scale-method-edited',bad))
    bad=dict(new);del bad[target];mutations.append(('existing-method-removed',bad))
    rejected=[]
    for name,methods in mutations:
        try:check_methods(old,methods)
        except AssertionError:rejected.append(name)
        else:raise AssertionError('Isolation accepted mutation: '+name)
    return {'baselineDexSha256':sha(before),'candidateDexSha256':sha(after),'baselineMethods':len(old),
            'unchangedMethods':len(old)-len(changed),'changedMethods':changed,'addedMethods':added,
            'newDeclarationCount':len(declarations),'newPlatformReferences':sorted(external),
            'existingDeclarationsPreserved':True,'newPluginReferences':[],
            'playerSessionAndVideoAndPreferencesAndProgressUnchanged':True,
            'mutationChecksRejected':rejected,'harnessSha256':sha(Path(__file__).read_bytes())}


if __name__=='__main__':
    result=verify((WORK/'ui.dex').read_bytes(),(WORK/'build/ui/classes.dex').read_bytes())
    (HERE/'reports/isolation.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))
