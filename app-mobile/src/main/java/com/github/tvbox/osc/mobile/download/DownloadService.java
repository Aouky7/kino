package com.github.tvbox.osc.mobile.download;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Context;
import android.content.Intent;
import android.os.Build;
import android.os.Handler;
import android.os.IBinder;
import android.os.Looper;
import android.util.Log;

/**
 * Host-side foreground service that keeps the download plugin's engine alive and
 * mirrors its state to a notification. All engine work lives in the download plugin.
 */
public final class DownloadService extends Service {
    private static final String TAG = "KinoDownloadService";
    private static final String CHANNEL = "kino_download";
    private static final int NOTIF_ID = 0x4b44;
    private final Handler handler = new Handler(Looper.getMainLooper());

    // 类名在运行时拼出，避免发布版把下载插件引擎折进宿主引用。
    private static Class<?> core(Context context) throws ClassNotFoundException {
        return Class.forName(context.getPackageName() + ".ext.download.DownloadCore");
    }
    private final Runnable tick = new Runnable() {
        public void run() {
            try {
                Context app = getApplicationContext();
                String summary = String.valueOf(call(app, "summaryShort"));
                boolean active = Boolean.TRUE.equals(call(app, "hasActive"));
                NotificationManager nm = (NotificationManager) getSystemService(NOTIFICATION_SERVICE);
                if (nm != null) nm.notify(NOTIF_ID, build(summary));
                if (!active) {
                    stopForeground(true);
                    stopSelf();
                    return;
                }
            } catch (Throwable e) {
                Log.w(TAG, "plugin state unavailable", e);
                stopForeground(true);
                stopSelf();
                return;
            }
            handler.postDelayed(this, 1000L);
        }
    };

    public void onCreate() {
        super.onCreate();
        createChannel();
        startForeground(NOTIF_ID, build("正在准备下载…"));
        try {
            callWithContext("attach", getApplicationContext());
            callWithContext("resumePending", getApplicationContext());
        } catch (Throwable e) {
            Log.w(TAG, "download plugin unavailable", e);
            stopForeground(true);
            stopSelf();
            return;
        }
        handler.postDelayed(tick, 600L);
    }

    public int onStartCommand(Intent intent, int flags, int startId) {
        return START_STICKY;
    }

    public void onDestroy() {
        handler.removeCallbacks(tick);
        super.onDestroy();
    }

    public IBinder onBind(Intent intent) {
        return null;
    }

    private void createChannel() {
        if (Build.VERSION.SDK_INT < 26) return;
        try {
            NotificationManager nm = (NotificationManager) getSystemService(NOTIFICATION_SERVICE);
            if (nm == null) return;
            NotificationChannel ch = new NotificationChannel(CHANNEL, "下载", NotificationManager.IMPORTANCE_LOW);
            ch.setShowBadge(false);
            nm.createNotificationChannel(ch);
        } catch (Throwable ignored) {
        }
    }

    @SuppressWarnings("deprecation")
    private Notification build(String text) {
        Intent intent = new Intent();
        intent.setClassName(getPackageName(), "com.github.tvbox.osc.mobile.ext.download.DownloadActivity");
        intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_SINGLE_TOP);
        PendingIntent pi = PendingIntent.getActivity(this, 0, intent,
                PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
        Notification.Builder b;
        if (Build.VERSION.SDK_INT >= 26) b = new Notification.Builder(this, CHANNEL);
        else b = new Notification.Builder(this);
        b.setSmallIcon(android.R.drawable.stat_sys_download);
        b.setContentTitle("Kino 下载");
        b.setContentText(text);
        b.setContentIntent(pi);
        b.setOngoing(true);
        b.setOnlyAlertOnce(true);
        b.setVisibility(Notification.VISIBILITY_PUBLIC);
        return b.build();
    }

    private static Object call(Context host, String name) throws Exception {
        return core(host).getMethod(name).invoke(null);
    }

    private static void callWithContext(String name, Context context) throws Exception {
        core(context).getMethod(name, Context.class).invoke(null, context);
    }
}
