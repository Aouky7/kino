// Compile-only ABI fixture; never include in a runtime artifact.
package okhttp3;
public final class HttpUrl {
    public static HttpUrl parse(String value) { throw new AssertionError(); }
}
