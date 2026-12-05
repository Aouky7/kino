package com.github.tvbox.osc.mobile.ui.player;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Context;
import android.content.ContextWrapper;
import android.content.res.ColorStateList;
import android.graphics.Typeface;
import android.os.Handler;
import android.os.Looper;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import com.github.tvbox.osc.mobile.data.PlayRequest;
import com.koreplay.player.mpv.MpvPlayer;
import java.lang.ref.WeakReference;
import java.util.ArrayList;
import java.util.List;
import java.util.WeakHashMap;
import kotlin.Pair;

/** UI-thread state only; the adapter owns native confirmation and source resets. */
public final class MpvAudioHost {
    private static final WeakHashMap<PlayerSession, State> states = new WeakHashMap<>();

    static final class State {
        final MpvPlayer player;
        final PlayRequest request;
        final int token;
        long requested;
        boolean submitted;
        WeakReference<AlertDialog> dialog = new WeakReference<>(null);
        State(PlayerSession s, MpvPlayer p) {
            player = p;
            request = PlayerSession.access$getRequest$p(s);
            token = s.getPlayToken();
            requested = clamp(p.getAudioDelay());
        }
    }

    public static boolean isMpv(PlayerSession s) { return MpvSubtitleHost.player(s) != null; }

    static long clamp(long value) { return Math.max(-10000L, Math.min(10000L, value)); }

    static boolean current(PlayerSession s, State b) {
        return b != null && states.get(s) == b && MpvSubtitleHost.player(s) == b.player
            && PlayerSession.access$getRequest$p(s) == b.request && s.getPlayToken() == b.token;
    }

    static State state(PlayerSession s) {
        MpvPlayer p = MpvSubtitleHost.player(s);
        if (p == null) { clear(s); return null; }
        State b = states.get(s);
        if (!current(s, b)) {
            clear(s);
            b = new State(s, p);
            states.put(s, b);
        }
        return b;
    }

    public static void clear(PlayerSession s) {
        State b = states.remove(s);
        if (b == null) return;
        AlertDialog d = b.dialog.get();
        if (d != null) d.dismiss();
    }

    static boolean adjust(PlayerSession s, State b, int step, boolean reset) {
        if (!current(s, b)) return false;
        if (!reset && step != -50 && step != 50) throw new IllegalArgumentException("Expected 50 ms step");
        long base = b.submitted ? b.requested : clamp(b.player.getAudioDelay());
        b.requested = reset ? 0L : clamp(base + step);
        b.submitted = true;
        b.player.setAudioDelay(b.requested);
        return true;
    }

    static String info(MpvPlayer p) {
        String value = p.getAudioInfo();
        if (value == null || value.trim().isEmpty()) value = "未知（等待播放器回读）";
        String error = p.getAudioError();
        if (error != null && !error.isEmpty() && !value.contains(error)) value += "\n音频状态：" + error;
        return value;
    }

    static String headline(State b) {
        long requested = b.submitted ? b.requested : clamp(b.player.getAudioDelay());
        String text = "回读值 · 请求 " + signed(requested) + " ms";
        String error = b.player.getAudioError();
        if (error != null && !error.isEmpty()) text += " · " + error;
        return text;
    }

    public static List<Pair<String, String>> appendInfo(PlayerSession s, List<Pair<String, String>> original) {
        MpvPlayer p = MpvSubtitleHost.player(s);
        if (p == null) return original;
        List<Pair<String, String>> result = new ArrayList<>(original);
        result.add(new Pair<>("MPV 音频", info(p)));
        return result;
    }

