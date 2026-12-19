package android.util;

import core.ui.fixture.SchedulerBridge;

/** Log stand-in: warnings land in the shared event log instead of logcat. */
public final class Log {

    private Log() {
    }

    public static int w(String tag, String message, Throwable error) {
        SchedulerBridge.event("log.w:" + tag + ":" + message + ":"
                + (error == null ? "null" : error.getClass().getName()));
        return 0;
    }
}
