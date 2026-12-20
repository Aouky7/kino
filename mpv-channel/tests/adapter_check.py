#!/usr/bin/env python3
"""Compile the adapter against the observed Doikki ABI; run a deterministic JNI lifecycle double."""
from pathlib import Path
import os
import hashlib
import json
import re
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[1]
HERE = Path(os.environ.get('KORE_ADAPTER_WORK', '/tmp/rev-kore-mpv-channel/adapter-worker'))
ANDROID = Path(os.environ.get('KORE_ANDROID_JAR', '/root/android-sdk/platforms/android-37.0/android.jar'))
D8 = Path(os.environ.get('KORE_D8', '/root/android-sdk/build-tools/37.0.0/d8'))
SOURCES = sorted((ROOT / 'src').rglob('*.java'))
TRACK_STUBS = sorted((ROOT / 'compile-stubs/com/github/tvbox/osc/player').glob('TrackInfo*.java'))
RUN_LOG = HERE / 'adapter-check-output.txt'
HERE.mkdir(parents=True, exist_ok=True)
if RUN_LOG.exists() and 'TRACKS_RED:' in RUN_LOG.read_text():
    (HERE / 'adapter-check-red.txt').write_bytes(RUN_LOG.read_bytes())
RUN_LOG.write_text('')

def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)

def run(args):
    process = subprocess.run([str(v) for v in args], text=True, capture_output=True)
    if process.stdout: print(process.stdout, end='')
    if process.stderr: print(process.stderr, end='')
    with RUN_LOG.open('a') as log:
        log.write('$ ' + ' '.join(map(str, args)) + '\n' + process.stdout + process.stderr)
        log.write(f'[exit code: {process.returncode}]\n')
    if process.returncode: raise RuntimeError(f'Command exited {process.returncode}: {args[0]}')
    return process.stdout

ABSTRACT = r'''package xyz.doikki.videoplayer.player;
import android.content.Context;
import android.content.res.AssetFileDescriptor;
import android.view.Surface;
import android.view.SurfaceHolder;
import java.util.Map;
public abstract class AbstractPlayer {
    public static final int MEDIA_INFO_BUFFERING_END=702, MEDIA_INFO_BUFFERING_START=701,
            MEDIA_INFO_RENDERING_START=3, MEDIA_INFO_VIDEO_ROTATION_CHANGED=10001;
    protected PlayerEventListener mPlayerEventListener;
    private boolean live;
    private volatile long start;
    private volatile boolean applied;
    public interface PlayerEventListener {
        void onCompletion(); void onError(); void onInfo(int what,int extra);
        void onPrepared(); void onVideoSizeChanged(int width,int height);
    }
    public void setPlayerEventListener(PlayerEventListener listener) { mPlayerEventListener=listener; }
    public final long getStartPosition() { return start; }
    public void setStartPosition(long value) { start=Math.max(0,value); applied=false; }
    public final boolean isStartPositionApplied() { return applied; }
    public final void markStartPositionApplied() { applied=true; }
    public boolean isLive() { return live; }
    public void setLive(boolean value) { live=value; }
    public boolean isSeekable() { return !live; }
    public boolean keepRenderViewOnReset() { return false; }
    public abstract int getBufferedPercentage();
    public abstract long getCurrentPosition();
    public abstract long getDuration();
    public abstract float getSpeed();
    public abstract long getTcpSpeed();
    public abstract void initPlayer();
    public abstract boolean isPlaying();
    public abstract void pause();
    public abstract void prepareAsync();
    public abstract void release();
    public abstract void reset();
    public abstract void seekTo(long position);
    public abstract void setDataSource(AssetFileDescriptor descriptor);
    public abstract void setDataSource(String source,Map<String,String> headers);
    public abstract void setDisplay(SurfaceHolder holder);
    public abstract void setLooping(boolean looping);
    public abstract void setOptions();
    public abstract void setSpeed(float speed);
    public abstract void setSurface(Surface surface);
    public abstract void setVolume(float left,float right);
    public abstract void start();
}'''
FACTORY = '''package xyz.doikki.videoplayer.player;
import android.content.Context;
public abstract class PlayerFactory {
    public abstract AbstractPlayer createPlayer(Context context);
}'''
stubs = HERE / 'stubs'
write(stubs / 'xyz/doikki/videoplayer/player/AbstractPlayer.java', ABSTRACT)
write(stubs / 'xyz/doikki/videoplayer/player/PlayerFactory.java', FACTORY)
for source in TRACK_STUBS:
    write(stubs / 'com/github/tvbox/osc/player' / source.name, source.read_text())
stub_classes = HERE / 'stub-classes'
stub_classes.mkdir(parents=True, exist_ok=True)
run(['javac','--release','8','-cp',ANDROID,'-d',stub_classes,*sorted(stubs.rglob('*.java'))])
stub_jar = HERE / 'doikki-stubs.jar'
with zipfile.ZipFile(stub_jar,'w',zipfile.ZIP_DEFLATED) as jar:
    for item in sorted(stub_classes.rglob('*.class')): jar.write(item,item.relative_to(stub_classes))
classes = HERE / 'android-classes'
classes.mkdir(exist_ok=True)
run(['javac','--release','8','-Xlint:all','-cp',f'{ANDROID}:{stub_jar}','-d',classes,*SOURCES])
plugin_jar = HERE / 'mpv-adapter.jar'
with zipfile.ZipFile(plugin_jar,'w',zipfile.ZIP_DEFLATED) as jar:
    for item in sorted(classes.rglob('*.class')): jar.write(item,item.relative_to(classes))
dex_dir = HERE / 'dex'
dex_dir.mkdir(exist_ok=True)
run([D8,'--min-api','24','--lib',ANDROID,'--classpath',stub_jar,'--output',dex_dir,plugin_jar])
# Inspect DEX class definitions: classpath stubs must remain external references.
import struct
def dex_class_names(path):
    data = path.read_bytes()
    u32 = lambda offset: struct.unpack_from('<I', data, offset)[0]
    string_ids, type_ids, count, class_defs = u32(60), u32(68), u32(96), u32(100)
    def string(index):
        offset = u32(string_ids + index * 4)
        while data[offset] & 128: offset += 1
        offset += 1
        return data[offset:data.index(b'\0', offset)].decode('utf-8')
    return {string(u32(type_ids + u32(class_defs + i * 32) * 4)) for i in range(count)}
