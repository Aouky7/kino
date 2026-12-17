// Compile-only declaration; never include in a runtime artifact.
package okhttp3;

public class Response {
    public ResponseBody body() { throw new AssertionError("compile-only"); }
}
