package com.github.tvbox.osc.cache;

import androidx.room.RoomDatabase;
import com.github.tvbox.osc.bean.VodInfo;
import com.github.tvbox.osc.data.AppDataBase;
import com.github.tvbox.osc.data.AppDataManager;
import com.google.gson.ExclusionStrategy;
import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import com.orhanobut.hawk.Hawk;

/** Room-backed collection/history facade and shared source helpers. */
public abstract class RoomDataManger {
    public static ExclusionStrategy vodInfoStrategy = new RoomDataManger$1();

    private RoomDataManger() {
    }

    public static String currentHistoryApi() {
        return ((String) Hawk.get("api_url", "")).trim();
    }

    public static Gson getVodInfoGson() {
        return new GsonBuilder().addSerializationExclusionStrategy(vodInfoStrategy).create();
    }

    public static String getVodRecordName(VodInfo info) {
        if (info != null && info.name != null) {
            return info.name.trim();
        }
        return "";
    }

    public static void setVodCollect(String sourceKey, VodInfo info, boolean collect) {
        RoomDatabase db = AppDataManager.get();
        db.runInTransaction(new $$ExternalSynthetic$kp$113ec91f8c0326b50903821e102e6c9f(collect, sourceKey, info));
    }

    public static void insertVodCollect(String sourceKey, VodInfo info) {
        VodCollectStore.insertVodCollect(sourceKey, info);
    }

    public static void deleteVodCollect(int id) {
        VodCollectStore.deleteVodCollect(id);
    }

    public static void deleteVodCollect(String sourceKey, VodInfo info) {
        VodCollectStore.deleteVodCollect(sourceKey, info);
    }

    public static void deleteVodCollectAll() {
        VodCollectStore.deleteVodCollectAll();
    }

    public static void insertVodRecord(String apiUrl, String sourceKey, VodInfo info) {
        AppDataBase db = AppDataManager.get();
        ((RoomDatabase) db).runInTransaction(
                new $$ExternalSynthetic$kp$c63fa0ff873f0af69e07720813413a61(db, apiUrl, sourceKey, info));
    }

    public static VodInfo getVodInfo(String apiUrl, String sourceKey, String vodId) {
        return VodHistoryStore.getVodInfo(apiUrl, sourceKey, vodId);
    }

    public static void saveHistory(VodRecordDao dao, String apiUrl, String sourceKey, VodInfo info) {
        VodHistoryStore.saveHistory(dao, apiUrl, sourceKey, info);
    }

    public static void removeSameNameVodRecords(VodRecordDao dao, String apiUrl, String sourceKey, VodInfo info) {
        VodHistoryStore.removeSameNameVodRecords(dao, apiUrl, sourceKey, info);
    }
}
