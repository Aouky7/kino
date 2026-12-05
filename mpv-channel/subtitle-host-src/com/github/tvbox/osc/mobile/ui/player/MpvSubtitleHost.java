package com.github.tvbox.osc.mobile.ui.player;

import android.app.Activity;
import android.app.AlertDialog;
import android.app.Fragment;
import android.content.Context;
import android.content.ContextWrapper;
import android.content.Intent;
import android.content.SharedPreferences;
import android.net.Uri;
import android.os.Bundle;
import android.text.InputType;
import android.view.View;
import android.widget.EditText;
import android.widget.Toast;
import com.github.tvbox.osc.mobile.bootstrap.CapabilityBootstrap;
import com.github.tvbox.osc.mobile.data.PlayRequest;
import com.github.tvbox.osc.player.TrackInfoBean;
import com.github.tvbox.osc.subtitle.widget.SimpleSubtitleView;
import com.koreplay.player.mpv.MpvPlayer;
import java.lang.ref.WeakReference;
import java.util.List;
import java.util.WeakHashMap;

/** UI-thread bridge. The current request/player pair owns every pending user action. */
public final class MpvSubtitleHost {
    private static final WeakHashMap<PlayerSession, Binding> bindings = new WeakHashMap<>();
    private static final String PREFS = "mpv_subtitle_host";

    private static final class Binding {
        final MpvPlayer player;
        final PlayRequest request;
        final SimpleSubtitleView simple;
        final MobileSubtitleView media3;
        Binding(MpvPlayer p, PlayRequest r, SimpleSubtitleView s, MobileSubtitleView m) {
            player = p; request = r; simple = s; media3 = m;
        }
        void hideOverlays() {
            simple.setText("");
            simple.setVisibility(View.GONE);
            media3.clear();
            media3.setVisibility(View.GONE);
        }
    }

    public static MpvPlayer player(PlayerSession session) {
        if (!CapabilityBootstrap.hasCapability("mpv")) return null;
        Object player = session.getVideoView().getMediaPlayer();
        return player instanceof MpvPlayer ? (MpvPlayer) player : null;
    }

    public static boolean isMpv(PlayerSession session) { return player(session) != null; }

    public static boolean bind(PlayerSession session, SimpleSubtitleView simple,
                               MobileSubtitleView media3, PlayRequest request) {
        MpvPlayer p = player(session);
        if (p == null) return false;
        Binding b = bindings.get(session);
        if (b == null || b.player != p || b.request != request) {
            if (b != null) clear(session);
            b = new Binding(p, request, simple, media3);
            bindings.put(session, b);
            // Detach the old generic engine before accepting MPV-owned subtitle output.
            simple.bindToMediaPlayer(null);
            simple.destroy();
            session.setSubtitleDelay(0L);
            p.selectSecondarySubtitle(-1);
            session.setSubtitleOn(true);
            p.setSubtitlePath(request == null ? "" : request.getSubtitle());
            SharedPreferences prefs = prefs(session);
            if (prefs.getBoolean("style_override", false)) applyStyle(session, p);
            String family = prefs.getString("font_family", "");
            if (!family.isEmpty()) p.setSubtitleFont(family);
        }
        b.hideOverlays();
        p.setSubtitleEnabled(session.getSubtitleOn());
        return true;
    }

    public static void clear(PlayerSession session) {
        Binding old = bindings.remove(session);
        if (old != null) {
            old.player.setSubtitlePath("");
            old.player.selectSecondarySubtitle(-1);
            old.player.setSubtitleDelay(0L);
            old.player.setSubtitleEnabled(false);
            old.hideOverlays();
        }
    }

    public static boolean visibility(PlayerSession session) {
        MpvPlayer p = player(session);
        if (p == null) return false;
        Binding b = bindings.get(session);
        if (b != null) b.hideOverlays();
        p.setSubtitleEnabled(session.getSubtitleOn());
        return true;
    }

    public static void enabled(PlayerSession session, boolean on) {
        MpvPlayer p = player(session);
        if (p != null) p.setSubtitleEnabled(on);
    }

    public static void delay(PlayerSession session, long milliseconds) {
        MpvPlayer p = player(session);
        if (p != null) p.setSubtitleDelay(milliseconds);
    }

