// B5a harness double: fixed server address with a call log.
package com.github.tvbox.osc.server;

import java.util.ArrayList;
import java.util.List;

public class ControlManager {
    public static final String ADDRESS = "http://127.0.0.1:9978/";
    public static final List<String> calls = new ArrayList<String>();
    private static final ControlManager INSTANCE = new ControlManager();

    public static void reset() { calls.clear(); }

    public static ControlManager get() {
        calls.add("get");
        return INSTANCE;
    }

    public String getAddress(boolean local) {
        calls.add("getAddress:" + local);
        return ADDRESS;
    }
}
