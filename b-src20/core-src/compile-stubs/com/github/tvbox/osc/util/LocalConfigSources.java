// Compile-only declaration; never include in a runtime artifact.
// The shipped class lives outside the host DEX and is resolved at run time.
package com.github.tvbox.osc.util;

import android.content.Context;

public final class LocalConfigSources {
    private LocalConfigSources() { }

    public static boolean isManaged(Context context, String url) {
        throw new AssertionError("compile-only");
    }
}
