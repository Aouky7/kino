// Compile-only declaration; never include in a runtime artifact.
package com.google.gson;

import java.lang.reflect.Type;

public class Gson {
    public <T> T fromJson(String json, Type type) { throw new AssertionError("compile-only"); }
    public String toJson(Object object) { throw new AssertionError("compile-only"); }
}
