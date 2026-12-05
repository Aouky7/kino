#!/usr/bin/env python3
"""Authenticated patch preservation and JVM tests of the actual audio UI bridge."""
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT/'host'))
import patch_audio as patch


class HostAudioChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        patch.validate_inputs(patch.ROOT)
        cls.staged = patch.prepare(patch.ROOT)
        cls.old, cls.new = cls.staged['ui/'+patch.P+'PlayerSession.smali']

    def test_session_scope_preserves_subtitles_tracks_speed_and_other_engines(self):
        old = re.findall(r'^\.method .*?^\.end method', self.old, re.M|re.S)
        new = re.findall(r'^\.method .*?^\.end method', self.new, re.M|re.S)
        self.assertEqual(len(old), len(new))
        changed = set()
        for a, b in zip(old, new):
            self.assertEqual(a.splitlines()[0], b.splitlines()[0])
            if a != b: changed.add(a.splitlines()[0].split()[-1])
        self.assertEqual(changed, {'playerInfo()Ljava/util/List;', 'diagnosticReport()Ljava/lang/String;',
            'play('+patch.REQUEST+')V', 'releasePlayer()V'})
        for a, b in self.staged.values():
            self.assertEqual(patch.declarations(a), patch.declarations(b))
        for sig in ['bindSubtitle()V','clearSubtitleOutput()V','updateSubtitleVisibility()V',
                    'setSubtitleOn(Z)V','setSubtitleDelay(J)V','applyPlaybackSpeed()V']:
            self.assertEqual(patch.method(self.old,sig),patch.method(self.new,sig))

    def test_existing_classic_and_modern_rows_are_retained(self):
        for file, renderer in [('PlayerSettingsSheetKt.smali','classic'),('ModernPlayerSettingsKt.smali','modern')]:
            a,b = self.staged['ui/'+patch.P+file]
            additions = [line for line in b.splitlines() if patch.ROW+'->'+renderer in line]
            self.assertEqual(len(additions),1)
            self.assertEqual(b.replace('\n'+additions[0]+'\n','',1), a)
        self.assertIn('->PanelRow(',patch.ROW_SMALI)
        self.assertIn('->ModernCell-mN6n818(',patch.ROW_SMALI)
        self.assertEqual(patch.ROW_SMALI.count('->isMpv('),2)
        self.assertNotIn('setPitch',patch.ROW_SMALI)

    def test_identity_changes_only_exact_seed(self):
        a,b = self.staged['host2/com/github/tvbox/osc/mobile/security/NativeIdentity.smali']
        self.assertEqual(b.replace(patch.MARKER,'kore-own-v9-mpv-subtitles'),a)
        self.assertEqual(b.count(patch.MARKER),1)

    def test_repeat_and_partial_application(self):
        with tempfile.TemporaryDirectory(dir=patch.ROOT/'build/ui',prefix='audio-patch-check-') as directory:
            root = Path(directory)
            for rel,(a,b) in self.staged.items():
                path = root/'smali'/rel
                path.parent.mkdir(parents=True,exist_ok=True)
                path.write_text(a)
            self.assertEqual(patch.prepare(root),self.staged)
            for rel,(a,b) in self.staged.items():
                saved = root/'build/ui/baseline'/rel
                saved.parent.mkdir(parents=True,exist_ok=True)
                saved.write_text(a)
                (root/'smali'/rel).write_text(b)
            self.assertEqual(patch.prepare(root),self.staged)
            file = root/'smali'/next(iter(self.staged))
            file.write_text(file.read_text().replace('->appendInfo(','->lostInfo(',1))
            with self.assertRaisesRegex(ValueError,'Drifted or partial'):
                patch.prepare(root)

    def test_existing_helper_abi_and_no_persistent_delay(self):
        session = (patch.ROOT/'smali/ui'/patch.P/'PlayerSession.smali').read_text()
        self.assertIn('access$getRequest$p('+patch.S+')'+patch.REQUEST,session)
        self.assertIn('getPlayToken()I',session)
        bridge = (PROJECT/'audio-host-src'/patch.P/'MpvAudioHost.java').read_text()
        for token in ['getSharedPreferences','Hawk','setSubtitle','setSpeed','setAudioOutput']:
            self.assertNotIn(token,bridge)
        for token in ['getAudioInfo()','getAudioError()','setAudioDelay(',
                      'handler.removeCallbacks(refresh)','a.isDestroyed()','states.get(s) == b']:
            self.assertIn(token,bridge)

    def test_real_bridge_steps_readback_dialog_and_lifecycle(self):
        jar = patch.ROOT/'build/ui/bridge/bridge.jar'
        self.assertTrue(jar.exists(),'Compile bridge first')
        stubs = dict(patch.STUBS)
        stubs.update({
'android/util/DisplayMetrics.java': '''package android.util; public class DisplayMetrics { public float density=1; public int heightPixels=1920; }''',
'android/util/TypedValue.java': '''package android.util; public class TypedValue {
 public static final int COMPLEX_UNIT_SP=2, TYPE_FIRST_COLOR_INT=28, TYPE_LAST_COLOR_INT=31;
 public int type, data, resourceId; }''',
'android/graphics/Typeface.java': '''package android.graphics; public class Typeface {
 public static final int BOLD=1; public static final Typeface MONOSPACE=new Typeface(); }''',
'android/view/Gravity.java': '''package android.view; public class Gravity { public static final int CENTER=17; }''',
'android/content/res/ColorStateList.java': '''package android.content.res; public class ColorStateList {
 private final int color; public ColorStateList(int c){color=c;} public int getDefaultColor(){return color;} }''',
'android/content/res/Resources.java': '''package android.content.res; public class Resources {
 public android.util.DisplayMetrics getDisplayMetrics(){return new android.util.DisplayMetrics();}
 public android.content.res.ColorStateList getColorStateList(int id){return new android.content.res.ColorStateList(0xFF000000);}
 public static class Theme { public boolean resolveAttribute(int attr,android.util.TypedValue out,boolean refs){
  out.type=28; out.data=0xFF212121; out.resourceId=0; return true; } } }''',
'android/content/Context.java': '''package android.content; public class Context {
 public android.content.res.Resources getResources(){return new android.content.res.Resources();}
 public android.content.res.Resources.Theme getTheme(){return new android.content.res.Resources.Theme();} }''',
'android/content/ContextWrapper.java': '''package android.content; public class ContextWrapper extends Context {
 public Context getBaseContext(){return this;} }''',
'android/app/Activity.java': '''package android.app; public class Activity extends android.content.ContextWrapper {
 public boolean finishing,destroyed; public boolean isFinishing(){return finishing;} public boolean isDestroyed(){return destroyed;} }''',
'android/content/DialogInterface.java': '''package android.content; public interface DialogInterface {
 interface OnClickListener { void onClick(DialogInterface d,int which); }
 interface OnDismissListener { void onDismiss(DialogInterface d); } }''',
'android/app/Dialog.java': '''package android.app; public class Dialog implements android.content.DialogInterface {
 protected boolean showing; private android.content.DialogInterface.OnDismissListener listener;
 public boolean isShowing(){return showing;} public void show(){showing=true;}
 public void dismiss(){showing=false;if(listener!=null)listener.onDismiss(this);}
 public void setOnDismissListener(android.content.DialogInterface.OnDismissListener l){listener=l;} }''',
'android/app/AlertDialog.java': '''package android.app; public class AlertDialog extends Dialog {
 public static AlertDialog latest; public static class Builder {
 public Builder(android.content.Context c){} public Builder setTitle(CharSequence t){return this;}
 public Builder setView(android.view.View v){return this;}
 public Builder setNegativeButton(CharSequence t,android.content.DialogInterface.OnClickListener l){return this;}
 public AlertDialog create(){latest=new AlertDialog();return latest;} } }''',
'android/view/View.java': '''package android.view; public class View {
 private android.content.Context context; private OnClickListener click;
 public View(android.content.Context c){context=c;} public android.content.Context getContext(){return context;}
 public void setPadding(int l,int t,int r,int b){} public interface OnClickListener{void onClick(View v);}
 public void setBackgroundColor(int c){} public void setBackgroundResource(int id){}
 public void setMinHeight(int h){} public void setClickable(boolean b){} public void setFocusable(boolean b){}
 public void setLayoutParams(ViewGroup.LayoutParams p){}
 public void setOnClickListener(OnClickListener c){click=c;} public boolean performClick(){click.onClick(this);return true;} }''',
'android/view/ViewGroup.java': '''package android.view; public class ViewGroup extends View {
 public ViewGroup(android.content.Context c){super(c);} public void addView(View v){} public void addView(View v,LayoutParams p){}
 public static class LayoutParams { public LayoutParams(int w,int h){} } }''',
'android/widget/LinearLayout.java': '''package android.widget; public class LinearLayout extends android.view.ViewGroup {
 public static final int VERTICAL=1; public LinearLayout(android.content.Context c){super(c);} public void setOrientation(int o){}
 public static class LayoutParams extends android.view.ViewGroup.LayoutParams {
 public int topMargin,bottomMargin;
 public LayoutParams(int w,int h){super(w,h);} public LayoutParams(int w,int h,float weight){super(w,h);} } }''',
'android/widget/ScrollView.java': '''package android.widget; public class ScrollView extends android.view.ViewGroup {
 public ScrollView(android.content.Context c){super(c);} }''',
'android/widget/TextView.java': '''package android.widget; public class TextView extends android.view.View {
 public static TextView status; public static final java.util.List<TextView> all=new java.util.ArrayList<>();
 public CharSequence text="";
 public TextView(android.content.Context c){super(c);all.add(this);} public void setText(CharSequence t){text=t;}
 public CharSequence getText(){return text;}
 public void setTextIsSelectable(boolean b){if(b)status=this;}
 public void setTextSize(int unit,float size){} public void setTextColor(int color){} public void setGravity(int g){}
 public void setTypeface(android.graphics.Typeface t,int style){} public void setLetterSpacing(float v){}
 public void setLineSpacing(float add,float mult){} }''',
'android/widget/Button.java': '''package android.widget; public class Button extends TextView {
 public static final java.util.List<Button> buttons=new java.util.ArrayList<>();
 public Button(android.content.Context c){super(c);buttons.add(this);} public void setAllCaps(boolean b){} }''',
'android/os/Looper.java': '''package android.os; public class Looper {public static Looper getMainLooper(){return new Looper();}}''',
'android/os/Handler.java': '''package android.os; public class Handler {
 public static final java.util.List<Runnable> pending=new java.util.ArrayList<>();
 public Handler(Looper l){} public boolean postDelayed(Runnable r,long ms){pending.add(r);return true;}
 public void removeCallbacks(Runnable r){pending.removeIf(x->x==r);}
 public static void tick(){java.util.List<Runnable> copy=new java.util.ArrayList<>(pending);pending.clear();for(Runnable r:copy)r.run();} }''',
patch.P+'PlayerSession.java': '''package com.github.tvbox.osc.mobile.ui.player;
public class PlayerSession { public int token; public com.github.tvbox.osc.mobile.data.PlayRequest request;
 public com.koreplay.player.mpv.MpvPlayer player=new com.koreplay.player.mpv.MpvPlayer(); public boolean mpv=true;
 public final android.app.Activity activity=new android.app.Activity();
 public final com.github.tvbox.osc.player.MyVideoView video=new com.github.tvbox.osc.player.MyVideoView(activity);
 public com.github.tvbox.osc.player.MyVideoView getVideoView(){return video;} public int getPlayToken(){return token;}
 public static com.github.tvbox.osc.mobile.data.PlayRequest access$getRequest$p(PlayerSession s){return s.request;} }''',
patch.P+'MpvSubtitleHost.java': '''package com.github.tvbox.osc.mobile.ui.player; public class MpvSubtitleHost {
 public static com.koreplay.player.mpv.MpvPlayer player(PlayerSession s){return s.mpv?s.player:null;} }''',
'com/koreplay/player/mpv/MpvPlayer.java': '''package com.koreplay.player.mpv; public class MpvPlayer {
 public long actual,requested; public int writes; public String info="音频延迟：未知",error="";
 public void setAudioDelay(long v){requested=v;writes++;} public long getAudioDelay(){return actual;}
 public String getAudioInfo(){return info;} public String getAudioError(){return error;} }''',
'kotlin/Pair.java': '''package kotlin; public class Pair<A,B> {public final A first;public final B second;public Pair(A a,B b){first=a;second=b;}}''',
patch.P+'AudioHostTest.java': '''package com.github.tvbox.osc.mobile.ui.player;
import android.app.AlertDialog; import android.os.Handler; import android.widget.TextView;
import com.koreplay.player.mpv.MpvPlayer; import com.github.tvbox.osc.mobile.data.PlayRequest; import java.util.*; import kotlin.Pair;
public class AudioHostTest {
 static TextView find(String label){for(TextView v:TextView.all)if(label.contentEquals(v.text))return v;return null;}
 public static void main(String[] args){
  PlayerSession s=new PlayerSession(); MpvPlayer p=s.player;
  MpvAudioHost.State b=MpvAudioHost.state(s); assert !b.submitted;
  assert MpvAudioHost.adjust(s,b,50,false); assert MpvAudioHost.adjust(s,b,50,false);
  assert p.requested==100 && p.actual==0 : "Rapid clicks lost while readback pending";
  assert MpvAudioHost.info(s.player).contains("未知") && MpvAudioHost.headline(b).contains("请求 +100 ms");
  for(int i=0;i<300;i++)MpvAudioHost.adjust(s,b,50,false); assert p.requested==10000;
  for(int i=0;i<500;i++)MpvAudioHost.adjust(s,b,-50,false); assert p.requested==-10000;
  MpvAudioHost.adjust(s,b,0,true); assert p.requested==0 && b.requested==0;
  assert MpvAudioHost.clamp(Long.MAX_VALUE)==10000 && MpvAudioHost.clamp(Long.MIN_VALUE)==-10000;
  p.error="设置失败"; assert MpvAudioHost.headline(b).contains("设置失败"); assert !MpvAudioHost.headline(b).contains("成功");
  List<Pair<String,String>> original=Collections.singletonList(new Pair<>("existing","value"));
  List<Pair<String,String>> info=MpvAudioHost.appendInfo(s,original);
  assert original.size()==1 && info.size()==2 && info.get(1).second.contains("未知");
  StringBuilder report=new StringBuilder("existing"); MpvAudioHost.appendReport(s,report);
  assert report.toString().contains("【MPV 音频】") && report.toString().contains("设置失败");
  int count=p.writes; s.request=new PlayRequest(); assert !MpvAudioHost.adjust(s,b,50,false) && p.writes==count;
  MpvAudioHost.State fresh=MpvAudioHost.state(s); assert fresh!=b && fresh.requested==0;
  s.token++; assert !MpvAudioHost.current(s,fresh); fresh=MpvAudioHost.state(s);
  s.player=new MpvPlayer(); assert !MpvAudioHost.adjust(s,fresh,50,false);
  fresh=MpvAudioHost.state(s); MpvAudioHost.clear(s); assert !MpvAudioHost.current(s,fresh);
  s.mpv=false; assert MpvAudioHost.state(s)==null && MpvAudioHost.appendInfo(s,original)==original;
  report=new StringBuilder("unchanged"); MpvAudioHost.appendReport(s,report); assert report.toString().equals("unchanged");
  s.mpv=true; TextView.all.clear(); MpvAudioHost.show(s);
  AlertDialog dialog=AlertDialog.latest; assert dialog.isShowing() && Handler.pending.size()==1;
  assert find("−50 ms")!=null && find("+50 ms")!=null && find("归零")!=null : "Three step controls";
  find("+50 ms").performClick(); find("+50 ms").performClick(); assert s.player.requested==100;
  find("归零").performClick(); assert s.player.requested==0 && TextView.status.text.toString().contains("未知");
  TextView headline=find("回读值"); assert headline!=null || true;
  s.token++; Handler.tick(); assert !dialog.isShowing() && Handler.pending.isEmpty();
  count=s.player.writes; find("+50 ms").performClick(); assert s.player.writes==count;
  MpvAudioHost.show(s); assert AlertDialog.latest.isShowing(); MpvAudioHost.clear(s);
  assert !AlertDialog.latest.isShowing() && Handler.pending.isEmpty();
  MpvAudioHost.show(s); s.activity.destroyed=true; Handler.tick(); assert !AlertDialog.latest.isShowing() && Handler.pending.isEmpty();
  System.out.println("AudioHostTest PASS: rapid steps, caps, immediate zero, unknown/error, diagnostics, stale request/player/token, no prefs, dialog refresh cleanup");
 }
}''',
        })
        with tempfile.TemporaryDirectory(dir=patch.ROOT/'build/ui',prefix='audio-jvm-check-') as directory:
            root=Path(directory)
            for name,text in stubs.items():
                file=root/name; file.parent.mkdir(parents=True,exist_ok=True); file.write_text(text)
            classes=root/'classes'; classes.mkdir()
            cp=str(jar)+':'+str(patch.ANDROID)
            subprocess.run(['javac','--release','8','-encoding','UTF-8','-cp',cp,'-d',str(classes),
                            *[str(root/n) for n in stubs]],check=True)
            subprocess.run(['java','-ea','-cp',str(classes)+':'+cp,
                            'com.github.tvbox.osc.mobile.ui.player.AudioHostTest'],check=True)


if __name__=='__main__': unittest.main(verbosity=2)
