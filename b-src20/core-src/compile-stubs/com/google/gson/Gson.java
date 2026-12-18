// Compile-only declaration; never include in a runtime artifact.
package com.google.gson;

import java.lang.reflect.Type;

public class Gson {
    public <T> T fromJson(String json, Type type) { throw new AssertionError("compile-only"); }
    // The shipped ApiConfig calls the Class overload for a statically typed target.
    public <T> T fromJson(String json, Class<T> type) { throw new AssertionError("compile-only"); }
    public <T> T fromJson(JsonElement json, Type type) { throw new AssertionError("compile-only"); }
    public String toJson(Object object) { throw new AssertionError("compile-only"); }
    // Overloads matter: javac records the receiver's declared argument type, and the
    // shipped class calls the JsonElement form for a statically typed JsonElement.
    public String toJson(JsonElement element) { throw new AssertionError("compile-only"); }
}
