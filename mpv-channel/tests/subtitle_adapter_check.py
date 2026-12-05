#!/usr/bin/env python3
"""Deterministic subtitle API/lifecycle/import checks; also runs existing adapter regressions."""
from pathlib import Path
import runpy
import tempfile

ROOT = Path(__file__).resolve().parents[1]
JAVA = r'''package com.koreplay.player.mpv;
import android.content.Context;
import android.os.Handler;
import android.os.Looper;
import android.view.Surface;
import is.xyz.mpv.MPVLib;
import com.github.tvbox.osc.player.TrackInfo;
import com.github.tvbox.osc.player.TrackInfoBean;
import java.io.File;
import java.nio.file.Files;
import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.Arrays;

public final class SubtitleCheck {
 static int checks;
 static final byte[] SRT="1\n00:00:00,000 --> 00:00:02,000\nSubtitle sample\n".getBytes(StandardCharsets.UTF_8);
 static void check(boolean yes,String message){checks++;if(!yes)throw new AssertionError(message);}
 static void close(MpvPlayer p){AdapterCheck.close(p);}
 static long commands(String name){return MPVLib.commands.stream().filter(c->c.get(0).equals(name)).count();}
 static List<String> last(String name){for(int i=MPVLib.commands.size()-1;i>=0;i--)if(MPVLib.commands.get(i).get(0).equals(name))return MPVLib.commands.get(i);throw new AssertionError(name);}
 static String value(String name){Object v=MPVLib.properties.get(name);return v==null?"":v.toString();}
 static void near(String name,double expected){check(Math.abs(Double.parseDouble(value(name))-expected)<.001,name+" = "+value(name));}
 static void leaf(int n,int id,String title,boolean external,String path){
  TracksCheck.leaf(n,"sub",id,title,"eng",true);
  MPVLib.properties.put("track-list/"+n+"/external",external);
  if(path!=null)MPVLib.properties.put("track-list/"+n+"/external-filename",path);
 }
 static void fixture(){
  TracksCheck.clearTracks();MPVLib.properties.put("track-list/count",4);
  TracksCheck.leaf(0,"video",19,"Movie","und",true);
  leaf(1,7,"English",false,null);leaf(2,31,"Chinese",false,null);
  leaf(3,65,"Existing",true,"https://example.invalid/existing.srt");
  MPVLib.properties.put("sid",7);MPVLib.properties.put("secondary-sid",-1);
 }
 static class Run {
  Context context=new Context(); AdapterCheck.Events events=new AdapterCheck.Events();
  MpvPlayer p=new MpvPlayer(context);
  Run(){p.initPlayer();p.setPlayerEventListener(events);p.setDataSource("/video.mkv",null);p.setSurface(new Surface());}
  void prepare(){p.prepareAsync();Handler.drain();fixture();}
  void load(){AdapterCheck.loaded();}
  void healthy(){check(events.errors==0&&MPVLib.created&&!MPVLib.shutdown,"Subtitle failure must preserve native/video");}
 }
 static File imported(){return new File(last("sub-add").get(1));}
 public static void main(String[] args)throws Exception {
  check(MpvPlayer.class.getMethod("setSubtitleStyle",float.class,int.class,float.class,float.class).getReturnType()==void.class,"Style ABI");
  check(MpvPlayer.class.getMethod("setSubtitlePath",String.class).getReturnType()==void.class,"Path ABI");
  check(MpvPlayer.class.getMethod("getSubtitleError").getReturnType()==String.class,"Error ABI");
  check(MpvPlayer.class.getMethod("selectSecondarySubtitle",int.class).getReturnType()==void.class,"Secondary ABI");
  Run r=new Run();MpvPlayer p=r.p;
  p.setSubtitleDelay(1250);p.setSubtitleEnabled(false);r.prepare();
  check(p.getSubtitleId()==-1&&p.getSecondarySubtitleId()==-1,"Before-load IDs");
  r.load();near("sub-delay",1.25);check(value("sub-visibility").equals("false"),"Pre-load visibility applied");
  check(value("sub-ass-override").equals("no"),"Default preserves authored ASS");
  TrackInfo tracks=p.getTrackInfo();check(tracks.subtitle.size()==3,"Internal and external subtitle tracks");
  TrackInfoBean first=tracks.subtitle.get(0);
  check(first.index==7&&first.trackId==7&&first.renderId==3&&first.selected,"Native subtitle ID and kind");
  check(first.name.contains("Internal")&&tracks.subtitle.get(2).name.contains("External"),"Track provenance labels");
  check(!tracks.subtitle.get(1).selected,"Selected flag must use sid, not secondary or native leaf selected");
  tracks.subtitle.clear();check(p.getTrackInfo().subtitle.size()==3,"Immutable snapshot copy");
  int queries=MPVLib.queries;
  for(int n=0;n<20;n++){p.getTrackInfo();p.getSubtitleId();p.getSecondarySubtitleId();p.getSubtitleError();}
  check(queries==MPVLib.queries,"UI reads never enter JNI");
  p.setSubtitleEnabled(true);Handler.drain();
  MPVLib.subtitleConfirm=false;p.selectTrack(3,31);Handler.drain();long choice=MPVLib.lastSubtitleCommand;
  check(p.getSubtitleId()==7,"Acceptance and successful reply are not selection readback");
  MPVLib.subtitleConfirm=true;MPVLib.confirmSubtitle(choice,false);Handler.drain();check(p.getSubtitleId()==31,"sid readback confirms selection");
  p.selectTrack(3,-1);Handler.drain();check(p.getSubtitleId()==-1&&value("sid").equals("-1"),"Primary off uses no");
  p.selectSecondarySubtitle(31);Handler.drain();check(p.getSecondarySubtitleId()==31,"Secondary selection");
  p.selectTrack(3,31);Handler.drain();check(p.getSubtitleId()==31&&p.getSecondarySubtitleId()==-1,"Primary moves duplicate from secondary");
  p.selectSecondarySubtitle(31);Handler.drain();check(p.getSubtitleId()==-1&&p.getSecondarySubtitleId()==31,"Secondary moves duplicate from primary");
  p.selectTrack(3,7);Handler.drain();p.setSubtitleEnabled(false);Handler.drain();
  check(p.getSubtitleId()==7&&p.getSecondarySubtitleId()==31&&value("sub-visibility").equals("false")&&value("secondary-sub-visibility").equals("false"),"Disable hides both planes");
  p.setSubtitleEnabled(true);Handler.drain();check(p.getSecondarySubtitleId()==31,"Enable restores secondary choice");
  p.selectSecondarySubtitle(-1);Handler.drain();check(p.getSecondarySubtitleId()==-1,"Secondary off");
  int count=MPVLib.commands.size();p.selectTrack(3,999);p.selectTrack(3,0);p.selectSecondarySubtitle(19);Handler.drain();
  check(MPVLib.commands.size()==count,"Reject unknown subtitle IDs and wrong track kinds");
  p.setSubtitleDelay(-500);Handler.drain();near("sub-delay",-.5);
  p.setSubtitleStyle(24,0x80ff0011,3,20);Handler.drain();near("sub-font-size",48);near("sub-border-size",3);near("sub-pos",80);
  check(value("sub-color").equals("#80FF0011")&&value("sub-ass-override").equals("force"),"Explicit style ARGB and ASS override");
  MPVLib.properties.put("osd-height",1440);MPVLib.emitProperty("osd-height",1440);Handler.drain();near("sub-font-size",24);near("sub-border-size",1.5);
  p.setSubtitleFont("Noto Sans CJK SC");Handler.drain();check(value("sub-font").equals("Noto Sans CJK SC"),"Family passed to libass");
  p.clearSubtitleStyle();Handler.drain();near("sub-font-size",55);near("sub-border-size",3);near("sub-pos",100);
  check(value("sub-ass-override").equals("no")&&value("sub-font").equals("sans-serif"),"Clear restores original style and font");
  p.setSubtitleStyle(Float.NaN,0,3,10);p.setSubtitleDelay(Long.MAX_VALUE);p.setSubtitleFont("/sdcard/font.ttf");Handler.drain();
  check(!p.getSubtitleError().isEmpty(),"Invalid settings expose nonfatal error");r.healthy();
  MPVLib.subtitleReject=-4;p.selectTrack(3,31);Handler.drain();MPVLib.subtitleReject=0;r.healthy();
  MPVLib.subtitleReplyError=-9;p.selectSecondarySubtitle(31);Handler.drain();r.healthy();
  MPVLib.subtitleThrow=true;p.setSubtitleDelay(400);Handler.drain();r.healthy();
  MPVLib.emitReply(MPVLib.lastSubtitleCommand,-7);Handler.drain();r.healthy();
  MPVLib.rejectSubtitleOption="sub-border-size";p.setSubtitleStyle(25,0xffffffff,4,15);Handler.drain();near("sub-outline-size",2);
  MPVLib.rejectSubtitleOption="sub-color";p.setSubtitleStyle(25,0xffffff00,4,15);Handler.drain();r.healthy();
  check(p.getSubtitleError().contains("sub-color"),"Unsupported styling reported without stopping video");MPVLib.rejectSubtitleOption=null;
  p.clearSubtitleStyle();Handler.drain();

  long adds=commands("sub-add");p.setSubtitlePath("https://example.invalid/a.srt");Handler.drain();
  int externalId=p.getSubtitleId();check(externalId>=100&&commands("sub-add")==adds+1,"HTTP external add/readback/select");
  for(int n=0;n<8;n++)p.setSubtitlePath("https://example.invalid/a.srt");Handler.drain();check(commands("sub-add")==adds+1,"Repeated bind never re-adds");
  p.setSubtitlePath("");Handler.drain();check(p.getTrackInfo().subtitle.size()==3,"Clearing path removes only owned external");
  adds=commands("sub-add");long removes=commands("sub-remove");
  p.setSubtitlePath("https://example.invalid/existing.srt");Handler.drain();check(p.getSubtitleId()==65&&commands("sub-add")==adds,"Reuses already present external filename");
  p.setSubtitlePath(null);Handler.drain();check(commands("sub-remove")==removes,"Reused foreign external never removed");
  String uri="content://subtitles/document/test.ass";r.context.resolver.contents.put(uri,SRT);
  p.setSubtitlePath(uri);Handler.drain();File temp=imported();
  check(temp.isFile()&&Arrays.equals(Files.readAllBytes(temp.toPath()),SRT),"Content URI copied exactly into app cache");
  check(temp.getParentFile().equals(r.context.getCacheDir())&&temp.getName().endsWith(".ass"),"App-cache ownership and extension");
  check(r.context.resolver.opens==1&&r.context.resolver.closes==1,"Provider stream closed");
  p.setSubtitlePath(uri);Handler.drain();check(r.context.resolver.opens==1,"Content bind dedup before provider re-open");
  p.setSubtitlePath("");Handler.drain();check(!temp.exists(),"Temp removed after native removal reply");
  File local=new File(System.getProperty("java.io.tmpdir"),"local subtitle.srt");Files.write(local.toPath(),SRT);
  p.setSubtitlePath(local.getPath());Handler.drain();check(imported().equals(local.getCanonicalFile()),"Direct file path with spaces");
  p.setSubtitlePath("");Handler.drain();check(local.isFile(),"Caller-owned file never deleted");
  p.setSubtitlePath(local.toURI().toString());Handler.drain();check(imported().equals(local.getCanonicalFile()),"file URI decoded");
  p.setSubtitlePath("");Handler.drain();
  for(String bad:new String[]{"ftp://example.invalid/a.srt","https://", "content://missing/file.srt", "/missing/file.srt", "bad\u0000path"}){
   adds=commands("sub-add");p.setSubtitlePath(bad);Handler.drain();check(commands("sub-add")==adds&&!p.getSubtitleError().isEmpty(),"Bad external rejected before native");r.healthy();
  }
  r.context.resolver.contents.put("content://subtitles/large.srt",new byte[16*1024*1024+1]);
  p.setSubtitlePath("content://subtitles/large.srt");Handler.drain();check(p.getSubtitleError().contains("16 MiB"),"Content copy bounded");
  r.context.resolver.contents.clear();check(r.context.getCacheDir().list().length==0,"Failed content import cleans partial file");

  // Re-selecting a cached ID must still recover from an intervening native selection change.
  p.selectTrack(3,7);Handler.drain();MPVLib.properties.put("sid",31);MPVLib.emitProperty("sid",31);Handler.drain();
  p.selectTrack(3,7);Handler.drain();check(p.getSubtitleId()==7,"Selection dedup never hides changed native sid");
  MPVLib.subtitleReject=-8;p.selectSecondarySubtitle(7);Handler.drain();MPVLib.subtitleReject=0;
  check(p.getSubtitleId()==7&&p.getSecondarySubtitleId()==-1,"Failed opposite-slot clear never duplicates track");r.healthy();
  p.selectSecondarySubtitle(31);Handler.drain();
  MPVLib.rejectSubtitleOption="secondary-sub-visibility";p.setSubtitleEnabled(false);Handler.drain();MPVLib.rejectSubtitleOption=null;
  check(p.getSecondarySubtitleId()==-1,"Old-runtime visibility fallback hides secondary");
  p.setSubtitleEnabled(true);Handler.drain();check(p.getSecondarySubtitleId()==31,"Visibility fallback preserves secondary intent");
  p.selectSecondarySubtitle(-1);Handler.drain();

  // Delay sub-add completion: later user choice must win, even if native auto-selects.
  MPVLib.subtitleConfirm=false;MPVLib.subtitleReply=false;
  p.setSubtitlePath("https://example.invalid/slow.srt");Handler.drain();long slow=MPVLib.lastAddCommand;
  p.setSubtitlePath("https://example.invalid/slow.srt");Handler.drain();
  MPVLib.subtitleConfirm=true;MPVLib.subtitleReply=true;p.selectTrack(3,-1);Handler.drain();
  MPVLib.confirmSubtitle(slow,true);Handler.drain();check(p.getSubtitleId()==-1,"Pending add cannot undo explicit off");
  p.setSubtitlePath("");Handler.drain();

  // A->B->A while add is pending: do not race duplicate IDs against removal.
  MPVLib.subtitleConfirm=false;MPVLib.subtitleReply=false;adds=commands("sub-add");
  p.setSubtitlePath("https://example.invalid/race-a.srt");Handler.drain();slow=MPVLib.lastAddCommand;
  p.setSubtitlePath("https://example.invalid/race-b.srt");Handler.drain();p.setSubtitlePath("https://example.invalid/race-a.srt");Handler.drain();
  check(commands("sub-add")==adds+1,"External additions serialized until old command settles");
  MPVLib.subtitleConfirm=true;MPVLib.subtitleReply=true;MPVLib.confirmSubtitle(slow,true);Handler.drain();
  check(commands("sub-add")==adds+2&&p.getTrackInfo().subtitle.size()==4,"Only newest path survives A-B-A");
  p.setSubtitlePath("");Handler.drain();

  // A success reply is not a track-list readback, including a retired load.
  MPVLib.subtitleConfirm=false;MPVLib.subtitleReply=true;
  p.setSubtitlePath("https://example.invalid/reply-first.srt");Handler.drain();slow=MPVLib.lastAddCommand;
  adds=commands("sub-add");p.setSubtitlePath("https://example.invalid/after-reply.srt");Handler.drain();
  check(commands("sub-add")==adds,"Retired add awaits track identity after early reply");
  MPVLib.subtitleConfirm=true;MPVLib.confirmSubtitle(slow,false);Handler.drain();
  check(commands("sub-add")==adds+1&&p.getTrackInfo().subtitle.size()==4,"Late readback removes retired track then loads current");
  p.setSubtitlePath("");Handler.drain();
  MPVLib.subtitleConfirm=false;MPVLib.subtitleReply=false;
  p.setSubtitlePath("https://example.invalid/timeout.srt");Handler.drain();slow=MPVLib.lastAddCommand;
  Handler.advance(15000);check(p.getSubtitleError().contains("timed out"),"Pending external command has bounded delivery timeout");r.healthy();
  MPVLib.subtitleConfirm=true;MPVLib.subtitleReply=true;MPVLib.confirmSubtitle(slow,true);Handler.drain();
  check(p.getTrackInfo().subtitle.size()==3,"Timed-out late add retired without selection");
  p.setSubtitlePath("");Handler.drain();

  // Native command rejection and import-time exceptions stay outside player error channel.
  MPVLib.queryThrows="track-list/count";p.setSubtitlePath("https://example.invalid/query-failure.srt");Handler.drain();
  MPVLib.queryThrows=null;check(!p.getSubtitleError().isEmpty(),"Import callback query errors isolated from WORK");r.healthy();
  p.setSubtitlePath("");Handler.drain();
  MPVLib.subtitleReplyError=-12;p.setSubtitlePath("https://example.invalid/broken.srt");Handler.drain();
  check(p.getSubtitleError().contains("failed"),"Async load error exposed");r.healthy();
  p.setSubtitlePath("");Handler.drain();
  r.context.resolver.contents.put(uri,SRT);p.setSubtitlePath(uri);Handler.drain();temp=imported();
  p.setSubtitleStyle(20,0xff00ff00,2,10);p.setSubtitleDelay(999);Handler.drain();
  MPVLib.Listener old=MPVLib.listener;adds=commands("sub-add");count=MPVLib.commands.size();
  p.selectTrack(3,31);p.setDataSource("/new.mkv",null);p.prepareAsync();Handler.drain();
  check(p.getSubtitleId()==-1&&p.getSecondarySubtitleId()==-1,"Media switch hides old snapshot immediately");
  check(temp.exists(),"Keep native-owned cache until shutdown barrier");
  MPVLib.completeShutdown();Handler.drain();check(!temp.exists(),"Shutdown barrier releases cached external");
  fixture();old.onProperty("sid",31);old.onCommandReply(-99,-4,0);Handler.drain();r.load();
  check(commands("sub-add")==adds,"Media switch clears external path");near("sub-delay",0);
  check(value("sub-ass-override").equals("force"),"Style preference survives media switch");r.healthy();
  r.context.resolver.contents.put(uri,SRT);r.context.resolver.beforeOpen=()->p.reset();
  adds=commands("sub-add");p.setSubtitlePath(uri);Handler.drain();
  check(commands("sub-add")==adds,"Reset drops pending import before any native add");
  if(MPVLib.shutdown){MPVLib.completeShutdown();Handler.drain();}
  check(r.context.getCacheDir().list().length==0,"Stale import cleans temp");
  r.context.resolver.beforeOpen=null;
  p.setDataSource("/last.mkv",null);p.prepareAsync();Handler.drain();fixture();r.load();
  p.setSubtitlePath(uri);Handler.drain();temp=imported();
  count=MPVLib.commands.size();p.selectSecondarySubtitle(31);p.release();Handler.drain();
  check(MPVLib.commands.size()==count&&p.getSubtitleId()==-1,"Release cancels queued subtitle selection");
  MPVLib.completeShutdown();Handler.drain();check(!temp.exists(),"Release clears final temp");

  Run brokenStyle=new Run();brokenStyle.p.setSubtitleStyle(20,0xffffffff,2,5);brokenStyle.prepare();
  MPVLib.queryThrows="osd-height";brokenStyle.load();MPVLib.queryThrows=null;brokenStyle.healthy();
  check(!brokenStyle.p.getSubtitleError().isEmpty(),"Optional style query failure nonfatal");close(brokenStyle.p);
  Run before=new Run();before.p.setSubtitlePath("https://example.invalid/preload.srt");before.prepare();adds=commands("sub-add");
  before.load();check(commands("sub-add")==adds+1&&before.p.getSubtitleId()>=100,"Path bound before file-loaded applied once");close(before.p);
  check(MPVLib.creates==MPVLib.destroys&&MPVLib.creates==MPVLib.barriers,"Subtitle tests preserve native ownership barrier");
  System.out.println("SUBTITLE_CHECK_PASS checks="+checks+" creates="+MPVLib.creates+" barriers="+MPVLib.barriers);
 }
}'''


def main():
    env = runpy.run_path(str(ROOT / 'tests/adapter_check.py'))
    here, classes = env['HERE'], env['host_classes']
    source = here / 'subtitle-test/com/koreplay/player/mpv/SubtitleCheck.java'
    env['write'](source, JAVA)
    env['run'](['javac', '--release', '8', '-Xlint:all', '-cp', classes, '-d', classes, source])
    with tempfile.TemporaryDirectory(prefix='subtitle-cache-', dir=here) as cache:
        result = env['run'](['java', '-ea', f'-Djava.io.tmpdir={cache}', '-cp', classes,
                             'com.koreplay.player.mpv.SubtitleCheck'])
    assert 'SUBTITLE_CHECK_PASS' in result
    (here / 'subtitle-check-output.txt').write_text(result)


if __name__ == '__main__':
    main()
