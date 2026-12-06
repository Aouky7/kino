#!/usr/bin/env python3
"""Verify resolved UI instruction isolation and preserved ABI after geometry assembly."""
import argparse
import importlib.util
import json
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
PROJECT=HERE.parent
sys.path.insert(0,str(PROJECT))
from package_subtitles import dex_facts,preserved_declarations,sha,symbol_id
spec=importlib.util.spec_from_file_location('resolved',PROJECT/'native-panel/verify.py')
resolved=importlib.util.module_from_spec(spec);spec.loader.exec_module(resolved)
P='Lcom/github/tvbox/osc/mobile/ui/player/'
UI_ALLOWED={P+'MobileSubtitleView;->onMeasure(II)V',P+'PlayerSession;->layoutExternalSubtitle()V',P+'PlayerSession;->syncVideoSize()V'}


def verify_ui(before,after):
    old,new=resolved.methods(before),resolved.methods(after)
    assert old.keys()<=new.keys(),'Existing UI method removed'
    changed={s for s,v in old.items() if new[s]!=v}
    assert changed==UI_ALLOWED,'Unexpected existing method changes: '+repr(changed^UI_ALLOWED)
    added=sorted(new.keys()-old.keys())
    assert added and all(s.startswith(P+'CaptionViewport;->') for s in added),'Unexpected UI helper method'
    bf,af=dex_facts(before,'viewport/ui-baseline'),dex_facts(after,'viewport/ui-candidate')
    declarations=preserved_declarations('ui',bf['symbols'],af['symbols'])
    own={symbol_id(s) for s in af['symbols']}
    external=af['references']-bf['references']-own
    new_mpv={'M|Lcom/koreplay/player/mpv/MpvPlayer;->setSubtitleViewport(FFFF)V'}
    platform={s for s in external if s.split('|',1)[1].startswith(('Landroid/','Ljava/','Ldalvik/'))}
    assert external-platform==new_mpv,'Unexpected new plugin reference: '+repr(external-platform)
    # The only changed player method bodies contain one additional hook each.
    for name in ('layoutExternalSubtitle()V','syncVideoSize()V'):
        sig=P+'PlayerSession;->'+name
        assert old[sig][:3]==new[sig][:3],'PlayerSession register/argument ABI changed'
        assert len(new[sig][3])==len(old[sig][3])+1,'Unexpected Session implementation edit'
        assert new[sig][3][0][0]=='invoke-static' and 'CaptionViewport;->update(' in new[sig][3][0][1]
    return {'baselineDexSha256':sha(before),'candidateDexSha256':sha(after),'baselineMethods':len(old),
            'unchangedMethods':len(old)-len(changed),'changedMethods':sorted(changed),'addedMethods':added,
            'existingDeclarationsPreserved':True,'newDeclarationCount':len(declarations),
            'newExternalPluginReferences':sorted(new_mpv),'newPlatformReferences':sorted(platform),
            'videoMeasurementAndZoomUnchanged':True,'progressAndPreferencesUnchanged':True,
            'verification':'Resolved DEX instruction comparison and declarations, not Android pixel execution'}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--work',type=Path,default=Path('/tmp/rev-kore-portrait-subtitles'))
    args=p.parse_args()
    result=verify_ui((args.work/'input/ui.dex').read_bytes(),(args.work/'build/ui/classes.dex').read_bytes())
    target=HERE/'reports/ui-isolation.json';target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))

if __name__=='__main__':main()
