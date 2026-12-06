#!/usr/bin/env python3
"""Patch only subtitle geometry in the authenticated detached UI 1.0.23 DEX."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys
import zipfile
HERE=Path(__file__).resolve().parent
PROJECT=HERE.parent
sys.path[:0]=[str(PROJECT/'host'),str(PROJECT/'local-resume')]
from patch_subtitles import ANDROID,D8,jar_tree,method,once,run
from progress_path_check import put
WORK=Path('/tmp/rev-kore-portrait-subtitles')
P='com/github/tvbox/osc/mobile/ui/player/'
H='L'+P+'CaptionViewport;'
S='L'+P+'PlayerSession;'
UI_SHA='eeb6b80dabbdd5248f05e5fc7e8e36d93ea8a32e8fbf41ec3f4a9aaf974ce3d7'


def patch_measure(text):
    signature='onMeasure(II)V'
    old=method(text,signature)
    new=once(old,'    :goto_20\n','    :goto_20\n    invoke-static {p0, p1, v2}, '+H+'->fit(Landroid/view/View;[II)[I\n    move-result-object p1\n\n')
    return once(text,old,new)


def patch_session(text):
    for signature in ('layoutExternalSubtitle()V','syncVideoSize()V'):
        old=method(text,signature)
        anchor=next(line for line in old.splitlines() if '.registers ' in line)+'\n'
        new=once(old,anchor,anchor+'\n    invoke-static {p0}, '+H+'->update('+S+')V\n')
        text=once(text,old,new)
    return text


STUBS={
P+'PlayerSession.java':'''package com.github.tvbox.osc.mobile.ui.player;public class PlayerSession{public int getScale(){return 0;}public android.widget.FrameLayout getHost(){return null;}public com.github.tvbox.osc.player.MyVideoView getVideoView(){return null;}}''',
P+'MpvSubtitleHost.java':'''package com.github.tvbox.osc.mobile.ui.player;public class MpvSubtitleHost{public static com.koreplay.player.mpv.MpvPlayer player(PlayerSession s){return null;}}''',
'com/github/tvbox/osc/player/MyVideoView.java':'''package com.github.tvbox.osc.player;public class MyVideoView extends android.widget.FrameLayout{public MyVideoView(android.content.Context c){super(c);}}''',
'com/koreplay/player/mpv/MpvPlayer.java':'''package com.koreplay.player.mpv;public class MpvPlayer{public void setSubtitleViewport(float left,float top,float right,float bottom){}}''',
}


def compile_bridge(build):
    src,stub,classes=build/'stub-src',build/'stub-classes',build/'classes'
    for root in (src,stub,classes):
        if root.exists():shutil.rmtree(root)
        root.mkdir(parents=True,exist_ok=True)
    for name,text in STUBS.items():put(src,name,text)
    run(['javac','--release','8','-cp',ANDROID,'-d',stub,*sorted(src.rglob('*.java'))])
    jar_tree(stub,build/'stubs.jar')
    sources=sorted((HERE/'src').rglob('*.java'))
    run(['javac','--release','8','-encoding','UTF-8','-cp',str(ANDROID)+':'+str(build/'stubs.jar'),'-d',classes,*sources])
    jar_tree(classes,build/'bridge.jar')
    with zipfile.ZipFile(build/'bridge.jar') as jar:
        assert jar.namelist()==[P+'CaptionViewport.class'],'Packaged ABI stub'
    run([D8,'--min-api','24','--lib',ANDROID,'--classpath',build/'stubs.jar','--output',build,build/'bridge.jar'])
    generated=build/'smali'
    if generated.exists():shutil.rmtree(generated)
    run(['baksmali','d','--jobs','2',build/'classes.dex','-o',generated])
    helpers={f.relative_to(generated):f.read_text() for f in generated.rglob('*.smali')}
    assert list(helpers)==[Path(P+'CaptionViewport.smali')],list(helpers)
    return helpers


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work',type=Path,default=WORK)
    parser.add_argument('--assemble',action='store_true')
    args=parser.parse_args();work=args.work
    assert hashlib.sha256((work/'input/ui.dex').read_bytes()).hexdigest()==UI_SHA,'UI baseline drift'
    tree=work/'build/ui-smali'
    patches={'MobileSubtitleView.smali':patch_measure,'PlayerSession.smali':patch_session}
    staged={}
    for name,fn in patches.items():
        baseline=(work/'baseline/ui'/P/name).read_text()
        candidate=fn(baseline)
        target=tree/P/name
        assert target.read_text() in (baseline,candidate),'Partial/drifted candidate: '+name
        assert [x for x in baseline.splitlines() if x.startswith(('.class ','.field ','.method '))]==[x for x in candidate.splitlines() if x.startswith(('.class ','.field ','.method '))]
        staged[target]=candidate
    helpers=compile_bridge(work/'build/viewport-bridge')
    for path,text in staged.items():path.write_text(text)
    for relative,text in helpers.items():put(tree,str(relative),text)
    result={'patchedClasses':sorted(patches),'newHelperClasses':[str(p) for p in helpers],
            'baselineDexSha256':UI_SHA,'videoMeasureAndZoomChanged':False,'preferencesChanged':False,
            'bridgeSourceSha256':hashlib.sha256((HERE/'src'/P/'CaptionViewport.java').read_bytes()).hexdigest()}
    if args.assemble:
        target=work/'build/ui/classes.dex';target.parent.mkdir(parents=True,exist_ok=True)
        run(['smali','a','--jobs','2',tree,'-o',target])
        result['dexSha256']=hashlib.sha256(target.read_bytes()).hexdigest()
    dest=HERE/'reports/ui-patch.json';dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))

if __name__=='__main__':main()
