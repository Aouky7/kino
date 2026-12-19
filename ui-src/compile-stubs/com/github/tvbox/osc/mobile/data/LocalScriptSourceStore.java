// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.mobile.data;

/**
 * Compile-only mirror of the shipped local-script aggregate store.  The batch only reads the
 * aggregate api text and the configuration name it reports.
 */
public final class LocalScriptSourceStore {

    public static final LocalScriptSourceStore INSTANCE = null;

    public String aggregateApi() {
        throw new AssertionError("compile stub");
    }

    public String configName() {
        throw new AssertionError("compile stub");
    }

    public boolean isAggregate(String url) {
        throw new AssertionError("compile stub");
    }
}
