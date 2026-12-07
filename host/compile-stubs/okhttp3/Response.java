// Compile-only ABI fixture; never include in a runtime artifact.
package okhttp3;
public final class Response implements java.io.Closeable {
    public boolean isSuccessful() { throw new AssertionError(); }
    public int code() { throw new AssertionError(); }
    public ResponseBody body() { throw new AssertionError(); }
    public void close() { throw new AssertionError(); }
}
