// B5c1 harness double: records the jar paths and returns the scripted load result.
package com.github.catvod.crawler;

import java.util.ArrayList;
import java.util.List;

public class JarLoader {
    public static final List<String> calls = new ArrayList<String>();
    public static boolean result = true;
    public static int constructed = 0;

    public JarLoader() {
        constructed++;
    }

    public static void reset(boolean loadResult) {
        calls.clear();
        result = loadResult;
        constructed = 0;
    }

    public boolean load(String path) {
        calls.add("load:" + path);
        return result;
    }

    public void clear() {
        calls.add("clear");
    }
}
