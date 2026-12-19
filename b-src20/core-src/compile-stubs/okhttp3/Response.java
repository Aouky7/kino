// Compile-only declaration; never include in a runtime artifact.
package okhttp3;

public class Response implements java.io.Closeable {
    public ResponseBody body() { throw new AssertionError("compile-only"); }

    public int code() { throw new AssertionError("compile-only"); }

    public boolean isSuccessful() { throw new AssertionError("compile-only"); }

    public void close() { throw new AssertionError("compile-only"); }
}
