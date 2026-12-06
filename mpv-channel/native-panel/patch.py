#!/usr/bin/env python3
"""Add a native audio-sync page to authenticated standalone UI 1.0.22 only."""
import argparse
import json
from pathlib import Path
import re
import shutil
import sys
import zipfile

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
sys.path.insert(0, str(PROJECT / 'host'))
import patch_audio
from patch_subtitles import ANDROID, D8, jar_tree, method, once, run, sha

WORK = Path('/tmp/rev-kore-native-panel')
DEX_SHA = '23432797d0b42b16b7484ae88d10acb74b47b4e89632e46aeeef0df77a6b050b'
BASE_SMALI = {
    'PlayerSheet.smali': 'e1339cf0fd93300d44cfdba32c20118e555138725cdb6de83113c363ba6aad8c',
    'PlayerSheetsKt.smali': 'dd2cf36ab8d3edc6d33b5f00b823b9dd911901ce6a1790d3f807d75f406b0bf7',
    'PlayerSettingsSheetKt.smali': '987433d3d0f214bb643a2df51e8098ce367d8fdaddcdd8262eeedd459a40b92f',
    'ModernPlayerSettingsKt.smali': 'fef84f324afa8254e901dde9727d029296963afe04b84a77cc3629a6e124282f',
}
P = patch_audio.P
S, C, F0 = patch_audio.S, patch_audio.C, patch_audio.F0
F1 = 'Lkotlin/jvm/functions/Function1;'
SHEET = 'L' + P + 'PlayerSheet;'
ROW = 'L' + P + 'MpvNativeAudioRow;'
PANEL = 'L' + P + 'MpvNativeAudioPanel;'
ACTION = 'L' + P + 'MpvNativeAudioAction;'


def patch_sheet(text):
    text = once(text, '# static fields\n', '# static fields\n.field public static final enum MpvAudioSync:' + SHEET + '\n\n')
    sig = '$values()[' + SHEET
    old = method(text, sig)
    new = once(old, '.registers 18', '.registers 19')
    new = once(new, '    filled-new-array/range {v1 .. v17}, [' + SHEET,
               '    sget-object v18, ' + SHEET + '->MpvAudioSync:' + SHEET + '\n\n'
               '    filled-new-array/range {v1 .. v18}, [' + SHEET)
    text = once(text, old, new)
    anchor = '    invoke-static {}, ' + SHEET + '->$values()[' + SHEET
    return once(text, anchor, f'''    new-instance v0, {SHEET}
    const-string v1, "MpvAudioSync"
    const/16 v2, 0x11
    invoke-direct {{v0, v1, v2}}, {SHEET}-><init>(Ljava/lang/String;I)V
    sput-object v0, {SHEET}->MpvAudioSync:{SHEET}

''' + anchor)


def patch_dispatch(text):
    # The existing trace/shouldExecute path and all seventeen old switch cases stay intact.
    candidates = [m.group() for m in re.finditer(r'^\.method .*?^\.end method', text, re.M | re.S)
                  if m.group().splitlines()[0].startswith('.method public static $r8$lambda$gJq6GCOUMW-znmUwi2ds52vnP7Y(')]
    if len(candidates) != 1:
        raise ValueError('Expected one native sheet dispatcher')
    old = candidates[0]
    anchor = '    :cond_25\n'
    new = once(old, anchor, anchor + f'''    sget-object v0, {SHEET}->MpvAudioSync:{SHEET}
    move-object/from16 v1, p0
    if-ne v0, v1, :native_audio_fallback
    const v0, 0x4d505620
    invoke-interface {{v10, v0}}, {C}->startReplaceGroup(I)V
    move-object/from16 v0, p3
    move-object/from16 v1, p1
    move-object/from16 v2, p5
    move-object/from16 v3, p4
    move/from16 v4, p2
    move/from16 v5, p6
    move-object v6, v10
    invoke-static/range {{v0 .. v6}}, {PANEL}->render({S}{F0}{F1}Landroidx/compose/ui/unit/Dp;ZZ{C})V
    invoke-interface {{v10}}, {C}->endReplaceGroup()V
    goto/16 :goto_5b1
    :native_audio_fallback
''')
    return once(text, old, new)


