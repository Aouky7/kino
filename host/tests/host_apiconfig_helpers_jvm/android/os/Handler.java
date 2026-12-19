// B5c1 harness double: Android Handler is not available on the JVM.  post() runs the
// runnable synchronously so the async jar-load chain stays deterministic.
package android.os;

import java.util.ArrayList;
import java.util.List;

public class Handler {
    public static final List<String> posts = new ArrayList<String>();

    public Handler() { }

    public Handler(Looper looper) { }

    public boolean post(Runnable runnable) {
        posts.add(runnable.getClass().getName());
        runnable.run();
        return true;
    }
}
