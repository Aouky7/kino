#!/usr/bin/env python3
"""Add bounded MPV audio controls to authenticated v9 UI; preserve other engines."""
import argparse
import json
import re
import shutil
import zipfile
from pathlib import Path
from patch_subtitles import ANDROID, D8, declarations, inject_start, jar_tree, method, once, run, sha

PROJECT = Path(__file__).resolve().parents[1]
ROOT = Path('/tmp/rev-kore-audio')
P = 'com/github/tvbox/osc/mobile/ui/player/'
S = 'L' + P + 'PlayerSession;'
H = 'L' + P + 'MpvAudioHost;'
ROW = 'L' + P + 'MpvAudioRow;'
C = 'Landroidx/compose/runtime/Composer;'
REQUEST = 'Lcom/github/tvbox/osc/mobile/data/PlayRequest;'
F0 = 'Lkotlin/jvm/functions/Function0;'
MARKER = 'kore-own-v11-mpv-audio'
BASELINE_APK = '941dffce469b9019fe6bb393c9640ea6873349149410eaf9146957ac21d913db'
INPUTS = {
    'ui/classes.dex': '015fb5650968fd7be352d0a8e4ccb7550bd6b7dd799d243733efad5fe1af5c51',
    'host/classes2.dex': '50c3962e74698844d8510f2e9030866146241075f6a6324f4495aa022b8a1274',
    'core/classes.dex': '205cf61cef6953ba8b9087176c55d8f5150a7762b6caab63df0aad2d66864d73',
}
BASE = {
    'ui/' + P + 'PlayerSession.smali': '914fa0fba359939361d50c64b57fb261cb7b6cf59ea3c457bfab7139c1d5226f',
    'ui/' + P + 'PlayerSettingsSheetKt.smali': '4bc7700f8f2c6b1722397ca463d1cc4801890ba1b51b8c009081022883cc0eac',
    'ui/' + P + 'ModernPlayerSettingsKt.smali': 'a9bb6caaaa05fb22373adaab2086aaea84ad2bdc274f9ccb779d88304d1b53ec',
    'host2/com/github/tvbox/osc/mobile/security/NativeIdentity.smali': '3459964f5e8d419948e30e0d63c8835d40d0340d9d649da355808f6ae2a41df9',
}


def patch_session(text):
    changes = []
    original = text
    def edit(sig, fn):
        nonlocal text
        old = method(text, sig)
        new = fn(old)
        changes.append((old, new))
        text = once(text, old, new)
    edit('playerInfo()Ljava/util/List;', lambda b: once(b, '    :cond_125\n',
        f'''    :cond_125
    invoke-static {{v0, v2}}, {H}->appendInfo({S}Ljava/util/List;)Ljava/util/List;
    move-result-object v2
'''))
    edit('diagnosticReport()Ljava/lang/String;', lambda b: once(b, '    :cond_ef\n',
        f'''    :cond_ef
    invoke-static {{p0, v2}}, {H}->appendReport({S}Ljava/lang/StringBuilder;)V
'''))
    for sig in [f'play({REQUEST})V', 'releasePlayer()V']:
        edit(sig, lambda b: inject_start(b, f'    invoke-static {{p0}}, {H}->clear({S})V'))
    restored = text
    for old, new in reversed(changes): restored = once(restored, new, old)
    assert restored == original
    assert declarations(text) == declarations(original)
    return text


def add_after_audio_row(text, label, component, call):
    bodies = [m.group() for m in re.finditer(r'^\.method .*?^\.end method', text, re.M | re.S)
              if label in m.group()]
    if len(bodies) != 1: raise ValueError('Expected one audio settings method')
    old = bodies[0]
    offset = old.index(label)
    match = re.search(r'^    invoke-static/range [^\n]*' + re.escape(component) + r'[^\n]*\n', old[offset:], re.M)
    if match is None: raise ValueError('Audio row call absent')
    end = offset + match.end()
    new = old[:end] + '\n    ' + call + '\n' + old[end:]
    assert new.replace('\n    ' + call + '\n', '', 1) == old
    return once(text, old, new)


