// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.api;

/** Compile-only mirror of the shipped load callback the activation hands to the host. */
public interface ApiConfig$LoadConfigCallback {

    void success();

    void error(String message);

    void notice(String message);
}
