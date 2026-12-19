// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.mobile.node;

/** Compile-only mirror of the shipped node api store: the batch only needs the md5 helper. */
public final class NodeJsApiStore {

    public static final NodeJsApiStore INSTANCE = null;

    public String md5(String value) {
        throw new AssertionError("compile stub");
    }
}