    public static void style(PlayerSession session) {
        MpvPlayer p = player(session);
        if (p == null) return;
        prefs(session).edit().putBoolean("style_override", true).apply();
        applyStyle(session, p);
    }

    private static void applyStyle(PlayerSession s, MpvPlayer p) {
        int color = s.getSubtitleColor() == 1 ? 0xffffe873
                  : s.getSubtitleColor() == 2 ? 0xffffb6c1 : 0xffffffff;
        // Contract: sp, ARGB, physical-pixel border, and bottom margin percent.
        p.setSubtitleStyle(s.getSubtitleSize(), color,
            Boolean.TRUE.equals(s.getSubtitleStroke()) ? 3f : 0f,
            s.getSubtitleOffsetPercent());
    }

    public static boolean select(PlayerSession session, TrackKind kind, TrackInfoBean track) {
        MpvPlayer p = player(session);
        if (p == null || kind != TrackKind.Subtitle) return false;
        p.selectTrack(3, track.trackId);
        session.setSubtitleOn(track.trackId >= 0);
        visibility(session);
        return true;
    }

    private static SharedPreferences prefs(PlayerSession s) {
        return s.getVideoView().getContext().getSharedPreferences(PREFS, Context.MODE_PRIVATE);
    }

    private static boolean current(PlayerSession s, Binding b) {
        return s != null && b != null && bindings.get(s) == b && player(s) == b.player;
    }

    private static Activity activity(Context c) {
        while (c instanceof ContextWrapper) {
            if (c instanceof Activity) return (Activity)c;
            Context next = ((ContextWrapper)c).getBaseContext();
            if (next == c) break;
            c = next;
        }
        return c instanceof Activity ? (Activity)c : null;
    }

    private static void toast(Context c, String text) {
        Toast.makeText(c, text, Toast.LENGTH_LONG).show();
    }

    public static void show(PlayerSession s) {
        Binding b = bindings.get(s);
        if (!current(s, b)) return;
        Activity a = activity(s.getVideoView().getContext());
        if (a == null || a.isFinishing()) return;
        String[] items = {"输入字幕直链 / URI", "选择字幕文件", "第二字幕轨道",
            "移除外挂字幕", "字体名称", "恢复字幕原始样式", "字幕状态 / 错误"};
        new AlertDialog.Builder(a).setTitle("MPV 外挂与双字幕")
            .setItems(items, (dialog, which) -> {
                if (!current(s, b)) return;
                switch (which) {
                    case 0: input(a, s, b, false); break;
                    case 1: openDocument(a, s, b); break;
                    case 2: secondary(a, s, b); break;
                    case 3: b.player.setSubtitlePath(""); break;
                    case 4: input(a, s, b, true); break;
                    case 5:
                        prefs(s).edit().remove("style_override").remove("font_family").apply();
                        b.player.setSubtitleFont("");
                        b.player.clearSubtitleStyle();
                        toast(a, "已恢复字幕原始样式");
                        break;
                    case 6:
                        String error = b.player.getSubtitleError();
                        new AlertDialog.Builder(a).setTitle("字幕状态")
                            .setMessage("主字幕 ID: " + b.player.getSubtitleId()
                                + "\n第二字幕 ID: " + b.player.getSecondarySubtitleId()
                                + "\n" + (error == null || error.isEmpty() ? "无字幕错误" : error))
                            .setPositiveButton("关闭", null).show();
                        break;
                }
            }).setNegativeButton("关闭", null).show();
    }

