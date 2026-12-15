package com.github.tvbox.osc.cache;

import com.github.tvbox.osc.bean.VodInfo;
import fixture.Trace;

/** Recording JVM double for the collection store seam. */
public final class VodCollectStore {
    public static boolean failInsert;

    private VodCollectStore() { }

    private static String text(Object value) {
        return value == null ? "null" : String.valueOf(value);
    }

    private static String info(VodInfo info) {
        if (info == null) {
            return "null:null:null";
        }
        return text(info.id) + ":" + text(info.name) + ":" + text(info.pic);
    }

    public static void insertVodCollect(String sourceKey, VodInfo info) {
        Trace.add("collect.insert:" + text(sourceKey) + ":" + info(info));
        if (failInsert) {
            throw new IllegalStateException("collect-fail");
        }
    }

    public static void deleteVodCollect(int id) {
        Trace.add("collect.delete.id:" + id);
    }

    public static void deleteVodCollect(String sourceKey, VodInfo info) {
        Trace.add("collect.delete.info:" + text(sourceKey) + ":" + info(info));
    }

    public static void deleteVodCollectAll() {
        Trace.add("collect.delete.all");
    }
}
