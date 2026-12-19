// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.util;

public final class MD5 {
    private MD5() { }

    public static String string2MD5(String source) { throw new AssertionError("compile-only"); }

    public static String encode(String source) { throw new AssertionError("compile-only"); }

    public static String getFileMd5(java.io.File file) { throw new AssertionError("compile-only"); }
}
