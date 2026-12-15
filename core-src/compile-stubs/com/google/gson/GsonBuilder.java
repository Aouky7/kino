// Compile-only declaration; never include in a runtime artifact.
package com.google.gson;

public class GsonBuilder {
    public GsonBuilder addSerializationExclusionStrategy(ExclusionStrategy strategy) { throw new AssertionError("compile-only"); }
    public Gson create() { throw new AssertionError("compile-only"); }
}