def patch_classic(text):
    return add_after_audio_row(text, r'const-string v4, "\u97f3\u8f68\u9009\u62e9"', '->PanelRow(',
        f'invoke-static {{v0, v9}}, {ROW}->classic({S}{C})V')


def patch_modern(text):
    return add_after_audio_row(text, r'const-string v3, "\u97f3\u8f68"', '->ModernCell-mN6n818(',
        f'invoke-static {{v0, v15}}, {ROW}->modern({S}{C})V')


def patch_identity(text):
    return once(text, 'const-string v4, "kore-own-v9-mpv-subtitles"', f'const-string v4, "{MARKER}"')


ROW_SMALI = f'''.class public final {ROW}
.super Ljava/lang/Object;
.implements {F0}
.field private final session:{S}

.method public constructor <init>({S})V
    .registers 2
    invoke-direct {{p0}}, Ljava/lang/Object;-><init>()V
    iput-object p1, p0, {ROW}->session:{S}
    return-void
.end method

.method public invoke()Ljava/lang/Object;
    .registers 2
    iget-object v0, p0, {ROW}->session:{S}
    invoke-static {{v0}}, {H}->show({S})V
    sget-object v0, Lkotlin/Unit;->INSTANCE:Lkotlin/Unit;
    return-object v0
.end method

.method public static classic({S}{C})V
    .registers 11
    const v0, 0x4d50560a
    invoke-interface {{p1, v0}}, {C}->startReplaceGroup(I)V
    invoke-static {{p0}}, {H}->isMpv({S})Z
    move-result v0
    if-eqz v0, :done
    const/4 v0, 0x0
    invoke-static {{p1, v0}}, L{P}PlayerPanelKt;->PanelDivider({C}I)V
    const-string v0, "音频同步"
    const-string v1, "MPV · ±50 ms、归零、实际音频信息"
    const/4 v2, 0x0
    sget-object v3, Landroidx/compose/material/icons/Icons$Rounded;->INSTANCE:Landroidx/compose/material/icons/Icons$Rounded;
    invoke-static {{v3}}, Landroidx/compose/material/icons/rounded/AudiotrackKt;->getAudiotrack(Landroidx/compose/material/icons/Icons$Rounded;)Landroidx/compose/ui/graphics/vector/ImageVector;
    move-result-object v3
    new-instance v4, {ROW}
    invoke-direct {{v4, p0}}, {ROW}-><init>({S})V
    move-object v5, p1
    const/16 v6, 0x36
    const/4 v7, 0x4
    invoke-static/range {{v0 .. v7}}, L{P}PlayerPanelKt;->PanelRow(Ljava/lang/String;Ljava/lang/String;ZLandroidx/compose/ui/graphics/vector/ImageVector;{F0}{C}II)V
    :done
    invoke-interface {{p1}}, {C}->endReplaceGroup()V
    return-void
.end method

.method public static modern({S}{C})V
    .registers 20
    move-object/from16 v0, p1
    const v1, 0x4d50560b
    invoke-interface {{v0, v1}}, {C}->startReplaceGroup(I)V
    invoke-static/range {{p0 .. p0}}, {H}->isMpv({S})Z
    move-result v0
    if-eqz v0, :done
    const-string v0, "音频同步"
    new-instance v1, {ROW}
    move-object/from16 v2, p0
    invoke-direct {{v1, v2}}, {ROW}-><init>({S})V
    const/4 v2, 0x0
    sget-object v3, Landroidx/compose/material/icons/Icons$Rounded;->INSTANCE:Landroidx/compose/material/icons/Icons$Rounded;
    invoke-static {{v3}}, Landroidx/compose/material/icons/rounded/AudiotrackKt;->getAudiotrack(Landroidx/compose/material/icons/Icons$Rounded;)Landroidx/compose/ui/graphics/vector/ImageVector;
    move-result-object v3
    sget-object v4, Lcom/github/tvbox/osc/mobile/ui/modern/ModernTileColors;->INSTANCE:Lcom/github/tvbox/osc/mobile/ui/modern/ModernTileColors;
    invoke-virtual {{v4}}, Lcom/github/tvbox/osc/mobile/ui/modern/ModernTileColors;->getRed-0d7_KjU()J
    move-result-wide v16
    invoke-static/range {{v16 .. v17}}, Landroidx/compose/ui/graphics/Color;->box-impl(J)Landroidx/compose/ui/graphics/Color;
    move-result-object v4
    const/4 v5, 0x0
    const-string v6, "MPV · ±50 ms / 归零 / 音频信息"
    const/4 v7, 0x0
    const/4 v8, 0x1
    const/4 v9, 0x0
    const/4 v10, 0x0
    const/4 v11, 0x0
    move-object/from16 v12, p1
    const v13, 0x6000006
    const/4 v14, 0x0
    const/16 v15, 0xea4
    invoke-static/range {{v0 .. v15}}, Lcom/github/tvbox/osc/mobile/ui/modern/ModernFieldsKt;->ModernCell-mN6n818(Ljava/lang/String;{F0}Landroidx/compose/ui/Modifier;Landroidx/compose/ui/graphics/vector/ImageVector;Landroidx/compose/ui/graphics/Color;Ljava/lang/String;Ljava/lang/String;ZZLandroidx/compose/ui/graphics/Color;ZLkotlin/jvm/functions/Function2;{C}III)V
    :done
    move-object/from16 v0, p1
    invoke-interface {{v0}}, {C}->endReplaceGroup()V
    return-void
.end method
'''

