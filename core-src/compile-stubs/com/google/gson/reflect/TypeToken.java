// Compile-only declaration; never include in a runtime artifact.
package com.google.gson.reflect;

import java.lang.reflect.Type;

public class TypeToken<T> {
    public Type getType() { throw new AssertionError("compile-only"); }
}
