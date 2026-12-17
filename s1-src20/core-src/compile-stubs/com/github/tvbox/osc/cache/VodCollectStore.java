// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.cache;

import com.github.tvbox.osc.bean.VodInfo;

public final class VodCollectStore {
    public static void insertVodCollect(String sourceKey, VodInfo info) { throw new AssertionError("compile-only"); }
    public static void deleteVodCollect(int id) { throw new AssertionError("compile-only"); }
    public static void deleteVodCollect(String sourceKey, VodInfo info) { throw new AssertionError("compile-only"); }
    public static void deleteVodCollectAll() { throw new AssertionError("compile-only"); }
}