STUBS = {
    'com/github/tvbox/osc/mobile/data/PlayRequest.java': 'package com.github.tvbox.osc.mobile.data; public class PlayRequest {}',
    'com/github/tvbox/osc/player/MyVideoView.java': '''package com.github.tvbox.osc.player;
public class MyVideoView extends android.view.View { public MyVideoView(android.content.Context c){super(c);} }''',
    P+'PlayerSession.java': '''package com.github.tvbox.osc.mobile.ui.player;
public class PlayerSession {
 public com.github.tvbox.osc.player.MyVideoView getVideoView(){return null;}
 public int getPlayToken(){return 0;}
 public static com.github.tvbox.osc.mobile.data.PlayRequest access$getRequest$p(PlayerSession s){return null;}
}''',
    P+'MpvSubtitleHost.java': '''package com.github.tvbox.osc.mobile.ui.player;
public class MpvSubtitleHost { public static com.koreplay.player.mpv.MpvPlayer player(PlayerSession s){return null;} }''',
    'com/koreplay/player/mpv/MpvPlayer.java': '''package com.koreplay.player.mpv;
public class MpvPlayer { public void setAudioDelay(long value){} public long getAudioDelay(){return 0;}
 public String getAudioInfo(){return null;} public String getAudioError(){return null;} }''',
    'kotlin/Pair.java': '''package kotlin; public class Pair<A,B> { public Pair(A a,B b){} }''',
}


def compile_bridge(build):
    build.mkdir(parents=True, exist_ok=True)
    stub_src, stub_cls, classes = [build/x for x in ('stub-src','stub-classes','classes')]
    for directory in (stub_src, stub_cls, classes):
        if directory.exists(): shutil.rmtree(directory)
        directory.mkdir(parents=True)
    for name, text in STUBS.items():
        path = stub_src/name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text+'\n')
    run(['javac','--release','8','-encoding','UTF-8','-cp',ANDROID,'-d',stub_cls,*sorted(stub_src.rglob('*.java'))])
    stub_jar, bridge_jar = build/'stubs.jar', build/'bridge.jar'
    jar_tree(stub_cls, stub_jar)
    sources = sorted((PROJECT/'audio-host-src').rglob('*.java'))
    assert sources
    run(['javac','--release','8','-encoding','UTF-8','-cp',str(ANDROID)+':'+str(stub_jar),'-d',classes,*sources])
    jar_tree(classes, bridge_jar)
    with zipfile.ZipFile(bridge_jar) as z:
        assert all(n.startswith(P+'MpvAudioHost') for n in z.namelist()), 'Packaged ABI stub'
    run([D8,'--min-api','24','--lib',ANDROID,'--classpath',stub_jar,'--output',build,bridge_jar])
    generated = build/'smali'
    if generated.exists(): shutil.rmtree(generated)
    run(['baksmali','d','--jobs','2',build/'classes.dex','-o',generated])
    return {p.relative_to(generated).as_posix():p.read_text() for p in generated.rglob('*.smali')}


