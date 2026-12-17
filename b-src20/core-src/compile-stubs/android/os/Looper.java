// Compile-only declaration; never include in a runtime artifact.
package android.os;

public class Looper {
    public static Looper getMainLooper() { throw new AssertionError("compile-only"); }
}
