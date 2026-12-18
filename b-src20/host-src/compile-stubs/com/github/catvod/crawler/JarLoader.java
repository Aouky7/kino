// Compile-only declaration; never include in a runtime artifact.
package com.github.catvod.crawler;

public class JarLoader {
    public boolean load(String path) { throw new AssertionError("compile-only"); }
    public void clear() { throw new AssertionError("compile-only"); }
}
