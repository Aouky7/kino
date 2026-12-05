#!/usr/bin/env python3
"""Compile the adapter and exercise worker-owned audio controls against deterministic JNI doubles."""
from pathlib import Path
import runpy

ROOT = Path(__file__).resolve().parents[1]
JAVA = r'''package com.koreplay.player.mpv;
import android.content.Context;
import android.os.Handler;
import android.os.Looper;
import android.view.Surface;
import is.xyz.mpv.MPVLib;
import java.util.Arrays;
import java.util.Map;

public final class AudioCheck {
 static int checks;
 static void check(boolean yes,String message){checks++;if(!yes)throw new AssertionError(message+" [check="+checks+"]");}
 static class Run {
  final MpvPlayer p=new MpvPlayer(new Context());final AdapterCheck.Events events=new AdapterCheck.Events();
  Run(){p.initPlayer();p.setPlayerEventListener(events);p.setDataSource("/title-must-not-be-a-codec.mkv",null);p.setSurface(new Surface());}
  void prepare(){p.prepareAsync();Handler.drain();}
  void load(){AdapterCheck.loaded();}
  void healthy(){check(events.errors==0&&MPVLib.created&&!MPVLib.shutdown,"Audio failures preserve video/session");}
 }
 static void close(Run r){AdapterCheck.close(r.p);}
 static long delayCommands(){return MPVLib.audioOptionWrites;}
 static void metadata(){
  MPVLib.properties.put("audio-codec-name","aac");MPVLib.properties.put("audio-codec","AAC (Advanced Audio Coding)");
  MPVLib.properties.put("audio-params/samplerate",48000);MPVLib.properties.put("audio-params/channels","5.1");
  MPVLib.properties.put("audio-params/channel-count",6);MPVLib.properties.put("audio-params/format","floatp");
  MPVLib.properties.put("audio-out-params/samplerate",44100);MPVLib.properties.put("audio-out-params/channels","stereo");
  MPVLib.properties.put("audio-out-params/channel-count",2);MPVLib.properties.put("audio-out-params/format","s16");
  MPVLib.properties.put("current-ao","audiotrack");
 }
 static void refresh(){MPVLib.emitEvent(18);Handler.drain();}
 public static void main(String[] args)throws Exception {
  check(MpvPlayer.class.getMethod("setAudioDelay",long.class).getReturnType()==void.class,"Delay setter ABI");
  check(MpvPlayer.class.getMethod("getAudioDelay").getReturnType()==long.class,"Confirmed delay ABI");
  check(MpvPlayer.class.getMethod("getAudioInfo").getReturnType()==String.class,"Diagnostics ABI");
  check(MpvPlayer.class.getMethod("getAudioError").getReturnType()==String.class,"Audio error ABI");
  Run r=new Run();MpvPlayer p=r.p;
  check(p.getAudioDelay()==0&&p.getAudioInfo().contains("音频延迟：未知"),"Unknown delay is explicit despite zero getter fallback");
  p.setAudioDelay(250);Handler.drain();check(p.getAudioDelay()==0&&p.getAudioInfo().contains("请求：250 ms，待确认"),"Pre-load intent is not confirmation");
  r.prepare();metadata();r.load();check(p.getAudioDelay()==250&&p.getAudioError().isEmpty(),"Pre-load delay applied and read back");
  check("0.25".equals(MPVLib.options.get("audio-delay")),"Milliseconds to seconds with unchanged sign");
  String info=p.getAudioInfo();
  int queries=MPVLib.queries;
  for(int i=0;i<100;i++){p.getAudioDelay();p.getAudioInfo();p.getAudioError();}
  check(MPVLib.queries==queries,"Audio UI getters are JNI-free");
  p.setAudioDelay(-350);Handler.drain();check(p.getAudioDelay()==-350&&"-0.35".equals(MPVLib.options.get("audio-delay")),"Signed negative delay readback");
  p.setAudioDelay(10000);Handler.drain();check(p.getAudioDelay()==10000,"Positive range boundary");
  p.setAudioDelay(-10000);Handler.drain();check(p.getAudioDelay()==-10000,"Negative range boundary");
  long commands=delayCommands();p.setAudioDelay(10001);p.setAudioDelay(-10001);p.setAudioDelay(Long.MIN_VALUE);Handler.drain();
  check(delayCommands()==commands&&p.getAudioDelay()==-10000&&!p.getAudioError().isEmpty(),"Invalid delay rejected without overwriting confirmed value");r.healthy();
  p.setAudioDelay(0);Handler.drain();check(p.getAudioDelay()==0&&p.getAudioError().isEmpty(),"Zero reset clears operation error");
  p.setAudioDelay(251);Handler.drain();check(p.getAudioDelay()==251,"Adapter preserves ms precision; UI alone chooses50ms step");
  commands=delayCommands();p.setAudioDelay(251);Handler.drain();check(delayCommands()==commands,"Repeated confirmed delay is a no-op");

  MPVLib.audioConfirm=false;p.setAudioDelay(500);Handler.drain();
  check(p.getAudioDelay()==251&&p.getAudioInfo().contains("请求：500 ms，待确认"),"Accepted write without readback stays pending");
  MPVLib.audioConfirm=true;MPVLib.properties.put("audio-delay",0.5);refresh();
  check(p.getAudioDelay()==500&&!p.getAudioInfo().contains("待确认"),"Property readback confirms the change");
  MPVLib.audioConfirm=false;commands=delayCommands();
  p.setAudioDelay(100);p.setAudioDelay(200);p.setAudioDelay(300);Handler.drain();
  check(delayCommands()==commands+1,"Rapid requests coalesce into one native write");
  MPVLib.audioConfirm=true;p.setAudioDelay(350);Handler.drain();
  check(p.getAudioDelay()==350&&!p.getAudioInfo().contains("待确认"),"Last queued delay wins once the runtime stores it");r.healthy();
  MPVLib.audioReject=-4;p.setAudioDelay(400);Handler.drain();MPVLib.audioReject=0;
  check(p.getAudioDelay()==350&&p.getAudioError().contains("rejected")&&!p.getAudioInfo().contains("待确认"),"Rejected write reports actual delay and error");r.healthy();
  MPVLib.failOption="audio-delay";p.setAudioDelay(500);Handler.drain();
  check(p.getAudioDelay()==350&&!p.getAudioError().isEmpty(),"Option rejection stays audio-only");r.healthy();
  MPVLib.audioThrow=true;p.setAudioDelay(600);Handler.drain();check(p.getAudioDelay()==350&&!p.getAudioError().isEmpty(),"Native exception stays audio-only");r.healthy();
  p.setAudioDelay(0);Handler.drain();check(p.getAudioDelay()==0&&p.getAudioError().isEmpty(),"Retry works after write failure");

  info=p.getAudioInfo();
  check(info.contains("源音频：编码：aac")&&info.contains("48000 Hz")&&info.contains("5.1（6 声道）")&&info.contains("floatp"),"Actual source format distinct from track title");
  check(info.contains("MPV输出参数：后端：audiotrack")&&info.contains("44100 Hz")&&info.contains("stereo（2 声道）")&&info.contains("s16"),"Actual MPV output distinct from source and physical speaker claims");
  check(!info.contains("title-must-not")&&!info.contains("待确认"),"Confirmed metadata has no guesses/pending label");
  MPVLib.properties.remove("audio-params/samplerate");MPVLib.properties.remove("audio-out-params/channels");refresh();info=p.getAudioInfo();
  check(info.contains("源音频：编码：aac；采样率：未知")&&info.contains("声道：未知（2 声道）"),"Unavailable metadata clears prior values, not stale reuse");
  MPVLib.properties.remove("audio-codec-name");refresh();check(p.getAudioInfo().contains("编码：AAC (Advanced Audio Coding)"),"Native codec description fallback");
  metadata();MPVLib.queryThrows="audio-out-params/samplerate";refresh();
  check(p.getAudioError().contains("audio-out-params/samplerate")&&p.getAudioInfo().contains("48000 Hz"),"Query failure clears only affected field");r.healthy();
  MPVLib.queryThrows=null;refresh();check(p.getAudioError().isEmpty(),"Diagnostic query recovery");
  for(Object invalid:new Object[]{Double.NaN,Double.POSITIVE_INFINITY,Double.NEGATIVE_INFINITY,Double.MAX_VALUE}){
   MPVLib.properties.put("audio-delay",invalid);MPVLib.emitProperty("audio-delay",invalid);Handler.drain();
   check(p.getAudioDelay()==0&&p.getAudioInfo().contains("音频延迟：未知"),"Invalid readback never fabricated as confirmed milliseconds");
  }
  MPVLib.properties.put("audio-delay",.45);MPVLib.emitProperty("audio-delay",.45);Handler.drain();
  MPVLib.properties.put("audio-codec-name",new String(new char[4096]).replace('\0','x')+"\nsecret");refresh();
  check(p.getAudioInfo().length()<2000&&!p.getAudioInfo().contains("secret"),"Metadata bounded and sanitized");metadata();
  for(float speed:new float[]{1.25f,1.5f,2f}){
   MPVLib.properties.put("audio-pitch-correction",true);p.setSpeed(speed);Handler.drain();
   check(p.getSpeed()==speed&&p.getAudioInfo().contains("音调校正（MPV）：开启"),"Read configured pitch correction at"+speed);
  }
  check(MPVLib.commands.stream().noneMatch(c->c.size()>1&&(c.get(1).equals("af")||c.get(1).equals("audio-pitch-correction"))),"No duplicated DSP or pitch toggle added");
  MPVLib.properties.put("audio-pitch-correction",false);MPVLib.emitProperty("audio-pitch-correction",false);Handler.drain();
  check(p.getAudioInfo().contains("音调校正（MPV）：关闭"),"Pitch flag is native truth, not assumed default");
  MPVLib.properties.remove("audio-pitch-correction");MPVLib.emitProperty("audio-pitch-correction",null);Handler.drain();
  check(p.getAudioInfo().contains("音调校正（MPV）：未知"),"Missing pitch flag explicit");
  MPVLib.properties.keySet().removeIf(k->k.startsWith("audio-params/")||k.startsWith("audio-out-params/")||k.startsWith("audio-codec")||k.equals("current-ao"));
  MPVLib.emitProperty("aid",null);Handler.drain();check(p.getAudioInfo().contains("源音频：编码：未知")&&p.getAudioError().isEmpty(),"No audio stream is unknown metadata, not playback failure");r.healthy();

  metadata();refresh();MPVLib.Listener old=MPVLib.listener;
  commands=delayCommands();p.setAudioDelay(750);p.setDataSource("/next.mkv",null);p.prepareAsync();Handler.drain();
  check(delayCommands()==commands&&p.getAudioDelay()==0&&p.getAudioInfo().contains("源音频：编码：未知"),"New source cancels queued delay and old metadata immediately");
  MPVLib.completeShutdown();Handler.drain();old.onProperty("audio-delay",9.9);old.onEvent(18);old.onCommandReply(-999,-8,0);Handler.drain();
  check(p.getAudioDelay()==0&&p.getAudioInfo().contains("音频延迟：未知"),"Previous session callbacks cannot publish");
  r.load();check(p.getAudioDelay()==0&&p.getAudioInfo().contains("音频延迟：0 ms"),"New source applies confirmed default zero");
  p.setAudioDelay(900);Handler.drain();p.reset();Handler.drain();check(p.getAudioDelay()==0&&p.getAudioError().isEmpty(),"Reset invalidates snapshot and errors");
  MPVLib.completeShutdown();Handler.drain();p.setDataSource("/final.mkv",null);p.prepareAsync();Handler.drain();r.load();
  check(p.getAudioDelay()==0,"Reset session clears old intent");commands=delayCommands();p.setAudioDelay(800);p.release();Handler.drain();
  check(delayCommands()==commands&&p.getAudioDelay()==0&&p.getAudioInfo().contains("音频延迟：未知"),"Release drops queued write and snapshots");
  MPVLib.completeShutdown();Handler.drain();
  check(MPVLib.creates==MPVLib.destroys&&MPVLib.creates==MPVLib.barriers,"Audio tests preserve every native ownership barrier");
  System.out.println("AUDIO_CHECK_PASS checks="+checks+" creates="+MPVLib.creates+" barriers="+MPVLib.barriers);
 }
}'''


def main():
    env = runpy.run_path(str(ROOT / 'tests/adapter_check.py'))
    here, classes = env['HERE'], env['host_classes']
    source = here / 'audio-test/com/koreplay/player/mpv/AudioCheck.java'
    env['write'](source, JAVA)
    env['run'](['javac', '--release', '8', '-Xlint:all', '-cp', classes, '-d', classes, source])
    result = env['run'](['java', '-ea', '-cp', classes, 'com.koreplay.player.mpv.AudioCheck'])
    assert 'AUDIO_CHECK_PASS' in result
    (here / 'audio-check-output.txt').write_text(result)


if __name__ == '__main__':
    main()
