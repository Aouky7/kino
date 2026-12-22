package com.github.tvbox.osc.mobile.ui.player;

import android.content.Context;
import android.widget.Toast;

import androidx.compose.material.icons.Icons;
import androidx.compose.material.icons.rounded.DownloadKt;

import java.lang.reflect.Field;
import java.lang.reflect.Method;
import java.util.List;
import java.util.Map;

import kotlin.Unit;
import kotlin.jvm.functions.Function0;

/** Adds a "下载" row to the player menu; delegates to the download plugin by reflection. */
public final class DownloadMenuEntry {
    private DownloadMenuEntry() {}

    public static void add(Object session, List list) {
        if (session == null || list == null) return;
        try {
            list.add(new MenuEntry("下载",
                    DownloadKt.getDownload(Icons.Rounded.INSTANCE),
                    null, false, new Action(session)));
        } catch (Throwable ignored) {
        }
    }

    static final class Action implements Function0 {
        private final Object session;

        Action(Object session) {
            this.session = session;
        }

        public Object invoke() {
            try {
                Object request = field(session, "mediaRequest");
                if (request == null) {
                    toast("没有可下载的内容");
                    return Unit.INSTANCE;
                }
                String url = (String) call(request, "getUrl");
                Object headers = call(request, "getHeaders");
                String title = (String) call(request, "getTitle");
                if (url == null || url.isEmpty()) {
                    toast("没有可下载的地址");
                    return Unit.INSTANCE;
                }
                Class<?> core = Class.forName("com.github.tvbox.osc.mobile.ext.download.DownloadCore");
                Object id = core.getMethod("enqueue", String.class, Map.class, String.class)
                        .invoke(null, url, headers, title);
                toast(id != null ? "已加入下载" : "下载插件未安装或未启用");
            } catch (Throwable e) {
                toast("下载失败：" + e.getMessage());
            }
            return Unit.INSTANCE;
        }
    }

    private static Object field(Object obj, String name) throws Exception {
        Class<?> c = obj.getClass();
        while (c != null) {
            try {
                Field f = c.getDeclaredField(name);
                f.setAccessible(true);
                return f.get(obj);
            } catch (NoSuchFieldException e) {
                c = c.getSuperclass();
            }
        }
        return null;
    }

    private static Object call(Object obj, String name) throws Exception {
        Method m = obj.getClass().getMethod(name);
        return m.invoke(obj);
    }

    private static void toast(String text) {
        try {
            Context ctx = (Context) Class.forName("android.app.ActivityThread")
                    .getMethod("currentApplication").invoke(null);
            if (ctx != null) Toast.makeText(ctx, text, Toast.LENGTH_SHORT).show();
        } catch (Throwable ignored) {
        }
    }
}
