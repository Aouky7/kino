package android.os;

import core.search.fixture.SearchBridge;

public class Handler {
    public Handler() { }
    public Handler(Looper looper) { }
    public boolean post(Runnable runnable) {
        SearchBridge.event("handler.post");
        runnable.run();
        return true;
    }
    public boolean postDelayed(Runnable runnable, long delay) {
        SearchBridge.event("handler.postDelayed");
        runnable.run();
        return true;
    }
    public void removeCallbacks(Runnable runnable) { }
}
