// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.util;

import java.util.ArrayList;

public final class VideoParseRuler {
    private VideoParseRuler() { }

    public static void addHostFilter(String host, ArrayList filters) { throw new AssertionError("compile-only"); }
    public static void addHostRegex(String host, ArrayList regex) { throw new AssertionError("compile-only"); }
    public static void addHostRule(String host, ArrayList rules) { throw new AssertionError("compile-only"); }
    public static void addHostScript(String host, ArrayList scripts) { throw new AssertionError("compile-only"); }
    public static void clearRule() { throw new AssertionError("compile-only"); }
}