    public static void appendReport(PlayerSession s, StringBuilder report) {
        MpvPlayer p = MpvSubtitleHost.player(s);
        if (p != null) report.append("\n【MPV 音频】").append(info(p));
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

    public static void show(PlayerSession s) {
        Activity a = activity(s.getVideoView().getContext());
        if (a == null || a.isFinishing() || a.isDestroyed()) return;
        State b = state(s);
        if (b == null) return;
        AlertDialog previous = b.dialog.get();
        if (previous != null && previous.isShowing()) return;

        float density = a.getResources().getDisplayMetrics().density;
        int pad = Math.round(20f * density);
        int gap = Math.round(14f * density);
        int touch = Math.round(48f * density);
        int primary = themeColor(a, android.R.attr.textColorPrimary, 0xFF212121);
        int secondary = themeColor(a, android.R.attr.textColorSecondary, 0xFF757575);
        int accent = themeColor(a, android.R.attr.colorAccent, primary);

        LinearLayout content = new LinearLayout(a);
        content.setOrientation(LinearLayout.VERTICAL);
        content.setPadding(pad, Math.round(8f * density), pad, pad);

        final TextView value = new TextView(a);
        value.setTextSize(TypedValue.COMPLEX_UNIT_SP, 34f);
        value.setTypeface(Typeface.MONOSPACE, Typeface.BOLD);
        value.setTextColor(primary);
        value.setGravity(Gravity.CENTER);
        content.addView(value, new LinearLayout.LayoutParams(-1, -2));

        final TextView summary = new TextView(a);
        summary.setTextSize(TypedValue.COMPLEX_UNIT_SP, 12f);
        summary.setTextColor(secondary);
        summary.setGravity(Gravity.CENTER);
        LinearLayout.LayoutParams stateParams = new LinearLayout.LayoutParams(-1, -2);
        stateParams.topMargin = Math.round(4f * density);
        content.addView(summary, stateParams);

        LinearLayout row = new LinearLayout(a);
        row.setOrientation(LinearLayout.HORIZONTAL);
        LinearLayout.LayoutParams rowParams = new LinearLayout.LayoutParams(-1, -2);
        rowParams.topMargin = gap;
        content.addView(row, rowParams);
        flatButton(a, row, "−50 ms", accent, touch, () -> {
            if (adjust(s, b, -50, false)) summary.setText(headline(b));
        });
        flatButton(a, row, "+50 ms", accent, touch, () -> {
            if (adjust(s, b, 50, false)) summary.setText(headline(b));
        });
        flatButton(a, row, "归零", accent, touch, () -> {
            if (adjust(s, b, 0, true)) summary.setText(headline(b));
        });

        View divider = new View(a);
        divider.setBackgroundColor((primary & 0x00FFFFFF) | 0x22000000);
        LinearLayout.LayoutParams dividerParams = new LinearLayout.LayoutParams(-1, Math.max(1, Math.round(density)));
        dividerParams.topMargin = gap;
        dividerParams.bottomMargin = Math.round(10f * density);
        content.addView(divider, dividerParams);

        TextView header = new TextView(a);
        header.setText("音轨");
        header.setTextSize(TypedValue.COMPLEX_UNIT_SP, 12f);
        header.setTextColor(secondary);
        header.setLetterSpacing(0.08f);
        content.addView(header);

        final TextView status = new TextView(a);
        status.setTextSize(TypedValue.COMPLEX_UNIT_SP, 13f);
        status.setTextColor(primary);
        status.setTextIsSelectable(true);
        status.setLineSpacing(Math.round(4f * density), 1f);
        LinearLayout.LayoutParams statusParams = new LinearLayout.LayoutParams(-1, -2);
        statusParams.topMargin = Math.round(6f * density);
        content.addView(status, statusParams);

        TextView note = new TextView(a);
        note.setText("相对画面调整声音，±10000 ms 内生效，仅本次播放有效；切集归零。音调跟随现有倍速读回，无单独开关。");
        note.setTextSize(TypedValue.COMPLEX_UNIT_SP, 12f);
        note.setTextColor(secondary);
        note.setLineSpacing(Math.round(3f * density), 1f);
        LinearLayout.LayoutParams noteParams = new LinearLayout.LayoutParams(-1, -2);
        noteParams.topMargin = gap;
        content.addView(note, noteParams);

        // A fixed height is what makes the dialog scroll: AlertDialog measures a custom view without a bound, so an
        // unconstrained ScrollView grows past the screen and swallows the drag instead of scrolling.
        ScrollView scroll = new ScrollView(a);
        scroll.addView(content);
        int maxHeight = Math.round(a.getResources().getDisplayMetrics().heightPixels * 0.62f);
        scroll.setLayoutParams(new LinearLayout.LayoutParams(-1, maxHeight));

        AlertDialog d = new AlertDialog.Builder(a).setTitle("音频同步")
            .setView(scroll).setNegativeButton("关闭", null).create();
        b.dialog = new WeakReference<>(d);
        Handler handler = new Handler(Looper.getMainLooper());
        Runnable refresh = new Runnable() {
            public void run() {
                if (!d.isShowing()) return;
                if (!current(s, b) || a.isFinishing() || a.isDestroyed()) { d.dismiss(); return; }
                long confirmed = clamp(b.player.getAudioDelay());
                String text = signed(confirmed) + " ms";
                if (!text.equals(value.getText().toString())) value.setText(text);
                String detail = headline(b);
                if (!detail.equals(summary.getText().toString())) summary.setText(detail);
                String body = info(b.player);
                if (!body.equals(status.getText().toString())) status.setText(body);
                handler.postDelayed(this, 250L);
            }
        };
        d.setOnDismissListener(ignored -> handler.removeCallbacks(refresh));
        d.show();
        refresh.run();
    }

    static String signed(long milliseconds) {
        return milliseconds > 0 ? "+" + milliseconds : Long.toString(milliseconds);
    }

    private static int themeColor(Context c, int attribute, int fallback) {
        TypedValue value = new TypedValue();
        if (!c.getTheme().resolveAttribute(attribute, value, true)) return fallback;
        if (value.type >= TypedValue.TYPE_FIRST_COLOR_INT && value.type <= TypedValue.TYPE_LAST_COLOR_INT) {
            return value.data;
        }
        if (value.resourceId != 0) {
            try {
                ColorStateList list = c.getResources().getColorStateList(value.resourceId);
                if (list != null) return list.getDefaultColor();
            } catch (RuntimeException ignored) { }
        }
        return fallback;
    }

    private static void flatButton(Activity a, LinearLayout row, String label, int color, int height, Runnable action) {
        TextView button = new TextView(a);
        button.setText(label);
        button.setTextSize(TypedValue.COMPLEX_UNIT_SP, 14f);
        button.setTextColor(color);
        button.setGravity(Gravity.CENTER);
        button.setMinHeight(height);
        button.setClickable(true);
        button.setFocusable(true);
        TypedValue ripple = new TypedValue();
        if (a.getTheme().resolveAttribute(android.R.attr.selectableItemBackground, ripple, true) && ripple.resourceId != 0) {
            button.setBackgroundResource(ripple.resourceId);
        }
        button.setOnClickListener(v -> action.run());
        LinearLayout.LayoutParams params = new LinearLayout.LayoutParams(0, height, 1f);
        row.addView(button, params);
    }
}
