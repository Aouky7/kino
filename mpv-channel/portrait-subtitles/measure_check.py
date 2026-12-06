#!/usr/bin/env python3
"""Execute shipped render/subtitle measure methods; Android views are explicit fixtures."""
from pathlib import Path
import argparse
import hashlib
import json
import shutil
import struct
import subprocess
import sys
import zipfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'local-resume'))
from progress_path_check import run, put, method, TOOLS
W=Path('/tmp/rev-kore-portrait-subtitles')
HERE=Path(__file__).resolve().parent
P='com/github/tvbox/osc/mobile/ui/player/'


def selected(desc, superclass, text, signatures, init):
    fields='\n'.join(x.replace('.field private ','.field public ').replace(' final ',' ') for x in text.splitlines() if x.startswith('.field '))
    return '.class public L'+desc+';\n.super L'+superclass+';\n'+fields+'\n'+init+'\n'+'\n\n'.join(method(text,s) for s in signatures)


STUBS={
'android/view/ViewParent.java':'package android.view; public interface ViewParent {ViewParent getParent();}',
'android/view/View.java':'''package android.view;
public class View {
 public int width,height,left,top,right,bottom;public ViewGroup parent;
 public ViewParent getParent(){return parent;}
 public void measure(int w,int h){onMeasure(w,h);}
 public void onMeasure(int w,int h){setMeasuredDimension(MeasureSpec.getSize(w),MeasureSpec.getSize(h));}
 public void setMeasuredDimension(int w,int h){width=w&0x00ffffff;height=h&0x00ffffff;}
 public int getMeasuredWidth(){return width;}public int getMeasuredHeight(){return height;}
 public int getWidth(){return width;}public int getHeight(){return height;}
 public void layout(int l,int t,int r,int b){left=l;top=t;right=r;bottom=b;width=r-l;height=b-t;onLayout(true,l,t,r,b);}
 public void onLayout(boolean c,int l,int t,int r,int b){}public void requestLayout(){}
 public static class MeasureSpec{public static int getSize(int n){return n&0x3fffffff;}public static int makeMeasureSpec(int s,int m){return s|m;}}
}''',
'android/view/ViewGroup.java':'''package android.view; import java.util.*;import android.graphics.Rect;
public class ViewGroup extends View implements ViewParent {
 public final List<View> children=new ArrayList<>();public void addView(View v){children.add(v);v.parent=this;}
 public int getChildCount(){return children.size();}public View getChildAt(int i){return children.get(i);}
 public void offsetDescendantRectToMyCoords(View v,Rect r){while(v!=this){r.offset(v.left,v.top);v=v.parent;if(v==null)throw new IllegalArgumentException("Not descendant");}}
}''',
'android/view/TextureView.java':'package android.view; public class TextureView extends View {}',
'android/view/SurfaceView.java':'package android.view; public class SurfaceView extends View {}',
'android/widget/FrameLayout.java':'package android.widget; public class FrameLayout extends android.view.ViewGroup {}',
'android/graphics/Rect.java':'''package android.graphics;public class Rect{public int left,top,right,bottom;public Rect(int l,int t,int r,int b){left=l;top=t;right=r;bottom=b;}public int width(){return right-left;}public int height(){return bottom-top;}public void offset(int x,int y){left+=x;right+=x;top+=y;bottom+=y;}}''',
'androidx/media3/ui/SubtitleView.java':'package androidx.media3.ui; public class SubtitleView extends android.view.View {}',
'xyz/doikki/videoplayer/player/AbstractPlayer.java':'package xyz.doikki.videoplayer.player; public class AbstractPlayer {}',
    'com/github/tvbox/osc/player/MyVideoView.java':'package com.github.tvbox.osc.player; public class MyVideoView extends android.widget.FrameLayout {public int[] size={1920,1080};public int[] getVideoSize(){return size;}}',
'com/koreplay/player/mpv/MpvPlayer.java':'''package com.koreplay.player.mpv;public class MpvPlayer{public float[] viewport;public void setSubtitleViewport(float l,float t,float r,float b){viewport=new float[]{l,t,r,b};}}''',
P+'PlayerSession.java':'''package com.github.tvbox.osc.mobile.ui.player;public class PlayerSession{public int scale=4;public final android.widget.FrameLayout host=new android.widget.FrameLayout();public final com.github.tvbox.osc.player.MyVideoView video=new com.github.tvbox.osc.player.MyVideoView();public com.koreplay.player.mpv.MpvPlayer player=new com.koreplay.player.mpv.MpvPlayer();public int getScale(){return scale;}public android.widget.FrameLayout getHost(){return host;}public com.github.tvbox.osc.player.MyVideoView getVideoView(){return video;}public PlayerSession(){host.addView(video);}}''',
P+'MpvSubtitleHost.java':'package com.github.tvbox.osc.mobile.ui.player;public class MpvSubtitleHost{public static com.koreplay.player.mpv.MpvPlayer player(PlayerSession s){return s.player;}}',
}
JAVA='''import com.github.tvbox.osc.mobile.ui.player.*;import xyz.doikki.videoplayer.render.*;import android.view.*;
public class LayoutCheck {
 static int checks;static void check(boolean b,String m){checks++;if(!b)throw new AssertionError(m);}
 static void near(float v,float n,String m){check(Math.abs(v-n)<.00001,m+": "+v);}
 public static void main(String[]a){
  for(int s=0;s<6;s++)for(int[]wh:new int[][]{{1080,608},{2400,1080}}){
   TextureRenderView r=new TextureRenderView();r.mMeasureHelper.setVideoSize(1920,1080);r.mMeasureHelper.setScreenScale(s);r.onMeasure(wh[0]|0x40000000,wh[1]|0x40000000);
   MobileSubtitleView m=new MobileSubtitleView();m.setVideoGeometry(1920,1080,s);m.onMeasure(wh[0]|0x40000000,wh[1]|0x40000000);m.layout(0,0,wh[0],wh[1]);
   System.out.println("scale="+s+" host="+wh[0]+"x"+wh[1]+" render="+r.width+"x"+r.height+" subtitle="+m.output.left+","+m.output.top+","+m.output.right+","+m.output.bottom);
   if(s==4){check(r.width==1920&&r.height==1080,"Original video measurement stays one-to-one");check(m.output.top>=0&&m.output.bottom<=wh[1]&&m.output.left>=0&&m.output.right<=wh[0],"Original captions outside visible host");}
   if(s==0)check(m.output.bottom<=wh[1],"FIT remains within host");
  }
  View host=new View();host.setMeasuredDimension(1080,608);int[] in={1920,1080};int[] out=CaptionViewport.fit(host,in,4);
  check(out[0]==1080&&out[1]==607,"Original subtitle output scales uniformly into viewport");check(in[0]==1920&&in[1]==1080,"Do not mutate source geometry");
  for(int s:new int[]{0,1,2,3,5})check(CaptionViewport.fit(host,in,s)==in,"Other scaling modes unchanged");
  int[] small={640,360};check(CaptionViewport.fit(host,small,4)==small,"No caption upscale below native size");
  host.setMeasuredDimension(0,0);check(CaptionViewport.fit(host,in,4)==in,"Pre-layout no-op");
  PlayerSession session=new PlayerSession();session.host.layout(0,0,1080,608);session.video.layout(0,0,1080,608);
  ViewGroup container=new ViewGroup();session.video.addView(container);container.layout(0,0,1080,608);TextureView surface=new TextureView();container.addView(surface);surface.layout(-420,-236,1500,844);
  CaptionViewport.update(session);near(session.player.viewport[0],420f/1920,"Visible left");near(session.player.viewport[1],236f/1080,"Visible top");near(session.player.viewport[2],1500f/1920,"Visible right");near(session.player.viewport[3],844f/1080,"Visible bottom");
  check(surface.left==-420&&surface.width==1920&&surface.height==1080,"MPV bridge never modifies video bounds");
  for(int n=0;n<40;n++){session.host.layout(0,0,2400,1080);surface.layout(240,0,2160,1080);CaptionViewport.update(session);near(session.player.viewport[1],0,"Full top restored");near(session.player.viewport[3],1,"Full bottom restored");session.host.layout(0,0,1080,608);surface.layout(-420,-236,1500,844);CaptionViewport.update(session);near(session.player.viewport[3],844f/1080,"Inline restored");}
  session.scale=0;CaptionViewport.update(session);near(session.player.viewport[0],0,"Default resets crop");near(session.player.viewport[3],1,"Default resets crop bottom");
  session.scale=4;surface.parent=null;CaptionViewport.update(session);near(session.player.viewport[3],1,"Temporary foreign parent resets without exception");surface.parent=container;
  container.children.clear();SurfaceView sv=new SurfaceView();container.addView(sv);sv.layout(-420,-236,1500,844);CaptionViewport.update(session);near(session.player.viewport[1],236f/1080,"SurfaceView path");
  session.player=null;CaptionViewport.update(session);check(true,"No MPV optional engine no-op");
  System.out.println("MEASURE_LOOP_PASS checks="+checks+" scope=actual-shipped-measure-methods+production-caption-bridge; Android-view=fixtures; not-device-pixels");
 }
}'''


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate',type=Path,help='Smali root with candidate MobileSubtitleView')
    parser.add_argument('--expect-gap',action='store_true')
    args=parser.parse_args()
    build=W/'build/measure-loop'/('candidate' if args.candidate else 'baseline')
    if build.exists():shutil.rmtree(build)
    tree,src=build/'smali',build/'src'
    helper=(W/'baseline/host2/xyz/doikki/videoplayer/render/MeasureHelper.smali').read_text()
    put(tree,'xyz/doikki/videoplayer/render/MeasureHelper.smali',helper)
    t=(W/'baseline/host2/xyz/doikki/videoplayer/render/TextureRenderView.smali').read_text()
    put(tree,'xyz/doikki/videoplayer/render/TextureRenderView.smali',selected('xyz/doikki/videoplayer/render/TextureRenderView','android/view/TextureView',t,['onMeasure(II)V'],'''
.method public constructor <init>()V
 .registers 2
 invoke-direct {p0},Landroid/view/TextureView;-><init>()V
 new-instance v0,Lxyz/doikki/videoplayer/render/MeasureHelper;
 invoke-direct {v0},Lxyz/doikki/videoplayer/render/MeasureHelper;-><init>()V
 iput-object v0,p0,Lxyz/doikki/videoplayer/render/TextureRenderView;->mMeasureHelper:Lxyz/doikki/videoplayer/render/MeasureHelper;
 return-void
.end method
'''))
    m=((args.candidate or (W/'baseline/ui'))/(P+'MobileSubtitleView.smali')).read_text()
    put(tree,P+'MobileSubtitleView.smali',selected(P+'MobileSubtitleView','android/widget/FrameLayout',m,['onMeasure(II)V','onLayout(ZIIII)V','setVideoGeometry(III)V'],'''
.method public constructor <init>()V
 .registers 2
 invoke-direct {p0},Landroid/widget/FrameLayout;-><init>()V
 new-instance v0,Lxyz/doikki/videoplayer/render/MeasureHelper;
 invoke-direct {v0},Lxyz/doikki/videoplayer/render/MeasureHelper;-><init>()V
 iput-object v0,p0,Lcom/github/tvbox/osc/mobile/ui/player/MobileSubtitleView;->measureHelper:Lxyz/doikki/videoplayer/render/MeasureHelper;
 new-instance v0,Landroidx/media3/ui/SubtitleView;
 invoke-direct {v0},Landroidx/media3/ui/SubtitleView;-><init>()V
 iput-object v0,p0,Lcom/github/tvbox/osc/mobile/ui/player/MobileSubtitleView;->output:Landroidx/media3/ui/SubtitleView;
 return-void
.end method
'''))
    for name,text in STUBS.items():put(src,name,text)
    put(src,'LayoutCheck.java',JAVA)
    put(src,P+'CaptionViewport.java',(HERE/'src'/(P+'CaptionViewport.java')).read_text())
    run(['smali','a','--jobs','2',tree,'-o',build/'actual.dex'])
    run(['bash',TOOLS/'d2j-dex2jar.sh','--force','-o',build/'converted.jar',build/'actual.dex'])
    with zipfile.ZipFile(build/'converted.jar') as z,zipfile.ZipFile(build/'actual.jar','w') as dst:
        for n in z.namelist():
            v=z.read(n)
            if n.endswith('.class'):v=v[:6]+struct.pack('>H',49)+v[8:]
            dst.writestr(n,v)
    run(['javac','--release','8','-cp',build/'actual.jar','-d',build/'classes',*sorted(src.rglob('*.java'))])
    result=subprocess.run(['java','-ea','-cp',str(build/'classes')+':'+str(build/'actual.jar'),'LayoutCheck'],capture_output=True,text=True)
    output=result.stdout+result.stderr
    (build/'output.txt').write_text(output)
    record={'candidate':bool(args.candidate),'exitCode':result.returncode,'output':output,
            'scope':'Actual authenticated MeasureHelper/TextureRenderView/MobileSubtitleView method bodies; production CaptionViewport. View tree and caption output are fixtures, not Android pixels.',
            'harnessSha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'methodSourceSha256':hashlib.sha256(m.encode()).hexdigest(),
            'bridgeSourceSha256':hashlib.sha256((HERE/'src'/(P+'CaptionViewport.java')).read_bytes()).hexdigest()}
    dest=HERE/'reports'/('measure-green.json' if args.candidate else 'measure-red.json')
    dest.parent.mkdir(parents=True,exist_ok=True);dest.write_text(json.dumps(record,indent=2)+'\n')
    print(output,end='')
    if args.expect_gap:
        if result.returncode==0 or 'Original captions outside visible host' not in output:raise AssertionError('Expected exact baseline failure')
        print('RED_CONFIRMED actual Java exit='+str(result.returncode))
    elif result.returncode:raise RuntimeError('Measure loop failed')

if __name__=='__main__':main()
