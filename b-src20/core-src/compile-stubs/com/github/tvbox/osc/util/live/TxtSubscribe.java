// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.util.live;

import com.google.gson.JsonArray;

public final class TxtSubscribe {
    private TxtSubscribe() { }

    public static JsonArray parseToJsonArray(String text) { throw new AssertionError("compile-only"); }
}
