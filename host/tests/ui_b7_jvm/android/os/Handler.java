package android.os;

import core.ui.fixture.SchedulerBridge;

/** Posts immediately so the replay is single-threaded; not an Android main looper. */
public class Handler {
    public Handler() {
    }

    public Handler(Looper looper) {
    }

    public boolean post(Runnable runnable) {
        SchedulerBridge.event("handler.post");
        runnable.run();
        return true;
    }

    public boolean postDelayed(Runnable runnable, long delay) {
        SchedulerBridge.event("handler.postDelayed." + delay);
        runnable.run();
        return true;
    }

    public void removeCallbacks(Runnable runnable) {
        SchedulerBridge.event("handler.removeCallbacks");
    }
}