def patch_entry(text, modern=False):
    name, composer = ('modern', 'v15') if modern else ('classic', 'v9')
    return once(text, f'invoke-static {{v0, {composer}}}, {patch_audio.ROW}->{name}({S}{C})V',
                f'invoke-static {{v0, v1, v2, {composer}}}, {ROW}->{name}({S}{F0}{F1}{C})V')


def row_smali():
    original = patch_audio.ROW_SMALI
    classic = method(original, f'classic({S}{C})V')
    classic = classic.replace(f'classic({S}{C})V', f'classic({S}{F0}{F1}{C})V')
    classic = classic.replace('.registers 11', '.registers 13')
    classic = re.sub(r'\bp1\b', 'p3', classic)
    classic = once(classic, f'''    new-instance v4, {patch_audio.ROW}
    invoke-direct {{v4, p0}}, {patch_audio.ROW}-><init>({S})V''', f'''    new-instance v4, {ACTION}
    const/4 v8, 0x0
    invoke-direct {{v4, p1, p2, v8}}, {ACTION}-><init>({F0}{F1}Z)V''')
    modern = method(original, f'modern({S}{C})V')
    modern = modern.replace(f'modern({S}{C})V', f'modern({S}{F0}{F1}{C})V')
    modern = modern.replace('.registers 20', '.registers 22')
    modern = re.sub(r'\bp1\b', 'p3', modern)
    modern = once(modern, f'''    new-instance v1, {patch_audio.ROW}
    move-object/from16 v2, p0
    invoke-direct {{v1, v2}}, {patch_audio.ROW}-><init>({S})V''', f'''    new-instance v1, {ACTION}
    move-object/from16 v2, p1
    move-object/from16 v3, p2
    const/4 v4, 0x0
    invoke-direct {{v1, v2, v3, v4}}, {ACTION}-><init>({F0}{F1}Z)V''')
    return f'.class public final {ROW}\n.super Ljava/lang/Object;\n\n' + classic + '\n\n' + modern + '\n'


STUBS = dict(patch_audio.STUBS)
STUBS.update({
    'kotlin/Unit.java': 'package kotlin; public final class Unit { public static final Unit INSTANCE=new Unit(); }',
    'kotlin/jvm/functions/Function0.java': 'package kotlin.jvm.functions; public interface Function0<R> { R invoke(); }',
    'kotlin/jvm/functions/Function1.java': 'package kotlin.jvm.functions; public interface Function1<P,R> { R invoke(P p); }',
    'androidx/compose/runtime/State.java': 'package androidx.compose.runtime; public interface State<T> { T getValue(); }',
    'androidx/compose/runtime/MutableState.java': 'package androidx.compose.runtime; public interface MutableState<T> extends State<T> { void setValue(T value); }',
    'androidx/compose/runtime/SnapshotMutationPolicy.java': 'package androidx.compose.runtime; public interface SnapshotMutationPolicy<T> {}',
    'androidx/compose/runtime/SnapshotStateKt.java': '''package androidx.compose.runtime;
public class SnapshotStateKt { public static <T> MutableState<T> mutableStateOf$default(T value,SnapshotMutationPolicy<T> policy,int mask,Object marker){return null;} }''',
    'androidx/compose/runtime/DisposableEffectScope.java': 'package androidx.compose.runtime; public final class DisposableEffectScope {}',
    'androidx/compose/runtime/DisposableEffectResult.java': 'package androidx.compose.runtime; public interface DisposableEffectResult { void dispose(); }',
    P + 'PlayerSheet.java': 'package com.github.tvbox.osc.mobile.ui.player; public enum PlayerSheet { Settings, MpvAudioSync }',
    P + 'MpvAudioHost.java': '''package com.github.tvbox.osc.mobile.ui.player;
public class MpvAudioHost {
 static class State { final com.koreplay.player.mpv.MpvPlayer player=null; }
 static State state(PlayerSession s){return null;} static boolean current(PlayerSession s,State b){return false;}
 static boolean adjust(PlayerSession s,State b,int step,boolean reset){return false;}
 static String info(com.koreplay.player.mpv.MpvPlayer p){return null;} static String headline(State b){return null;}
}''',
})


