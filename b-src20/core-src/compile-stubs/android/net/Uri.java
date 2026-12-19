// Compile-only declaration; never include in a runtime artifact.
package android.net;

public abstract class Uri {
    public static Uri parse(String uri) { throw new AssertionError("compile-only"); }

    public String getQueryParameter(String key) { throw new AssertionError("compile-only"); }
}
