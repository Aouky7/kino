#!/usr/bin/env python3
"""Compile the real MPV adapter and verify subtitle viewport mapping through its JNI seam."""
from pathlib import Path
import argparse
import ast
import hashlib
import json
import os
import subprocess

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'src/com/koreplay/player/mpv/MpvPlayer.java'
ADAPTER = ROOT / 'tests/adapter_check.py'
WORK = Path(os.environ.get('KORE_VIEWPORT_WORK', '/tmp/rev-kore-mpv-channel/mpv-viewport-check'))
HOST = WORK / 'host'
CLASSES = WORK / 'classes'
GREEN_LOG = WORK / 'green-commands.log'
RED_LOG = WORK / 'red-commands.log'
REPORT = Path(os.environ.get('KORE_VIEWPORT_REPORT', str(ROOT / 'portrait-subtitles/reports/mpv-viewport-check.json')))
RED_REPORT = REPORT.with_name('mpv-viewport-red.json')

JAVA = r'''package com.koreplay.player.mpv;
import android.content.Context;
import android.os.Handler;
import android.os.Looper;
import android.view.Surface;
import com.github.tvbox.osc.player.TrackInfo;
import is.xyz.mpv.MPVLib;
import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Method;
import java.util.List;
import xyz.doikki.videoplayer.player.AbstractPlayer;

public final class MpvViewportCheck {
 static int checks;
 static void check(boolean yes,String message){checks++;if(!yes)throw new AssertionError(message);}
 static double number(String name){Object value=MPVLib.properties.get(name);if(!(value instanceof Number))throw new AssertionError(name+" missing: "+value);return ((Number)value).doubleValue();}
 static String text(String name){Object value=MPVLib.properties.get(name);return value==null?"":value.toString();}
 static void near(String name,double expected){check(Math.abs(number(name)-expected)<.01,name+" expected="+expected+" actual="+number(name));}
 static int optionCommands(String name){int count=0;for(List<String> c:MPVLib.commands)if(c.size()>=3&&c.get(0).equals("set")&&c.get(1).equals(name))count++;return count;}
 static class Events implements AbstractPlayer.PlayerEventListener {
  int prepared,errors;
  void main(){check(Looper.myLooper()==Looper.getMainLooper(),"callback outside MAIN");}
  public void onPrepared(){main();prepared++;} public void onError(){main();errors++;}
  public void onCompletion(){main();} public void onInfo(int what,int extra){main();}
  public void onVideoSizeChanged(int width,int height){main();}
 }
 static final float LEFT=.2185f,TOP=.2185f,RIGHT=.78125f,BOTTOM=.7815f;
 static void queueViewport(MpvPlayer p,float l,float t,float r,float b)throws Exception{
  Method method=MpvPlayer.class.getMethod("setSubtitleViewport",float.class,float.class,float.class,float.class);
  try{method.invoke(p,l,t,r,b);}catch(InvocationTargetException error){throw new AssertionError(error.getCause());}
 }
 static void viewport(MpvPlayer p,float l,float t,float r,float b)throws Exception{queueViewport(p,l,t,r,b);Handler.drain();}
 static MpvPlayer create(Events events){
  MpvPlayer p=new MpvPlayer(new Context());p.setPlayerEventListener(events);p.initPlayer();
  p.setDataSource("/fixture/video.mkv",null);p.setSurface(new Surface());p.prepareAsync();Handler.drain();
  check(MPVLib.created,"session created");return p;
 }
 static void loaded(Events events){MPVLib.emitEvent(8);Handler.drain();check(events.prepared==MPVLib.creates,"loaded callback");}
 static void healthy(Events events){check(events.errors==0&&MPVLib.created&&!MPVLib.shutdown,"subtitle update preserves playback");}
 public static void main(String[] args)throws Exception{
  Method api;
  try{api=MpvPlayer.class.getMethod("setSubtitleViewport",float.class,float.class,float.class,float.class);}
  catch(NoSuchMethodException missing){throw new AssertionError("VIEWPORT_RED: public normalized API absent",missing);}
  check(api.getReturnType()==void.class,"exact public API");
  Events events=new Events();MpvPlayer p=create(events);loaded(events);
  check(text("sub-ass-override").equals("no"),"initial authored ASS mode");
  p.setSubtitleEnabled(false);Handler.drain();
  check(!Boolean.TRUE.equals(MPVLib.properties.get("sub-visibility")),"subtitle can remain off");
  int beforeInvalid=MPVLib.commands.size();viewport(p,-.1f,TOP,RIGHT,BOTTOM);
  check(p.getSubtitleError().contains("Invalid subtitle viewport"),"out-of-range viewport is reported");
  check(MPVLib.commands.size()==beforeInvalid,"invalid viewport sends no native commands");
  viewport(p,0,0,1,1);check(p.getSubtitleError().isEmpty(),"valid unchanged viewport clears its own validation error");
  p.setSubtitlePath("ftp://example.invalid/a.srt");Handler.drain();
  String subtitleImportError=p.getSubtitleError();
  check(subtitleImportError.contains("Subtitle import failed"),"external subtitle import error fixture");
  viewport(p,0,0,1,1);check(p.getSubtitleError().equals(subtitleImportError),"same viewport preserves external subtitle error");
  viewport(p,.02f,.02f,.98f,.98f);check(p.getSubtitleError().equals(subtitleImportError),"changed viewport preserves external subtitle error");
  int seekCount=MPVLib.commands.size();
  viewport(p,LEFT,TOP,RIGHT,BOTTOM);
  check(text("sub-ass-override").equals("scale"),"viewport-only uses scale override");
  near("sub-pos",78.15);near("secondary-sub-pos",21.85);near("sub-scale",.5625);
  check(!Boolean.TRUE.equals(MPVLib.properties.get("sub-visibility")),"viewport never enables subtitles");
  check(optionCommands("sub-pos")>0&&optionCommands("secondary-sub-pos")>0,"both subtitle planes repositioned");
  check(optionCommands("sub-scale")>0,"visible crop scales the rendered subtitles");
  near("sub-font-size",55);check(text("sub-color").equals("#FFFFFFFF"),"scale override preserves native font size and color");
  check(MPVLib.commands.size()>seekCount,"viewport submitted subtitle options");
  for(int i=seekCount;i<MPVLib.commands.size();i++){
   List<String> c=MPVLib.commands.get(i);
   check(!c.get(0).equals("seek"),"viewport does not seek video");
   check(!(c.size()>1&&c.get(0).equals("set")&&java.util.Arrays.asList("width","height","video-params/rotate","osd-height").contains(c.get(1))),"viewport does not change video properties");
  }
  viewport(p,0,0,1,1);
  check(text("sub-ass-override").equals("no"),"full viewport restores authored ASS mode");
  near("sub-pos",100);near("secondary-sub-pos",0);near("sub-scale",1);
  viewport(p,.2f,0f,.8f,1f);
  check(text("sub-ass-override").equals("scale"),"horizontal crop uses viewport-only scale mode");
  near("sub-pos",100);near("secondary-sub-pos",0);near("sub-scale",.6);
  viewport(p,0,0,1,1);near("sub-scale",1);

  p.setSubtitleStyle(24,0x80ff0011,3,20);Handler.drain();
  viewport(p,LEFT,TOP,RIGHT,BOTTOM);
  check(text("sub-ass-override").equals("force"),"explicit style keeps force override");
  near("sub-pos",66.89);near("sub-scale",1);
  check(text("sub-color").equals("#80FF0011"),"explicit color stays intact");
  p.clearSubtitleStyle();Handler.drain();
  check(text("sub-ass-override").equals("scale"),"clearing explicit style returns to viewport scale mode");
  near("sub-pos",78.15);near("sub-scale",.5625);check(text("sub-color").equals("#FFFFFFFF"),"clearing style restores native color");
  viewport(p,0,0,1,1);
  near("sub-pos",100);near("secondary-sub-pos",0);near("sub-scale",1);

  int secondaryBefore=optionCommands("secondary-sub-pos");
  MPVLib.rejectSubtitleOption="secondary-sub-pos";
  viewport(p,LEFT,TOP,RIGHT,BOTTOM);MPVLib.rejectSubtitleOption=null;
  check(text("sub-ass-override").equals("scale"),"secondary option rejection leaves primary mapping active");
  healthy(events);
  int rejectedCount=optionCommands("secondary-sub-pos");
  viewport(p,.2f,.2f,.8f,.8f);
  check(optionCommands("secondary-sub-pos")==rejectedCount,"unsupported secondary position is not retried");
  healthy(events);
  check(rejectedCount>secondaryBefore,"older-runtime secondary option was attempted once");

  viewport(p,0,0,1,1);
  MPVLib.Listener old=MPVLib.listener;
  int beforeReset=MPVLib.commands.size();
  queueViewport(p,LEFT,TOP,RIGHT,BOTTOM);p.reset();Handler.drain();
  check(MPVLib.commands.size()==beforeReset,"reset invalidates queued viewport update");
  check(MPVLib.shutdown,"reset begins serialized native shutdown");
  MPVLib.completeShutdown();Handler.drain();
  p.setDataSource("/fixture/next.mkv",null);p.prepareAsync();Handler.drain();loaded(events);
  check(text("sub-ass-override").equals("no"),"new session starts with full viewport mode");
  near("sub-pos",100);near("secondary-sub-pos",0);near("sub-scale",1);
  viewport(p,.1f,.1f,.9f,.9f);
  double currentPos=number("sub-pos");old.onEvent(8);Handler.drain();
  near("sub-pos",currentPos);healthy(events);
  p.release();Handler.drain();if(MPVLib.shutdown)MPVLib.completeShutdown();Handler.drain();
  check(!MPVLib.created,"release completes through native shutdown barrier");
  System.out.println("MPV_VIEWPORT_CHECK_PASS checks="+checks+" commands="+MPVLib.commands.size()+" assertions=vertical-primary-secondary-scale-style-reset-late");
 }
}'''

