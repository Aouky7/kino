// Compile-only ABI fixture; never include in a runtime artifact.
package okhttp3;
public interface Call {
    void enqueue(Callback callback);
    void cancel();
    interface Factory { Call newCall(Request request); }
}
