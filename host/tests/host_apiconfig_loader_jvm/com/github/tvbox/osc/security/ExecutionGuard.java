// B5c1 harness double: records the capability the guard was asked for.
package com.github.tvbox.osc.security;

import java.util.ArrayList;
import java.util.List;

public final class ExecutionGuard {
    public static final List<String> calls = new ArrayList<String>();

    private ExecutionGuard() { }

    public static void reset() {
        calls.clear();
    }

    public static void require(String capability) {
        calls.add("require:" + capability);
    }
}
