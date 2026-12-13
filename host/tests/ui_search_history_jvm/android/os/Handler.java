package android.os;

/** Test double: never posts anything, because the replay never reaches the handler path. */
public class Handler {
    public Handler() {
    }

    public Handler(Looper looper) {
    }

    public boolean post(Runnable runnable) {
        return true;
    }

    public boolean postDelayed(Runnable runnable, long delay) {
        return true;
    }

    public void removeCallbacks(Runnable runnable) {
    }
}
