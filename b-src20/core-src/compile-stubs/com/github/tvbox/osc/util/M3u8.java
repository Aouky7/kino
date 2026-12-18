// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.util;

public final class M3u8 {
    private M3u8() { }

    public static boolean isAd(String line) { throw new AssertionError("compile-only"); }
}
