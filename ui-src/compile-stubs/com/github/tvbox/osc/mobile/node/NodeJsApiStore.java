// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.mobile.node;

/**
 * Compile-only mirror of the shipped node api store: the md5 helper, the node url predicate, the
 * cache-duration pair the save path copies and the active-url reset.
 */
public final class NodeJsApiStore {

    public static final NodeJsApiStore INSTANCE = null;

    public String md5(String value) {
        throw new AssertionError("compile stub");
    }

    public boolean isNodeUrl(String url) {
        throw new AssertionError("compile stub");
    }

    public int cacheDurationMinutes(String url) {
        throw new AssertionError("compile stub");
    }

    public void setCacheDurationMinutes(String url, int minutes) {
        throw new AssertionError("compile stub");
    }

    public void clearActive() {
        throw new AssertionError("compile stub");
    }

    public void setActive(String apiUrl) {
        throw new AssertionError("compile stub");
    }

    public com.github.tvbox.osc.bean.SourceBean preferredSource() {
        throw new AssertionError("compile stub");
    }
}
