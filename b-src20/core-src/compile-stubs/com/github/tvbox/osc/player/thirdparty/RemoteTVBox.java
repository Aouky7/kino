// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.player.thirdparty;

import java.util.Map;

public class RemoteTVBox {
    public static void post(String url, Map params, okhttp3.Callback callback) {
        throw new AssertionError("compile-only");
    }
}
