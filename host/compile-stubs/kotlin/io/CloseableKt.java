// Compile-only ABI fixture; never include in a runtime artifact.
package kotlin.io;
public final class CloseableKt {
    public static void closeFinally(java.io.Closeable resource, Throwable cause) { throw new AssertionError(); }
}
