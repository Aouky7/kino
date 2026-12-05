#!/usr/bin/env python3
"""Patch authenticated v8 host subtitle seams, compile bridge, assemble with two jobs.

No package metadata, adapter source, user preferences, manifest or signing edits.
Every original declaration and every non-MPV branch remains present.
"""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import zipfile
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
ROOT = Path('/tmp/rev-kore-subtitles')
ANDROID = Path('/root/android-sdk/platforms/android-37.0/android.jar')
D8 = Path('/root/android-sdk/build-tools/37.0.0/d8')
P = 'com/github/tvbox/osc/mobile/ui/player/'
S = 'L' + P + 'PlayerSession;'
H = 'L' + P + 'MpvSubtitleHost;'
ROW = 'L' + P + 'MpvSubtitleRow;'
K = 'L' + P + 'TrackKind;'
T = 'Lcom/github/tvbox/osc/player/TrackInfoBean;'
COMPOSER = 'Landroidx/compose/runtime/Composer;'
SIMPLE = 'Lcom/github/tvbox/osc/subtitle/widget/SimpleSubtitleView;'
MEDIA3 = 'L' + P + 'MobileSubtitleView;'
REQUEST = 'Lcom/github/tvbox/osc/mobile/data/PlayRequest;'
MARKER = 'kore-own-v9-mpv-subtitles'
BASE = {
    'ui/' + P + 'PlayerSession.smali': '6a6726b3595cff1633a70c55e2784b080e21112e1466098ea6318739c19c6f60',
    'ui/' + P + 'PlayerSheetsKt.smali': 'a61511ee9d8a3d5b23c47f2c5b23c78ee19f86454006313943ba739717769ae3',
    'host2/com/github/tvbox/osc/mobile/security/NativeIdentity.smali': '9f296e8789d891d4709ffb8a2cc8ffa215c64ba0fdaf2ab7b0b3def06b6ff02d',
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def method(text, signature):
    matches = list(re.finditer(r'^\.method [^\n]* ' + re.escape(signature) + r'\n.*?^\.end method', text, re.M | re.S))
    if len(matches) != 1:
        raise ValueError('Expected unique method: ' + signature)
    return matches[0].group()


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError('Anchor count ' + str(text.count(old)) + ': ' + old[:140])
    return text.replace(old, new, 1)


def inject_start(body, code):
    anchor = re.search(r'    \.registers \d+\n', body).group()
    return once(body, anchor, anchor + '\n' + code + '\n')


def patch_session(text):
    original = text
    changes = []
    def edit(sig, fn):
        nonlocal text
        old = method(text, sig)
        new = fn(old)
        changes.append((old, new))
        text = once(text, old, new)
    edit('bindSubtitle()V', lambda b: once(b,
        f'    invoke-direct {{p0}}, {S}->bindMpvTracks()V\n',
        f'''    invoke-direct {{p0}}, {S}->bindMpvTracks()V

    iget-object v0, p0, {S}->subtitleView:{SIMPLE}
    iget-object v1, p0, {S}->exoSubtitleView:{MEDIA3}
    iget-object v2, p0, {S}->request:{REQUEST}
    invoke-static {{p0, v0, v1, v2}}, {H}->bind({S}{SIMPLE}{MEDIA3}{REQUEST})Z
    move-result v0
    if-eqz v0, :mpv_subtitle_bind_fallback
    return-void
    :mpv_subtitle_bind_fallback
'''))
    edit('updateSubtitleVisibility()V', lambda b: inject_start(b, f'''    invoke-static {{p0}}, {H}->visibility({S})Z
    move-result v0
    if-eqz v0, :mpv_subtitle_visibility_fallback
    return-void
    :mpv_subtitle_visibility_fallback'''))
    for sig in ['clearSubtitleOutput()V', 'releasePlayer()V']:
        edit(sig, lambda b: inject_start(b, f'    invoke-static {{p0}}, {H}->clear({S})V'))
    edit('setSubtitleOn(Z)V', lambda b: inject_start(b,
        f'    invoke-static {{p0, p1}}, {H}->enabled({S}Z)V'))
    edit('setSubtitleDelay(J)V', lambda b: inject_start(b,
        f'    invoke-static {{p0, p1, p2}}, {H}->delay({S}J)V'))
    for sig, anchor in [
        ('applySubtitleColor(I)V', f'    invoke-virtual {{p0, p1}}, {S}->setSubtitleColor(I)V\n'),
        ('applySubtitleOffset(IZ)V', f'    invoke-virtual {{p0, p1}}, {S}->setSubtitleOffsetPercent(I)V\n'),
        ('setSubtitleTextSize(IZ)V', f'    invoke-virtual {{p0, p1}}, {S}->setSubtitleSize(I)V\n'),
        ('toggleSubtitleStroke()V', f'    invoke-virtual {{p0, v0}}, {S}->setSubtitleStroke(Ljava/lang/Boolean;)V\n')]:
        edit(sig, lambda b, a=anchor: once(b, a, a + f'\n    invoke-static {{p0}}, {H}->style({S})V\n'))
    # Replace the prior MPV-only no-op with selection before the generic pause/seek path.
    def selection(b):
        begin = b.index('    const-string v3, "mpv"')
        end = b.index('    :cond_20', begin)
        old = b[begin:end]
        assert 'if-ne p1, v3, :cond_20' in old and old.endswith('    return-void\n\n')
        new = f'''    invoke-static {{p0, p1, p2}}, {H}->select({S}{K}{T})Z
    move-result v3
    if-eqz v3, :cond_20
    return-void

'''
        return once(b, old, new)
    edit(f'selectTrack({K}{T})V', selection)
    def tracks(b):
        old = f'''    sget-object v1, {K}->Subtitle:{K}

    if-eq p1, v1, :cond_2e

'''
        b = once(b, old, '')
        old = '''    :cond_2e
    invoke-static {}, Lkotlin/collections/CollectionsKt__CollectionsKt;->emptyList()Ljava/util/List;

    move-result-object p0

    return-object p0

'''
        return once(b, old, '')
    edit(f'tracks({K})Ljava/util/List;', tracks)
    assert declarations(text) == declarations(original)
    # Reversibility also proves no instruction outside these small seams moved.
    restored = text
    for old, new in reversed(changes):
        restored = once(restored, new, old)
    assert restored == original
    return text


def patch_sheets(text):
    sig = f'SubtitleSheetContent({S}Lkotlin/jvm/functions/Function0;{COMPOSER}I)V'
    old = method(text, sig)
    anchor = '    :cond_5a\n'
    new = once(old, anchor, anchor + f'    invoke-static {{v0, v11}}, {ROW}->render({S}{COMPOSER})V\n\n')
    return once(text, old, new)


def patch_identity(text):
    return once(text, 'const-string v4, ".own-mpv-seeded"', 'const-string v4, "' + MARKER + '"')


def declarations(text):
    return {x for x in text.splitlines() if x.startswith(('.class ', '.super ', '.implements ', '.field ', '.method '))}


ROW_SMALI = f'''.class public final {ROW}
.super Ljava/lang/Object;
.implements Lkotlin/jvm/functions/Function0;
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

.method public static render({S}{COMPOSER})V
    .registers 11
    const v0, 0x4d505609
    invoke-interface {{p1, v0}}, {COMPOSER}->startReplaceGroup(I)V
    invoke-static {{p0}}, {H}->isMpv({S})Z
    move-result v0
    if-eqz v0, :done
    const-string v0, "MPV 外挂与双字幕"
    const-string v1, "字幕直链、文件、第二轨道、字体"
    const/4 v2, 0x0
    const/4 v3, 0x0
    new-instance v4, {ROW}
    invoke-direct {{v4, p0}}, {ROW}-><init>({S})V
    move-object v5, p1
    const/16 v6, 0x36
    const/16 v7, 0xc
    invoke-static/range {{v0 .. v7}}, L{P}PlayerPanelKt;->PanelRow(Ljava/lang/String;Ljava/lang/String;ZLandroidx/compose/ui/graphics/vector/ImageVector;Lkotlin/jvm/functions/Function0;{COMPOSER}II)V
    :done
    invoke-interface {{p1}}, {COMPOSER}->endReplaceGroup()V
    return-void
.end method
'''

# Compilation-only ABI snapshots; never packaged into the UI DEX.
STUBS = {
'com/github/tvbox/osc/mobile/bootstrap/CapabilityBootstrap.java': '''package com.github.tvbox.osc.mobile.bootstrap;
public class CapabilityBootstrap { public static boolean hasCapability(String s) { return false; } }''',
'com/github/tvbox/osc/mobile/data/PlayRequest.java': '''package com.github.tvbox.osc.mobile.data;
public class PlayRequest { public String getSubtitle() { return null; } }''',
'com/github/tvbox/osc/player/MyVideoView.java': '''package com.github.tvbox.osc.player;
public class MyVideoView extends android.view.View {
 public MyVideoView(android.content.Context c) { super(c); }
 public xyz.doikki.videoplayer.player.AbstractPlayer getMediaPlayer() { return null; }
}''',
'com/github/tvbox/osc/subtitle/widget/SimpleSubtitleView.java': '''package com.github.tvbox.osc.subtitle.widget;
public class SimpleSubtitleView extends android.widget.TextView {
 public SimpleSubtitleView(android.content.Context c) { super(c); }
 public void bindToMediaPlayer(xyz.doikki.videoplayer.player.AbstractPlayer p) {}
 public void destroy() {}
}''',
P+'MobileSubtitleView.java': '''package com.github.tvbox.osc.mobile.ui.player;
public class MobileSubtitleView extends android.view.View {
 public MobileSubtitleView(android.content.Context c) { super(c); } public void clear() {}
}''',
P+'TrackKind.java': '''package com.github.tvbox.osc.mobile.ui.player;
public enum TrackKind { Audio, Video, Subtitle }''',
P+'PlayerSession.java': '''package com.github.tvbox.osc.mobile.ui.player;
public class PlayerSession {
 public com.github.tvbox.osc.player.MyVideoView getVideoView() { return null; }
 public int getSubtitleSize() { return 24; } public int getSubtitleColor() { return 0; }
 public int getSubtitleOffsetPercent() { return 0; } public Boolean getSubtitleStroke() { return true; }
 public boolean getSubtitleOn() { return true; } public void setSubtitleOn(boolean value) {}
 public void setSubtitleDelay(long value) {}
 public java.util.List<com.github.tvbox.osc.player.TrackInfoBean> tracks(TrackKind k) { return null; }
}''',
'com/koreplay/player/mpv/MpvPlayer.java': '''package com.koreplay.player.mpv;
public class MpvPlayer extends xyz.doikki.videoplayer.player.AbstractPlayer {
 public void setSubtitlePath(String s) {} public void setSubtitleEnabled(boolean b) {}
 public void setSubtitleDelay(long ms) {} public void setSubtitleStyle(float s,int c,float w,float p) {}
 public void selectTrack(int kind,int id) {} public void selectSecondarySubtitle(int id) {}
 public int getSubtitleId() { return -1; } public int getSecondarySubtitleId() { return -1; }
 public String getSubtitleError() { return null; } public void setSubtitleFont(String family) {}
 public void clearSubtitleStyle() {}
}''',
'xyz/doikki/videoplayer/player/AbstractPlayer.java': '''package xyz.doikki.videoplayer.player;
public class AbstractPlayer {}''',
'com/github/tvbox/osc/player/TrackInfoBean.java': '''package com.github.tvbox.osc.player;
public class TrackInfoBean { public int trackId; public String name; public String language; }''',
}


def run(args):
    subprocess.run([str(a) for a in args], check=True)


def jar_tree(tree, output):
    with zipfile.ZipFile(output, 'w', zipfile.ZIP_DEFLATED) as z:
        for p in sorted(tree.rglob('*.class')):
            z.write(p, p.relative_to(tree).as_posix())


def compile_bridge(build):
    build.mkdir(parents=True, exist_ok=True)
    stub_src, stub_cls, classes = [build / x for x in ('stub-src', 'stub-classes', 'classes')]
    for p in (stub_cls, classes):
        if p.exists(): shutil.rmtree(p)
        p.mkdir(parents=True)
    for name, text in STUBS.items():
        p = stub_src / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text + '\n')
    run(['javac', '--release', '8', '-encoding', 'UTF-8', '-cp', ANDROID,
         '-d', stub_cls, *sorted(stub_src.rglob('*.java'))])
    stub_jar, source_jar = build/'stubs.jar', build/'bridge.jar'
    jar_tree(stub_cls, stub_jar)
    sources = sorted((PROJECT/'subtitle-host-src').rglob('*.java'))
    assert sources
    run(['javac', '--release', '8', '-encoding', 'UTF-8', '-cp', str(ANDROID)+':'+str(stub_jar),
         '-d', classes, *sources])
    jar_tree(classes, source_jar)
    with zipfile.ZipFile(source_jar) as z:
        assert all(n.startswith(P+'MpvSubtitleHost') for n in z.namelist()), 'Unexpected packaged stub'
    run([D8, '--min-api', '24', '--lib', ANDROID, '--classpath', stub_jar, '--output', build, source_jar])
    generated = build/'smali'
    if generated.exists(): shutil.rmtree(generated)
    run(['baksmali', 'd', '--jobs', '2', build/'classes.dex', '-o', generated])
    return {p.relative_to(generated).as_posix(): p.read_text() for p in generated.rglob('*.smali')}


