package android.os;

import core.sourcelist.fixture.ListBridge;

public class Handler {
    public Handler() { }
    public Handler(Looper looper) { }
    public boolean post(Runnable runnable) {
        ListBridge.event("handler.post");
        runnable.run();
        return true;
    }
    public boolean postDelayed(Runnable runnable, long delay) {
        ListBridge.event("handler.postDelayed");
        runnable.run();
        return true;
    }
    public void removeCallbacks(Runnable runnable) { }
}
