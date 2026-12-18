// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.util;

public final class AdBlocker {
    private AdBlocker() { }

    public static boolean isEmpty() { throw new AssertionError("compile-only"); }
    public static boolean hasHost(String host) { throw new AssertionError("compile-only"); }
    public static void addAdHost(String host) { throw new AssertionError("compile-only"); }
}
