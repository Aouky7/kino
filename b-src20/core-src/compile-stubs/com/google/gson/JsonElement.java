// Compile-only declaration; never include in a runtime artifact.
package com.google.gson;

public abstract class JsonElement {
    public String getAsString() { throw new AssertionError("compile-only"); }
    public int getAsInt() { throw new AssertionError("compile-only"); }
    public JsonObject getAsJsonObject() { throw new AssertionError("compile-only"); }
    public JsonArray getAsJsonArray() { throw new AssertionError("compile-only"); }
    public boolean isJsonObject() { throw new AssertionError("compile-only"); }
    public boolean isJsonPrimitive() { throw new AssertionError("compile-only"); }
    public boolean isJsonArray() { throw new AssertionError("compile-only"); }
    public boolean isJsonNull() { throw new AssertionError("compile-only"); }
}