assert not any(name.startswith(('Lxyz/doikki/', 'Lcom/github/tvbox/osc/player/TrackInfo'))
               for name in dex_class_names(dex_dir/'classes.dex'))
abi = run(['javap','-classpath',classes,'-s','is.xyz.mpv.MPVLib'])
assert len(re.findall(r'public static native ',abi)) == 18
for descriptor in ['(I)V','(IILjava/lang/String;)V','(JIJ)V','(JI)V',
        '(Ljava/lang/String;)V','(Ljava/lang/String;Z)V','(Ljava/lang/String;J)V',
        '(Ljava/lang/String;D)V','(Ljava/lang/String;Ljava/lang/String;)V','(Ljava/lang/String;ILjava/lang/String;)V']:
    assert 'descriptor: '+descriptor in abi, descriptor
factory_abi = run(['javap','-classpath',classes,'-s','com.koreplay.player.mpv.MpvPlayerFactory'])
assert '(Landroid/content/Context;)Lxyz/doikki/videoplayer/player/AbstractPlayer;' in factory_abi
assert '()Lcom/koreplay/player/mpv/MpvPlayerFactory;' in factory_abi
assert not any(p.startswith(('xyz/', 'com/github/tvbox/osc/')) for p in zipfile.ZipFile(plugin_jar).namelist())

