// Compile-only declaration; never include in a runtime artifact.
package android.util;

public final class Base64 {
    public static final int DEFAULT = 0;

    public static byte[] decode(String text, int flags) { throw new AssertionError("compile-only"); }
    public static String encodeToString(byte[] data, int flags) { throw new AssertionError("compile-only"); }
}
