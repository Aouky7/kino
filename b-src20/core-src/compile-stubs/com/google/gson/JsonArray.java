// Compile-only declaration; never include in a runtime artifact.
package com.google.gson;

import java.util.Iterator;

public class JsonArray extends JsonElement implements Iterable {
    public Iterator iterator() { throw new AssertionError("compile-only"); }
    public int size() { throw new AssertionError("compile-only"); }
    public JsonElement get(int index) { throw new AssertionError("compile-only"); }
    public void add(JsonElement element) { throw new AssertionError("compile-only"); }
}
