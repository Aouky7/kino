// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.util;

import java.util.Map;

public final class Proxy {
    private Proxy() { }

    public static Object[] itv(Map map) { throw new AssertionError("compile-only"); }
}