HOST = {
'android/content/Context.java': '''package android.content;
import java.util.HashMap; import java.util.Map;
public class Context {
 public static final int MODE_PRIVATE=0; private final Map<String,Map<String,Object>> stores=new HashMap<>();
 public Context getApplicationContext(){return this;}
 public final ContentResolver resolver=new ContentResolver();
 public final android.content.res.Resources resources=new android.content.res.Resources();
 public java.io.File cache=new java.io.File(System.getProperty("java.io.tmpdir"),"kore-subtitle-test-cache");
 public ContentResolver getContentResolver(){return resolver;}
 public android.content.res.Resources getResources(){return resources;}
 public java.io.File getCacheDir(){cache.mkdirs();return cache;}
 public java.io.File files=new java.io.File(System.getProperty("java.io.tmpdir"),"kore-mpv-test-files");
 public java.io.File getFilesDir(){files.mkdirs();return files;}
 public android.content.SharedPreferences getSharedPreferences(String name,int mode){
  Map<String,Object> values=stores.computeIfAbsent(name,k->new HashMap<>());
  return new android.content.SharedPreferences(){
   public int getInt(String key,int fallback){Object v=values.get(key);return v instanceof Integer?(Integer)v:fallback;}
   public Editor edit(){return new Editor(){final Map<String,Object> pending=new HashMap<>();
    public Editor putInt(String key,int value){pending.put(key,value);return this;}
    public void apply(){values.putAll(pending);}
   };}
  };
 }
}''',
 'android/content/SharedPreferences.java': '''package android.content;
public interface SharedPreferences {
 int getInt(String key,int fallback); Editor edit();
 interface Editor { Editor putInt(String key,int value); void apply(); }
}''',
'android/content/ContentResolver.java': '''package android.content;
 public class ContentResolver {
  public final java.util.Map<String,byte[]> contents=new java.util.HashMap<>();
  public int opens,closes; public Runnable beforeOpen;
  public java.io.InputStream openInputStream(android.net.Uri uri)throws java.io.IOException {
   if(android.os.Looper.myLooper()==android.os.Looper.WORKER)throw new AssertionError("Import blocks native owner");
   opens++;if(beforeOpen!=null)beforeOpen.run();byte[] data=contents.get(uri.toString());
   if(data==null)throw new java.io.IOException("Missing fixture");
   return new java.io.ByteArrayInputStream(data){public void close()throws java.io.IOException{closes++;super.close();}};
  }
 }''',
 'android/net/Uri.java': '''package android.net;
 public class Uri {
  final String text;final java.net.URI uri;
  private Uri(String value){text=value;uri=java.net.URI.create(value.replace(" ","%20"));}
  public static Uri parse(String value){return new Uri(value);}
  public String getScheme(){return uri.getScheme();} public String getHost(){return uri.getHost();}
  public String getAuthority(){return uri.getAuthority();} public String getPath(){return uri.getPath();}
  public String getLastPathSegment(){String path=getPath();return path==null?null:path.substring(path.lastIndexOf('/')+1);}
  public String toString(){return text;}
 }''',
 'android/util/DisplayMetrics.java': '''package android.util;
 public class DisplayMetrics {public float density=2,scaledDensity=2; public int heightPixels=1080;}''',
 'android/content/res/Resources.java': '''package android.content.res;
 public class Resources {public final android.util.DisplayMetrics metrics=new android.util.DisplayMetrics();
 public android.util.DisplayMetrics getDisplayMetrics(){return metrics;}}''',
 'android/content/res/AssetFileDescriptor.java': '''package android.content.res; public class AssetFileDescriptor {}''',
'android/util/Log.java': '''package android.util; public class Log {
 public static int i(String tag,String text){return 0;} public static int e(String tag,String text){return 0;}
 public static int e(String tag,String text,Throwable e){return 0;} public static int w(String tag,String text){return 0;}
 public static int w(String tag,String text,Throwable e){return 0;} }''',
'android/view/Surface.java': '''package android.view; public class Surface {
 public boolean valid=true; public boolean isValid(){return valid;} public void release(){valid=false;} }''',
'android/view/SurfaceHolder.java': '''package android.view; public interface SurfaceHolder { Surface getSurface(); }''',
'android/os/Looper.java': '''package android.os; public class Looper {
 static final Looper MAIN=new Looper(); static Looper current=MAIN; public static Looper WORKER;
 public static Looper getMainLooper(){return MAIN;} public static Looper myLooper(){return current;} }''',
'android/os/HandlerThread.java': '''package android.os; public class HandlerThread {
 final Looper looper=new Looper(); public HandlerThread(String name){if(name.equals("KoreMPV"))Looper.WORKER=looper;}
 public void start(){} public Looper getLooper(){return looper;} }''',
'android/os/Handler.java': r'''package android.os;
import java.util.ArrayList; import java.util.List;
public class Handler {
 static class Task {long due; Looper looper; Runnable action; Task(long d,Looper l,Runnable a){due=d;looper=l;action=a;}}
 static final List<Task> tasks=new ArrayList<>(); static long now; final Looper looper;
 public Handler(Looper looper){this.looper=looper;}
 public boolean post(Runnable action){tasks.add(new Task(now,looper,action));return true;}
 public boolean postDelayed(Runnable action,long delay){tasks.add(new Task(now+delay,looper,action));return true;}
 public static boolean runNext(Looper target){
  for(int i=0;i<tasks.size();i++){Task task=tasks.get(i);if(task.due<=now&&(target==null||target==task.looper)){
   tasks.remove(i);Looper before=Looper.current;Looper.current=task.looper;
   try{task.action.run();}finally{Looper.current=before;}return true;}}
  return false;
 }
 public static void drain(){int limit=10000;while(runNext(null)){if(--limit==0)throw new AssertionError("Endless queue");}}
 public static void advance(long delta){now+=delta;drain();}
}''',
'is/xyz/mpv/MPVLib.java': r'''package is.xyz.mpv;
import android.content.Context; import android.os.Handler; import android.os.Looper; import android.view.Surface;
import java.util.ArrayList; import java.util.Arrays; import java.util.HashMap; import java.util.List; import java.util.Map;
public class MPVLib {
 public interface Listener {
  default void onEvent(int event){} default void onProperty(String name,Object value){}
  default void onEndFile(int reason,int error,String text){}
  default void onCommandReply(long id,int error,long result){}
  default void onLog(String prefix,int level,String text){}
 }
 public static Listener listener; static final Handler MAIN=new Handler(Looper.getMainLooper());
 public static int creates,destroys,barriers,queries,attaches,replaces,detaches; public static boolean created,initialized,shutdown;
 public static int destroyResult; public static String failOption;
 public static int trackReject,trackReplyError; public static boolean trackThrows; public static long lastTrackCommand;
 public static boolean trackAutoConfirm; public static String queryThrows;
 public static int maxTrackIndex=-1;
 public static boolean subtitleConfirm=true,subtitleReply=true,subtitleThrow;
 public static int subtitleReject,subtitleReplyError,nextSubtitleId=100;
 public static String rejectSubtitleOption;
 public static long lastSubtitleCommand,lastAddCommand;
 public static final Map<Long,String[]> deferredSubtitles=new java.util.LinkedHashMap<>();
 public static boolean audioConfirm=true,audioReply=true,audioThrow;
 public static int audioOptionWrites;
 public static int audioReject,audioReplyError;
 public static long lastAudioCommand;
 public static final Map<Long,String[]> deferredAudio=new java.util.LinkedHashMap<>();
 public static final List<List<String>> commands=new ArrayList<>(); public static final Map<String,String> options=new HashMap<>();
 public static final Map<String,Object> properties=new HashMap<>();
 static void check(boolean yes,String message){if(!yes)throw new AssertionError(message);}
 static void worker(){check(Looper.myLooper()==Looper.WORKER,"Native call outside WORK");}
 static void live(){worker();check(created&&!shutdown,"Native session is stopping/absent");}
 public static void loadLibraries(){worker();}
 public static void setListener(Listener value){worker();listener=value;}
 public static void create(Context context){worker();check(!created&&!shutdown,"Create before shutdown barrier");
  created=true;creates++;properties.clear();options.clear();properties.put("duration",24.0);properties.put("width",640);
  properties.put("height",360);properties.put("seekable",true);properties.put("osd-height",720);
  properties.put("sub-font-size",55.0);properties.put("sub-border-size",3.0);
  properties.put("sub-color","#FFFFFFFF");properties.put("sub-pos",100.0);properties.put("sub-font","sans-serif");
  properties.put("audio-delay",0.0);properties.put("audio-pitch-correction",true);}
 public static void init(){live();initialized=true;}
 public static int destroy(){worker();check(created,"Destroy absent session");destroys++;
  if(destroyResult<0)return destroyResult;
  if(initialized)shutdown=true;else{created=false;barriers++;} return 0;}
 public static void completeShutdown(){check(shutdown||destroyResult<0,"Not stopping");shutdown=false;created=false;initialized=false;
  barriers++;destroyResult=0;emitEvent(1);}
 public static void attachSurface(Surface surface){live();check(surface.isValid(),"Invalid surface");attaches++;}
 public static void replaceSurface(Surface surface){live();check(surface.isValid(),"Invalid surface");replaces++;}
 public static void detachSurface(){live();detaches++;}
 public static int setOptionString(String name,String value){live();if(name.equals(failOption)){failOption=null;return -7;}
  if(name.equals("audio-delay")){audioOptionWrites++;options.put(name,value);
   if(audioThrow){audioThrow=false;throw new IllegalStateException("Audio delay exception");}
   if(audioReject<0)return audioReject;
   if(audioConfirm)properties.put("audio-delay",Double.parseDouble(value));
   return 0;}
  options.put(name,value);if(name.equals("pause"))properties.put("pause",value.equals("yes"));return 0;}
 public static int observeProperty(String name,int format){live();return 0;}
 public static int enqueueCommand(long id,String[] args){live();commands.add(Arrays.asList(args));
  if(args[0].equals("set")&&args[1].equals("audio-delay")){
   lastAudioCommand=id;if(audioThrow){audioThrow=false;throw new IllegalStateException("Audio delay exception");}
   if(audioReject<0)return audioReject;
   if(audioReplyError<0){int error=audioReplyError;audioReplyError=0;emitReply(id,error);return 0;}
   if(audioConfirm){double value=Double.parseDouble(args[2]);properties.put("audio-delay",value);emitProperty("audio-delay",value);}
   else deferredAudio.put(id,args);
   if(audioReply)emitReply(id,0);return 0;
  }
  if(args[0].startsWith("sub-")||args[0].equals("set")&&(args[1].startsWith("sub-")||args[1].equals("sid")||args[1].startsWith("secondary-sub-")||args[1].equals("secondary-sid"))){
   lastSubtitleCommand=id;if(args[0].equals("sub-add"))lastAddCommand=id;
   if(subtitleThrow){subtitleThrow=false;throw new IllegalStateException("Subtitle command exception");}
   if(subtitleReject<0)return subtitleReject;
   if(args[0].equals("set")&&args[1].equals(rejectSubtitleOption)){emitReply(id,-8);return 0;}
   if(subtitleReplyError<0){int error=subtitleReplyError;subtitleReplyError=0;emitReply(id,error);return 0;}
   if(subtitleConfirm)applySubtitle(args);else deferredSubtitles.put(id,args);
   if(subtitleReply)emitReply(id,0);return 0;
  }
  if(args[0].equals("set")&&(args[1].equals("aid")||args[1].equals("vid"))){
   lastTrackCommand=id;if(trackThrows){trackThrows=false;throw new IllegalStateException("Track command failure");}
   if(trackReject<0)return trackReject;
   if(trackAutoConfirm){int value=Integer.parseInt(args[2]);properties.put(args[1],value);emitProperty(args[1],value);}
   if(trackReplyError<0){int error=trackReplyError;trackReplyError=0;emitReply(id,error);}return 0;}
  if(args[0].equals("set")){String key=args[1],text=args[2];Object value;
   if(key.equals("pause"))value=text.equals("yes");else if(key.equals("loop-file"))value=text;else value=Double.valueOf(text);
   properties.put(key,value);emitProperty(key,value);}
  if(args[0].equals("seek")){double value=Double.parseDouble(args[1]);properties.put("time-pos",value);emitProperty("time-pos",value);}
  return 0;}
 public static void confirmAudio(long id,boolean reply){
  String[] args=deferredAudio.remove(id);if(args==null)throw new AssertionError("Missing audio command "+id);
  double value=Double.parseDouble(args[2]);properties.put("audio-delay",value);emitProperty("audio-delay",value);
  if(reply)emitReply(id,0);
 }
 public static void confirmSubtitle(long id,boolean reply){
  String[] args=deferredSubtitles.remove(id);if(args==null)throw new AssertionError("Missing subtitle command "+id);
  applySubtitle(args);if(reply)emitReply(id,0);
 }
 static void applySubtitle(String[] args){
  if(args[0].equals("set")){
   String key=args[1],text=args[2];Object value=text;
   if(key.equals("sid")||key.equals("secondary-sid"))value=text.equals("no")?-1:Integer.valueOf(text);
   else if((key.equals("sub-visibility")||key.equals("secondary-sub-visibility")))value=text.equals("yes");
   else {try{value=Double.valueOf(text);}catch(NumberFormatException ignored){}}
   properties.put(key,value);emitProperty(key,value);
  }else if(args[0].equals("sub-add")){
   int i=((Number)properties.getOrDefault("track-list/count",0)).intValue(),id=nextSubtitleId++;
   String root="track-list/"+i+"/";
   properties.put(root+"type","sub");properties.put(root+"id",id);properties.put(root+"external",true);
   properties.put(root+"external-filename",args[1]);properties.put(root+"title","Imported");
   properties.put("track-list/count",i+1);emitProperty("track-list",null);
  }else if(args[0].equals("sub-remove")){
   int id=Integer.parseInt(args[1]),n=((Number)properties.getOrDefault("track-list/count",0)).intValue();
   for(int i=0;i<n;i++)if(Integer.valueOf(id).equals(properties.get("track-list/"+i+"/id"))){
    String root="track-list/"+i+"/";properties.keySet().removeIf(key->key.startsWith(root));}
   for(String key:new String[]{"sid","secondary-sid"})if(Integer.valueOf(id).equals(properties.get(key)))properties.put(key,-1);
   emitProperty("track-list",null);
  }
 }
 static Object query(String name){live();queries++;if(name.equals(queryThrows))throw new IllegalStateException("Query failure");
  if(name.startsWith("track-list/")&&!name.equals("track-list/count")){
   int index=Integer.parseInt(name.split("/")[1]);maxTrackIndex=Math.max(maxTrackIndex,index);}
  return properties.get(name);}
 public static Double getPropertyDouble(String name){Object v=query(name);return v instanceof Number?((Number)v).doubleValue():null;}
 public static Boolean getPropertyBoolean(String name){Object v=query(name);return v instanceof Boolean?(Boolean)v:null;}
 public static Integer getPropertyInt(String name){Object v=query(name);return v instanceof Number?((Number)v).intValue():null;}
 public static String getPropertyString(String name){Object v=query(name);return v==null?null:v.toString();}
 static void emit(java.util.function.Consumer<Listener> action){Listener expected=listener;MAIN.post(()->{if(expected!=null&&listener==expected)action.accept(expected);});}
 public static void emitEvent(int event){emit(l->l.onEvent(event));}
 public static void emitProperty(String name,Object value){emit(l->l.onProperty(name,value));}
 public static void emitEnd(int reason,int error){emit(l->l.onEndFile(reason,error,""));}
 public static void emitReply(int error){emitReply(1,error);}
 public static void emitReply(long id,int error){emit(l->l.onCommandReply(id,error,0));}
}''',
'com/koreplay/player/mpv/AdapterCheck.java': r'''package com.koreplay.player.mpv;
import android.content.Context; import android.content.res.AssetFileDescriptor; import android.os.Handler; import android.os.Looper;
import android.view.Surface; import is.xyz.mpv.MPVLib; import java.util.ArrayList; import java.util.LinkedHashMap;
import java.util.List; import java.util.Map; import xyz.doikki.videoplayer.player.AbstractPlayer;
public class AdapterCheck {
 static int checks;
 static void check(boolean value,String message){checks++;if(!value)throw new AssertionError(message);}
 static class Events implements AbstractPlayer.PlayerEventListener {
  int prepared,errors,completion,size; final List<Integer> info=new ArrayList<>();
  void main(){check(Looper.myLooper()==Looper.getMainLooper(),"Callback outside MAIN");}
  public void onPrepared(){main();prepared++;} public void onError(){main();errors++;}
  public void onCompletion(){main();completion++;} public void onInfo(int what,int extra){main();info.add(what);}
  public void onVideoSizeChanged(int width,int height){main();check(width==640&&height==360,"Dimensions");size++;}
 }
 static MpvPlayer player(Events events,boolean surface){
  MpvPlayer player=MpvPlayerFactory.create().createPlayer(new Context());
  player.setPlayerEventListener(events);player.initPlayer();
  player.setDataSource("/test/video.mp4",null);if(surface)player.setSurface(new Surface());return player;
 }
 static void loaded(){MPVLib.emitEvent(8);Handler.drain();MPVLib.emitEvent(21);Handler.drain();}
 static void close(MpvPlayer player){player.release();Handler.drain();if(MPVLib.shutdown)MPVLib.completeShutdown();Handler.drain();}
 public static void main(String[] args){
  Events a=new Events();MpvPlayer first=player(a,true);first.setStartPosition(2250);
  Map<String,String> headers=new LinkedHashMap<>();headers.put("User-Agent","Kore/test");headers.put("X-List","a,b\\c");
  first.setDataSource("https://example.invalid/video",headers);first.prepareAsync();headers.clear();Handler.drain();
  check(MPVLib.creates==1,"Initial create");check(a.prepared==0,"Prepared waits for event8");
  check("User-Agent: Kore/test,X-List: a\\,b\\\\c".equals(MPVLib.options.get("http-header-fields")),"Copied/escaped headers");
  loaded();check(a.prepared==1&&a.info.contains(3)&&a.size>0,"Prepared/render/size callbacks");
  check(first.isStartPositionApplied(),"Start position marked");
  check(MPVLib.commands.contains(java.util.Arrays.asList("seek","2.25","absolute+exact")),"Start ms to seconds");
  MPVLib.emitProperty("time-pos",3.25);MPVLib.emitProperty("demuxer-cache-time",12.0);
  MPVLib.emitProperty("cache-speed",1024.0);MPVLib.emitProperty("paused-for-cache",true);Handler.drain();
  MPVLib.emitProperty("paused-for-cache",false);Handler.drain();
  int queries=MPVLib.queries;
  check(first.getCurrentPosition()==3250&&first.getDuration()==24000,"Cached milliseconds");
  check(first.getBufferedPercentage()==50&&first.getTcpSpeed()==1024,"Cache percentage/TCP speed");
  check(first.isPlaying()&&first.isSeekable()&&first.getSpeed()==1f,"Cached flags");
  check(MPVLib.queries==queries,"Getters never enter native");check(a.info.contains(701)&&a.info.contains(702),"Buffer events");
  first.pause();first.setSpeed(1.5f);first.setVolume(.2f,.4f);first.seekTo(12345);Handler.drain();
  check(!first.isPlaying()&&first.getSpeed()==1.5f,"Pause and speed");
  check(MPVLib.commands.contains(java.util.Arrays.asList("seek","12.345","absolute+exact")),"Seek precision");
  check(Math.abs(((Number)MPVLib.properties.get("volume")).doubleValue()-30.0)<.001,"Volume mapping");
  first.start();Handler.drain();check(first.isPlaying(),"Resume");
  Surface borrowed=new Surface();first.setSurface(borrowed);Handler.drain();check(MPVLib.replaces==1,"Surface replace");
  first.setSurface(null);Handler.drain();check(MPVLib.detaches==1&&borrowed.isValid(),"Detach preserves caller surface");
  first.setSurface(new Surface());Handler.drain();check(MPVLib.attaches==2,"Surface reattach");
  MPVLib.emitEnd(0,0);MPVLib.emitEnd(0,0);Handler.drain();check(a.completion==1&&!first.isPlaying(),"EOF once");
  first.start();Handler.drain();check(MPVLib.creates==1&&MPVLib.shutdown,"Replay also waits for event1");
  MPVLib.completeShutdown();Handler.drain();check(MPVLib.creates==2,"Replay recreate");loaded();
  MPVLib.Listener stale=MPVLib.listener;first.release();Events b=new Events();MpvPlayer second=player(b,true);second.prepareAsync();Handler.drain();
  check(MPVLib.listener==stale&&MPVLib.creates==2&&MPVLib.shutdown,"Retain listener during stop");
  MPVLib.emitEnd(0,0);MPVLib.emitReply(-1);Handler.drain();check(a.completion==1&&b.errors==0,"Stopping ignores EOF/reply");
  MPVLib.completeShutdown();Handler.drain();check(MPVLib.creates==3,"Cross-object barrier handoff");
  stale.onProperty("time-pos",999.0);Handler.drain();check(second.getCurrentPosition()==0,"Old session callback isolated");
  MPVLib.emitEvent(8);check(Handler.runNext(Looper.getMainLooper()),"Dispatch event8");
  check(Handler.runNext(Looper.WORKER),"Handle event8");second.reset();Handler.drain();
  check(b.prepared==0,"Queued prepared invalidated at reset");
  second.setDataSource("/test/next.mp4",null);second.prepareAsync();Handler.drain();
  check(MPVLib.creates==3,"Same-object reset remains serialized");MPVLib.completeShutdown();Handler.drain();
  check(MPVLib.creates==4,"Reset creates after event1");loaded();check(b.prepared==1,"Reset prepared");
  second.release();Events c=new Events(),d=new Events();MpvPlayer skipped=player(c,true),latest=player(d,true);
  skipped.prepareAsync();latest.prepareAsync();Handler.drain();int before=MPVLib.creates;MPVLib.completeShutdown();Handler.drain();
  check(MPVLib.creates==before+1,"Latest pending request wins");loaded();check(c.prepared==0&&d.prepared==1,"No obsolete pending playback");
  latest.release();Events timeout=new Events();MpvPlayer waiter=player(timeout,true);waiter.prepareAsync();Handler.drain();
  before=MPVLib.creates;Handler.advance(8000);check(timeout.errors==1,"Shutdown timeout reported");
  check(MPVLib.creates==before&&MPVLib.listener!=null,"Timeout preserves stopping ownership");
  waiter.prepareAsync();Handler.drain();check(timeout.errors==2&&MPVLib.creates==before,"No forced create after timeout");
  MPVLib.completeShutdown();Handler.drain();check(MPVLib.creates==before,"Timed-out request stays cancelled");
  waiter.prepareAsync();Handler.drain();check(MPVLib.creates==before+1,"Explicit retry after late shutdown");close(waiter);
  Events preinit=new Events();MpvPlayer broken=player(preinit,true);MPVLib.failOption="config";broken.prepareAsync();Handler.drain();
  check(preinit.errors==1&&!MPVLib.created&&MPVLib.listener==null,"Pre-init synchronous destroy");
  Events invalid=new Events();MpvPlayer bad=player(invalid,true);Map<String,String> injection=new LinkedHashMap<>();
  injection.put("X-Test","a\r\nInjected: yes");bad.setDataSource("https://example.invalid",injection);before=MPVLib.creates;
  bad.prepareAsync();Handler.drain();check(invalid.errors==1&&MPVLib.creates==before,"Reject CRLF headers");
  bad.setDataSource(new AssetFileDescriptor());bad.prepareAsync();Handler.drain();check(invalid.errors==2,"AFD error callback");
  Events waiting=new Events();MpvPlayer noSurface=player(waiting,false);noSurface.prepareAsync();Handler.drain();
  check(MPVLib.creates==before,"Wait for valid surface");Surface invalidSurface=new Surface();invalidSurface.release();
  noSurface.setSurface(invalidSurface);Handler.drain();check(MPVLib.creates==before,"Ignore invalid surface");
  noSurface.setSurface(new Surface());Handler.drain();check(MPVLib.creates==before+1,"Create when surface arrives");close(noSurface);
  Events replaceError=new Events();MpvPlayer replacing=player(replaceError,true);replacing.prepareAsync();Handler.drain();loaded();
  replacing.setDataSource("",null);replacing.prepareAsync();Handler.drain();
  check(replaceError.errors==1&&MPVLib.shutdown,"Invalid replacement also stops previous session");
  MPVLib.completeShutdown();Handler.drain();
  Events rejected=new Events(),waitingReject=new Events();MpvPlayer old=player(rejected,true);old.prepareAsync();Handler.drain();
  MPVLib.destroyResult=-4;old.release();MpvPlayer afterReject=player(waitingReject,true);afterReject.prepareAsync();Handler.drain();
  before=MPVLib.creates;check(waitingReject.errors==1&&MPVLib.listener!=null,"Destroy rejection retains ownership/listener");
  Handler.advance(8000);check(MPVLib.creates==before,"Destroy rejection never forces create");
  MPVLib.completeShutdown();Handler.drain();check(MPVLib.creates==before,"Rejected request stays cancelled after late event");
  afterReject.prepareAsync();Handler.drain();close(afterReject);
  Events mediaError=new Events();MpvPlayer missing=player(mediaError,true);missing.prepareAsync();Handler.drain();
  MPVLib.emitEnd(4,-13);Handler.drain();check(mediaError.errors==1&&mediaError.completion==0&&MPVLib.shutdown,"Load error is not EOF");
  MPVLib.completeShutdown();Handler.drain();
  for(int cycle=0;cycle<10;cycle++){
   Events events=new Events();MpvPlayer p=player(events,true);p.prepareAsync();Handler.drain();loaded();
   check(events.prepared==1,"Cycle prepare");p.release();Handler.drain();before=MPVLib.creates;
   Events nextEvents=new Events();MpvPlayer next=player(nextEvents,true);next.prepareAsync();Handler.drain();
   check(MPVLib.creates==before,"Cycle waits for barrier");MPVLib.completeShutdown();Handler.drain();
   check(MPVLib.creates==before+1,"Cycle handoff");close(next);
  }
  check(MPVLib.creates==MPVLib.destroys&&MPVLib.creates==MPVLib.barriers,"Every native create has a completed destroy");
  java.io.File confDir=new java.io.File(new Context().getFilesDir(),"mpv");confDir.mkdirs();
  java.io.File conf=new java.io.File(confDir,"mpv.conf");
  try{java.nio.file.Files.write(conf.toPath(),"# comment\nvolume-max=130\nprofile=high-quality\ndeband=yes\npause=no\nbroken line\n=novalue\n".getBytes(java.nio.charset.StandardCharsets.UTF_8));}catch(Exception e){throw new AssertionError(e);}
  Events cfgEvents=new Events();MpvPlayer cfgPlayer=player(cfgEvents,true);cfgPlayer.prepareAsync();Handler.drain();loaded();
  check("130".equals(MPVLib.options.get("volume-max")),"mpv.conf volume-max applied");
  check("high-quality".equals(MPVLib.options.get("profile")),"mpv.conf profile applied");
  check("yes".equals(MPVLib.options.get("deband")),"mpv.conf deband applied");
  check("yes".equals(MPVLib.options.get("pause")),"adapter option overrides mpv.conf");
  check(cfgEvents.errors==0&&MPVLib.created,"mpv.conf session stays healthy");
  close(cfgPlayer);conf.delete();
  System.out.println("ADAPTER_CHECK_PASS checks="+checks+" creates="+MPVLib.creates+" destroys="+MPVLib.destroys+" barriers="+MPVLib.barriers);
 }
}'''
}
HOST['com/koreplay/player/mpv/TracksCheck.java'] = r'''package com.koreplay.player.mpv;
import android.os.Handler; import android.os.Looper; import is.xyz.mpv.MPVLib;
import com.github.tvbox.osc.player.TrackInfo; import com.github.tvbox.osc.player.TrackInfoBean;
import java.lang.reflect.Method; import java.util.List;
public class TracksCheck {
 static int checks; static Method get,select,listen;
 static void check(boolean value,String message){checks++;if(!value)throw new AssertionError(message);}
 static Object invoke(Method method,MpvPlayer p,Object...args){try{return method.invoke(p,args);}catch(Exception e){throw new AssertionError(e);}}
 static TrackInfo tracks(MpvPlayer p){return (TrackInfo)invoke(get,p);}
 static void select(MpvPlayer p,int kind,int id){invoke(select,p,kind,id);}
 static void listen(MpvPlayer p,Runnable listener){invoke(listen,p,listener);}
 static TrackInfoBean selected(List<TrackInfoBean> entries){for(TrackInfoBean entry:entries)if(entry.selected)return entry;return null;}
 static void leaf(int index,String type,Integer id,String title,String lang,Boolean selected){
  String root="track-list/"+index+"/";
  if(type!=null)MPVLib.properties.put(root+"type",type);
  if(id!=null)MPVLib.properties.put(root+"id",id);
  if(title!=null)MPVLib.properties.put(root+"title",title);
  if(lang!=null)MPVLib.properties.put(root+"lang",lang);
  if(selected!=null)MPVLib.properties.put(root+"selected",selected);
 }
 static void clearTracks(){MPVLib.properties.keySet().removeIf(k->k.startsWith("track-list/")||k.equals("aid")||k.equals("vid"));}
 static void fixture(){
  clearTracks();MPVLib.properties.put("track-list/count",9);
  leaf(0,"audio",7,"English","eng",true);leaf(1,"audio",31,null,null,false);
  leaf(2,"video",19,"Main",null,true);leaf(3,"video",60,"Cover",null,false);
  MPVLib.properties.put("track-list/3/albumart",true);leaf(4,"video",61,"Still",null,false);
  MPVLib.properties.put("track-list/4/image",true);leaf(5,"sub",9,"Subtitles",null,false);
  leaf(6,"audio",null,"No ID",null,false);leaf(7,null,999,"No type",null,false);
  leaf(8,"audio",7,"Duplicate",null,false);MPVLib.properties.put("aid",7);MPVLib.properties.put("vid",19);
 }
 static class Events extends AdapterCheck.Events {
  MpvPlayer owner; boolean verifyPrepared;
  @Override public void onPrepared(){if(verifyPrepared)check(tracks(owner).getAudio().size()==2,"Tracks published before onPrepared");super.onPrepared();}
 }
 public static void main(String[] args)throws Exception {
  try {get=MpvPlayer.class.getMethod("getTrackInfo");select=MpvPlayer.class.getMethod("selectTrack",int.class,int.class);
   listen=MpvPlayer.class.getMethod("setOnTracksChangedListener",Runnable.class);}
  catch(NoSuchMethodException missing){throw new AssertionError("TRACKS_RED: required adapter ABI is absent",missing);}
  check(get.getReturnType()==TrackInfo.class&&select.getReturnType()==void.class&&listen.getReturnType()==void.class,"Exact public ABI");
  Events e=new Events();MpvPlayer p=AdapterCheck.player(e,true);e.owner=p;e.verifyPrepared=true;
  int queries=MPVLib.queries;TrackInfo empty=tracks(p);
  check(empty!=null&&empty.audio.isEmpty()&&empty.video.isEmpty()&&empty.subtitle.isEmpty(),"Before load snapshot is empty");
  check(MPVLib.queries==queries,"Empty getter is native-free");
  final int[] notifications={0};Runnable callback=()->{check(Looper.myLooper()==Looper.getMainLooper(),"Track callback on MAIN");notifications[0]++;};
  listen(p,callback);p.prepareAsync();Handler.drain();fixture();AdapterCheck.loaded();
  TrackInfo info=tracks(p);check(info.audio.size()==2&&info.video.size()==1&&info.subtitle.size()==1,"Include subtitles; filter image/albumart/invalid/duplicates");
  check(info.audio.get(0).index==7&&info.audio.get(1).index==31&&info.video.get(0).index==19,"Noncontiguous native IDs, not indices");
  check(info.audio.get(1).trackId==31&&info.audio.get(1).renderId==1&&info.video.get(0).renderId==2,"Bean stable ID/type mapping");
  check(selected(info.audio).index==7&&selected(info.video).index==19,"Native selected state");
  check(info.audio.get(1).name!=null&&!info.audio.get(1).name.isEmpty()&&info.audio.get(1).language!=null,"Null metadata labels");
  check(notifications[0]>0,"Track snapshot notifies MAIN");
  queries=MPVLib.queries;for(int n=0;n<100;n++)tracks(p);check(MPVLib.queries==queries,"Track getter never enters native");
  info.audio.get(0).selected=false;info.audio.get(0).index=100;info.audio.clear();
  check(tracks(p).audio.size()==2&&selected(tracks(p).audio).index==7,"Host mutation cannot corrupt snapshot");
  int count=MPVLib.commands.size();select(p,1,31);Handler.drain();
  check(MPVLib.commands.size()==count+1&&MPVLib.commands.get(count).equals(java.util.Arrays.asList("set","aid","31")),"Select uses real ID");
  check(selected(tracks(p).audio).index==7,"Acceptance is not selected confirmation");
  MPVLib.emitReply(MPVLib.lastTrackCommand,0);Handler.drain();check(selected(tracks(p).audio).index==7,"Success reply without property change is not confirmation");
  int before=notifications[0];MPVLib.properties.put("aid",31);MPVLib.emitProperty("aid",31L);Handler.drain();
  check(selected(tracks(p).audio).index==31&&notifications[0]>before,"Confirmed aid refreshes selected");
  p.pause();Handler.drain();before=notifications[0];MPVLib.properties.put("aid",7);MPVLib.emitProperty("aid",7L);Handler.drain();
  check(!p.isPlaying()&&selected(tracks(p).audio).index==7&&notifications[0]>before,"Paused open panel refreshes");
  before=notifications[0];MPVLib.emitProperty("aid",7L);Handler.drain();check(notifications[0]==before,"Unchanged snapshot does not loop notifications");
  count=MPVLib.commands.size();select(p,1,999);select(p,2,7);select(p,4,9);select(p,-1,7);Handler.drain();
  check(MPVLib.commands.size()==count,"Reject absent/type-mismatch/unknown kinds");
  MPVLib.trackReject=-4;select(p,1,31);Handler.drain();MPVLib.trackReject=0;
  long rejectedId=MPVLib.lastTrackCommand;check(rejectedId<0,"Selection replies use separate negative ID domain");
  MPVLib.emitReply(rejectedId,-4);Handler.drain();
  check(e.errors==0&&MPVLib.created&&!MPVLib.shutdown&&selected(tracks(p).audio).index==7,"Immediate selection error preserves session");
  MPVLib.trackReplyError=-9;select(p,1,31);Handler.drain();
  MPVLib.emitReply(MPVLib.lastTrackCommand,-9);Handler.drain();
  check(e.errors==0&&!MPVLib.shutdown&&selected(tracks(p).audio).index==7,"Async/duplicate selection error preserves session");
  MPVLib.trackThrows=true;select(p,1,31);Handler.drain();check(e.errors==0&&!MPVLib.shutdown,"Track command exception preserves session");
  MPVLib.properties.put("track-list/3/albumart",false);MPVLib.emitProperty("track-list",null);Handler.drain();
  check(tracks(p).video.size()==2,"Multiple video tracks");count=MPVLib.commands.size();select(p,2,60);Handler.drain();
  check(MPVLib.commands.get(count).equals(java.util.Arrays.asList("set","vid","60")),"Video selection targets vid/native ID");
  check(selected(tracks(p).video).index==19,"Video waits for confirmation");
  MPVLib.properties.put("vid",60);MPVLib.emitProperty("vid",60L);Handler.drain();
  check(selected(tracks(p).video).index==60&&!p.isPlaying(),"Video readback confirms while paused");
  count=MPVLib.commands.size();clearTracks();MPVLib.properties.put("track-list/count",1);leaf(0,"audio",7,"Only",null,true);
  MPVLib.properties.put("aid",7);select(p,1,31);Handler.drain();check(MPVLib.commands.size()==count,"Recheck leaf membership at click execution");
  MPVLib.queryThrows="track-list/count";MPVLib.emitProperty("track-list/count",1L);Handler.drain();MPVLib.queryThrows=null;
  check(e.errors==0&&!MPVLib.shutdown,"Track query failure preserves session");
  clearTracks();MPVLib.emitProperty("track-list/count",null);Handler.drain();
  check(tracks(p).audio.isEmpty()&&tracks(p).video.isEmpty(),"Null count yields empty snapshot");
  MPVLib.properties.put("track-list/count",-5);MPVLib.emitProperty("track-list/count",-5L);Handler.drain();
  check(tracks(p).audio.isEmpty(),"Negative count yields empty snapshot");
  MPVLib.maxTrackIndex=-1;MPVLib.properties.put("track-list/count",1000000);MPVLib.emitProperty("track-list/count",1000000L);Handler.drain();
  check(MPVLib.maxTrackIndex<128,"Track leaf iteration is bounded");
  clearTracks();MPVLib.properties.put("track-list/count",1);leaf(0,"audio",45,null,null,null);MPVLib.emitProperty("track-list/count",1L);Handler.drain();
  info=tracks(p);check(info.audio.size()==1&&info.video.isEmpty()&&info.subtitle.isEmpty(),"Pure audio supported");
  check(!info.audio.get(0).selected,"No guessed selection for missing native confirmation");
  MPVLib.properties.put("track-list/0/title",new String(new char[4096]).replace('\0','x'));MPVLib.emitProperty("track-list",null);Handler.drain();
  check(tracks(p).audio.get(0).name.length()<=256,"Display text bounded");
  // Queue a track change on WORK, then revoke the UI registration before MAIN runs it.
  fixture();before=notifications[0];MPVLib.emitProperty("track-list/count",9L);
  check(Handler.runNext(Looper.getMainLooper()),"Dispatch track change");
  while(Handler.runNext(Looper.WORKER)){}p.reset();Handler.drain();
  check(notifications[0]==before&&tracks(p).audio.isEmpty(),"Reset drops queued old callback and snapshot");
  MPVLib.Listener old=MPVLib.listener;p.setDataSource("/next.mp4",null);p.prepareAsync();Handler.drain();MPVLib.completeShutdown();Handler.drain();
  fixture();old.onProperty("track-list/count",9L);Handler.drain();check(tracks(p).audio.isEmpty(),"Old native session cannot publish into next");
  AdapterCheck.loaded();check(notifications[0]==before,"Reset clears tracks listener");
  listen(p,callback);MPVLib.properties.put("aid",31);MPVLib.emitProperty("aid",31L);Handler.drain();check(notifications[0]>before,"Rebind callback after reset");
  before=notifications[0];MPVLib.properties.put("aid",7);MPVLib.emitProperty("aid",7L);
  check(Handler.runNext(Looper.getMainLooper()),"Dispatch before unbind");while(Handler.runNext(Looper.WORKER)){}
  listen(p,null);Handler.drain();check(notifications[0]==before,"Explicit null drops queued notification");
  listen(p,callback);count=MPVLib.commands.size();select(p,1,31);p.reset();Handler.drain();
  check(MPVLib.commands.size()==count,"Reset cancels queued click");
  MPVLib.completeShutdown();Handler.drain();p.setDataSource("/final.mp4",null);p.prepareAsync();Handler.drain();fixture();AdapterCheck.loaded();
  before=notifications[0];listen(p,callback);MPVLib.properties.put("aid",31);MPVLib.emitProperty("aid",31L);
  check(Handler.runNext(Looper.getMainLooper()),"Dispatch before release");while(Handler.runNext(Looper.WORKER)){}
  p.release();Handler.drain();check(notifications[0]==before&&tracks(p).audio.isEmpty(),"Release clears snapshot and queued listener");
  MPVLib.completeShutdown();Handler.drain();
  check(MPVLib.creates==MPVLib.destroys&&MPVLib.creates==MPVLib.barriers,"Track tests retain event1 ownership barrier");
  System.out.println("TRACKS_CHECK_PASS checks="+checks+" creates="+MPVLib.creates+" destroys="+MPVLib.destroys+" barriers="+MPVLib.barriers);
 }
}'''
host_dir = HERE / 'host-test'
for name, content in HOST.items(): write(host_dir / name, content)
for source in TRACK_STUBS:
    write(host_dir / 'com/github/tvbox/osc/player' / source.name, source.read_text())