def prepare(root):
    transformers = [patch_session, patch_sheets, patch_identity]
    staged = {}
    for (relative, digest), fn in zip(BASE.items(), transformers):
        path = root/'smali'/relative
        current = path.read_text()
        saved = root/'build/ui/baseline'/relative
        if sha(current.encode()) == digest:
            baseline = current
        elif saved.is_file() and sha(saved.read_bytes()) == digest:
            baseline = saved.read_text()
            if current != fn(baseline):
                raise ValueError('Drifted or partial subtitle patch: ' + relative)
        else:
            raise ValueError('Not authenticated v8 smali: ' + relative)
        patched = fn(baseline)
        assert declarations(baseline) == declarations(patched)
        staged[relative] = (baseline, patched)
    return staged


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--root', type=Path, default=ROOT)
    ap.add_argument('--check', action='store_true', help='Validate anchors/idempotent postimages without writes')
    ap.add_argument('--assemble', action='store_true')
    args = ap.parse_args()
    staged = prepare(args.root)
    if args.check:
        print(json.dumps({'validated': list(staged), 'marker': MARKER}))
        return
    helpers = compile_bridge(args.root/'build/ui/bridge')
    helpers[P+'MpvSubtitleRow.smali'] = ROW_SMALI
    # Only helper names owned by this patch may be introduced or replaced.
    annotation = 'com/android/tools/r8/annotations/LambdaMethod.smali'
    assert all(n.startswith(P+'MpvSubtitle') or n == annotation for n in helpers)
    if (args.root/'smali/ui'/annotation).exists():
        assert (args.root/'smali/ui'/annotation).read_text() == helpers[annotation]
    for relative, (baseline, patched) in staged.items():
        saved = args.root/'build/ui/baseline'/relative
        saved.parent.mkdir(parents=True, exist_ok=True)
        if not saved.exists(): saved.write_text(baseline)
        (args.root/'smali'/relative).write_text(patched)
    for relative, text in helpers.items():
        target = args.root/'smali/ui'/relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text)
    assert prepare(args.root) == staged
    outputs = {}
    if args.assemble:
        # Sequential DEX assembly; each assembler uses at most two worker jobs.
        for part in ('ui', 'host2'):
            out = args.root/'build'/part/'classes.dex'
            out.parent.mkdir(parents=True, exist_ok=True)
            run(['smali', 'a', '--jobs', '2', args.root/'smali'/part, '-o', out])
            data = out.read_bytes()
            assert data.startswith(b'dex\n')
            outputs[part] = {'path': str(out), 'sha256': sha(data), 'bytes': len(data)}
        core = args.root/'build/core/classes.dex'
        core.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(args.root/'input/core/classes.dex', core)
        outputs['core'] = {'path': str(core), 'sha256': sha(core.read_bytes()), 'unchanged': True}
    report = {'marker': MARKER, 'files': {r: {'before': sha(a.encode()), 'after': sha(b.encode())}
        for r, (a, b) in staged.items()}, 'helpers': sorted(helpers), 'outputs': outputs,
        'sources': {str(p.relative_to(PROJECT)): sha(p.read_bytes())
                    for p in (PROJECT/'subtitle-host-src').rglob('*.java')}}
    (args.root/'build/ui/host-subtitles.json').write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
