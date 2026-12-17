// Compile-only declaration; never include in a runtime artifact.
package com.google.gson;

public class JsonParser {
    public static JsonElement parseString(String json) { throw new AssertionError("compile-only"); }
}