def run(args, outputs, log_path, allow_failure=False):
    process = subprocess.run([str(value) for value in args], text=True, capture_output=True)
    record = {'command': [str(value) for value in args], 'exitCode': process.returncode,
              'stdout': process.stdout, 'stderr': process.stderr}
    outputs.append(record)
    with log_path.open('a', encoding='utf-8') as log:
        log.write('$ ' + ' '.join(map(str, args)) + '\n')
        log.write(process.stdout + process.stderr)
        log.write(f'[exit code: {process.returncode}]\n')
    if process.returncode and not allow_failure:
        raise RuntimeError(f"Command exited {process.returncode}: {args[0]}\n{process.stdout}{process.stderr}")
    return process if allow_failure else process.stdout

def write(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')

def fixtures():
    module = ast.parse(ADAPTER.read_text(encoding='utf-8'))
    found = {}
    for node in module.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            name = node.targets[0].id
            if name in {'ABSTRACT', 'FACTORY', 'HOST'}:
                found[name] = ast.literal_eval(node.value)
    if set(found) != {'ABSTRACT', 'FACTORY', 'HOST'}:
        raise RuntimeError('Could not extract the adapter test ABI fixtures')
    return found

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, help='Compile this MpvPlayer.java instead of the working source')
    args = parser.parse_args()
    source_path = (args.source or SOURCE).resolve()
    log_path = RED_LOG if args.source else GREEN_LOG
    WORK.mkdir(parents=True, exist_ok=True)
    HOST.mkdir(parents=True, exist_ok=True)
    CLASSES.mkdir(parents=True, exist_ok=True)
    if not args.source:
        log_path.write_text('', encoding='utf-8')
    commands = []
    initial_hash = hashlib.sha256(source_path.read_bytes()).hexdigest()
    abstract, factory, sources = fixtures().values()
    for path, content in sources.items():
        if path == 'is/xyz/mpv/MPVLib.java':
            marker = 'properties.put("sub-font-size",55.0);'
            if marker not in content:
                raise RuntimeError('MPVLib test fixture default marker changed')
            content = content.replace(marker, marker + 'properties.put("sub-scale",1.0);properties.put("secondary-sub-pos",0.0);')
        write(HOST / path, content)
    write(HOST / 'xyz/doikki/videoplayer/player/AbstractPlayer.java', abstract)
    write(HOST / 'xyz/doikki/videoplayer/player/PlayerFactory.java', factory)
    for path in sorted((ROOT / 'compile-stubs/com/github/tvbox/osc/player').glob('TrackInfo*.java')):
        write(HOST / 'com/github/tvbox/osc/player' / path.name, path.read_text(encoding='utf-8'))
    write(HOST / 'com/koreplay/player/mpv/MpvViewportCheck.java', JAVA)
    project_sources = [source_path, ROOT / 'src/com/koreplay/player/mpv/MpvPlayerFactory.java',
                       ROOT / 'src/com/koreplay/player/mpv/SubtitleSource.java']
    java_sources = sorted(HOST.rglob('*.java')) + project_sources
    compile_out = run(['javac', '--release', '8', '-Xlint:all', '-d', CLASSES, *java_sources], commands, log_path)
    process = run(['java', '-ea', '-cp', CLASSES, 'com.koreplay.player.mpv.MpvViewportCheck'],
                  commands, log_path, allow_failure=True)
    final_hash = hashlib.sha256(source_path.read_bytes()).hexdigest()
    if initial_hash != final_hash:
        raise RuntimeError('MpvPlayer.java changed while the check was running')
    if process.returncode:
        if not args.source or 'VIEWPORT_RED: public normalized API absent' not in process.stdout + process.stderr:
            raise RuntimeError(f'Unexpected MPV viewport check failure: {process.stdout}{process.stderr}')
        report = {
            'result': 'VIEWPORT_RED: public normalized API absent',
            'source': str(source_path),
            'sourceSha256': initial_hash,
            'expectedExitCode': 1,
            'actualExitCode': process.returncode,
            'realSourceCompiled': True,
            'commands': commands,
        }
        write(RED_REPORT, json.dumps(report, ensure_ascii=False, indent=2) + '\n')
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return
    result = process.stdout
    report = {
        'result': result.strip(),
        'sourceSha256': initial_hash,
        'realSourceCompiled': True,
        'seam': 'MpvPlayer public API -> WORK Handler -> actual subtitle commands through deterministic MPVLib JNI double',
        'optionEvidence': 'mpv-channel/reports/subtitles/runtime-options-v8.json, runId subtitle-options-v8-complete, captured APK SHA-256 8de5f5173426f5d7fee7ca82c3bcd0d540219d89583b0661f7f7bd1dd9ece405; historical shipped MPV v0.42.0-dev probe, not a claim about the current runtime.',
        'covered': ['normalized API validation and out-of-range rejection',
                    'primary and secondary vertical position mapping',
                    'viewport-only sub-ass-override=scale and sub-scale restore',
                    'horizontal crop scale and full-viewport restore',
                    'native ASS font size/color preservation; explicit style force and clear',
                    'subtitle off remains off', 'optional secondary-sub-pos rejection',
                    'same/changed viewport preserves external subtitle errors',
                    'reset drops queued update', 'late callback cannot overwrite current session',
                    'no seek or video property writes'],
        'mapping': 'mappedPos = top * 100 + (bottom - top) * nativePos; viewport-only sub-scale = nativeSubScale * min(widthRatio, heightRatio).',
        'nativeAss': 'Viewport-only scale mode preserves authored ASS font face, font-size fields, colors, and border. Explicit app style remains force and does not receive an additional sub-scale change.',
        'limits': ['JVM/JNI double does not prove Android rendering pixels or actual native-font glyph bounds.',
                   'secondary-sub-pos rejection on older builds stays nonfatal and is attempted once; support outside the cited historical probe remains runtime-dependent.',
                   'Bitmap cues are heuristic: global sub-scale shrinks bitmap regions around their center and cannot reshape or independently reposition arbitrary signs. Long SRT wrapping can still use the full Surface width and clip horizontally; temporary sub-margin-x is left out.'],
        'commands': commands,
        'compileOutput': compile_out,
    }
    write(REPORT, json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        print(f'MPV_VIEWPORT_CHECK_FAIL: {error}')
        raise
