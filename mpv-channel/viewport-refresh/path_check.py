#!/usr/bin/env python3
"""Replay issued PlayerSession/renderer methods through the real MPV adapter; no phone."""
import argparse
import ast
import importlib.util
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
WORK = Path('/tmp/rev-kore-viewport-followup')
P = 'com/github/tvbox/osc/mobile/ui/player/'
sys.path[:0] = [str(PROJECT / 'local-resume'), str(PROJECT / 'open-plugins'), str(PROJECT)]
from progress_path_check import TOOLS, method, put
from package_split import sha
spec = importlib.util.spec_from_file_location('measurement', PROJECT / 'portrait-subtitles/measure_check.py')
measurement = importlib.util.module_from_spec(spec)
spec.loader.exec_module(measurement)

SESSION = '''.class public Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;
.super Ljava/lang/Object;
.field public host:Landroid/widget/FrameLayout;
.field public videoView:Lcom/github/tvbox/osc/player/MyVideoView;
.field public exoSubtitleView:Lcom/github/tvbox/osc/mobile/ui/player/MobileSubtitleView;
.field public scale:I
.method public constructor <init>()V
 .registers 2
 invoke-direct {p0},Ljava/lang/Object;-><init>()V
 new-instance v0,Landroid/widget/FrameLayout;
 invoke-direct {v0},Landroid/widget/FrameLayout;-><init>()V
 iput-object v0,p0,Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->host:Landroid/widget/FrameLayout;
 new-instance v0,Lcom/github/tvbox/osc/player/MyVideoView;
 invoke-direct {v0},Lcom/github/tvbox/osc/player/MyVideoView;-><init>()V
 iput-object v0,p0,Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;
 new-instance v0,Lcom/github/tvbox/osc/mobile/ui/player/MobileSubtitleView;
 invoke-direct {v0},Lcom/github/tvbox/osc/mobile/ui/player/MobileSubtitleView;-><init>()V
 iput-object v0,p0,Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->exoSubtitleView:Lcom/github/tvbox/osc/mobile/ui/player/MobileSubtitleView;
 return-void
.end method
.method public getHost()Landroid/widget/FrameLayout;
 .registers 2
 iget-object v0,p0,Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->host:Landroid/widget/FrameLayout;
 return-object v0
.end method
.method public getVideoView()Lcom/github/tvbox/osc/player/MyVideoView;
 .registers 2
 iget-object v0,p0,Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->videoView:Lcom/github/tvbox/osc/player/MyVideoView;
 return-object v0
.end method
.method public getScale()I
 .registers 2
 iget v0,p0,Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->scale:I
 return v0
.end method
.method public setScale(I)V
 .registers 2
 iput p1,p0,Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->scale:I
 return-void
.end method
.method public setVideoAspect(F)V
 .registers 2
 return-void
.end method
.method public setVideoSizeText(Ljava/lang/String;)V
 .registers 2
 return-void
.end method
'''
VIDEO = '''.class public Lxyz/doikki/videoplayer/player/VideoView;
.super Landroid/widget/FrameLayout;
.field public mCurrentScreenScaleType:I
.field public mRenderView:Lxyz/doikki/videoplayer/render/IRenderView;
.method public constructor <init>()V
 .registers 1
 invoke-direct {p0},Landroid/widget/FrameLayout;-><init>()V
 return-void
.end method
'''
JAVA = r'''import com.github.tvbox.osc.mobile.ui.player.*;
import com.github.tvbox.osc.player.MyVideoView;
import com.koreplay.player.mpv.MpvPlayer;
import android.os.Handler;
import android.view.*;
import is.xyz.mpv.MPVLib;
import xyz.doikki.videoplayer.render.TextureRenderView;
public class PathCheck {
 static int checks;static void check(boolean x,String s){checks++;if(!x)throw new AssertionError(s);}
 static double number(String n){return ((Number)MPVLib.properties.get(n)).doubleValue();}
 static void near(String n,double e){check(Math.abs(number(n)-e)<.01,n+" expected="+e+" actual="+number(n));}
 static int count(String verb){int n=0;for(java.util.List<String> c:MPVLib.commands)if(c.get(0).equals(verb))n++;return n;}
 static void settle(){Handler.drain();}
 public static void main(String[]a){
  PlayerSession s=new PlayerSession();s.host.addView(s.videoView);s.host.layout(0,0,1080,608);s.videoView.layout(0,0,1080,608);
  TextureRenderView r=new TextureRenderView();s.videoView.addView(r);s.videoView.mRenderView=r;r.mMeasureHelper.setVideoSize(1920,1080);r.layout(0,0,1080,607);
  MpvPlayer p=new MpvPlayer(new android.content.Context());s.videoView.player=p;p.initPlayer();p.setDataSource("/fixture/video.mkv",null);p.setSurface(new Surface());p.prepareAsync();settle();MPVLib.emitEvent(8);settle();
  s.updateScale(0);settle();near("sub-pos",100);near("sub-scale",1);
  p.setSubtitleEnabled(false);settle();int seeks=count("seek"),creates=MPVLib.creates;Object sid=MPVLib.properties.get("sid"),secondary=MPVLib.properties.get("secondary-sid");
  s.updateScale(4);settle();check(r.requestedLayouts>0,"Actual setScaleType requested traversal");near("sub-pos",100);
  r.onMeasure(1080|0x40000000,608|0x40000000);check(r.getMeasuredWidth()==1920&&r.getMeasuredHeight()==1080,"Raw video remains 1:1");r.layout(-420,-236,1500,844);settle();
  check(Math.abs(number("sub-pos")-78.14815)<.01,"MPV_RAW_SWITCH_VIEWPORT_STALE expected sub-pos=78.14815 actual="+number("sub-pos"));
  near("sub-scale",.5625);near("secondary-sub-pos",21.85185);check(!Boolean.TRUE.equals(MPVLib.properties.get("sub-visibility")),"Layout preserves disabled captions");
  check(r.listenerCount()==1&&s.host.listenerCount()==1,"One listener per host/render");
  for(int i=0;i<40;i++){
   s.host.layout(0,0,2400,1080);r.layout(240,0,2160,1080);settle();near("sub-pos",100);near("sub-scale",1);
   s.host.layout(0,0,1080,608);r.layout(-420,-236,1500,844);settle();near("sub-pos",78.14815);near("sub-scale",.5625);
  }
  s.updateScale(0);r.layout(0,0,1080,607);settle();near("sub-pos",100);near("sub-scale",1);
  s.updateScale(4);r.layout(-420,-236,1500,844);settle();near("sub-pos",78.14815);near("sub-scale",.5625);
  p.setSubtitleStyle(24,0xffffffff,3,20);settle();check(MPVLib.properties.get("sub-ass-override").equals("force"),"Explicit style preserved");
  near("sub-pos",66.88889);p.clearSubtitleStyle();settle();near("sub-pos",78.14815);
  p.setSubtitleEnabled(true);settle();check(Boolean.TRUE.equals(MPVLib.properties.get("sub-visibility")),"User may enable captions after layout");
  check(java.util.Objects.equals(sid,MPVLib.properties.get("sid"))&&java.util.Objects.equals(secondary,MPVLib.properties.get("secondary-sid")),"No primary/secondary track mutation");
  check(count("seek")==seeks&&MPVLib.creates==creates,"No seek or playback session recreation");
  for(java.util.List<String> c:MPVLib.commands)if(c.size()>1&&c.get(0).equals("set"))check(!java.util.Arrays.asList("width","height","video-params/rotate","osd-height").contains(c.get(1)),"No video property mutation");
  check(r.listenerCount()==1&&s.host.listenerCount()==1,"Repeated transitions deduplicate listeners");
  p.release();settle();if(MPVLib.shutdown)MPVLib.completeShutdown();settle();
  int commands=MPVLib.commands.size();r.layout(-400,-220,1520,860);settle();check(MPVLib.commands.size()==commands,"Late layout after release sends no JNI call");
  System.out.println("VIEWPORT_PATH_PASS checks="+checks+" cycles=40 seam=issued-PlayerSession+VideoView+TextureRenderView+CaptionViewport+production-MpvPlayer; Android/JNI=fixtures; not-device-pixels");
 }
}'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate', type=Path, help='Use the new assembled UI DEX; default is issued 1.0.24')
    parser.add_argument('--expect-gap', action='store_true')
    args = parser.parse_args()
    build = WORK / 'build/path-check' / ('candidate' if args.candidate else 'issued')
    if build.exists():shutil.rmtree(build)
    src, tree = build / 'src', build / 'smali'
    calls = []
    def run(command, failure=False):
        result = subprocess.run(list(map(str,command)), capture_output=True, text=True)
        calls.append({'command':list(map(str,command)),'exitCode':result.returncode,'stdout':result.stdout,'stderr':result.stderr})
        if result.returncode and not failure:raise RuntimeError(result.stdout+result.stderr)
        return result
    dex = args.candidate or WORK / 'ui.dex'
    classes = [P+'CaptionViewport',P+'CaptionViewport$Watcher']
    run(['baksmali','d','--jobs','2','--classes',','.join('L'+n+';' for n in classes),dex,'-o',tree])
    issued = (WORK / 'baseline/ui' / (P+'PlayerSession.smali')).read_text()
    put(tree,P+'PlayerSession.smali',SESSION+'\n'+method(issued,'updateScale(I)V')+'\n'+method(issued,'syncVideoSize()V'))
    video = (WORK / 'baseline/host2/xyz/doikki/videoplayer/player/VideoView.smali').read_text()
    put(tree,'xyz/doikki/videoplayer/player/VideoView.smali',VIDEO+method(video,'setScreenScaleType(I)V'))
    render = (WORK / 'baseline/host2/xyz/doikki/videoplayer/render/TextureRenderView.smali').read_text()
    render_skeleton = measurement.selected('xyz/doikki/videoplayer/render/TextureRenderView','android/view/TextureView',render,['onMeasure(II)V','setScaleType(I)V'],'''.method public constructor <init>()V
 .registers 2
 invoke-direct {p0},Landroid/view/TextureView;-><init>()V
 new-instance v0,Lxyz/doikki/videoplayer/render/MeasureHelper;
 invoke-direct {v0},Lxyz/doikki/videoplayer/render/MeasureHelper;-><init>()V
 iput-object v0,p0,Lxyz/doikki/videoplayer/render/TextureRenderView;->mMeasureHelper:Lxyz/doikki/videoplayer/render/MeasureHelper;
 return-void
