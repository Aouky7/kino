// B5c1 harness double: the managed-source predicate is scripted per fixture.
package com.github.tvbox.osc.util;

import android.content.Context;
import java.util.ArrayList;
import java.util.List;

public final class LocalConfigSources {
    public static final List<String> calls = new ArrayList<String>();
    public static final List<String> managed = new ArrayList<String>();

    private LocalConfigSources() { }

    public static void reset() {
        calls.clear();
        managed.clear();
    }

    public static boolean isManaged(Context context, String url) {
        calls.add("isManaged:" + url);
        return managed.contains(url);
    }
}
