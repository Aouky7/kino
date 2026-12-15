package com.github.tvbox.osc.cache;

import com.github.tvbox.osc.bean.VodInfo;
import fixture.Trace;

/** Recording JVM double for the history store seam. */
public final class VodHistoryStore {
    public static VodInfo nextInfo;
    public static boolean failSave;

    private VodHistoryStore() { }

    private static String text(Object value) {
        return value == null ? "null" : String.valueOf(value);
    }

    private static String info(VodInfo info) {
        return info == null ? "null:null:null"
                : text(info.id) + ":" + text(info.name) + ":" + text(info.pic);
    }

    public static VodRecordDao dao() {
        return new FakeVodRecordDao();
    }

    public static VodInfo getVodInfo(String apiUrl, String sourceKey, String vodId) {
        Trace.add("history.get:" + text(apiUrl) + ":" + text(sourceKey) + ":" + text(vodId));
        return nextInfo;
    }

    public static void saveHistory(VodRecordDao dao, String apiUrl, String sourceKey, VodInfo info) {
        Trace.add("history.save:" + (dao == null ? "null" : "dao") + ":"
                + text(apiUrl) + ":" + text(sourceKey) + ":" + info(info));
        if (failSave) {
            throw new IllegalStateException("save-fail");
        }
    }

    public static void removeSameNameVodRecords(VodRecordDao dao, String apiUrl, String sourceKey, VodInfo info) {
        Trace.add("history.remove:" + (dao == null ? "null" : "dao") + ":"
                + text(apiUrl) + ":" + text(sourceKey) + ":" + info(info));
    }
}
