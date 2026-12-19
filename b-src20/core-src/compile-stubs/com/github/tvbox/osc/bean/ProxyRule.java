// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.bean;

import com.google.gson.JsonElement;
import java.util.List;

public class ProxyRule {
    public static List arrayFrom(JsonElement element) { throw new AssertionError("compile-only"); }
}
