// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.util;

public class LOG {
    public static void i(String message) { throw new AssertionError("compile-only"); }
    public static void e(String message) { throw new AssertionError("compile-only"); }
    public static void trace(String tag, String key, String name, String state, String detail) {
        throw new AssertionError("compile-only");
    }
}
