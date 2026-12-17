// Compile-only declaration; never include in a runtime artifact.
package android.text;

public final class TextUtils {
    public static boolean isEmpty(CharSequence value) { throw new AssertionError("compile-only"); }
    public static boolean equals(CharSequence left, CharSequence right) { throw new AssertionError("compile-only"); }
}
