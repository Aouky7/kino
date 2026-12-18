// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.util;

public final class AES {
    private AES() { }

    public static boolean isJson(String text) { throw new AssertionError("compile-only"); }
    public static byte[] toBytes(String text) { throw new AssertionError("compile-only"); }
    public static String rightPadding(String text, String pad, int length) {
        throw new AssertionError("compile-only");
    }
    public static String CBC(String content, String iv, String key) {
        throw new AssertionError("compile-only");
    }
    public static String ECB(String content, String key) { throw new AssertionError("compile-only"); }
}
