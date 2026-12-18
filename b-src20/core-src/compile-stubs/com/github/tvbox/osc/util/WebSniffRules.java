// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.util;

import com.google.gson.JsonArray;

public final class WebSniffRules {
    private WebSniffRules() { }

    public static void load(JsonArray rules, JsonArray ads) { throw new AssertionError("compile-only"); }
}
