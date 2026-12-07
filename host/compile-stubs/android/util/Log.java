// Compile-only ABI fixture; never include in a runtime artifact.
package android.util;
public class Log {
    public static int e(String tag, String message) { throw new AssertionError(); }
    public static int e(String tag, String message, Throwable error) { throw new AssertionError(); }
    public static int i(String tag, String message) { throw new AssertionError(); }
    public static int w(String tag, String message) { throw new AssertionError(); }
    public static int w(String tag, String message, Throwable error) { throw new AssertionError(); }
}
