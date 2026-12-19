// Compile-only declaration; never include in a runtime artifact.
package com.github.catvod.crawler;

public final class JsLoader {

    private JsLoader() {
    }

    public static void stopSearch() {
        throw new AssertionError("compile stub");
    }
}
