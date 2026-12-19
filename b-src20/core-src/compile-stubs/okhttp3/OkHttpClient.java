// Compile-only declaration; never include in a runtime artifact.
package okhttp3;

public class OkHttpClient {
    public Call newCall(Request request) { throw new AssertionError("compile-only"); }
}
