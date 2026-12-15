// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.cache;

import com.github.tvbox.osc.bean.VodInfo;

public final class VodHistoryStore {
    public static VodInfo getVodInfo(String apiUrl, String sourceKey, String vodId) { throw new AssertionError("compile-only"); }
    public static void saveHistory(VodRecordDao dao, String apiUrl, String sourceKey, VodInfo info) { throw new AssertionError("compile-only"); }
    public static void removeSameNameVodRecords(VodRecordDao dao, String apiUrl, String sourceKey, VodInfo info) { throw new AssertionError("compile-only"); }
}