def validate_inputs(root):
    index = json.loads((root/'input/index.json').read_text())
    assert index['baselineSha256'] == BASELINE_APK
    for relative, digest in INPUTS.items():
        assert sha((root/'input'/relative).read_bytes()) == digest, 'Input drift: '+relative


def prepare(root):
    staged = {}
    for (relative, digest), fn in zip(BASE.items(), [patch_session,patch_classic,patch_modern,patch_identity]):
        current = (root/'smali'/relative).read_text()
        saved = root/'build/ui/baseline'/relative
        if sha(current.encode()) == digest:
            baseline = current
        elif saved.is_file() and sha(saved.read_bytes()) == digest:
            baseline = saved.read_text()
            if current != fn(baseline): raise ValueError('Drifted or partial audio patch: '+relative)
        else:
            raise ValueError('Not authenticated v9 smali: '+relative)
        patched = fn(baseline)
        assert declarations(patched) == declarations(baseline)
        staged[relative] = baseline, patched
    return staged


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--root',type=Path,default=ROOT)
    ap.add_argument('--check',action='store_true')
    ap.add_argument('--assemble',action='store_true')
    args = ap.parse_args()
    validate_inputs(args.root)
    staged = prepare(args.root)
    if args.check:
        print(json.dumps({'validated':list(staged),'marker':MARKER}))
        return
    helpers = compile_bridge(args.root/'build/ui/bridge')
    helpers[P+'MpvAudioRow.smali'] = ROW_SMALI
    annotation = 'com/android/tools/r8/annotations/LambdaMethod.smali'
    assert all(n.startswith(P+'MpvAudio') or n==annotation for n in helpers)
    if (args.root/'smali/ui'/annotation).exists() and annotation in helpers:
        assert (args.root/'smali/ui'/annotation).read_text() == helpers[annotation]
    subtitle_files = {p:sha(p.read_bytes()) for p in (args.root/'smali/ui'/P).glob('MpvSubtitle*.smali')}
    for relative,(baseline,patched) in staged.items():
        saved = args.root/'build/ui/baseline'/relative
        saved.parent.mkdir(parents=True,exist_ok=True)
        if not saved.exists(): saved.write_text(baseline)
        (args.root/'smali'/relative).write_text(patched)
    for relative,text in helpers.items():
        target = args.root/'smali/ui'/relative
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_text(text)
    assert prepare(args.root)==staged
    assert all(sha(p.read_bytes())==digest for p,digest in subtitle_files.items())
    outputs = {}
    if args.assemble:
        for part in ('ui','host2'):
            output = args.root/'build'/part/'classes.dex'
            output.parent.mkdir(parents=True,exist_ok=True)
            run(['smali','a','--jobs','2',args.root/'smali'/part,'-o',output])
            data = output.read_bytes()
            assert data.startswith(b'dex\n')
            outputs[part] = {'path':str(output),'sha256':sha(data),'bytes':len(data)}
        core = args.root/'build/core/classes.dex'
        core.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(args.root/'input/core/classes.dex',core)
        outputs['core'] = {'path':str(core),'sha256':sha(core.read_bytes()),'unchanged':True}
    report = {'baselineSha256':BASELINE_APK,'marker':MARKER,
        'files':{r:{'before':sha(a.encode()),'after':sha(b.encode())} for r,(a,b) in staged.items()},
        'helpers':sorted(helpers),'outputs':outputs,'preservedSubtitleHelpers':len(subtitle_files),
        'sources':{str(p.relative_to(PROJECT)):sha(p.read_bytes()) for p in (PROJECT/'audio-host-src').rglob('*.java')}}
    (args.root/'build/ui/host-audio.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))


if __name__=='__main__': main()
