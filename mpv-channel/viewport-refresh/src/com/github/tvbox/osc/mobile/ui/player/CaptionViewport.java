package com.github.tvbox.osc.mobile.ui.player;

import android.graphics.Rect;
import android.view.SurfaceView;
import android.view.TextureView;
import android.view.View;
import android.view.ViewGroup;
import com.koreplay.player.mpv.MpvPlayer;
import java.lang.ref.WeakReference;
import java.util.WeakHashMap;

/** Caption geometry follows the visible window, never the video's one-to-one zoom. */
public final class CaptionViewport {
    private static final WeakHashMap<View, Watcher> WATCHERS = new WeakHashMap<>();

    private CaptionViewport() {}

    public static int[] fit(View host, int[] size, int scale) {
        int width = host.getMeasuredWidth(), height = host.getMeasuredHeight();
        if (scale != 4 || width <= 0 || height <= 0 || size[0] <= 0 || size[1] <= 0
                || size[0] <= width && size[1] <= height) return size;
        double factor = Math.min((double) width / size[0], (double) height / size[1]);
        return new int[] {Math.max(1, (int) (size[0] * factor)),
                          Math.max(1, (int) (size[1] * factor))};
    }

    public static void update(PlayerSession session) {
        MpvPlayer player = MpvSubtitleHost.player(session);
        if (player == null) return;
        ViewGroup host = session.getHost();
        View render = session.getScale() == 4 ? render(session.getVideoView()) : null;
        if (host != null) watch(session, host);
        if (render != null) watch(session, render);
        if (render == null || render.getWidth() <= 0 || render.getHeight() <= 0
                || host.getWidth() <= 0 || host.getHeight() <= 0) {
            player.setSubtitleViewport(0f, 0f, 1f, 1f);
            return;
        }
        android.view.ViewParent parent = render.getParent();
        while (parent != null && parent != host) parent = parent.getParent();
        if (parent != host) {
            player.setSubtitleViewport(0f, 0f, 1f, 1f);
            return;
        }
        Rect bounds = new Rect(0, 0, render.getWidth(), render.getHeight());
        host.offsetDescendantRectToMyCoords(render, bounds);
        float width = bounds.width(), height = bounds.height();
        float left = Math.max(0, -bounds.left) / width;
        float top = Math.max(0, -bounds.top) / height;
        float right = Math.min(width, host.getWidth() - bounds.left) / width;
        float bottom = Math.min(height, host.getHeight() - bounds.top) / height;
        if (right > left && bottom > top) player.setSubtitleViewport(left, top, right, bottom);
    }

    private static void watch(PlayerSession session, View view) {
        if (WATCHERS.containsKey(view)) return;
        Watcher watcher = new Watcher(session);
        WATCHERS.put(view, watcher);
        view.addOnLayoutChangeListener(watcher);
    }

    private static final class Watcher implements View.OnLayoutChangeListener {
        private final WeakReference<PlayerSession> session;

        Watcher(PlayerSession session) { this.session = new WeakReference<>(session); }

        @Override public void onLayoutChange(View view, int left, int top, int right, int bottom,
                int oldLeft, int oldTop, int oldRight, int oldBottom) {
            PlayerSession current = session.get();
            if (current == null) {
                view.removeOnLayoutChangeListener(this);
                WATCHERS.remove(view);
            } else update(current);
        }
    }

    private static View render(View view) {
        if (view instanceof TextureView || view instanceof SurfaceView) return view;
        if (view instanceof ViewGroup) {
            ViewGroup group = (ViewGroup) view;
            for (int i = 0; i < group.getChildCount(); i++) {
                View found = render(group.getChildAt(i));
                if (found != null) return found;
            }
        }
        return null;
    }
}
