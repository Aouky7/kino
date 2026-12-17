// Compile-only declaration; never include in a runtime artifact.
package android.os;

public class Handler {
    public boolean post(Runnable runnable) { throw new AssertionError("compile-only"); }
}
