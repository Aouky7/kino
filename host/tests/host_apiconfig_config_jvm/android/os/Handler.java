// B5a harness double: Android Handler is not available on the JVM.
package android.os;

public class Handler {
    public Handler() { }
    public Handler(Looper looper) { }
    public boolean post(Runnable runnable) { return true; }
}
