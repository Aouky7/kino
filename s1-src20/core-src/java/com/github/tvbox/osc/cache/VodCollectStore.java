package com.github.tvbox.osc.cache;

import com.github.tvbox.osc.bean.VodInfo;
import com.github.tvbox.osc.data.AppDataManager;

public final class VodCollectStore {
    private VodCollectStore() {}

    public static void insertVodCollect(String sourceKey, VodInfo info) {
        if (AppDataManager.get().getVodCollectDao().getVodCollect(sourceKey, info.id) != null) {
            return;
        }
        VodCollect collect = new VodCollect();
        collect.sourceKey = sourceKey;
        collect.vodId = info.id;
        collect.updateTime = System.currentTimeMillis();
        collect.name = info.name;
        collect.pic = info.pic;
        AppDataManager.get().getVodCollectDao().insert(collect);
    }

    public static void deleteVodCollect(int id) {
        AppDataManager.get().getVodCollectDao().delete(id);
    }

    public static void deleteVodCollect(String sourceKey, VodInfo info) {
        VodCollect collect = AppDataManager.get().getVodCollectDao().getVodCollect(sourceKey, info.id);
        if (collect != null) {
            AppDataManager.get().getVodCollectDao().delete(collect);
        }
    }

    public static void deleteVodCollectAll() {
        AppDataManager.get().getVodCollectDao().deleteAll();
    }
}
