#!/usr/bin/env python3
"""Execute shipped progress/cache/lifecycle method bodies on JVM; Android/DAO are fixtures."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import zipfile

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
WORK = Path('/tmp/rev-kore-local-resume')
TOOLS = Path('/root/tools/dex-tools-v2.4')
KOTLIN = Path('/root/.gradle/caches/modules-2/files-2.1/org.jetbrains.kotlin/kotlin-stdlib/2.2.10/30de6faa127a4a012db8e71bf1b9c0a99b1402b2/kotlin-stdlib-2.2.10.jar')
P = 'com/github/tvbox/osc/mobile/ui/player/'
V = 'xyz/doikki/videoplayer/player/'


def run(cmd):
    p = subprocess.run(list(map(str, cmd)), capture_output=True, text=True)
    if p.returncode:
        raise RuntimeError(' '.join(map(str, cmd)) + '\n' + p.stdout + p.stderr)
    return p.stdout + p.stderr


def put(root, name, text):
    p = root / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)


def method(text, signature):
    found = [m.group() for m in re.finditer(r'^\.method .*?^\.end method', text, re.M | re.S)
             if m.group().splitlines()[0].endswith(' ' + signature)]
    if len(found) != 1:
        raise ValueError('Expected method: ' + signature)
    return found[0]


def bare(desc, text, signatures, extra=''):
    bodies = '\n\n'.join(method(text, s) for s in signatures)
    fields = {m.group(1) for m in re.finditer(re.escape('L'+desc+';->') + r'([\w$]+):', bodies)}
    declarations = '\n'.join(re.sub(r'\b(private|protected|final)\s+', '', line).replace('.field ', '.field public ', 1)
                             for line in text.splitlines() if line.startswith('.field ') and line.split(':')[0].split()[-1] in fields)
    return '.class public L'+desc+';\n.super Ljava/lang/Object;\n'+declarations+'''
.method public constructor <init>()V
 .registers 1
 invoke-direct {p0}, Ljava/lang/Object;-><init>()V
 return-void
.end method
'''+bodies+'\n'+extra


STUBS = {
'android/view/View.java': 'package android.view; public class View {public void setKeepScreenOn(boolean b){}}',
'android/view/ViewGroup.java': 'package android.view; public class ViewGroup extends View {public void removeView(View v){}}',
'android/widget/FrameLayout.java': 'package android.widget; public class FrameLayout extends android.view.ViewGroup {}',
'android/content/res/AssetFileDescriptor.java': 'package android.content.res; public class AssetFileDescriptor {public void close()throws java.io.IOException{}}',
'android/text/TextUtils.java': 'package android.text; public class TextUtils {public static boolean isEmpty(CharSequence c){return c==null||c.length()==0;}}',
V+'AudioFocusHelper.java': 'package xyz.doikki.videoplayer.player; public class AudioFocusHelper {public AudioFocusHelper(VideoView v){} public void abandonFocus(){}public void requestFocus(){}}',
'xyz/doikki/videoplayer/render/IRenderView.java': 'package xyz.doikki.videoplayer.render; public interface IRenderView {android.view.View getView();void release();void attachToPlayer(xyz.doikki.videoplayer.player.AbstractPlayer p);}',
'xyz/doikki/videoplayer/util/L.java': 'package xyz.doikki.videoplayer.util; public class L {public static void d(String s){}}',
V+'AbstractPlayer.java': '''package xyz.doikki.videoplayer.player; import java.util.Map;
public class AbstractPlayer {public long position,start,seek=-1; public boolean applied,seekable=true,released;
 public void setDataSource(String s,Map h){} public void setDataSource(android.content.res.AssetFileDescriptor d){}
 public void reset(){} public void prepareAsync(){} public long getCurrentPosition(){return position;}
 public void setStartPosition(long n){start=n;applied=false;}public boolean isStartPositionApplied(){return applied;}
 public boolean isSeekable(){return seekable;} public void seekTo(long n){seek=n;position=n;}
 public void release(){released=true;position=0;}}
''',
'com/github/tvbox/osc/cache/CacheManager.java': '''package com.github.tvbox.osc.cache; import java.util.*;
public class CacheManager {public static final Map<String,Object> data=new HashMap<>();public static void save(String k,Object v){data.put(k,v);}public static Object getCache(String k){return data.get(k);}}''',
P+'PlaybackPrefs.java': 'package com.github.tvbox.osc.mobile.ui.player; public class PlaybackPrefs {public static final PlaybackPrefs INSTANCE=new PlaybackPrefs();public boolean resume=true;public boolean getResumeProgress(){return resume;}}',
'com/github/tvbox/osc/mobile/data/PlayRequest.java': '''package com.github.tvbox.osc.mobile.data;public class PlayRequest {public String url,api;public boolean live;public PlayRequest(String a,String u){api=a;url=u;}public String getUrl(){return url;}public String getHistoryApi(){return api;}public boolean isLive(){return live;}}''',
'okio/ByteString.java': '''package okio;public class ByteString {public static final Companion Companion=new Companion();byte[] b;ByteString(byte[]x){b=x;}public ByteString sha256(){try{return new ByteString(java.security.MessageDigest.getInstance("SHA-256").digest(b));}catch(Exception e){throw new AssertionError(e);}}public String hex(){StringBuilder s=new StringBuilder();for(byte v:b)s.append(String.format("%02x",v&255));return s.toString();}public static class Companion{public ByteString encodeUtf8(String s){return new ByteString(s.getBytes(java.nio.charset.StandardCharsets.UTF_8));}}}''',
}
JAVA = '''package com.github.tvbox.osc.mobile.ui.player;
import java.lang.reflect.*;import java.util.*;import kotlin.Unit;import com.github.tvbox.osc.mobile.data.PlayRequest;import com.github.tvbox.osc.cache.CacheManager;import xyz.doikki.videoplayer.player.*;
public class ProgressPathCheck {
 static int n;static void check(boolean b,String m){n++;if(!b)throw new AssertionError(m);}
 static void field(Object x,String k,Object v)throws Exception{Field f=x.getClass().getDeclaredField(k);f.setAccessible(true);f.set(x,v);}
 static Object get(Object x,String k)throws Exception{Field f=x.getClass().getDeclaredField(k);f.setAccessible(true);return f.get(x);}
 static class Binding{PlayerSession s;VideoView v;ProgressManager p;String key;AbstractPlayer a;
  Binding(String uri)throws Exception{s=new PlayerSession();PlayRequest r=new PlayRequest("fixture-api",uri);field(s,"request",r);field(s,"mediaHistoryApi",r.api);field(s,"duration",120000L);p=(ProgressManager)Class.forName("com.github.tvbox.osc.mobile.ui.player.PlayerSession$progress$1").getConstructor(PlayerSession.class).newInstance(s);key=s.progressKey(r);v=new VideoView();field(v,"mVideoSize",new int[2]);field(v,"mPlayerContainer",new android.widget.FrameLayout());field(v,"mProgressManager",p);field(v,"mProgressKey",key);field(v,"mUrl",uri);a=new AbstractPlayer();field(v,"mMediaPlayer",a);}
 }
 public static void main(String[] args)throws Exception {
  String uri="content://fixture.documents/document/video%3A123";Binding a=new Binding(uri);a.v.startPlay();check(a.a.start==0,"First selection starts at zero");a.v.onPrepared();field(a.v,"mCurrentPlayState",3);a.a.position=42000;check(a.v.getCurrentPosition()==42000,"Poll caches actual time");a.v.release();check(Long.valueOf(42000).equals(CacheManager.getCache(a.key)),"Exit persists before cached position reset");
  Binding b=new Binding(uri);check(b.key.equals(a.key),"Same file URI key stable");b.v.startPlay();check(b.a.start==42000,"Re-selection passes cached position into prepare");b.v.onPrepared();check(b.a.seek==42000,"Prepared seeks to saved position");
  Binding other=new Binding("content://fixture.documents/document/video%3A124");other.v.startPlay();check(other.a.start==0,"Different file isolated");
  b.v.onCompletion();Binding done=new Binding(uri);done.v.startPlay();check(done.a.start==0,"Completion clears position");
  CacheManager.save(done.key,60000L);PlaybackPrefs.INSTANCE.resume=false;Binding off=new Binding(uri);off.v.startPlay();check(off.a.start==0,"Existing preference is respected");PlaybackPrefs.INSTANCE.resume=true;
  CacheManager.save(done.key,"55000");check(done.p.getSavedProgress(done.key)==55000,"Legacy string value retained");
  System.out.println("PROGRESS_PATH_PASS checks="+n+" scope=shipped-progress-methods+VideoView-lifecycle; Android/DAO/player-boundaries=fixtures");
 }
}
'''


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work',type=Path,default=WORK)
    args=parser.parse_args()
    root=args.work/'build/progress-path'
    root.mkdir(parents=True,exist_ok=True)
    src=args.work/'baseline/ui'
    session=(src/(P+'PlayerSession.smali')).read_text()
    view=(args.work/'baseline/host2'/(V+'VideoView.smali')).read_text()
    tree=root/'smali'
    selected=['progressKey(Lcom/github/tvbox/osc/mobile/data/PlayRequest;)Ljava/lang/String;',
              'access$getRequest$p(L'+P+'PlayerSession;)Lcom/github/tvbox/osc/mobile/data/PlayRequest;',
              'access$getMediaHistoryApi$p(L'+P+'PlayerSession;)Ljava/lang/String;',
              'getOnHistoryProgress()Lkotlin/jvm/functions/Function3;']
    body=bare(P+'PlayerSession',session,selected)
    body=body.replace('.method public constructor', '.field public duration:J\n\n.method public constructor',1)
    body+='''
.method public getDuration()J
 .registers 3
 iget-wide v0,p0,Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->duration:J
 return-wide v0
.end method
'''
    put(tree,P+'PlayerSession.smali',body)
    put(tree,P+'PlayerSession$progress$1.smali',(src/(P+'PlayerSession$progress$1.smali')).read_text())
    put(tree,V+'ProgressManager.smali',(args.work/'baseline/host2'/(V+'ProgressManager.smali')).read_text())
    sigs=['startPlay()Z','startPrepare(Z)V','startPrepare(ZZ)V','prepareDataSource()Z','onPrepared()V','getCurrentPosition()J','isInPlaybackState()Z','saveProgress()V','release()V','onCompletion()V']
    extra=''
    for name in ['showNetWarning','isMute','isFullScreen','isTinyScreen']:
        extra+=f'\n.method public {name}()Z\n .registers 1\n const/4 v0,0x0\n return v0\n.end method\n'
    for name in ['initPlayer','addDisplay','setOptions']:
        extra+=f'\n.method public {name}()V\n .registers 1\n return-void\n.end method\n'
    extra+='''
.method public isInIdleState()Z
 .registers 2
 iget v0,p0,Lxyz/doikki/videoplayer/player/VideoView;->mCurrentPlayState:I
 if-nez v0,:active
 const/4 v0,0x1
 return v0
 :active
 const/4 v0,0x0
 return v0
.end method
.method public setPlayState(I)V
 .registers 2
 iput p1,p0,Lxyz/doikki/videoplayer/player/VideoView;->mCurrentPlayState:I
 return-void
.end method
.method public setPlayerState(I)V
 .registers 2
 return-void
.end method
'''
    put(tree,V+'VideoView.smali',bare(V+'VideoView',view,sigs,extra))
    dex=root/'actual.dex'
    run(['smali','a','--jobs','2',tree,'-o',dex])
    converted=root/'converted.jar'
    run(['bash',TOOLS/'d2j-dex2jar.sh','--force','-o',converted,dex])
    with zipfile.ZipFile(converted) as z,zipfile.ZipFile(root/'actual.jar','w') as dst:
        for name in z.namelist():
            b=z.read(name)
            if name.endswith('.class'):b=b[:6]+struct.pack('>H',49)+b[8:]
            dst.writestr(name,b)
    fix='''import org.objectweb.asm.*;import java.util.jar.*;import java.io.*;
public class FrameFix{public static void main(String[]a)throws Exception{try(JarFile in=new JarFile(a[0]);JarOutputStream out=new JarOutputStream(new FileOutputStream(a[1]))){for(java.util.Enumeration<JarEntry> e=in.entries();e.hasMoreElements();){JarEntry n=e.nextElement();byte[]b;try(InputStream s=in.getInputStream(n)){b=s.readAllBytes();}if(n.getName().endsWith(".class")){ClassWriter w=new ClassWriter(a.length>2?0:ClassWriter.COMPUTE_MAXS);ClassVisitor v=a.length>2?new ClassVisitor(Opcodes.ASM9,w){public void visit(int z,int access,String n,String s,String p,String[]i){super.visit(z,(access&~(Opcodes.ACC_PRIVATE|Opcodes.ACC_PROTECTED))|Opcodes.ACC_PUBLIC,n,s,p,i);}}:w;new ClassReader(b).accept(v,a.length>2?0:ClassReader.SKIP_FRAMES);b=w.toByteArray();}out.putNextEntry(new JarEntry(n.getName()));out.write(b);out.closeEntry();}}}}'''
    put(root,'FrameFix.java',fix)
    asm=TOOLS/'lib/asm-9.5.jar'
    run(['javac','-cp',asm,'-d',root,root/'FrameFix.java'])
    run(['java','-cp',str(root)+':'+str(asm),'FrameFix',root/'actual.jar',root/'fixed.jar'])
    for name,text in STUBS.items():put(root/'src',name,text)
    put(root/'src',P+'ProgressPathCheck.java',JAVA)
    run(['java','-cp',str(root)+':'+str(asm),'FrameFix',KOTLIN,root/'kotlin-public.jar','public'])
    cp=str(root/'fixed.jar')+':'+str(root/'kotlin-public.jar')
    run(['javac','--release','8','-cp',cp,'-d',root/'classes',*sorted((root/'src').rglob('*.java'))])
    result=run(['java','-ea','-cp',str(root/'classes')+':'+cp,'com.github.tvbox.osc.mobile.ui.player.ProgressPathCheck'])
    print(result.strip())
    report={'output':result.strip(),'scope':'Real unmodified method bodies selected from authenticated UI/host DEX; cache DAO, media player and Android UI are fixtures. Not Android/device playback.', 'productionChanges':False}
    (root/'result.json').write_text(json.dumps(report,indent=2)+'\n')

if __name__=='__main__':main()