.end method
''')
    render_skeleton=render_skeleton.replace('.super Landroid/view/TextureView;','.super Landroid/view/TextureView;\n.implements Lxyz/doikki/videoplayer/render/IRenderView;')
    put(tree,'xyz/doikki/videoplayer/render/TextureRenderView.smali',render_skeleton)
    put(tree,'xyz/doikki/videoplayer/render/MeasureHelper.smali',(WORK/'baseline/host2/xyz/doikki/videoplayer/render/MeasureHelper.smali').read_text())
    run(['smali','a','--jobs','2',tree,'-o',build/'actual.dex'])
    run(['bash',TOOLS/'d2j-dex2jar.sh','--force','-o',build/'converted.jar',build/'actual.dex'])
    import zipfile
    with zipfile.ZipFile(build/'converted.jar') as archive,zipfile.ZipFile(build/'actual.jar','w') as out:
        for name in archive.namelist():
            raw=archive.read(name)
            if name.endswith('.class'):raw=raw[:6]+struct.pack('>H',49)+raw[8:]
            out.writestr(name,raw)
    module=ast.parse((PROJECT/'tests/adapter_check.py').read_text())
    constants={n.targets[0].id:ast.literal_eval(n.value) for n in module.body if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name) and n.targets[0].id in {'ABSTRACT','FACTORY','HOST'}}
    for name,text in constants['HOST'].items():
        if name.endswith('AdapterCheck.java'):continue
        if name=='is/xyz/mpv/MPVLib.java':text=text.replace('properties.put("sub-font-size",55.0);','properties.put("sub-font-size",55.0);properties.put("sub-scale",1.0);properties.put("secondary-sub-pos",0.0);')
        put(src,name,text)
    for name,text in measurement.STUBS.items():
        if name in {'xyz/doikki/videoplayer/player/AbstractPlayer.java','com/koreplay/player/mpv/MpvPlayer.java',P+'PlayerSession.java'}:continue
        if name=='android/view/View.java':text=(HERE/'View.java.fixture').read_text().replace('public void requestLayout(){}','public int requestedLayouts;public void requestLayout(){requestedLayouts++;}')
        if name=='com/github/tvbox/osc/player/MyVideoView.java':text='package com.github.tvbox.osc.player;public class MyVideoView extends xyz.doikki.videoplayer.player.VideoView{public com.koreplay.player.mpv.MpvPlayer player;public int[] getVideoSize(){return new int[]{1920,1080};}}'
        if name==P+'MpvSubtitleHost.java':text='package com.github.tvbox.osc.mobile.ui.player;public class MpvSubtitleHost{public static com.koreplay.player.mpv.MpvPlayer player(PlayerSession s){return s.videoView.player;}}'
        put(src,name,text)
    put(src,P+'MobileSubtitleView.java','package com.github.tvbox.osc.mobile.ui.player;public class MobileSubtitleView{public void setVideoGeometry(int w,int h,int s){}}')
    put(src,'com/orhanobut/hawk/Hawk.java','package com.orhanobut.hawk;public class Hawk{public static boolean put(String k,Object v){return true;}}')
    put(src,'xyz/doikki/videoplayer/render/IRenderView.java','package xyz.doikki.videoplayer.render;public interface IRenderView{void setScaleType(int scale);}')
    put(src,'xyz/doikki/videoplayer/player/AbstractPlayer.java',constants['ABSTRACT'])
    put(src,'xyz/doikki/videoplayer/player/PlayerFactory.java',constants['FACTORY'])
    for path in (PROJECT/'compile-stubs/com/github/tvbox/osc/player').glob('TrackInfo*.java'):put(src,'com/github/tvbox/osc/player/'+path.name,path.read_text())
    put(src,'PathCheck.java',JAVA)
    source=PROJECT/'src/com/koreplay/player/mpv/MpvPlayer.java'
    assert sha(source.read_bytes())=='0fd77e49864e7fff8fa9c32aba66cff4dc497a0cd10388be018e325bcab4f259','Unchanged MPV source drift'
    run(['javac','--release','8','-cp',build/'actual.jar','-d',build/'classes',*sorted(src.rglob('*.java')),source,PROJECT/'src/com/koreplay/player/mpv/SubtitleSource.java'])
    result=run(['java','-ea','-cp',str(build/'classes')+':'+str(build/'actual.jar'),'PathCheck'],True)
    output=result.stdout+result.stderr
    report={'candidate':bool(args.candidate),'uiDexSha256':sha(dex.read_bytes()),'exitCode':result.returncode,'output':output,'mpvSourceSha256':sha(source.read_bytes()),'harnessSha256':sha(Path(__file__).read_bytes()),'viewFixtureSha256':sha((HERE/'View.java.fixture').read_bytes()),'calls':calls,'scope':'Exact issued updateScale/syncVideoSize/VideoView/TextureRenderView methods and issued or candidate CaptionViewport DEX execute into unchanged production MpvPlayer. State getters, Android View traversal, Hawk, JNI, media are deterministic doubles. Not native pixel evidence.'}
    target=HERE/'reports'/('path-green.json' if args.candidate else 'path-red.json')
    target.parent.mkdir(parents=True,exist_ok=True);target.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(output,end='')
    if args.expect_gap:
        assert result.returncode!=0 and 'MPV_RAW_SWITCH_VIEWPORT_STALE' in output,'Expected exact current-candidate stale viewport failure'
        print('RED_CONFIRMED Java exit='+str(result.returncode))
    elif result.returncode:raise RuntimeError('Viewport path check failed')

if __name__=='__main__':main()
