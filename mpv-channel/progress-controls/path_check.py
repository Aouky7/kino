#!/usr/bin/env python3
"""Execute issued control visibility branches and the complete mini-bar predicate on JVM.

Only branch-entry register values and PlayerSession.getBottomProgress are fixtures;
this does not render Compose or exercise taps/dragging on an Android device.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import zipfile

HERE = Path(__file__).resolve().parent
from prepare import WORK, REPORTS
P = 'com/github/tvbox/osc/mobile/ui/player/'
DEX2JAR = Path(os.environ.get('KORE_PROGRESS_DEX2JAR', '/root/tools/dex-tools-v2.4/d2j-dex2jar.sh'))


def sha(data):
    return hashlib.sha256(data).hexdigest()


def run(command):
    result = subprocess.run(list(map(str, command)), capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError(result.stdout + result.stderr)
    return '\n'.join(line for line in (result.stdout + result.stderr).splitlines()
                     if not line.startswith('Picked up JAVA_TOOL_OPTIONS:'))


def method(text, prefix):
    found = [m.group() for m in re.finditer(r'^\.method .*?^\.end method', text, re.M | re.S)
             if m.group().splitlines()[0].split()[-1].startswith(prefix + '(')]
    assert len(found) == 1, (prefix, len(found))
    return found[0]


def slices(tree):
    host = (tree / P / 'PlayerHostKt.smali').read_text()
    cinema = (tree / P / 'PlayerChromeCinemaKt.smali').read_text()
    definitions = [
        ('classicInline', method(host, '$r8$lambda$WZYtiP8BcmNz_tJY7tgCRyx5aJQ'), '', 'v0'),
        ('classicFullscreen', method(host, 'FullscreenChrome-4y9YqzQ'), '', 'v0'),
        ('cinemaInline', method(cinema, 'CinemaInlineChrome'), ' const/16 v18, 0x0\n', 'v12'),
        ('cinemaFullscreen', method(cinema, 'CinemaFullscreenChrome-JLIJb5c'), ' const/4 v0, 0x0\n const/4 v5, 0x1\n', 'v0'),
    ]
    output, identities = [], {}
    for name, body, entry, result in definitions:
        start = re.search(r'    invoke-virtual/range .*?;->getBottomProgress\(\)I', body)
        assert start, name
        tail = body[start.start():]
        if name.startswith('classic'):
            branch = re.search(r'^    if-\w+[^\n]*', tail, re.M)
            assert branch
            snippet = tail[:branch.end()]
            label = branch.group().split()[-1]
            snippet += '\n const/4 v0, 0x1\n return v0\n ' + label + '\n const/4 v0, 0x0\n'
        elif name == 'cinemaInline':
            end = tail.index('    sget-object')
            snippet = tail[:end]
        else:
            end = re.search(r'^    :cond_\w+\n', tail, re.M)
            assert end
            snippet = tail[:end.end()]
        output.append(f'.method public static {name}(L{P}PlayerSession;)Z\n .locals 20\n' + entry + snippet + f'\n return {result}\n.end method\n')
        identities[name] = {'method': body.splitlines()[0], 'methodSha256': sha(body.encode()),
                            'executedSliceSha256': sha(snippet.encode())}
    overlay = (tree / P / 'PlayerOverlayLayoutKt.smali').read_text()
    mini = method(overlay, 'showPlayerMiniProgress')
    output.append(mini)
    identities['mini'] = {'methodSha256': sha(mini.encode())}
    return '\n'.join(output), identities


JAVA = '''import com.github.tvbox.osc.mobile.ui.player.*;
public class VisibilityCheck {
 static int checks, failures;
 static void check(boolean actual,boolean expected,String name){checks++;if(actual!=expected){failures++;System.out.println("FAIL "+name+" expected="+expected+" actual="+actual);}}
 public static void main(String[]args){
  PlayerSession s=new PlayerSession();
  for(int mode=0;mode<3;mode++){
   s.mode=mode;boolean expected=mode!=2;
   check(Branches.classicInline(s),expected,"classicInline mode="+mode);
   check(Branches.classicFullscreen(s),expected,"classicFullscreen mode="+mode);
   check(Branches.cinemaInline(s),expected,"cinemaInline mode="+mode);
   check(Branches.cinemaFullscreen(s),expected,"cinemaFullscreen mode="+mode);
   for(boolean full:new boolean[]{false,true})for(boolean controls:new boolean[]{false,true})for(boolean locked:new boolean[]{false,true})for(long duration:new long[]{-1,0,120000}){
    boolean mini=duration>0&&!controls&&!locked&&(mode==0||(mode==1&&!full));
    check(Branches.showPlayerMiniProgress(mode,full,controls,locked,duration),mini,"mini mode="+mode+" full="+full+" controls="+controls+" locked="+locked+" duration="+duration);
   }
  }
  System.out.println("VISIBILITY_"+(failures==0?"PASS":"FAIL")+" checks="+checks+" failures="+failures+" scope=issued-branch-slices+complete-mini-predicate; Android/Compose=not-executed");
  if(failures!=0)System.exit(1);
 }
}'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tree', type=Path, default=WORK / 'baseline/ui')
    parser.add_argument('--label', choices=['red', 'green', 'sealed'], required=True)
    args = parser.parse_args()
    body, identities = slices(args.tree)
    build = WORK / 'build' / ('path-' + args.label)
    smali = build / 'smali' / P
    smali.mkdir(parents=True, exist_ok=True)
    (smali / 'Branches.smali').write_text('.class public L' + P + 'Branches;\n.super Ljava/lang/Object;\n' + body)
    (smali / 'PlayerSession.smali').write_text('''.class public Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;
.super Ljava/lang/Object;
.field public mode:I
.method public constructor <init>()V
 .registers 1
 invoke-direct {p0}, Ljava/lang/Object;-><init>()V
 return-void
.end method
.method public getBottomProgress()I
 .registers 2
 iget v0,p0,Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->mode:I
 return v0
.end method
''')
    assembly = run(['smali', 'a', '--jobs', '2', build / 'smali', '-o', build / 'branches.dex'])
    assert (build / 'branches.dex').exists() and not assembly.strip(), assembly
    conversion = run(['bash', DEX2JAR, '--force', '-o', build / 'converted.jar', build / 'branches.dex'])
    assert (build / 'converted.jar').exists(), conversion
    with zipfile.ZipFile(build / 'converted.jar') as src, zipfile.ZipFile(build / 'actual.jar', 'w') as dst:
        for name in src.namelist():
            data = src.read(name)
            if name.endswith('.class'):
                data = data[:6] + struct.pack('>H', 49) + data[8:]
            dst.writestr(name, data)
    (build / 'VisibilityCheck.java').write_text(JAVA)
    run(['javac', '--release', '8', '-cp', build / 'actual.jar', '-d', build, build / 'VisibilityCheck.java'])
    result = subprocess.run(['java', '-ea', '-cp', str(build) + ':' + str(build / 'actual.jar'), 'VisibilityCheck'], capture_output=True, text=True)
    report = {'exitCode': result.returncode, 'output': result.stdout + result.stderr,
              'harnessSha256': sha(Path(__file__).read_bytes()), 'sourceTree': str(args.tree),
              'methods': identities, 'scope': 'Actual issued visibility branch instructions, entry-register fixtures, full mini-bar predicate; not Android rendering or gesture execution.',
              'deviceTestsExecuted': False}
    reports = REPORTS
    reports.mkdir(parents=True, exist_ok=True)
    (reports / ('path-' + args.label + '.json')).write_text(json.dumps(report, indent=2) + '\n')
    print(report['output'], end='')
    return result.returncode


if __name__ == '__main__':
    raise SystemExit(main())
