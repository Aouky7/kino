#!/usr/bin/env python3
"""Structural patch regressions plus real Java bridge lifecycle tests with fake host ABI."""
import importlib.util
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('subtitle_patch', PROJECT/'host/patch_subtitles.py')
patch = importlib.util.module_from_spec(spec)
spec.loader.exec_module(patch)


class HostPatchChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.staged = patch.prepare(patch.ROOT)
        cls.original, cls.session = cls.staged['ui/'+patch.P+'PlayerSession.smali']

    def test_declarations_retained_and_other_methods_identical(self):
        old_methods = re.findall(r'^\.method .*?^\.end method', self.original, re.M | re.S)
        new_methods = re.findall(r'^\.method .*?^\.end method', self.session, re.M | re.S)
        changed = []
        self.assertEqual(len(old_methods), len(new_methods))
        for old, new in zip(old_methods, new_methods):
            self.assertEqual(old.splitlines()[0], new.splitlines()[0])
            if old != new: changed.append(old.splitlines()[0].split()[-1].split('(')[0])
        self.assertEqual(set(changed), {'bindSubtitle','updateSubtitleVisibility','clearSubtitleOutput',
            'releasePlayer','setSubtitleOn','setSubtitleDelay','applySubtitleColor','applySubtitleOffset',
            'setSubtitleTextSize','toggleSubtitleStroke','selectTrack','tracks'})
        for a, b in self.staged.values(): self.assertEqual(patch.declarations(a), patch.declarations(b))

    def test_non_mpv_paths_preserved(self):
        for sig, label in [('bindSubtitle()V', '    .line 1283'),
                           ('updateSubtitleVisibility()V', '    .line 1325')]:
            a, b = patch.method(self.original, sig), patch.method(self.session, sig)
            self.assertEqual(a[a.index(label):], b[b.index(label):])
        for sig, label in [(f'selectTrack({patch.K}{patch.T})V','    :cond_20'),
                           (f'tracks({patch.K})Ljava/util/List;', '    :cond_33')]:
            a, b = patch.method(self.original, sig), patch.method(self.session, sig)
            self.assertEqual(a[a.index(label):], b[b.index(label):])

    def test_p0_hooks_precede_destructive_parameter_reuse(self):
        for sig in ['setSubtitleOn(Z)V', 'setSubtitleDelay(J)V']:
            b = patch.method(self.session, sig)
            self.assertLess(b.index(patch.H), b.index('iget-object p0'))
            self.assertEqual(re.search(r'\.registers \d+', b).group(),
                             re.search(r'\.registers \d+', patch.method(self.original, sig)).group())
        for sig in ['applySubtitleColor(I)V','applySubtitleOffset(IZ)V','setSubtitleTextSize(IZ)V']:
            b = patch.method(self.session, sig)
            self.assertLess(b.index('->style('), b.index('move-result p0') if 'move-result p0' in b else b.index('move-result-object p0'))

    def test_idempotence_and_partial_patch_fail_closed(self):
        with tempfile.TemporaryDirectory(dir=patch.ROOT/'build/ui', prefix='patch-check-') as temp:
            root = Path(temp)
            for relative, (old, new) in self.staged.items():
                file = root/'smali'/relative
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_text(old)
            self.assertEqual(patch.prepare(root), self.staged)
            for relative, (old, new) in self.staged.items():
                backup = root/'build/ui/baseline'/relative
                backup.parent.mkdir(parents=True, exist_ok=True)
                backup.write_text(old)
                (root/'smali'/relative).write_text(new)
            self.assertEqual(patch.prepare(root), self.staged)
            file = root/'smali'/next(iter(self.staged))
            file.write_text(file.read_text().replace('->enabled(', '->missing(', 1))
            with self.assertRaisesRegex(ValueError, 'Drifted or partial'):
                patch.prepare(root)

    def test_real_panel_entry_and_system_picker(self):
        sheets = self.staged['ui/'+patch.P+'PlayerSheetsKt.smali'][1]
        self.assertIn('MpvSubtitleRow;->render(', sheets)
        self.assertIn('->PanelRow(', patch.ROW_SMALI)
        self.assertLess(patch.ROW_SMALI.index('->isMpv('), patch.ROW_SMALI.index('MPV 外挂'))
        source = (PROJECT/'subtitle-host-src'/ (patch.P+'MpvSubtitleHost.java')).read_text()
        for feature in ['Intent.ACTION_OPEN_DOCUMENT', 'setSingleChoiceItems', 'content', 'getSubtitleError()',
                        'setSubtitleFont(', 'clearSubtitleStyle()', 'bindings.get(s) == b']:
            self.assertIn(feature, source)
        self.assertNotIn('Danmaku', source)

    def test_real_bridge_lifecycle(self):
        build = patch.ROOT/'build/ui/bridge'
        self.assertTrue((build/'bridge.jar').exists(), 'Compile bridge first')
        with tempfile.TemporaryDirectory(dir=patch.ROOT/'build/ui', prefix='bridge-check-') as temp:
            root = Path(temp)
            stubs = dict(patch.STUBS)
            stubs['com/github/tvbox/osc/mobile/bootstrap/CapabilityBootstrap.java'] = '''package com.github.tvbox.osc.mobile.bootstrap;
public class CapabilityBootstrap { public static boolean installed=true; public static boolean hasCapability(String s){return installed;} }'''
            stubs['com/github/tvbox/osc/mobile/data/PlayRequest.java'] = '''package com.github.tvbox.osc.mobile.data;
public class PlayRequest { public String path=""; public String getSubtitle(){return path;} }'''
            stubs['android/content/SharedPreferences.java'] = '''package android.content;
public interface SharedPreferences { boolean getBoolean(String k,boolean d); String getString(String k,String d); Editor edit();
interface Editor { Editor putBoolean(String k,boolean v); Editor putString(String k,String v); Editor remove(String k); void apply(); } }'''
            stubs['android/content/Context.java'] = '''package android.content;
public class Context { public static final int MODE_PRIVATE=0; public final java.util.Map<String,Object> values=new java.util.HashMap<>();
public SharedPreferences getSharedPreferences(String n,int mode){ return new SharedPreferences(){
 public boolean getBoolean(String k,boolean d){return values.containsKey(k)?(Boolean)values.get(k):d;}
 public String getString(String k,String d){return values.containsKey(k)?(String)values.get(k):d;}
 public Editor edit(){return new Editor(){ public Editor putBoolean(String k,boolean v){values.put(k,v);return this;}
 public Editor putString(String k,String v){values.put(k,v);return this;} public Editor remove(String k){values.remove(k);return this;} public void apply(){} };}
};} }'''
            stubs['com/github/tvbox/osc/player/MyVideoView.java'] = '''package com.github.tvbox.osc.player;
public class MyVideoView { public xyz.doikki.videoplayer.player.AbstractPlayer player;
 public final android.content.Context context=new android.content.Context();
 public xyz.doikki.videoplayer.player.AbstractPlayer getMediaPlayer(){return player;}
 public android.content.Context getContext(){return context;} }'''
            stubs['com/github/tvbox/osc/subtitle/widget/SimpleSubtitleView.java'] = '''package com.github.tvbox.osc.subtitle.widget;
public class SimpleSubtitleView { public int visibility; public int destroys; public String text="old"; public Object bound;
 public void bindToMediaPlayer(xyz.doikki.videoplayer.player.AbstractPlayer p){bound=p;} public void destroy(){destroys++;}
 public void setText(CharSequence s){text=s.toString();} public void setVisibility(int v){visibility=v;} }'''
            stubs[patch.P+'MobileSubtitleView.java'] = '''package com.github.tvbox.osc.mobile.ui.player;
public class MobileSubtitleView { public int visibility; public int clears; public void clear(){clears++;} public void setVisibility(int v){visibility=v;} }'''
            stubs[patch.P+'PlayerSession.java'] = '''package com.github.tvbox.osc.mobile.ui.player;
public class PlayerSession { public final com.github.tvbox.osc.player.MyVideoView view=new com.github.tvbox.osc.player.MyVideoView();
 public boolean on; public long delay; public int size=24,color=0,offset=10; public Boolean stroke=true;
 public com.github.tvbox.osc.player.MyVideoView getVideoView(){return view;}
 public int getSubtitleSize(){return size;} public int getSubtitleColor(){return color;}
 public int getSubtitleOffsetPercent(){return offset;} public Boolean getSubtitleStroke(){return stroke;}
 public boolean getSubtitleOn(){return on;} public void setSubtitleOn(boolean v){MpvSubtitleHost.enabled(this,v);on=v;}
 public void setSubtitleDelay(long v){MpvSubtitleHost.delay(this,v);delay=v;}
 public java.util.List<com.github.tvbox.osc.player.TrackInfoBean> tracks(TrackKind k){return java.util.Collections.emptyList();} }'''
            stubs['com/koreplay/player/mpv/MpvPlayer.java'] = '''package com.koreplay.player.mpv;
public class MpvPlayer extends xyz.doikki.videoplayer.player.AbstractPlayer {
 public String path="",font=""; public int pathCalls,styleCalls,primary=-1,secondary=-1; public boolean on; public long delay;
 public float size,stroke,offset; public int color;
 public void setSubtitlePath(String s){path=s;pathCalls++;} public void setSubtitleEnabled(boolean b){on=b;}
 public void setSubtitleDelay(long ms){delay=ms;} public void setSubtitleStyle(float s,int c,float w,float p){size=s;color=c;stroke=w;offset=p;styleCalls++;}
 public void selectTrack(int k,int id){primary=id;} public void selectSecondarySubtitle(int id){secondary=id;}
 public int getSubtitleId(){return primary;} public int getSecondarySubtitleId(){return secondary;}
 public String getSubtitleError(){return "";} public void setSubtitleFont(String s){font=s;} public void clearSubtitleStyle(){} }'''
            stubs['HostLifecycleTest.java'] = '''import com.github.tvbox.osc.mobile.ui.player.*;
import com.github.tvbox.osc.mobile.data.PlayRequest;
import com.github.tvbox.osc.subtitle.widget.SimpleSubtitleView;
import com.github.tvbox.osc.player.TrackInfoBean;
import com.koreplay.player.mpv.MpvPlayer;
public class HostLifecycleTest {
 public static void main(String[] args) throws Exception {
  PlayerSession s=new PlayerSession(); MpvPlayer p=new MpvPlayer(); s.view.player=p;
  SimpleSubtitleView v=new SimpleSubtitleView(); MobileSubtitleView m=new MobileSubtitleView();
  PlayRequest r=new PlayRequest(); r.path="https://fixture/sub.srt";
  assert MpvSubtitleHost.bind(s,v,m,r); assert p.path.equals(r.path); assert p.on;
  assert p.styleCalls==0 : "Default bind overrides authored ASS";
  assert v.visibility==8 && m.visibility==8 && v.text.isEmpty() && v.destroys==1;
  MpvSubtitleHost.bind(s,v,m,r); assert p.pathCalls==1 : "Duplicate bind reloads external";
  s.setSubtitleOn(false); assert !p.on; MpvSubtitleHost.visibility(s); assert !p.on;
  s.size=36; s.color=1; s.offset=25; s.stroke=false; MpvSubtitleHost.style(s);
  assert p.size==36 && p.color==0xffffe873 && p.offset==25 && p.stroke==0;
  s.setSubtitleDelay(-500); assert p.delay==-500;
  TrackInfoBean t=new TrackInfoBean(); t.trackId=7;
  assert MpvSubtitleHost.select(s,TrackKind.Subtitle,t); assert p.primary==7 && s.on;
  assert !MpvSubtitleHost.select(s,TrackKind.Audio,t);
  java.lang.reflect.Field bf=MpvSubtitleHost.class.getDeclaredField("bindings"); bf.setAccessible(true);
  Object old=((java.util.Map<?,?>)bf.get(null)).get(s);
  java.lang.reflect.Method current=MpvSubtitleHost.class.getDeclaredMethod("current",PlayerSession.class,old.getClass()); current.setAccessible(true);
  MpvSubtitleHost.clear(s); assert p.path.isEmpty() && p.secondary==-1 && p.delay==0 && !p.on;
  assert !(Boolean)current.invoke(null,s,old) : "Stale picker accepted after clear";
  PlayRequest r2=new PlayRequest(); MpvSubtitleHost.bind(s,v,m,r2);
  assert p.path.isEmpty() : "Old episode subtitle leaked";
  assert !(Boolean)current.invoke(null,s,old);
  MpvSubtitleHost.clear(s); s.view.player=new xyz.doikki.videoplayer.player.AbstractPlayer();
  int destroys=v.destroys; assert !MpvSubtitleHost.bind(s,v,m,r2);
  assert !MpvSubtitleHost.visibility(s); MpvSubtitleHost.style(s); assert v.destroys==destroys;
  System.out.println("HostLifecycleTest PASS: default ASS, dedup, overlays, style, delay, tracks, stale picker, episode, non-MPV");
 }
}'''
            for name, text in stubs.items():
                p = root/name; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(text)
            classes = root/'classes'; classes.mkdir()
            cp = str(build/'bridge.jar')+':'+str(patch.ANDROID)
            subprocess.run(['javac','--release','8','-Xlint:-options','-cp',cp,'-d',str(classes),
                            *[str(root/n) for n in stubs]], check=True)
            subprocess.run(['java','-ea','-cp',str(classes)+':'+cp,'HostLifecycleTest'], check=True)


if __name__ == '__main__':
    unittest.main(verbosity=2)
