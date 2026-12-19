// Compile-only declaration; never include in a runtime artifact.
package com.lzy.okgo;

public final class OkGo {

    private OkGo() {
    }

    public static OkGo getInstance() {
        throw new AssertionError("compile stub");
    }

    public void cancelTag(Object tag) {
        throw new AssertionError("compile stub");
    }
}
