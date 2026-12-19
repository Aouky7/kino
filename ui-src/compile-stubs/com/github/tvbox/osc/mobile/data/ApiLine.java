// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.mobile.data;

/**
 * Compile-only mirror of the shipped source-line value object.  {@code refresh} builds one per
 * persisted line; the released class keeps its own constructor and accessors.
 */
public final class ApiLine {

    public ApiLine(String name, String url, String api) {
        throw new AssertionError("compile stub");
    }

    public final boolean isNode() {
        throw new AssertionError("compile stub");
    }

    public final String getUrl() {
        throw new AssertionError("compile stub");
    }
}
