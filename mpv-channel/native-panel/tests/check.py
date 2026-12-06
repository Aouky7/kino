#!/usr/bin/env python3
"""Native-panel patch isolation and real production bridge JVM checks (no device)."""
import ast
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parents[1]
PROJECT = HERE.parent
spec = importlib.util.spec_from_file_location('native_audio_patch', HERE / 'patch.py')
patch = importlib.util.module_from_spec(spec)
spec.loader.exec_module(patch)


class NativePanelChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.staged = patch.prepare(patch.WORK)

    def test_only_four_existing_classes_and_targeted_methods_change(self):
        expected = {
            'PlayerSheet.smali': {'$values()', '<clinit>()'},
            'PlayerSheetsKt.smali': {'$r8$lambda$gJq6GCOUMW-znmUwi2ds52vnP7Y('},
            'PlayerSettingsSheetKt.smali': {'PlayerSettingsPanel_fPzlwME$lambda$5$1('},
            'ModernPlayerSettingsKt.smali': {'ModernSettingsRoot_hAhCLxo$lambda$0$4('},
        }
        self.assertEqual(set(self.staged), set(expected))
        for name, (before, after) in self.staged.items():
            old = re.findall(r'^\.method .*?^\.end method', before, re.M | re.S)
            new = re.findall(r'^\.method .*?^\.end method', after, re.M | re.S)
            self.assertEqual(len(old), len(new))
            changed = []
            for a, b in zip(old, new):
                self.assertEqual(a.splitlines()[0], b.splitlines()[0])
                if a != b: changed.append(a.splitlines()[0])
            self.assertEqual(len(changed), len(expected[name]))
            for prefix in expected[name]: self.assertTrue(any(prefix in sig for sig in changed), prefix)

    def test_enum_append_keeps_old_ordinals_and_all_fallback_paths(self):
        old, new = self.staged['PlayerSheet.smali']
        clinit = patch.method(old, '<clinit>()V')
        updated = patch.method(new, '<clinit>()V')
        anchor = '    new-instance v0, ' + patch.SHEET + '\n    const-string v1, "MpvAudioSync"'
        start = updated.index(anchor)
        end = updated.index('    invoke-static {}, ' + patch.SHEET + '->$values()', start)
        self.assertEqual(updated[:start] + updated[end:], clinit)
        self.assertIn('const/16 v2, 0x11', updated[start:end])
        self.assertIn('filled-new-array/range {v1 .. v18}', new)
        old, new = self.staged['PlayerSheetsKt.smali']
        start = new.index('    sget-object v0, ' + patch.SHEET + '->MpvAudioSync:')
        end = new.index('    :native_audio_fallback\n', start) + len('    :native_audio_fallback\n')
        self.assertEqual(new[:start] + new[end:], old)
        self.assertIn('goto/16 :goto_5b1', new[start:end])

    def test_both_entrypoints_preserve_native_rows_and_mpv_gate(self):
        for name, renderer, composer in [('PlayerSettingsSheetKt.smali', 'classic', 'v9'),
                                        ('ModernPlayerSettingsKt.smali', 'modern', 'v15')]:
            old, new = self.staged[name]
            self.assertEqual(new.replace(
                f'invoke-static {{v0, v1, v2, {composer}}}, {patch.ROW}->{renderer}({patch.S}{patch.F0}{patch.F1}{patch.C})V',
                f'invoke-static {{v0, {composer}}}, {patch.patch_audio.ROW}->{renderer}({patch.S}{patch.C})V'), old)
        rows = patch.row_smali()
        self.assertEqual(rows.count('->isMpv('), 2)
        self.assertIn('->PanelRow(', rows)
        self.assertIn('->ModernCell-mN6n818(', rows)
        self.assertNotIn('->show(', rows)

    def test_native_content_no_window_color_or_new_dimensions(self):
        panel = (HERE / 'smali/MpvNativeAudioPanel.smali').read_text()
        for method in ['PlayerPanel-vVIl1s8', 'PanelRow', 'PanelSection', 'PanelInfo', 'PanelDivider']:
            self.assertIn('->' + method + '(', panel)
        self.assertIn('const v11, 0x30000006', panel)
        self.assertIn('const/16 v12, 0x26', panel)
        for token in ['AlertDialog', 'TextView', 'ScrollView', '0xff', 'textColor', 'colorAccent', 'setAudioDelay']:
            self.assertNotIn(token, panel)
        # Dynamic snapshot values are not marked static (only the static label has flag6).
        self.assertIn('const/4 v3, 0x6', panel)
        self.assertIn('EffectsKt;->DisposableEffect(', panel)
        self.assertIn('const-string v0, "声音提前"', panel)
        self.assertIn('const-string v0, "声音延后"', panel)
        self.assertIn('const-string v0, "归零"', panel)

    def test_visibility_inline_and_all_new_compose_group_paths(self):
        panel = (HERE / 'smali/MpvNativeAudioPanel.smali').read_text()
        render = patch.method(panel, 'render(' + patch.S + patch.F0 + patch.F1 + 'Landroidx/compose/ui/unit/Dp;ZZ' + patch.C + ')V')
        self.assertIn('move/from16 v6, p4', render, 'visible=false must be forwarded, not forced on')
        self.assertIn('move-object/from16 v4, p3', render, 'Native top offset stays in the same slot')
        self.assertIn('move/from16 v0, p5', render, 'Only inline chooses the existing height helper')
        for body in re.findall(r'^\.method .*?^\.end method', panel + patch.row_smali(), re.M | re.S):
            lines = [line.strip() for line in body.splitlines() if line.strip()]
            labels = {line: i for i, line in enumerate(lines) if line.startswith(':')}
            pending, seen, exits = [(0, 0)], set(), 0
            while pending:
                index, depth = pending.pop()
                if (index, depth) in seen: continue
                seen.add((index, depth))
                self.assertLess(index, len(lines))
                line = lines[index]
                if '->startReplaceGroup(' in line: depth += 1
                if '->endReplaceGroup()' in line: depth -= 1
                self.assertGreaterEqual(depth, 0, body.splitlines()[0])
                if line.startswith('return'):
                    self.assertEqual(depth, 0, body.splitlines()[0])
                    exits += 1
                    continue
                if line.startswith('if-'):
                    pending.append((labels[line.rsplit(',', 1)[1].strip()], depth))
                if line.startswith('goto'):
                    pending.append((labels[line.split()[-1]], depth))
                else:
                    pending.append((index + 1, depth))
            self.assertGreater(exits, 0)

    def test_repeat_apply_and_partial_drift(self):
        with tempfile.TemporaryDirectory(dir=patch.WORK / 'build', prefix='native-patch-check-') as name:
            root = Path(name)
            (root / 'input/ui').mkdir(parents=True)
            (root / 'input/ui/classes.dex').write_bytes((patch.WORK / 'input/ui/classes.dex').read_bytes())
            for name, (old, new) in self.staged.items():
                path = root / 'smali/ui' / patch.P / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(old)
            self.assertEqual(patch.prepare(root), self.staged)
            for name, (old, new) in self.staged.items():
                backup = root / 'build/baseline' / name
                backup.parent.mkdir(parents=True, exist_ok=True)
                backup.write_text(old)
                (root / 'smali/ui' / patch.P / name).write_text(new)
            self.assertEqual(patch.prepare(root), self.staged)
            path = root / 'smali/ui' / patch.P / 'PlayerSheet.smali'
            path.write_text(path.read_text().replace('MpvAudioSync', 'LostPage', 1))
            with self.assertRaisesRegex(ValueError, 'Drifted or partial'): patch.prepare(root)

    def test_actual_bridge_navigation_steps_readback_dispose_and_stale_binding(self):
        # Reuse the existing Android fixtures, not a second implementation of the audio backend.
        tree = ast.parse((PROJECT / 'tests/host_audio_check.py').read_text())
        call = next(n for n in ast.walk(tree) if isinstance(n, ast.Call)
                    and isinstance(n.func, ast.Attribute) and n.func.attr == 'update'
                    and n.args and isinstance(n.args[0], ast.Dict))
        fixtures = eval(compile(ast.Expression(call.args[0]), '<existing audio fixtures>', 'eval'), {'patch': patch.patch_audio})
        stubs = dict(patch.STUBS)
        stubs.update(fixtures)
        stubs['android/widget/LinearLayout.java'] = stubs['android/widget/LinearLayout.java'].replace(
            'public static final int VERTICAL=1;', 'public static final int VERTICAL=1,HORIZONTAL=0;')
        stubs.pop(patch.P + 'AudioHostTest.java')
        stubs.pop(patch.P + 'MpvAudioHost.java')
        stubs['androidx/compose/runtime/SnapshotStateKt.java'] = '''package androidx.compose.runtime;
public class SnapshotStateKt {
 public static class Value<T> implements MutableState<T> { T value; public int updates;
  Value(T v){value=v;} public T getValue(){return value;} public void setValue(T v){value=v;updates++;} }
 public static <T> MutableState<T> mutableStateOf$default(T value,SnapshotMutationPolicy<T> p,int mask,Object marker){return new Value<T>(value);}
}'''
        stubs[patch.P + 'NativePanelTest.java'] = r'''package com.github.tvbox.osc.mobile.ui.player;
import android.os.Handler;
import androidx.compose.runtime.DisposableEffectScope;
import androidx.compose.runtime.SnapshotStateKt;
import java.util.*;
import kotlin.Unit;
import kotlin.jvm.functions.Function0;
import kotlin.jvm.functions.Function1;
public class NativePanelTest {
 static int checks;
 static void check(boolean yes,String message){checks++;if(!yes)throw new AssertionError(message);}
 static class Close implements Function0<Unit> {int calls;public Unit invoke(){calls++;return Unit.INSTANCE;}}
 public static void main(String[] args) {
  List<String> navigation=new ArrayList<>();
  Function0<Unit> close=()->{navigation.add("dismiss");return Unit.INSTANCE;};
  Function1<PlayerSheet,Unit> route=sheet->{navigation.add(sheet.name());return Unit.INSTANCE;};
  new MpvNativeAudioAction(close,route,false).invoke();
  check(navigation.equals(Arrays.asList("dismiss","MpvAudioSync")),"Entry uses existing dismiss-then-open ordering");
  navigation.clear();new MpvNativeAudioAction(close,route,true).invoke();
  check(navigation.equals(Arrays.asList("Settings")),"Header back navigates to settings, without closing callback");
  PlayerSession s=new PlayerSession();Close dismissed=new Close();
  MpvNativeAudioState panel=new MpvNativeAudioState(s,dismissed);
  check(panel.snapshot.getValue().length==6 && panel.snapshot.getValue()[0].startsWith("未知"),"Unknown is not fabricated as zero");
  panel.invoke(new DisposableEffectScope());
  check(Handler.pending.size()==1,"One composition-owned refresh");
  panel.invoke(new DisposableEffectScope());check(Handler.pending.size()==1,"Idempotent effect start");
  panel.later.invoke();panel.later.invoke();
  check(s.player.requested==100 && s.player.actual==0,"Rapid clicks use requested base before readback");
  check(panel.snapshot.getValue()[0].startsWith("未知") && panel.snapshot.getValue()[1].contains("+100 ms"),"Pending request distinct from confirmation");
  panel.earlier.invoke();check(s.player.requested==50,"Earlier preserves negative50ms sign");
  s.player.actual=50;
  s.player.info="源音频：编码：aac；采样率：48000 Hz；声道：5.1（6 声道）；格式：floatp\nMPV输出参数：后端：audiotrack；采样率：44100 Hz；声道：stereo（2 声道）；格式：s16\n音频延迟：50 ms；音调校正（MPV）：开启";
  Handler.tick();String[] value=panel.snapshot.getValue();
  check(value[0].equals("50 ms"),"Confirmed delay displayed");
  check(value[2].startsWith("编码：aac") && value[2].contains("48000"),"Source fields preserved");
  check(value[3].startsWith("后端：audiotrack") && value[3].contains("44100"),"Output fields distinct from source");
  check(value[4].equals("开启"),"Pitch is readback only");
  Handler.tick();check(panel.snapshot.getValue()==value,"Unchanged readback does not recompose");
  panel.reset.invoke();check(s.player.requested==0 && panel.snapshot.getValue()[0].equals("50 ms"),"Reset request is immediate; confirmed value remains truthful");
  for(int i=0;i<300;i++)panel.later.invoke();check(s.player.requested==10000,"Positive cap retained");
  for(int i=0;i<500;i++)panel.earlier.invoke();check(s.player.requested==-10000,"Negative cap retained");
  s.player.error="Audio delay rejected (-4)";Handler.tick();
  check(panel.snapshot.getValue()[5].contains("rejected"),"Native failure remains visible");
  panel.dispose();int writes=s.player.writes;panel.later.invoke();Handler.tick();
  check(Handler.pending.isEmpty() && s.player.writes==writes,"Dispose cancels refresh and stale actions");
  check(dismissed.calls==0,"Normal disposal does not navigate");
  panel=new MpvNativeAudioState(s,dismissed);panel.invoke(new DisposableEffectScope());
  s.request=new com.github.tvbox.osc.mobile.data.PlayRequest();Handler.tick();
  check(Handler.pending.isEmpty() && dismissed.calls==1,"Source change closes old panel and cancels polling");
  writes=s.player.writes;panel.reset.invoke();check(s.player.writes==writes,"Old source callback performs no write");
  panel=new MpvNativeAudioState(s,dismissed);panel.invoke(new DisposableEffectScope());s.token++;Handler.tick();
  check(dismissed.calls==2 && Handler.pending.isEmpty(),"Play token invalidates observer");
  panel=new MpvNativeAudioState(s,dismissed);panel.invoke(new DisposableEffectScope());s.player=new com.koreplay.player.mpv.MpvPlayer();Handler.tick();
  check(dismissed.calls==3 && Handler.pending.isEmpty(),"Player replacement invalidates observer");
  panel=new MpvNativeAudioState(s,dismissed);panel.invoke(new DisposableEffectScope());s.mpv=false;Handler.tick();
  check(dismissed.calls==4 && Handler.pending.isEmpty(),"EXO/IJK switch closes MPV-only observer");
  panel=new MpvNativeAudioState(s,dismissed);panel.invoke(new DisposableEffectScope());
  check(dismissed.calls==5 && Handler.pending.isEmpty(),"Null binding does not crash or poll");
  System.out.println("NATIVE_PANEL_JVM_PASS checks="+checks);
 }
}'''
        jar = patch.WORK / 'build/bridge/bridge.jar'
        self.assertTrue(jar.exists(), 'Compile native bridge first')
        with tempfile.TemporaryDirectory(dir=patch.WORK / 'build', prefix='native-jvm-check-') as name:
            root = Path(name)
            for name, text in stubs.items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text)
            classes = root / 'classes'
            classes.mkdir()
            cp = str(jar) + ':' + str(patch.ANDROID)
            original_bridge = PROJECT / 'audio-host-src' / patch.P / 'MpvAudioHost.java'
            subprocess.run(['javac', '--release', '8', '-encoding', 'UTF-8', '-cp', cp, '-d', str(classes),
                            *[str(root / name) for name in stubs], str(original_bridge)], check=True)
            result = subprocess.run(['java', '-ea', '-cp', str(classes) + ':' + cp,
                'com.github.tvbox.osc.mobile.ui.player.NativePanelTest'], check=True, text=True, capture_output=True)
            print(result.stdout.strip())
            self.assertIn('NATIVE_PANEL_JVM_PASS', result.stdout)


if __name__ == '__main__': unittest.main(verbosity=2)
