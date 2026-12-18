// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.player;

public final class MediaUriResolver {
    private MediaUriResolver() { }

    public static String resolve(String base, String relative) {
        throw new AssertionError("compile-only");
    }
}
