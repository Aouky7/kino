#!/usr/bin/env python3
"""Probe actual MPV adapter with the existing deterministic JNI boundary fixture."""
import argparse
import ast
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
PROJECT=HERE.parent
WORK=Path(os.environ.get('KORE_TIMING_WORK', '/tmp/rev-kore-local-resume/build/mpv-timing'))


def literals():
    tree=ast.parse((PROJECT/'tests/adapter_check.py').read_text())
    found={}
    for node in tree.body:
        if isinstance(node,ast.Assign):
            for name in node.targets:
                if isinstance(name,ast.Name) and name.id in ('HOST','ABSTRACT','FACTORY'):
                    found[name.id]=ast.literal_eval(node.value)
    return found


JAVA=r'''package com.koreplay.player.mpv;
import android.os.Handler;import is.xyz.mpv.MPVLib;import java.util.*;
public class ResumeTimingCheck {
 static int checks;
 static void check(boolean b,String m){checks++;if(!b)throw new AssertionError(m);}
 static long seeks(){return MPVLib.commands.stream().filter(c->c.get(0).equals("seek")).count();}
 static MpvPlayer pending(AdapterCheck.Events e,Boolean seekable,Double duration){
  MpvPlayer p=AdapterCheck.player(e,true);p.setDataSource("content://fixture.documents/document/video%3A123",null);
  p.setStartPosition(12000);p.prepareAsync();Handler.drain();
  if(duration==null)MPVLib.properties.remove("duration");else MPVLib.properties.put("duration",duration);
  if(seekable==null)MPVLib.properties.remove("seekable");else MPVLib.properties.put("seekable",seekable);
  MPVLib.emitEvent(8);Handler.drain();return p;
 }
 public static void main(String[] args) {
  AdapterCheck.Events e=new AdapterCheck.Events();long before=seeks();
  MpvPlayer p=pending(e,null,null);boolean markedBeforeReady=p.isStartPositionApplied();
  MPVLib.properties.put("duration",120.0);MPVLib.properties.put("seekable",true);
  MPVLib.emitProperty("seekable",true);Handler.drain();
  boolean restored=seeks()==before+1;
  System.out.println("RESUME_TIMING_OBSERVATION startMarkedBeforeReady="+markedBeforeReady+" seekAfterReady="+restored+" prepared="+e.prepared);
  check(restored,"Saved local position was discarded before seek metadata became ready");
  check(!markedBeforeReady,"Start position marked applied before an actual seek");
  check(p.isStartPositionApplied()&&p.getCurrentPosition()==12000,"Actual submission marks startup applied");
  MPVLib.emitProperty("seekable",true);MPVLib.emitEvent(17);Handler.drain();check(seeks()==before+1,"Readiness repeats do not repeat startup seek");AdapterCheck.close(p);
  before=seeks();p=pending(new AdapterCheck.Events(),null,null);
  MPVLib.properties.put("duration",120.0);MPVLib.emitProperty("duration",120.0);Handler.drain();
  check(seeks()==before+1&&p.getCurrentPosition()==12000,"Duration-only readiness uses existing unknown-seekable fallback");AdapterCheck.close(p);
  before=seeks();p=pending(new AdapterCheck.Events(),false,120.0);
  MPVLib.emitProperty("duration",120.0);Handler.drain();check(seeks()==before&&!p.isStartPositionApplied(),"Explicit false is not overridden by duration");
  MPVLib.properties.put("seekable",true);MPVLib.emitProperty("seekable",true);Handler.drain();check(seeks()==before+1,"Explicit false can become seekable later");AdapterCheck.close(p);
  before=seeks();p=pending(new AdapterCheck.Events(),false,120.0);p.seekTo(5000);Handler.drain();
  MPVLib.properties.put("seekable",true);MPVLib.emitProperty("seekable",true);MPVLib.emitEvent(17);Handler.drain();
  check(seeks()==before,"Immediate manual seek cancels old deferred startup and retains nonseekable rejection");
  p.seekTo(0);Handler.drain();check(seeks()==before+1&&p.getCurrentPosition()==0,"Manual zero is a valid target");AdapterCheck.close(p);
  before=seeks();p=AdapterCheck.player(new AdapterCheck.Events(),true);p.setLive(true);p.setStartPosition(12000);p.prepareAsync();Handler.drain();AdapterCheck.loaded();
  check(seeks()==before,"Live ignores stored startup position");AdapterCheck.close(p);
  before=seeks();e=new AdapterCheck.Events();p=pending(e,false,120.0);MPVLib.Listener stale=MPVLib.listener;
  p.setDataSource("file:///fixture/other.mp4",null);p.setStartPosition(0);p.prepareAsync();Handler.drain();
  stale.onProperty("seekable",true);Handler.drain();MPVLib.completeShutdown();Handler.drain();AdapterCheck.loaded();
  check(seeks()==before&&p.getCurrentPosition()==0,"New media and stale listener cannot inherit prior startup position");AdapterCheck.close(p);
  before=seeks();p=pending(new AdapterCheck.Events(),false,120.0);p.release();Handler.drain();
  MPVLib.emitProperty("seekable",true);Handler.drain();MPVLib.completeShutdown();Handler.drain();
  check(seeks()==before,"Release cancels pending startup");
  before=seeks();p=pending(new AdapterCheck.Events(),true,8.0);check(seeks()==before+1&&p.getCurrentPosition()==7999,"Saved position is bounded to current duration");AdapterCheck.close(p);
  before=seeks();p=pending(new AdapterCheck.Events(),false,120.0);final MpvPlayer invalidated=p;
  xyz.doikki.videoplayer.player.AbstractPlayer.beforeIsLive=()->invalidated.setDataSource("file:///fixture/replacement.mp4",null);
  MPVLib.emitProperty("seekable",true);Handler.drain();
  check(seeks()==before,"Invalidation before admission issues no seek");
  check(!p.isStartPositionApplied()&&p.getCurrentPosition()==0,"Unaccepted seek must not mark startup applied or publish its target");AdapterCheck.close(p);
  check(MPVLib.creates==MPVLib.destroys&&MPVLib.creates==MPVLib.barriers,"All test sessions released through event1 barrier");
  System.out.println("RESUME_TIMING_PASS checks="+checks+" scope=actual-production-MpvPlayer;JNI-events=fixture");
 }
}'''


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--expect-gap',action='store_true')
    parser.add_argument('--baseline',action='store_true',help='Replay the authenticated MPV 1.0.7 source snapshot')
    args=parser.parse_args()
    data=literals()
    root=WORK
    root.mkdir(parents=True,exist_ok=True)
    sources=dict(data['HOST'])
    sources['xyz/doikki/videoplayer/player/AbstractPlayer.java']=data['ABSTRACT'].replace(
        'public boolean isLive() { return live; }',
        'public static Runnable beforeIsLive; public boolean isLive() { '
        'Runnable action=beforeIsLive; beforeIsLive=null; if(action!=null)action.run(); return live; }')
    sources['xyz/doikki/videoplayer/player/PlayerFactory.java']=data['FACTORY']
    sources['com/koreplay/player/mpv/ResumeTimingCheck.java']=JAVA
    for n,t in sources.items():
        p=root/'src'/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(t)
    production=[p for p in (PROJECT/'src').rglob('*.java') if p.name!='MPVLib.java']
    if args.baseline:
        spec='718c2ab0f504ab817362772a39b31307fc5dd576:mpv-channel/src/com/koreplay/player/mpv/MpvPlayer.java'
        raw=subprocess.run(['git','show',spec],cwd=PROJECT,check=True,capture_output=True).stdout
        if hashlib.sha256(raw).hexdigest()!='846f93375ccfd8b3a99b1a5def848276610edcc2a3fa89999d9c9da0dfcef953':
            raise ValueError('Baseline source identity changed')
        baseline=root/'baseline/MpvPlayer.java';baseline.parent.mkdir(exist_ok=True);baseline.write_bytes(raw)
        production=[baseline if p.name=='MpvPlayer.java' else p for p in production]
    inputs=sorted((root/'src').rglob('*.java'))+production+list((PROJECT/'compile-stubs/com/github/tvbox/osc/player').glob('TrackInfo*.java'))
    result=subprocess.run(['javac','--release','8','-d',str(root/'classes'),*map(str,inputs)],capture_output=True,text=True)
    if result.returncode:raise RuntimeError(result.stdout+result.stderr)
    result=subprocess.run(['java','-ea','-cp',str(root/'classes'),'com.koreplay.player.mpv.ResumeTimingCheck'],capture_output=True,text=True)
    output=result.stdout+result.stderr
    print(output,end='')
    report={'exitCode':result.returncode,'output':output,'baselineSource':args.baseline,
            'sourceSha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in production},
            'harnessSha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'scope':'Production Java with controlled late-metadata JNI fixture and one-shot source invalidation; not proof of actual device event timing'}
    (root/('result-baseline.json' if args.baseline else 'result.json')).write_text(json.dumps(report,indent=2)+'\n')
    if args.expect_gap or args.baseline:
        if result.returncode==0 or 'Saved local position was discarded' not in output:raise AssertionError('Expected specific timing gap did not reproduce')
        print('BASELINE_TIMING_GAP_CONFIRMED (fixture event order, not device attribution)')
    elif result.returncode:sys.exit(result.returncode)


if __name__=='__main__':main()
