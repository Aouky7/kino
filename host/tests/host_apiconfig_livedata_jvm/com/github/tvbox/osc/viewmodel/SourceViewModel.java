// B5a harness double: only the static runtime-cache entry ApiConfig calls.
package com.github.tvbox.osc.viewmodel;

public class SourceViewModel {
    public static int clearRuntimeCacheCalls = 0;

    public static void reset() {
        clearRuntimeCacheCalls = 0;
    }

    public static void clearRuntimeCache() {
        clearRuntimeCacheCalls++;
    }
}
