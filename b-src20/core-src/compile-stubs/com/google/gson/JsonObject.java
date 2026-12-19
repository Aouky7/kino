// Compile-only declaration; never include in a runtime artifact.
package com.google.gson;

import java.util.Set;

public class JsonObject extends JsonElement {
    public boolean has(String name) { throw new AssertionError("compile-only"); }
    public JsonElement get(String name) { throw new AssertionError("compile-only"); }
    public JsonObject getAsJsonObject(String name) { throw new AssertionError("compile-only"); }
    public JsonArray getAsJsonArray(String name) { throw new AssertionError("compile-only"); }
    public Set keySet() { throw new AssertionError("compile-only"); }
    public void add(String name, JsonElement value) { throw new AssertionError("compile-only"); }

    public void addProperty(String name, String value) { throw new AssertionError("compile-only"); }

    public Set entrySet() { throw new AssertionError("compile-only"); }
}