    private static void input(Activity a, PlayerSession s, Binding b, boolean font) {
        EditText text = new EditText(a);
        text.setSingleLine(true);
        text.setInputType(InputType.TYPE_CLASS_TEXT | (font ? 0 : InputType.TYPE_TEXT_VARIATION_URI));
        text.setHint(font ? "例如 sans-serif；留空恢复默认" : "https://… / file://… / content://…");
        if (font) text.setText(prefs(s).getString("font_family", ""));
        AlertDialog d = new AlertDialog.Builder(a).setTitle(font ? "MPV 字体名称" : "外挂字幕")
            .setView(text).setPositiveButton("应用", null).setNegativeButton("取消", null).create();
        d.setOnShowListener(ignored -> d.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener(v -> {
            if (!current(s, b)) { d.dismiss(); return; }
            String value = text.getText().toString().trim();
            if (font) {
                if (value.length() > 128 || value.indexOf('\n') >= 0) {
                    text.setError("请输入简短字体名称"); return;
                }
                b.player.setSubtitleFont(value);
                prefs(s).edit().putString("font_family", value).apply();
            } else {
                Uri uri = Uri.parse(value);
                String scheme = uri.getScheme();
                boolean network = "https".equalsIgnoreCase(scheme) || "http".equalsIgnoreCase(scheme);
                if (value.length() > 8192 || !(network || "file".equalsIgnoreCase(scheme)
                    || "content".equalsIgnoreCase(scheme)) || (network && uri.getHost() == null)) {
                    text.setError("请输入 HTTP(S)、file 或 content 字幕地址"); return;
                }
                load(s, b, value);
            }
            d.dismiss();
        }));
        d.show();
    }

    private static void load(PlayerSession s, Binding b, String path) {
        if (!current(s, b)) return;
        b.player.setSubtitlePath(path);
        s.setSubtitleOn(true);
        visibility(s);
        toast(s.getVideoView().getContext(), "已提交字幕加载；错误可在字幕状态中查看");
    }

    private static void secondary(Activity a, PlayerSession s, Binding b) {
        List<TrackInfoBean> tracks = s.tracks(TrackKind.Subtitle);
        String[] names = new String[tracks.size() + 1];
        int[] ids = new int[names.length];
        names[0] = "关闭第二字幕";
        ids[0] = -1;
        int selected = 0;
        for (int i = 0; i < tracks.size(); i++) {
            TrackInfoBean t = tracks.get(i);
            ids[i + 1] = t.trackId;
            names[i + 1] = t.trackId + " · " + (t.name == null ? "字幕" : t.name)
                + (t.language == null || t.language.isEmpty() ? "" : " · " + t.language);
            if (t.trackId == b.player.getSecondarySubtitleId()) selected = i + 1;
        }
        new AlertDialog.Builder(a).setTitle("第二字幕轨道")
            .setSingleChoiceItems(names, selected, (dialog, which) -> {
                if (current(s, b)) {
                    b.player.selectSecondarySubtitle(ids[which]);
                    if (ids[which] >= 0) s.setSubtitleOn(true);
                    visibility(s);
                }
                dialog.dismiss();
            }).setNegativeButton("取消", null).show();
    }

    private static void openDocument(Activity a, PlayerSession s, Binding b) {
        if (a.getFragmentManager().findFragmentByTag("mpv-subtitle-document") != null) return;
        DocumentPicker f = new DocumentPicker();
        f.session = new WeakReference<>(s);
        f.binding = b;
        a.getFragmentManager().beginTransaction().add(f, "mpv-subtitle-document").commit();
        a.getFragmentManager().executePendingTransactions();
        try {
            Intent intent = new Intent(Intent.ACTION_OPEN_DOCUMENT).setType("*/*")
                .addCategory(Intent.CATEGORY_OPENABLE).addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
            f.startActivityForResult(intent, 1409);
        } catch (RuntimeException error) {
            toast(a, "文件选择器启动失败: " + error.getClass().getSimpleName());
            f.finish();
        }
    }

    public static final class DocumentPicker extends Fragment {
        private WeakReference<PlayerSession> session;
        private Binding binding;
        public DocumentPicker() {}
        @Override public void onCreate(Bundle state) {
            super.onCreate(state);
            // A process-restored picker has no owning playback session.
            if (session == null) finish();
        }
        @Override public void onActivityResult(int code, int result, Intent data) {
            super.onActivityResult(code, result, data);
            if (code == 1409 && result == Activity.RESULT_OK && data != null && data.getData() != null) {
                PlayerSession s = session == null ? null : session.get();
                if (current(s, binding)) load(s, binding, data.getData().toString());
            }
            finish();
        }
        private void finish() {
            if (getFragmentManager() != null)
                getFragmentManager().beginTransaction().remove(this).commitAllowingStateLoss();
            session = null;
            binding = null;
        }
    }
}