for name, content in [('AbstractPlayer',ABSTRACT),('PlayerFactory',FACTORY)]:
    write(host_dir / f'xyz/doikki/videoplayer/player/{name}.java',content)
write(host_dir/'com/koreplay/player/mpv/DecoderCheck.java',(ROOT/'tests/DecoderCheck.java').read_text())
host_classes = HERE / 'host-classes'
host_classes.mkdir(exist_ok=True)
run(['javac','--release','8','-Xlint:all','-d',host_classes,*sorted(host_dir.rglob('*.java')),
     *[p for p in SOURCES if p.name != 'MPVLib.java']])
result = run(['java','-ea','-cp',host_classes,'com.koreplay.player.mpv.AdapterCheck'])
assert 'ADAPTER_CHECK_PASS' in result
tracks_result = run(['java','-ea','-cp',host_classes,'com.koreplay.player.mpv.TracksCheck'])
assert 'TRACKS_CHECK_PASS' in tracks_result
decoder_result = run(['java','-ea','-cp',host_classes,'com.koreplay.player.mpv.DecoderCheck'])
assert 'DECODER_CHECK_PASS' in decoder_result
report = {
    'androidJavac':'--release 8 -Xlint:all', 'androidJar':str(ANDROID),
    'stubJar':str(stub_jar), 'pluginJar':str(plugin_jar),'dex':str(dex_dir/'classes.dex'),
    'nativeDeclarations':18, 'factoryBridgeVerified':True,'noHostStubsInPluginJar':True,
    'constantValues':{'rendering':3,'bufferingStart':701,'bufferingEnd':702,'rotation':10001},
    'hostSelfCheck':result.strip(), 'tracksSelfCheck':tracks_result.strip(),
    'decoderSelfCheck':decoder_result.strip(), 'candidate':'subtitles', 'runtimeLimit':'Deterministic JNI double, not Android/native playback',
    'sources':{p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in SOURCES}
}
write(HERE/'adapter-check.json',json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(report,ensure_ascii=False,indent=2))