def compile_bridge(build):
    build.mkdir(parents=True, exist_ok=True)
    stub_src, stub_cls, classes = [build / x for x in ('stub-src', 'stub-classes', 'classes')]
    for directory in (stub_src, stub_cls, classes):
        if directory.exists(): shutil.rmtree(directory)
        directory.mkdir(parents=True)
    for name, text in STUBS.items():
        path = stub_src / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text + '\n')
    run(['javac', '--release', '8', '-encoding', 'UTF-8', '-cp', ANDROID, '-d', stub_cls,
         *sorted(stub_src.rglob('*.java'))])
    stub_jar, bridge_jar = build / 'stubs.jar', build / 'bridge.jar'
    jar_tree(stub_cls, stub_jar)
    sources = sorted((HERE / 'src').rglob('*.java'))
    run(['javac', '--release', '8', '-encoding', 'UTF-8', '-cp', str(ANDROID) + ':' + str(stub_jar),
         '-d', classes, *sources])
    jar_tree(classes, bridge_jar)
    with zipfile.ZipFile(bridge_jar) as archive:
        assert all(n.startswith(P + 'MpvNativeAudio') for n in archive.namelist()), 'Packaged ABI stub'
    run([D8, '--min-api', '24', '--lib', ANDROID, '--classpath', stub_jar, '--output', build, bridge_jar])
    generated = build / 'smali'
    if generated.exists(): shutil.rmtree(generated)
    run(['baksmali', 'd', '--jobs', '2', build / 'classes.dex', '-o', generated])
    return {p.relative_to(generated).as_posix(): p.read_text() for p in generated.rglob('*.smali')}


PATCHES = {
    'PlayerSheet.smali': patch_sheet,
    'PlayerSheetsKt.smali': patch_dispatch,
    'PlayerSettingsSheetKt.smali': patch_entry,
    'ModernPlayerSettingsKt.smali': lambda text: patch_entry(text, modern=True),
}


def prepare(work):
    if sha((work / 'input/ui/classes.dex').read_bytes()) != DEX_SHA:
        raise ValueError('Not authenticated standalone UI 1.0.22 DEX')
    staged = {}
    for name, patch in PATCHES.items():
        path = work / 'smali/ui' / P / name
        backup = work / 'build/baseline' / name
        baseline = backup.read_text() if backup.exists() else path.read_text()
        if sha(baseline.encode()) != BASE_SMALI[name]:
            raise ValueError('Not authenticated UI 1.0.22 smali: ' + name)
        candidate = patch(baseline)
        current = path.read_text()
        if current not in (baseline, candidate):
            raise ValueError('Drifted or partial native-panel patch: ' + name)
        staged[name] = baseline, candidate
    return staged


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work', type=Path, default=WORK)
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--assemble', action='store_true')
    args = parser.parse_args()
    staged = prepare(args.work)
    if not args.check:
        helpers = compile_bridge(args.work / 'build/bridge')
        helpers[P + 'MpvNativeAudioPanel.smali'] = (HERE / 'smali/MpvNativeAudioPanel.smali').read_text()
        helpers[P + 'MpvNativeAudioRow.smali'] = row_smali()
        assert all(n.startswith(P + 'MpvNativeAudio') or n == 'com/android/tools/r8/annotations/LambdaMethod.smali' for n in helpers)
        for name, (baseline, candidate) in staged.items():
            backup = args.work / 'build/baseline' / name
            backup.parent.mkdir(parents=True, exist_ok=True)
            if not backup.exists(): backup.write_text(baseline)
            (args.work / 'smali/ui' / P / name).write_text(candidate)
        for name, text in helpers.items():
            path = args.work / 'smali/ui' / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
        if args.assemble:
            output = args.work / 'build/ui/classes.dex'
            output.parent.mkdir(parents=True, exist_ok=True)
            run(['smali', 'a', '--jobs', '2', args.work / 'smali/ui', '-o', output])
    print(json.dumps({'baselineDexSha256': DEX_SHA, 'changedClasses': list(staged),
                      'audioBackendChanged': False, 'hostApkChanged': False,
                      'deviceTestsExecuted': False, 'checkOnly': args.check}, ensure_ascii=False))


if __name__ == '__main__':
    main()
