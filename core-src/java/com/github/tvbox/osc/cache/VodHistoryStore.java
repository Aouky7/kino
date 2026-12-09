package com.github.tvbox.osc.cache;

import com.github.tvbox.osc.bean.VodInfo;
import com.github.tvbox.osc.data.AppDataManager;
import com.google.gson.Gson;
import com.google.gson.reflect.TypeToken;
import com.orhanobut.hawk.Hawk;

import java.util.List;

public final class VodHistoryStore {
    private VodHistoryStore() {}

    public static VodInfo getVodInfo(String apiUrl, String sourceKey, String vodId) {
        VodRecord record = AppDataManager.get().getVodRecordDao().getVodRecord(apiUrl, sourceKey, vodId);
        if (record == null) {
            return null;
        }
        try {
            String json = record.dataJson;
            if (json == null || android.text.TextUtils.isEmpty(json)) {
                return null;
            }
            VodInfo info = RoomDataManger.getVodInfoGson().fromJson(json, new RoomDataManger$2().getType());
            if (info.name == null) {
                return null;
            }
            return info;
        } catch (Exception exception) {
            exception.printStackTrace();
            return null;
        }
    }

    public static void saveHistory(VodRecordDao dao, String apiUrl, String sourceKey, VodInfo info) {
        if (((Boolean) Hawk.get("history_merge", Boolean.FALSE)).booleanValue()) {
            removeSameNameVodRecords(dao, apiUrl, sourceKey, info);
        }
        VodRecord record = dao.getVodRecord(apiUrl, sourceKey, info.id);
        if (record == null) {
            record = new VodRecord();
            record.apiUrl = apiUrl;
        }
        record.sourceKey = sourceKey;
        record.vodId = info.id;
        record.updateTime = System.currentTimeMillis();
        record.dataJson = RoomDataManger.getVodInfoGson().toJson(info);
        dao.insert(record);
    }

    public static void removeSameNameVodRecords(VodRecordDao dao, String apiUrl, String sourceKey, VodInfo info) {
        String name = RoomDataManger.getVodRecordName(info);
        if (android.text.TextUtils.isEmpty(name)) {
            return;
        }
        List<VodRecord> records = dao.getAll(apiUrl, Integer.MAX_VALUE);
        for (VodRecord record : records) {
            if (android.text.TextUtils.equals(sourceKey, record.sourceKey)
                    && android.text.TextUtils.equals(info.id, record.vodId)) {
                continue;
            }
            try {
                VodInfo oldInfo = RoomDataManger.getVodInfoGson().fromJson(
                        record.dataJson, new RoomDataManger$4().getType());
                String oldName = RoomDataManger.getVodRecordName(oldInfo);
                if (android.text.TextUtils.equals(name, oldName)) {
                    dao.delete(record);
                }
            } catch (Exception exception) {
                continue;
            }
        }
    }
}
